#!/usr/bin/env python3
"""
Pet Supply USA — 18 Canonical Buying Guides Validator & Admin GraphQL Migrator
Python 3 standard library only. Defaults to --dry-run.

Validates:
  - Exactly 18 guides matching canonical slugs in docs/llms.txt
  - Every quick_verdict is 150-250 words
  - Every guide has 3-5 FAQ items
  - Every guide has semantic HTML comparison table (table.comparison-table)
  - Zero duplicate /collections/*/products/* links inside body_html or comparison_rows

With --apply and SHOPIFY_ADMIN_TOKEN in .env:
  - Ensures blog handle='pet-guides' exists
  - Upserts all 18 articles (title, handle, body_html, published=True)
  - Resolves featured_product_handles to Product GIDs
  - Writes guides.quick_verdict, guides.featured_products, guides.faq via metafieldsSet
  - Creates 301 redirects via urlRedirectCreate for every mapped legacy_path
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
GUIDES_JSON = ROOT / "data" / "buying_guides_18.json"
LLMS_TXT = ROOT / "docs" / "llms.txt"
DEFAULT_SNAPSHOT_DIR = ROOT / "data" / "snapshots"


def load_env(env_path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if env_path.exists():
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            values[k.strip()] = v.strip().strip('"').strip("'")
    for key in ("SHOPIFY_SHOP", "SHOPIFY_ADMIN_TOKEN", "SHOPIFY_API_VERSION"):
        if os.environ.get(key):
            values[key] = os.environ[key]
    return values


def word_count(text: str) -> int:
    return len(re.findall(r"\b[\w'-]+\b", text or ""))


def validate_guides(guides: list[dict[str, Any]]) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    llms_text = LLMS_TXT.read_text(encoding="utf-8")
    expected_handles = re.findall(r"https://petssupplyusa\.com/blogs/pet-guides/([a-z0-9-]+)", llms_text)
    actual_handles = [g.get("handle", "") for g in guides]

    if len(guides) != 18:
        errors.append(f"Expected 18 buying guides, found {len(guides)}")
    if set(expected_handles) != set(actual_handles):
        missing = sorted(set(expected_handles) - set(actual_handles))
        extra = sorted(set(actual_handles) - set(expected_handles))
        if missing:
            errors.append(f"Missing canonical handles from docs/llms.txt: {missing}")
        if extra:
            errors.append(f"Unexpected non-canonical handles: {extra}")

    for g in guides:
        h = g.get("handle", "(missing)")
        qv = (g.get("quick_verdict") or "").strip()
        wc = word_count(qv)
        if wc < 150 or wc > 250:
            errors.append(f"{h}: quick_verdict has {wc} words (must be 150-250)")

        faqs = g.get("faq") or []
        if not (3 <= len(faqs) <= 5):
            errors.append(f"{h}: has {len(faqs)} FAQ items (must be 3-5)")
        for idx, item in enumerate(faqs, 1):
            if not (item.get("question") and item.get("answer")):
                errors.append(f"{h}: FAQ #{idx} missing question or answer")

        rows = g.get("comparison_rows") or []
        if len(rows) < 3:
            errors.append(f"{h}: has {len(rows)} comparison_rows (minimum 3)")
        for r in rows:
            url = r.get("product_url", "")
            if "/collections/" in url and "/products/" in url:
                errors.append(f"{h}: non-canonical collection-scoped product URL: {url}")

        body = g.get("body_html") or ""
        if "comparison-table" not in body or "<th scope=\"col\">" not in body:
            errors.append(f"{h}: body_html missing semantic table.comparison-table with <th scope=\"col\">")
        if re.search(r"/collections/[^\"']+/products/", body):
            errors.append(f"{h}: body_html contains duplicate /collections/*/products/* URL")

        feat = g.get("featured_product_handles") or []
        if not (2 <= len(feat) <= 4):
            warnings.append(f"{h}: featured_product_handles count is {len(feat)} (recommended 2-4)")

    return errors, warnings


def gql_call(shop: str, token: str, api_version: str, query: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
    endpoint = f"https://{shop.replace('https://', '').replace('http://', '').strip('/')}/admin/api/{api_version}/graphql.json"
    req = urllib.request.Request(
        endpoint,
        data=json.dumps({"query": query, "variables": variables or {}}).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-Shopify-Access-Token": token,
            "User-Agent": "PetSupplyUSA-GuideMigrator/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")[:300]
        raise RuntimeError(f"HTTP {exc.code}: {detail}") from exc
    if body.get("errors"):
        raise RuntimeError(json.dumps(body["errors"]))
    return body.get("data", {})


def ensure_blog(shop: str, token: str, api_version: str) -> str:
    q = """
    query {
      blogs(first: 20) {
        nodes { id handle title }
      }
    }
    """
    blogs = gql_call(shop, token, api_version, q).get("blogs", {}).get("nodes", [])
    for b in blogs:
        if b["handle"] == "pet-guides":
            return b["id"]
    m = """
    mutation($blog: BlogCreateInput!) {
      blogCreate(blog: $blog) {
        blog { id handle }
        userErrors { field message }
      }
    }
    """
    res = gql_call(shop, token, api_version, m, {"blog": {"title": "Buying Guides", "handle": "pet-guides"}})["blogCreate"]
    if res["userErrors"]:
        raise RuntimeError(f"Failed creating blog pet-guides: {res['userErrors']}")
    return res["blog"]["id"]


def capture_pre_mutation_snapshot(
    guides: list[dict[str, Any]],
    shop: str,
    token: str,
    api_version: str,
) -> dict[str, Any]:
    """Capture read-only pre-change state for blog, articles, metafields, and redirects."""
    blogs_q = """
    query {
      blogs(first: 20) {
        nodes { id handle title }
      }
    }
    """
    blogs = gql_call(shop, token, api_version, blogs_q).get("blogs", {}).get("nodes", [])
    blog_node = next((b for b in blogs if b.get("handle") == "pet-guides"), None)
    blog_snap: dict[str, Any] = (
        {"existed": True, "id": blog_node["id"], "handle": blog_node["handle"], "title": blog_node.get("title")}
        if blog_node
        else {"existed": False, "id": None, "handle": "pet-guides", "title": None}
    )

    art_q = """
    query($query: String!) {
      articles(first: 5, query: $query) {
        nodes {
          id
          handle
          title
          body
          summary
          isPublished
          blog { id handle }
          metafields(first: 10, namespace: "guides") {
            nodes { id namespace key type value }
          }
        }
      }
    }
    """
    article_snaps: list[dict[str, Any]] = []
    legacy_paths: list[str] = []
    seen_paths: set[str] = set()

    for g in guides:
        h = g["handle"]
        nodes = gql_call(shop, token, api_version, art_q, {"query": f"handle:{h}"}).get("articles", {}).get("nodes", [])
        existing = next(
            (a for a in nodes if a.get("handle") == h and (a.get("blog") or {}).get("handle") == "pet-guides"),
            None,
        )
        if existing:
            mf_map: dict[str, dict[str, Any]] = {}
            for mf in (existing.get("metafields") or {}).get("nodes", []):
                mf_map[mf["key"]] = {"id": mf.get("id"), "type": mf.get("type"), "value": mf.get("value")}
            article_snaps.append(
                {
                    "handle": h,
                    "existed": True,
                    "id": existing["id"],
                    "title": existing.get("title"),
                    "body": existing.get("body"),
                    "summary": existing.get("summary"),
                    "isPublished": existing.get("isPublished"),
                    "metafields": mf_map,
                }
            )
        else:
            article_snaps.append({"handle": h, "existed": False, "id": None, "metafields": {}})

        target = f"/blogs/pet-guides/{h}"
        for legacy in g.get("legacy_paths") or []:
            if legacy != target and legacy not in seen_paths:
                seen_paths.add(legacy)
                legacy_paths.append(legacy)

    redir_q = """
    query($query: String!) {
      urlRedirects(first: 5, query: $query) {
        nodes { id path target }
      }
    }
    """
    redirect_snaps: list[dict[str, Any]] = []
    for path in legacy_paths:
        rnodes = gql_call(shop, token, api_version, redir_q, {"query": f"path:{path}"}).get("urlRedirects", {}).get("nodes", [])
        match = next((r for r in rnodes if r.get("path") == path), None)
        if match:
            redirect_snaps.append({"path": path, "existed": True, "id": match["id"], "target": match.get("target")})
        else:
            redirect_snaps.append({"path": path, "existed": False, "id": None, "target": None})

    return {
        "schema_version": "1.0.0",
        "script": "migrate_buying_guides",
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "shop": shop,
        "api_version": api_version,
        "blog": blog_snap,
        "articles": article_snaps,
        "redirects": redirect_snaps,
    }


def save_snapshot(snapshot: dict[str, Any], snapshot_dir: Path) -> Path:
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = snapshot_dir / f"migrate_buying_guides_{ts}.json"
    out_path.write_text(json.dumps(snapshot, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return out_path


def rollback_from_snapshot(snapshot_path: Path, env: dict[str, str]) -> int:
    if not snapshot_path.exists():
        print(f"ERROR: Snapshot file not found: {snapshot_path}", file=sys.stderr)
        return 1
    try:
        snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"ERROR: Invalid snapshot JSON ({snapshot_path}): {exc}", file=sys.stderr)
        return 1

    if snapshot.get("script") != "migrate_buying_guides" or not all(
        k in snapshot for k in ("blog", "articles", "redirects")
    ):
        print(f"ERROR: Snapshot {snapshot_path} is not a valid migrate_buying_guides snapshot.", file=sys.stderr)
        return 1

    shop = env.get("SHOPIFY_SHOP", snapshot.get("shop", "petssupplyusa.myshopify.com"))
    token = env.get("SHOPIFY_ADMIN_TOKEN", "")
    api_version = env.get("SHOPIFY_API_VERSION", snapshot.get("api_version", "2025-01"))
    if not token:
        print("ERROR: SHOPIFY_ADMIN_TOKEN missing in .env. Cannot run --rollback.", file=sys.stderr)
        return 1

    print("=== Pet Supply USA — Buying Guides Rollback ===")
    print(f"Snapshot: {snapshot_path}")
    print(f"Captured: {snapshot.get('created_at', 'unknown')} | Store: {shop}\n")

    redir_lookup_q = """
    query($query: String!) {
      urlRedirects(first: 5, query: $query) {
        nodes { id path target }
      }
    }
    """
    redir_del_m = """
    mutation($id: ID!) {
      urlRedirectDelete(id: $id) {
        deletedUrlRedirectId
        userErrors { field message }
      }
    }
    """
    for r in snapshot["redirects"]:
        if r.get("existed"):
            continue
        nodes = gql_call(shop, token, api_version, redir_lookup_q, {"query": f"path:{r['path']}"}).get("urlRedirects", {}).get("nodes", [])
        match = next((n for n in nodes if n.get("path") == r["path"]), None)
        if not match:
            continue
        res = gql_call(shop, token, api_version, redir_del_m, {"id": match["id"]})["urlRedirectDelete"]
        if res["userErrors"]:
            raise RuntimeError(f"Failed deleting redirect {r['path']}: {res['userErrors']}")
        print(f"  [ROLLED BACK 301] Deleted {r['path']}")

    art_lookup_q = """
    query($query: String!) {
      articles(first: 5, query: $query) {
        nodes { id handle blog { handle } }
      }
    }
    """
    art_del_m = """
    mutation($id: ID!) {
      articleDelete(id: $id) {
        deletedArticleId
        userErrors { field message }
      }
    }
    """
    art_upd_m = """
    mutation($id: ID!, $article: ArticleUpdateInput!) {
      articleUpdate(id: $id, article: $article) {
        article { id handle }
        userErrors { field message }
      }
    }
    """
    mf_set_m = """
    mutation($metafields: [MetafieldsSetInput!]!) {
      metafieldsSet(metafields: $metafields) {
        userErrors { field message }
      }
    }
    """
    mf_del_m = """
    mutation($metafields: [MetafieldIdentifierInput!]!) {
      metafieldsDelete(metafields: $metafields) {
        deletedMetafields { key namespace ownerId }
        userErrors { field message }
      }
    }
    """

    for a in snapshot["articles"]:
        h = a["handle"]
        if not a.get("existed"):
            nodes = gql_call(shop, token, api_version, art_lookup_q, {"query": f"handle:{h}"}).get("articles", {}).get("nodes", [])
            current = next(
                (n for n in nodes if n.get("handle") == h and (n.get("blog") or {}).get("handle") == "pet-guides"),
                None,
            )
            if not current:
                print(f"  [OK] /blogs/pet-guides/{h} not present; nothing to delete")
                continue
            res = gql_call(shop, token, api_version, art_del_m, {"id": current["id"]})["articleDelete"]
            if res["userErrors"]:
                raise RuntimeError(f"Failed deleting article {h}: {res['userErrors']}")
            print(f"  [ROLLED BACK] Deleted article /blogs/pet-guides/{h}")
        else:
            res = gql_call(
                shop,
                token,
                api_version,
                art_upd_m,
                {
                    "id": a["id"],
                    "article": {
                        "title": a.get("title"),
                        "body": a.get("body") or "",
                        "summary": a.get("summary") or "",
                        "isPublished": bool(a.get("isPublished")),
                    },
                },
            )["articleUpdate"]
            if res["userErrors"]:
                raise RuntimeError(f"Failed restoring article {h}: {res['userErrors']}")

            prev_mfs = a.get("metafields") or {}
            to_set = []
            to_del = []
            for key in ("quick_verdict", "faq", "featured_products"):
                if key in prev_mfs:
                    to_set.append(
                        {
                            "ownerId": a["id"],
                            "namespace": "guides",
                            "key": key,
                            "type": prev_mfs[key]["type"],
                            "value": prev_mfs[key]["value"],
                        }
                    )
                else:
                    to_del.append({"ownerId": a["id"], "namespace": "guides", "key": key})
            if to_set:
                mf_res = gql_call(shop, token, api_version, mf_set_m, {"metafields": to_set})["metafieldsSet"]
                if mf_res["userErrors"]:
                    raise RuntimeError(f"Failed restoring metafields for {h}: {mf_res['userErrors']}")
            if to_del:
                del_res = gql_call(shop, token, api_version, mf_del_m, {"metafields": to_del})["metafieldsDelete"]
                if del_res["userErrors"]:
                    raise RuntimeError(f"Failed deleting new metafields for {h}: {del_res['userErrors']}")
            print(f"  [ROLLED BACK] Restored article /blogs/pet-guides/{h}")

    blog_snap = snapshot["blog"]
    if not blog_snap.get("existed"):
        blogs_q = """
        query {
          blogs(first: 20) {
            nodes { id handle }
          }
        }
        """
        blogs = gql_call(shop, token, api_version, blogs_q).get("blogs", {}).get("nodes", [])
        current_blog = next((b for b in blogs if b.get("handle") == "pet-guides"), None)
        if current_blog:
            blog_del_m = """
            mutation($id: ID!) {
              blogDelete(id: $id) {
                deletedBlogId
                userErrors { field message }
              }
            }
            """
            res = gql_call(shop, token, api_version, blog_del_m, {"id": current_blog["id"]})["blogDelete"]
            if res["userErrors"]:
                raise RuntimeError(f"Failed deleting blog pet-guides: {res['userErrors']}")
            print(f"  [ROLLED BACK] Deleted blog 'pet-guides' ({res['deletedBlogId']})")

    print("\nRollback complete.")
    return 0


def apply_guides(
    guides: list[dict[str, Any]],
    env: dict[str, str],
    snapshot_dir: Path = DEFAULT_SNAPSHOT_DIR,
) -> int:
    shop = env.get("SHOPIFY_SHOP", "petssupplyusa.myshopify.com")
    token = env.get("SHOPIFY_ADMIN_TOKEN", "")
    api_version = env.get("SHOPIFY_API_VERSION", "2025-01")
    if not token:
        print("ERROR: SHOPIFY_ADMIN_TOKEN missing in .env.", file=sys.stderr)
        return 1

    snapshot = capture_pre_mutation_snapshot(guides, shop, token, api_version)
    snapshot_file = save_snapshot(snapshot, snapshot_dir)
    print(f"[SNAPSHOT] Saved pre-mutation state to {snapshot_file}")
    print(f"[SNAPSHOT] Rollback command: python scripts/migrate_buying_guides.py --rollback {snapshot_file}\n")

    blog_id = ensure_blog(shop, token, api_version)
    print(f"[OK] Blog 'pet-guides' ready ({blog_id})")

    # Build handle -> Product GID cache
    prod_q = """
    query($handle: String!) {
      productByHandle(handle: $handle) { id handle }
    }
    """
    prod_cache: dict[str, str] = {}

    art_lookup_q = """
    query($query: String!) {
      articles(first: 5, query: $query) {
        nodes { id handle blog { handle } }
      }
    }
    """
    art_create_m = """
    mutation($article: ArticleCreateInput!) {
      articleCreate(article: $article) {
        article { id handle }
        userErrors { field message }
      }
    }
    """
    art_update_m = """
    mutation($id: ID!, $article: ArticleUpdateInput!) {
      articleUpdate(id: $id, article: $article) {
        article { id handle }
        userErrors { field message }
      }
    }
    """
    mf_m = """
    mutation($metafields: [MetafieldsSetInput!]!) {
      metafieldsSet(metafields: $metafields) {
        userErrors { field message }
      }
    }
    """
    redir_m = """
    mutation($urlRedirect: UrlRedirectInput!) {
      urlRedirectCreate(urlRedirect: $urlRedirect) {
        urlRedirect { id path target }
        userErrors { field message }
      }
    }
    """

    for g in guides:
        h = g["handle"]
        existing_nodes = gql_call(shop, token, api_version, art_lookup_q, {"query": f"handle:{h}"}).get("articles", {}).get("nodes", [])
        existing = next((a for a in existing_nodes if a["handle"] == h and a.get("blog", {}).get("handle") == "pet-guides"), None)

        if existing:
            res = gql_call(
                shop,
                token,
                api_version,
                art_update_m,
                {
                    "id": existing["id"],
                    "article": {
                        "title": g["title"],
                        "body": g["body_html"],
                        "summary": g["summary"],
                        "isPublished": True,
                    },
                },
            )["articleUpdate"]
            if res["userErrors"]:
                raise RuntimeError(f"Update failed for {h}: {res['userErrors']}")
            article_id = res["article"]["id"]
            action = "UPDATED"
        else:
            res = gql_call(
                shop,
                token,
                api_version,
                art_create_m,
                {
                    "article": {
                        "blogId": blog_id,
                        "title": g["title"],
                        "handle": h,
                        "author": {"name": "Pet Supply USA Editorial Team"},
                        "body": g["body_html"],
                        "summary": g["summary"],
                        "isPublished": True,
                    }
                },
            )["articleCreate"]
            if res["userErrors"]:
                raise RuntimeError(f"Create failed for {h}: {res['userErrors']}")
            article_id = res["article"]["id"]
            action = "CREATED"

        # Resolve featured product GIDs
        gids = []
        for ph in g.get("featured_product_handles") or []:
            if ph not in prod_cache:
                pnode = gql_call(shop, token, api_version, prod_q, {"handle": ph}).get("productByHandle")
                prod_cache[ph] = pnode["id"] if pnode else ""
            if prod_cache[ph]:
                gids.append(prod_cache[ph])

        mfs = [
            {
                "ownerId": article_id,
                "namespace": "guides",
                "key": "quick_verdict",
                "type": "multi_line_text_field",
                "value": g["quick_verdict"],
            },
            {
                "ownerId": article_id,
                "namespace": "guides",
                "key": "faq",
                "type": "json",
                "value": json.dumps(g["faq"], ensure_ascii=False),
            },
        ]
        if gids:
            mfs.append(
                {
                    "ownerId": article_id,
                    "namespace": "guides",
                    "key": "featured_products",
                    "type": "list.product_reference",
                    "value": json.dumps(gids),
                }
            )
        mf_res = gql_call(shop, token, api_version, mf_m, {"metafields": mfs})["metafieldsSet"]
        if mf_res["userErrors"]:
            print(f"  [WARN] {h} metafields: {mf_res['userErrors']}")

        # Create 301 redirects for legacy paths
        for legacy in g.get("legacy_paths") or []:
            target = f"/blogs/pet-guides/{h}"
            if legacy != target:
                rres = gql_call(shop, token, api_version, redir_m, {"urlRedirect": {"path": legacy, "target": target}})["urlRedirectCreate"]
                if rres["userErrors"]:
                    print(f"  [INFO] Redirect {legacy} -> {target}: {rres['userErrors']}")
                else:
                    print(f"  [301] {legacy} -> {target}")

        print(f"  [{action}] /blogs/pet-guides/{h} (featured_products={len(gids)}, faqs={len(g['faq'])})")

    print("\nAll 18 Buying Guides migrated.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate & migrate 18 canonical Pet Buying Guides")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Validate payloads only (default)")
    mode.add_argument("--apply", action="store_true", help="Execute live Shopify Admin mutations")
    mode.add_argument("--rollback", metavar="SNAPSHOT", help="Rollback live Admin state from a pre-mutation snapshot JSON")
    parser.add_argument("--snapshot-dir", default=str(DEFAULT_SNAPSHOT_DIR), help="Directory for pre-mutation snapshots")
    parser.add_argument("--input", default=str(GUIDES_JSON), help="Path to buying_guides_18.json")
    parser.add_argument("--env-file", default=str(ROOT / ".env"), help="Path to .env file")
    args = parser.parse_args()

    if args.rollback:
        return rollback_from_snapshot(Path(args.rollback), load_env(Path(args.env_file)))

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"ERROR: Guide payload file not found: {input_path}", file=sys.stderr)
        return 1

    guides = json.loads(input_path.read_text(encoding="utf-8"))
    errors, warnings = validate_guides(guides)

    print("=== Pet Supply USA — 18 Buying Guides Validation ===")
    for g in guides:
        wc = word_count(g.get("quick_verdict", ""))
        print(
            f"  [GUIDE] {g.get('handle'):<36} | verdict={wc:>3}w | rows={len(g.get('comparison_rows', []))} "
            f"| faqs={len(g.get('faq', []))} | featured={len(g.get('featured_product_handles', []))} "
            f"| redirects={len(g.get('legacy_paths', []))}"
        )
    for w in warnings:
        print(f"  [WARN] {w}")
    for e in errors:
        print(f"  [FAIL] {e}")

    print(f"\nValidation summary: {len(guides)} guides, {len(errors)} errors, {len(warnings)} warnings")
    if errors:
        return 1

    if args.apply:
        return apply_guides(guides, load_env(Path(args.env_file)), snapshot_dir=Path(args.snapshot_dir))

    print("Dry run passed. Add SHOPIFY_ADMIN_TOKEN to .env and pass --apply to migrate live.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
