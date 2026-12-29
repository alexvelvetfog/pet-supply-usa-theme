#!/usr/bin/env python3
"""
Pet Supply USA — Catalog Audit & Bulk Backfill Tool
Modes:
  --public              Read-only public storefront audit (no token required).
                        Outputs docs/CATALOG_AUDIT_REPORT.md, the quarantine review queue
                        drafts/quarantine_catalog_review.csv (no inferred values), and the
                        untracked local snapshot data/public_store_snapshot.json.
                        Fails closed (exit 1, writes no files) on any network/HTTP error
                        (including HTTP 0), password/WAF gate, invalid JSON/XML, or zero
                        products.
  --admin               Full Admin GraphQL audit including pet_supply.* and reviews.* metafields.
  --backfill <csv>      Bulk-apply human-verified CSV rows (pet_supply.* metafields, USA Sourced tag).
                        Defaults to dry-run unless --apply is passed. Both modes run the
                        quarantine gate and exit 1 if any row is not human-verified.
                        --apply saves a pre-mutation rollback snapshot before any Admin mutation.
  --rollback <json>     Restore product metafields/tags from a pre-mutation snapshot JSON.

Quarantine gate (fail-closed, evaluated before any token lookup or network call):
  - CSV paths under drafts/ are Stage-0 drafts and are never eligible.
  - Required columns: handle, review_status, verified_source.
  - Every row needs review_status == "verified" and a non-empty verified_source.
  - Applied fields may not contain placeholder tokens (TBD, TODO, verify, review, check, ...).
  - Handles must be non-blank and unique; add_usa_sourced_tag must be yes, no, or blank.

No field values are ever inferred from keywords or vendor names.
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import os
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

import shopify_auth  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DRAFTS_DIR = ROOT / "drafts"
QUARANTINE_CSV = DRAFTS_DIR / "quarantine_catalog_review.csv"
METAFIELD_KEYS = ("best_for", "materials_ingredients", "care_washability")
BACKFILL_FIELDNAMES = [
    "handle",
    "title",
    "vendor",
    "sku_sample",
    "missing_alts",
    "add_usa_sourced_tag",
    "suggested_image_alt",
    "best_for",
    "materials_ingredients",
    "care_washability",
    "priority",
    "review_status",
    "verified_source",
]
REQUIRED_GATE_COLUMNS = ("handle", "review_status", "verified_source")
QUARANTINE_STATUS = "quarantine_review"
VERIFIED_STATUS = "verified"
PLACEHOLDER_PATTERN = re.compile(
    r"\b(tbd|tba|todo|fixme|xxx|lorem|placeholder|verify|review|check|confirm)\b",
    re.IGNORECASE,
)
LOCK_PATH = ROOT / "CANONICAL_TRUTH.lock.json"
DEFAULT_SNAPSHOT_DIR = ROOT / "data" / "snapshots"


def load_trusted_brands_config() -> dict[str, Any]:
    """Return trusted_brands block from CANONICAL_TRUTH.lock.json."""
    lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    tb = lock.get("trusted_brands")
    return tb if isinstance(tb, dict) else {}


def load_locked_trusted_brands() -> set[str] | None:
    """Return a static trusted brand set only when human-locked as a fixed list."""
    tb = load_trusted_brands_config()
    if tb.get("strategy") == "dynamic_live_shop_vendors":
        return None
    if tb.get("status") not in ("verified", "verified_locked"):
        return None
    brands = tb.get("brands") or tb.get("vendors") or []
    if not isinstance(brands, list) or not all(isinstance(b, str) and b.strip() for b in brands):
        return None
    return {b.strip() for b in brands}


def load_locked_collection_handles() -> list[str]:
    """Collection handles come from the human-owned lock; Shopify owns membership."""
    lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    handles = lock["catalog_and_content_architecture"]["canonical_collection_handles"]
    if not handles or not all(isinstance(h, str) and h for h in handles):
        raise SystemExit(f"ERROR: canonical_collection_handles missing or invalid in {LOCK_PATH.name}")
    return list(handles)


load_env = shopify_auth.load_env


def strip_html(text: str) -> str:
    clean = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", html.unescape(clean)).strip()


def http_get_text(url: str, timeout: int = 20) -> tuple[int, str, str]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; PetSupplyUSA-Audit/1.0)",
            "Accept": "application/json, application/xml, text/html, */*",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.geturl(), resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        return exc.code, url, body
    except Exception as exc:
        return 0, url, str(exc)


def evaluate_backfill_gate(csv_path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> list[str]:
    """Pure, offline quarantine gate. Returns a list of violations (empty == eligible)."""
    violations: list[str] = []
    resolved = csv_path.resolve()
    drafts_resolved = DRAFTS_DIR.resolve()
    if resolved == drafts_resolved or drafts_resolved in resolved.parents:
        violations.append(f"{csv_path}: files under drafts/ are Stage-0 drafts and never eligible for backfill")

    missing_cols = [c for c in REQUIRED_GATE_COLUMNS if c not in fieldnames]
    if missing_cols:
        violations.append(f"{csv_path.name}: missing required gate column(s): {', '.join(missing_cols)}")
        return violations
    if not rows:
        violations.append(f"{csv_path.name}: zero data rows")
        return violations

    seen: dict[str, int] = {}
    for line_no, r in enumerate(rows, start=2):
        handle = (r.get("handle") or "").strip()
        label = f"line {line_no} ({handle or '<blank handle>'})"
        if not handle:
            violations.append(f"{label}: blank handle")
        elif handle in seen:
            violations.append(f"{label}: duplicate handle (first seen on line {seen[handle]})")
        else:
            seen[handle] = line_no

        status = (r.get("review_status") or "").strip()
        if status != VERIFIED_STATUS:
            violations.append(f"{label}: review_status={status!r} (must be {VERIFIED_STATUS!r})")
        if not (r.get("verified_source") or "").strip():
            violations.append(f"{label}: verified_source is blank")

        usa = (r.get("add_usa_sourced_tag") or "").strip().lower()
        if usa not in ("", "yes", "no"):
            violations.append(f"{label}: add_usa_sourced_tag={usa!r} (must be yes, no, or blank)")

        for key in METAFIELD_KEYS + ("verified_source",):
            match = PLACEHOLDER_PATTERN.search(r.get(key) or "")
            if match:
                violations.append(f"{label}: {key} contains placeholder token {match.group(0)!r}")
    return violations


def fetch_public_catalog(shop_domain: str) -> dict[str, Any]:
    base = f"https://{shop_domain.replace('https://', '').replace('http://', '').strip('/')}"
    products: list[dict[str, Any]] = []
    collections: list[dict[str, Any]] = []
    blog_urls: list[str] = []
    errors: list[str] = []

    # Paginate /products.json
    for page in range(1, 10):
        code, final_url, body = http_get_text(f"{base}/products.json?limit=250&page={page}")
        if "/password" in final_url or code in (401, 403):
            errors.append(f"Storefront appears password-protected or gated (HTTP {code}, url={final_url})")
            break
        if code != 200:
            if page == 1:
                errors.append(f"Failed fetching /products.json (HTTP {code})")
            else:
                errors.append(f"Failed fetching /products.json page {page} (HTTP {code})")
            break
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            errors.append(f"Non-JSON response from /products.json page {page} (possible password page or WAF challenge)")
            break
        if not isinstance(data, dict) or not isinstance(data.get("products"), list):
            errors.append(f"Unexpected JSON payload from /products.json page {page} (missing products list)")
            break
        batch = data["products"]
        if not batch:
            break
        products.extend(batch)
        if len(batch) < 250:
            break

    # Fetch /collections.json and /sitemap.xml only when /products.json succeeded
    if not errors:
        code, final_url, body = http_get_text(f"{base}/collections.json?limit=250")
        if "/password" in final_url or code in (401, 403):
            errors.append(f"Storefront /collections.json appears password-protected or gated (HTTP {code}, url={final_url})")
        elif code != 200:
            errors.append(f"Failed fetching /collections.json (HTTP {code})")
        else:
            try:
                col_data = json.loads(body)
                if not isinstance(col_data, dict) or not isinstance(col_data.get("collections"), list):
                    errors.append("Unexpected JSON payload from /collections.json (missing collections list)")
                else:
                    collections = col_data["collections"]
            except json.JSONDecodeError:
                errors.append("Non-JSON response from /collections.json (possible password page or WAF challenge)")

        # Discover blog URLs from sitemap.xml -> sitemap_blogs*.xml / sitemap_articles*.xml
        code, final_url, sm_body = http_get_text(f"{base}/sitemap.xml")
        if "/password" in final_url or code in (401, 403):
            errors.append(f"Storefront /sitemap.xml appears password-protected or gated (HTTP {code}, url={final_url})")
        elif code != 200:
            errors.append(f"Failed fetching /sitemap.xml (HTTP {code})")
        elif "<sitemapindex" not in sm_body and "<urlset" not in sm_body:
            errors.append("Unexpected non-sitemap response from /sitemap.xml")
        else:
            try:
                sm_root = ET.fromstring(sm_body)
                ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
                blog_sitemaps = [
                    el.text.strip()
                    for el in sm_root.findall(".//sm:sitemap/sm:loc", ns)
                    if el.text and ("blog" in el.text.lower() or "article" in el.text.lower())
                ]
                for bs_url in blog_sitemaps:
                    bcode, bfinal_url, bxml = http_get_text(bs_url)
                    if "/password" in bfinal_url or bcode in (401, 403):
                        errors.append(f"Child sitemap {bs_url} appears password-protected or gated (HTTP {bcode}, url={bfinal_url})")
                        continue
                    if bcode != 200:
                        errors.append(f"Failed fetching child sitemap {bs_url} (HTTP {bcode})")
                        continue
                    try:
                        broot = ET.fromstring(bxml)
                    except ET.ParseError as exc:
                        errors.append(f"Invalid XML in child sitemap {bs_url} ({exc})")
                        continue
                    for loc in broot.findall(".//sm:url/sm:loc", ns):
                        if loc.text and "/blogs/" in loc.text:
                            blog_urls.append(loc.text.strip())
            except ET.ParseError as exc:
                errors.append(f"Invalid XML in /sitemap.xml ({exc})")

    unique_blog_urls = sorted(set(blog_urls))
    status_note = "OK" if not errors else "; ".join(errors)

    return {
        "shop": shop_domain,
        "status": status_note,
        "errors": errors,
        "product_count": len(products),
        "collection_count": len(collections),
        "blog_url_count": len(unique_blog_urls),
        "products": products,
        "collections": collections,
        "blog_urls": unique_blog_urls,
    }


def validate_public_snapshot(snapshot: dict[str, Any]) -> list[str]:
    """Fail-closed validation for public catalog snapshots before writing audit outputs."""
    violations: list[str] = []
    errors = [e for e in (snapshot.get("errors") or []) if isinstance(e, str) and e.strip()]
    status = snapshot.get("status")
    if errors:
        violations.extend(errors)
    elif status != "OK":
        violations.append(f"Public catalog fetch failed: {status!r}")

    products = snapshot.get("products")
    if not isinstance(products, list) or len(products) == 0:
        violations.append("Public catalog fetch returned 0 products (refusing to overwrite audit outputs)")
    return violations


def write_audit_outputs(snapshot: dict[str, Any]) -> None:
    errors = validate_public_snapshot(snapshot)
    if errors:
        raise ValueError("; ".join(errors))

    data_dir = ROOT / "data"
    docs_dir = ROOT / "docs"
    data_dir.mkdir(parents=True, exist_ok=True)
    docs_dir.mkdir(parents=True, exist_ok=True)

    # Save slim snapshot (safe, public catalog data only)
    slim_products = []
    for p in snapshot["products"]:
        slim_products.append(
            {
                "id": p.get("id"),
                "handle": p.get("handle"),
                "title": p.get("title"),
                "vendor": p.get("vendor"),
                "product_type": p.get("product_type"),
                "tags": p.get("tags"),
                "variants": [
                    {
                        "id": v.get("id"),
                        "sku": v.get("sku"),
                        "price": v.get("price"),
                        "available": v.get("available"),
                    }
                    for v in (p.get("variants") or [])
                ],
                "images": [
                    {"id": im.get("id"), "alt": im.get("alt"), "src": im.get("src")}
                    for im in (p.get("images") or [])
                ],
                "body_excerpt": strip_html(p.get("body_html") or "")[:300],
            }
        )
    slim_snapshot = {
        "shop": snapshot["shop"],
        "status": snapshot["status"],
        "product_count": len(slim_products),
        "collection_count": snapshot["collection_count"],
        "blog_url_count": snapshot["blog_url_count"],
        "collections": [
            {
                "handle": c.get("handle"),
                "title": c.get("title"),
                "products_count": c.get("products_count"),
            }
            for c in snapshot["collections"]
        ],
        "blog_urls": snapshot["blog_urls"],
        "products": slim_products,
    }
    (data_dir / "public_store_snapshot.json").write_text(
        json.dumps(slim_snapshot, indent=2), encoding="utf-8"
    )

    # Audit metrics (observed facts only; no inferred field values or unverified vendor heuristics)
    tb_cfg = load_trusted_brands_config()
    is_dynamic_brands = tb_cfg.get("status") == "verified_locked" and tb_cfg.get("strategy") == "dynamic_live_shop_vendors"
    locked_trusted_brands = load_locked_trusted_brands()
    missing_alt_products = []
    missing_sku_products = []
    vendor_counts: dict[str, int] = {}

    csv_rows = []
    for p in snapshot["products"]:
        handle = p.get("handle", "")
        title = p.get("title", "")
        vendor = (p.get("vendor") or "").strip() or "(blank)"
        vendor_counts[vendor] = vendor_counts.get(vendor, 0) + 1

        imgs = p.get("images") or []
        missing_alts = sum(1 for im in imgs if not (im.get("alt") or "").strip())
        if not imgs or missing_alts > 0:
            missing_alt_products.append((handle, title, f"{missing_alts}/{len(imgs)} missing"))

        variants = p.get("variants") or []
        skus_missing = sum(1 for v in variants if not (v.get("sku") or "").strip())
        if skus_missing > 0:
            missing_sku_products.append((handle, title, f"{skus_missing}/{len(variants)} blank"))

        suggested_alt = f"{title} by {vendor}" if vendor != "(blank)" else title
        is_trusted = locked_trusted_brands is not None and vendor in locked_trusted_brands
        csv_rows.append(
            {
                "handle": handle,
                "title": title,
                "vendor": vendor,
                "sku_sample": (variants[0].get("sku") or "") if variants else "",
                "missing_alts": missing_alts,
                "add_usa_sourced_tag": "",
                "suggested_image_alt": suggested_alt,
                "best_for": "",
                "materials_ingredients": "",
                "care_washability": "",
                "priority": "high" if is_trusted else "normal",
                "review_status": QUARANTINE_STATUS,
                "verified_source": "",
            }
        )

    # Sort locked trusted vendors first (if verified), otherwise deterministic vendor/title order
    csv_rows.sort(key=lambda r: (0 if r["priority"] == "high" else 1, r["vendor"], r["title"]))
    DRAFTS_DIR.mkdir(parents=True, exist_ok=True)
    with QUARANTINE_CSV.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=BACKFILL_FIELDNAMES)
        writer.writeheader()
        writer.writerows(csv_rows)

    existing_col_handles = {c.get("handle") for c in snapshot["collections"]}
    lines = [
        "# Pet Supply USA — Live Catalog & Buying Guides Audit Report",
        "",
        f"- **Store:** `{snapshot['shop']}`",
        f"- **Public Fetch Status:** {snapshot['status']}",
        f"- **Active Products Discovered:** {len(snapshot['products'])}",
        f"- **Collections Discovered:** {len(snapshot['collections'])}",
        f"- **Blog / Guide URLs Discovered:** {len(snapshot['blog_urls'])}",
        "",
        "## 1. Locked Collections vs. Live Shopify",
        "",
        "| Collection Handle (CANONICAL_TRUTH.lock.json) | Live Status |",
        "|---|---|",
    ]
    for h in load_locked_collection_handles():
        lines.append(f"| `/collections/{h}` | {'PRESENT' if h in existing_col_handles else 'MISSING in Shopify — human: restore in Shopify Admin or update the lock'} |")

    lines += [
        "",
        "## 2. Vendor Breakdown",
        "",
        "| Vendor | Product Count | Trusted Brand Highlight |",
        "|---|---:|---|",
    ]
    for v, cnt in sorted(vendor_counts.items(), key=lambda x: (-x[1], x[0])):
        if is_dynamic_brands:
            mark = "Dynamic (live shop.vendors)"
        elif locked_trusted_brands is None:
            mark = "Unverified (pending human confirmation in CANONICAL_TRUTH.lock.json)"
        else:
            mark = "Yes" if v in locked_trusted_brands else "No"
        lines.append(f"| `{v}` | {cnt} | {mark} |")

    lines += [
        "",
        "## 3. Data Quality Gaps (Actionable Backfill Queue)",
        "",
        f"- **Products missing image `alt` text:** {len(missing_alt_products)}",
        f"- **Products with blank variant SKU(s):** {len(missing_sku_products)}",
        f"- **Products held in quarantine review (no verified source yet):** {len(csv_rows)}",
        f"- **`pet_supply.*` metafields (`best_for`, `materials_ingredients`, `care_washability`):** Run `python scripts/audit_catalog.py --admin` with `.env` token to verify exact live coverage.",
        "",
        "### Top 20 Products Missing Alt Text",
        "",
    ]
    for handle, title, note in missing_alt_products[:20]:
        lines.append(f"- `/products/{handle}` — {title} ({note})")
    if not missing_alt_products:
        lines.append("- None discovered (or storefront returned 0 products).")

    lines += [
        "",
        "### Top 20 Products Missing Variant SKUs",
        "",
    ]
    for handle, title, note in missing_sku_products[:20]:
        lines.append(f"- `/products/{handle}` — {title} ({note})")
    if not missing_sku_products:
        lines.append("- None discovered.")

    lines += [
        "",
        "### Discovered Existing Blog / Guide URLs",
        "",
    ]
    for u in snapshot["blog_urls"]:
        lines.append(f"- {u}")
    if not snapshot["blog_urls"]:
        lines.append("- None discovered in public sitemap.")

    lines += [
        "",
        "## 4. Next Step — Review & Bulk Backfill",
        "",
        "1. `drafts/quarantine_catalog_review.csv` lists every product with blank `pet_supply.*` fields and `review_status=quarantine_review`. No values are inferred.",
        "2. For each product, fill fields only from a primary source (manufacturer label/spec sheet), set `verified_source`, set `review_status=verified`, and copy verified rows to a CSV outside `drafts/` (e.g. `data/catalog_backfill_verified.csv`).",
        "3. Add `SHOPIFY_ADMIN_TOKEN` to `.env` (see `docs/SHOPIFY_ADMIN_RUNBOOK.md`).",
        "4. Dry-run (runs the quarantine gate; exit 1 on any unverified row): `python scripts/audit_catalog.py --backfill data/catalog_backfill_verified.csv`",
        "5. Apply: `python scripts/audit_catalog.py --backfill data/catalog_backfill_verified.csv --apply`",
        "",
    ]
    (docs_dir / "CATALOG_AUDIT_REPORT.md").write_text("\n".join(lines), encoding="utf-8")


def graphql_call(shop: str, token: str, api_version: str, query: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
    endpoint = f"https://{shop.replace('https://', '').replace('http://', '').strip('/')}/admin/api/{api_version}/graphql.json"
    req = urllib.request.Request(
        endpoint,
        data=json.dumps({"query": query, "variables": variables or {}}).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-Shopify-Access-Token": token,
            "User-Agent": "PetSupplyUSA-Audit/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if data.get("errors"):
        raise RuntimeError(json.dumps(data["errors"]))
    return data.get("data", {})


def run_admin_audit(env: dict[str, str]) -> int:
    shop = env.get("SHOPIFY_SHOP", "petssupplyusa.myshopify.com")
    api_version = env.get("SHOPIFY_API_VERSION", "2025-01")
    try:
        token = shopify_auth.resolve_admin_token(env, default_shop=shop)
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if not token:
        print("ERROR: SHOPIFY_CLIENT_ID/SHOPIFY_CLIENT_SECRET or SHOPIFY_ADMIN_TOKEN missing in .env. Use --public for read-only audit.", file=sys.stderr)
        return 1

    q = """
    query($cursor: String) {
      products(first: 100, after: $cursor, query: "status:active") {
        pageInfo { hasNextPage endCursor }
        nodes {
          id handle title vendor tags
          bestFor: metafield(namespace: "pet_supply", key: "best_for") { value }
          materials: metafield(namespace: "pet_supply", key: "materials_ingredients") { value }
          care: metafield(namespace: "pet_supply", key: "care_washability") { value }
          images(first: 10) { nodes { id altText } }
          variants(first: 20) { nodes { sku } }
        }
      }
    }
    """
    cursor = None
    total = 0
    missing_mf = 0
    missing_alt = 0
    missing_sku = 0
    while True:
        res = graphql_call(shop, token, api_version, q, {"cursor": cursor})["products"]
        for p in res["nodes"]:
            total += 1
            if not (p.get("bestFor") and p.get("materials") and p.get("care")):
                missing_mf += 1
            if any(not (im.get("altText") or "").strip() for im in p["images"]["nodes"]):
                missing_alt += 1
            if any(not (v.get("sku") or "").strip() for v in p["variants"]["nodes"]):
                missing_sku += 1
        if not res["pageInfo"]["hasNextPage"]:
            break
        cursor = res["pageInfo"]["endCursor"]

    print(f"=== Admin Catalog Audit ({shop}) ===")
    print(f"Active products      : {total}")
    print(f"Missing pet_supply.* : {missing_mf}")
    print(f"Missing image alt    : {missing_alt}")
    print(f"Missing variant SKU  : {missing_sku}")
    return 0


def capture_pre_mutation_snapshot(
    rows: list[dict[str, str]],
    shop: str,
    token: str,
    api_version: str,
) -> dict[str, Any]:
    """Capture read-only pre-change state for all target products before --backfill --apply."""
    snap_q = """
    query($handle: String!) {
      productByHandle(handle: $handle) {
        id
        handle
        tags
        metafields(first: 10, namespace: "pet_supply") {
          nodes { id namespace key type value }
        }
      }
    }
    """
    product_snaps: list[dict[str, Any]] = []
    seen_handles: set[str] = set()
    for r in rows:
        handle = (r.get("handle") or "").strip()
        if not handle or handle in seen_handles:
            continue
        seen_handles.add(handle)
        prod = graphql_call(shop, token, api_version, snap_q, {"handle": handle}).get("productByHandle")
        if not prod:
            product_snaps.append(
                {
                    "handle": handle,
                    "existed": False,
                    "id": None,
                    "tags": [],
                    "had_usa_sourced_tag": False,
                    "metafields": {},
                }
            )
            continue
        tags = list(prod.get("tags") or [])
        mf_map: dict[str, dict[str, Any]] = {}
        for mf in (prod.get("metafields") or {}).get("nodes", []):
            key = mf.get("key")
            if key in METAFIELD_KEYS:
                mf_map[key] = {
                    "id": mf.get("id"),
                    "type": mf.get("type"),
                    "value": mf.get("value"),
                }
        product_snaps.append(
            {
                "handle": handle,
                "existed": True,
                "id": prod["id"],
                "tags": tags,
                "had_usa_sourced_tag": "USA Sourced" in tags,
                "metafields": mf_map,
            }
        )

    return {
        "schema_version": "1.0.0",
        "script": "audit_catalog",
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "shop": shop,
        "api_version": api_version,
        "products": product_snaps,
    }


def save_snapshot(snapshot: dict[str, Any], snapshot_dir: Path) -> Path:
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = snapshot_dir / f"audit_catalog_{ts}.json"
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

    if snapshot.get("script") != "audit_catalog" or not isinstance(snapshot.get("products"), list):
        print(f"ERROR: Snapshot {snapshot_path} is not a valid audit_catalog snapshot.", file=sys.stderr)
        return 1

    shop = env.get("SHOPIFY_SHOP", snapshot.get("shop", "petssupplyusa.myshopify.com"))
    api_version = env.get("SHOPIFY_API_VERSION", snapshot.get("api_version", "2025-01"))
    try:
        token = shopify_auth.resolve_admin_token(env, default_shop=shop)
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if not token:
        print("ERROR: SHOPIFY_CLIENT_ID/SHOPIFY_CLIENT_SECRET or SHOPIFY_ADMIN_TOKEN missing in .env. Cannot run --rollback.", file=sys.stderr)
        return 1

    print("=== Pet Supply USA — Catalog Backfill Rollback ===")
    print(f"Snapshot: {snapshot_path}")
    print(f"Captured: {snapshot.get('created_at', 'unknown')} | Store: {shop}\n")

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
    tag_add_m = """
    mutation($id: ID!, $tags: [String!]!) {
      tagsAdd(id: $id, tags: $tags) { userErrors { field message } }
    }
    """
    tag_rem_m = """
    mutation($id: ID!, $tags: [String!]!) {
      tagsRemove(id: $id, tags: $tags) { userErrors { field message } }
    }
    """

    for p in snapshot["products"]:
        handle = p.get("handle", "")
        if not p.get("existed") or not p.get("id"):
            print(f"  [OK] /products/{handle} did not exist pre-apply; nothing to restore")
            continue

        pid = p["id"]
        prev_mfs = p.get("metafields") or {}
        to_set: list[dict[str, Any]] = []
        to_del: list[dict[str, Any]] = []
        for key in METAFIELD_KEYS:
            if key in prev_mfs:
                to_set.append(
                    {
                        "ownerId": pid,
                        "namespace": "pet_supply",
                        "key": key,
                        "type": prev_mfs[key].get("type") or "single_line_text_field",
                        "value": prev_mfs[key]["value"],
                    }
                )
            else:
                to_del.append({"ownerId": pid, "namespace": "pet_supply", "key": key})

        if to_set:
            mf_res = graphql_call(shop, token, api_version, mf_set_m, {"metafields": to_set})["metafieldsSet"]
            if mf_res["userErrors"]:
                raise RuntimeError(f"Failed restoring metafields for {handle}: {mf_res['userErrors']}")
        if to_del:
            del_res = graphql_call(shop, token, api_version, mf_del_m, {"metafields": to_del})["metafieldsDelete"]
            if del_res["userErrors"]:
                raise RuntimeError(f"Failed deleting new metafields for {handle}: {del_res['userErrors']}")

        if p.get("had_usa_sourced_tag"):
            tag_res = graphql_call(shop, token, api_version, tag_add_m, {"id": pid, "tags": ["USA Sourced"]})["tagsAdd"]
            if tag_res["userErrors"]:
                raise RuntimeError(f"Failed restoring USA Sourced tag for {handle}: {tag_res['userErrors']}")
        else:
            tag_res = graphql_call(shop, token, api_version, tag_rem_m, {"id": pid, "tags": ["USA Sourced"]})["tagsRemove"]
            if tag_res["userErrors"]:
                raise RuntimeError(f"Failed removing USA Sourced tag for {handle}: {tag_res['userErrors']}")

        print(f"  [ROLLED BACK] Restored /products/{handle}")

    print("\nRollback complete.")
    return 0


def run_backfill(
    csv_path: Path,
    env: dict[str, str],
    apply_changes: bool,
    snapshot_dir: Path = DEFAULT_SNAPSHOT_DIR,
) -> int:
    if not csv_path.exists():
        print(f"ERROR: CSV file not found: {csv_path}", file=sys.stderr)
        return 1
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
        fieldnames = list(reader.fieldnames or [])

    violations = evaluate_backfill_gate(csv_path, fieldnames, rows)
    mode = "APPLY" if apply_changes else "DRY RUN"
    if violations:
        print(f"=== Backfill {mode} BLOCKED by quarantine gate ({len(violations)} violation(s) in {csv_path.name}) ===", file=sys.stderr)
        for v in violations[:25]:
            print(f"  [FAIL] {v}", file=sys.stderr)
        if len(violations) > 25:
            print(f"  ... and {len(violations) - 25} more violation(s).", file=sys.stderr)
        print("No changes made. Only human-verified rows outside drafts/ are eligible.", file=sys.stderr)
        return 1
    print(f"[PASS] Quarantine gate: {len(rows)} verified row(s) in {csv_path.name}")

    if not apply_changes:
        print(f"=== Backfill DRY RUN ({len(rows)} rows in {csv_path.name}) ===")
        for r in rows[:10]:
            print(f"  - /products/{r['handle']} (USA tag={r.get('add_usa_sourced_tag')}, alt='{r.get('suggested_image_alt', '')[:45]}')")
        if len(rows) > 10:
            print(f"  ... and {len(rows) - 10} more rows.")
        print("Pass --apply with SHOPIFY_CLIENT_ID/SHOPIFY_CLIENT_SECRET (or legacy SHOPIFY_ADMIN_TOKEN) in .env to execute live updates.")
        return 0

    shop = env.get("SHOPIFY_SHOP", "petssupplyusa.myshopify.com")
    api_version = env.get("SHOPIFY_API_VERSION", "2025-01")
    try:
        token = shopify_auth.resolve_admin_token(env, default_shop=shop)
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if not token:
        print("ERROR: SHOPIFY_CLIENT_ID/SHOPIFY_CLIENT_SECRET or SHOPIFY_ADMIN_TOKEN missing in .env.", file=sys.stderr)
        return 1

    snapshot = capture_pre_mutation_snapshot(rows, shop, token, api_version)
    snapshot_file = save_snapshot(snapshot, snapshot_dir)
    print(f"[SNAPSHOT] Saved pre-mutation state to {snapshot_file}")
    print(f"[SNAPSHOT] Rollback command: python scripts/audit_catalog.py --rollback {snapshot_file}\n")

    lookup_q = """
    query($handle: String!) {
      productByHandle(handle: $handle) {
        id tags
        media(first: 10) { nodes { id alt } }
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
    tag_m = """
    mutation($id: ID!, $tags: [String!]!) {
      tagsAdd(id: $id, tags: $tags) { userErrors { field message } }
    }
    """
    updated = 0
    for r in rows:
        handle = (r.get("handle") or "").strip()
        if not handle:
            continue
        prod = graphql_call(shop, token, api_version, lookup_q, {"handle": handle}).get("productByHandle")
        if not prod:
            print(f"  [SKIP] Not found: {handle}")
            continue
        mfs = []
        for key in ("best_for", "materials_ingredients", "care_washability"):
            val = (r.get(key) or "").strip()
            if val:
                mfs.append(
                    {
                        "ownerId": prod["id"],
                        "namespace": "pet_supply",
                        "key": key,
                        "type": "single_line_text_field",
                        "value": val,
                    }
                )
        if mfs:
            res = graphql_call(shop, token, api_version, mf_m, {"metafields": mfs})["metafieldsSet"]
            if res["userErrors"]:
                print(f"  [WARN] {handle} metafields: {res['userErrors']}")
        if (r.get("add_usa_sourced_tag") or "").strip().lower() == "yes":
            if "USA Sourced" not in (prod.get("tags") or []):
                graphql_call(shop, token, api_version, tag_m, {"id": prod["id"], "tags": ["USA Sourced"]})
        updated += 1
        print(f"  [OK] Updated {handle}")
    print(f"\nBackfill complete: {updated} products processed.")
    return 0


def evaluate_store_parity(
    snapshot: dict[str, Any],
    lock: dict[str, Any],
    guides: list[dict[str, Any]],
) -> list[tuple[str, str, str]]:
    """Pure, offline parity gate comparing live storefront snapshot against lock & buying guides."""
    checks: list[tuple[str, str, str]] = []
    products = snapshot.get("products") or []
    collections = snapshot.get("collections") or []
    blog_urls = snapshot.get("blog_urls") or []

    # 1. Storefront Reachability
    if snapshot.get("status") != "OK" or len(products) == 0:
        checks.append(
            (
                "FAIL",
                "Storefront Reachability",
                f"status={snapshot.get('status')!r}, active_products={len(products)}",
            )
        )
    else:
        checks.append(
            (
                "PASS",
                "Storefront Reachability",
                f"status='OK', active_products={len(products)}",
            )
        )

    # 2. Live Vendors / Dynamic Brands
    live_vendors = sorted({(p.get("vendor") or "").strip() for p in products if (p.get("vendor") or "").strip()})
    tb_status = (lock.get("trusted_brands") or {}).get("status")
    tb_strategy = (lock.get("trusted_brands") or {}).get("strategy")
    if len(live_vendors) == 0:
        checks.append(("FAIL", "Live Vendors / Dynamic Brands", "0 distinct non-blank vendors found across live products"))
    elif tb_status != "verified_locked":
        checks.append(
            (
                "FAIL",
                "Live Vendors / Dynamic Brands",
                f"trusted_brands.status={tb_status!r} (must be 'verified_locked'); live_vendors={len(live_vendors)}",
            )
        )
    else:
        checks.append(
            (
                "PASS",
                "Live Vendors / Dynamic Brands",
                f"live_vendors={len(live_vendors)}, lock_status={tb_status!r}, strategy={tb_strategy!r}",
            )
        )

    # 3. Collections Parity
    arch = lock.get("catalog_and_content_architecture") or {}
    locked_cols = set(arch.get("canonical_collection_handles") or [])
    live_cols = {(c.get("handle") or "").strip() for c in collections if (c.get("handle") or "").strip()}
    missing_cols = sorted(locked_cols - live_cols)
    extra_cols = sorted(live_cols - locked_cols)
    if missing_cols:
        checks.append(
            (
                "FAIL",
                "Collections Parity",
                f"Missing locked collection handle(s) on live store: {missing_cols}",
            )
        )
    elif extra_cols:
        checks.append(
            (
                "WARN",
                "Collections Parity",
                f"All {len(locked_cols)} locked collections present; extra live collection(s) outside lock: {extra_cols}",
            )
        )
    else:
        checks.append(
            (
                "PASS",
                "Collections Parity",
                f"Exact match: {len(live_cols)} live collections match {len(locked_cols)} locked handles",
            )
        )

    # 4. Buying Guides Product Handle Parity
    live_prod_handles = {(p.get("handle") or "").strip() for p in products if (p.get("handle") or "").strip()}
    prod_url_re = re.compile(r"/products/([a-z0-9][a-z0-9-]*)")
    referenced_handles: set[str] = set()
    for g in guides:
        for h in g.get("featured_product_handles") or []:
            if isinstance(h, str) and h.strip():
                referenced_handles.add(h.strip())
        for row in g.get("comparison_rows") or []:
            url = row.get("product_url") or ""
            referenced_handles.update(prod_url_re.findall(url))
        referenced_handles.update(prod_url_re.findall(g.get("body_html") or ""))

    missing_prods = sorted(referenced_handles - live_prod_handles)
    if missing_prods:
        checks.append(
            (
                "FAIL",
                "Buying Guides Product Handle Parity",
                f"{len(missing_prods)}/{len(referenced_handles)} guide product handle(s) missing on live store: {missing_prods}",
            )
        )
    else:
        checks.append(
            (
                "PASS",
                "Buying Guides Product Handle Parity",
                f"All {len(referenced_handles)} guide product handle(s) exist on live store",
            )
        )

    # 5. Buying Guides Live Article Parity
    blog_handle = arch.get("canonical_blog_handle") or "pet-guides"
    locked_articles = set(arch.get("canonical_article_handles") or [])
    article_re = re.compile(rf"/blogs/{re.escape(blog_handle)}/([a-z0-9][a-z0-9-]*)$")
    live_articles: set[str] = set()
    for u in blog_urls:
        clean_u = u.strip().rstrip("/")
        m = article_re.search(clean_u)
        if m:
            live_articles.add(m.group(1))

    missing_articles = sorted(locked_articles - live_articles)
    extra_articles = sorted(live_articles - locked_articles)
    if missing_articles:
        checks.append(
            (
                "FAIL",
                "Buying Guides Live Article Parity",
                f"Missing locked article handle(s) in live /{blog_handle}/ sitemap ({len(live_articles)}/{len(locked_articles)} present): {missing_articles}",
            )
        )
    elif extra_articles:
        checks.append(
            (
                "WARN",
                "Buying Guides Live Article Parity",
                f"All {len(locked_articles)} locked articles present; extra live article(s) outside lock: {extra_articles}",
            )
        )
    else:
        checks.append(
            (
                "PASS",
                "Buying Guides Live Article Parity",
                f"Exact match: {len(live_articles)} live /{blog_handle}/ articles match {len(locked_articles)} locked handles",
            )
        )

    return checks


def run_verify_store(shop: str, strict: bool) -> int:
    """Read-only live storefront parity verification. Writes zero files."""
    lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    guides = json.loads((ROOT / "data" / "buying_guides_18.json").read_text(encoding="utf-8"))
    snapshot = fetch_public_catalog(shop)
    checks = evaluate_store_parity(snapshot, lock, guides)

    print(f"=== Pet Supply USA — Pre-Upload Live Store Parity Check ({shop}) ===")
    counts = {"PASS": 0, "WARN": 0, "FAIL": 0}
    for status, name, detail in checks:
        counts[status] = counts.get(status, 0) + 1
        print(f"  [{status:<4}] {name}: {detail}")

    print(f"\nSummary: {counts['PASS']} PASS, {counts['WARN']} WARN, {counts['FAIL']} FAIL")
    if counts["FAIL"] > 0:
        return 1
    if strict and counts["WARN"] > 0:
        print("Strict mode (--strict): FAIL-CLOSED (exit 1)")
        return 1
    return 0


def run_public_audit(shop: str) -> int:
    """Fetch public storefront catalog and write audit outputs only when valid."""
    snapshot = fetch_public_catalog(shop)
    errors = validate_public_snapshot(snapshot)
    if errors:
        print(f"=== Public Catalog Audit FAILED ({shop}) ===", file=sys.stderr)
        for err in errors:
            print(f"  [FAIL] {err}", file=sys.stderr)
        print("No files written. Existing audit outputs were left untouched.", file=sys.stderr)
        return 1

    write_audit_outputs(snapshot)
    print(f"=== Public Catalog Audit Complete ({shop}) ===")
    print(f"Status       : {snapshot['status']}")
    print(f"Products     : {snapshot['product_count']}")
    print(f"Collections  : {snapshot['collection_count']}")
    print(f"Blog URLs    : {snapshot['blog_url_count']}")
    print("Wrote: docs/CATALOG_AUDIT_REPORT.md")
    print("Wrote: drafts/quarantine_catalog_review.csv")
    print("Wrote: data/public_store_snapshot.json")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Pet Supply USA Catalog Audit & Backfill")
    parser.add_argument("--public", action="store_true", help="Run public storefront discovery audit")
    parser.add_argument("--verify-store", action="store_true", help="Read-only live store parity check against CANONICAL_TRUTH.lock.json and buying_guides_18.json (writes no files)")
    parser.add_argument("--strict", action="store_true", help="Fail closed on WARN > 0 during --verify-store")
    parser.add_argument("--admin", action="store_true", help="Run Admin GraphQL catalog audit")
    parser.add_argument("--backfill", metavar="CSV", help="Human-verified CSV (outside drafts/) to backfill pet_supply.* metafields")
    parser.add_argument("--apply", action="store_true", help="Apply live mutations during --backfill")
    parser.add_argument("--rollback", metavar="SNAPSHOT", help="Rollback live Admin product metafields/tags from a pre-mutation snapshot JSON")
    parser.add_argument("--snapshot-dir", default=str(DEFAULT_SNAPSHOT_DIR), help="Directory for pre-mutation snapshots")
    parser.add_argument("--shop", default="petssupplyusa.myshopify.com", help="Shopify shop domain")
    parser.add_argument("--env-file", default=str(ROOT / ".env"), help="Path to .env file")
    args = parser.parse_args()

    if args.verify_store:
        return run_verify_store(args.shop, strict=args.strict)

    env = load_env(Path(args.env_file))
    if args.rollback:
        return rollback_from_snapshot(Path(args.rollback), env)
    if args.admin:
        return run_admin_audit(env)
    if args.backfill:
        return run_backfill(Path(args.backfill), env, args.apply, snapshot_dir=Path(args.snapshot_dir))

    return run_public_audit(args.shop)


if __name__ == "__main__":
    sys.exit(main())
