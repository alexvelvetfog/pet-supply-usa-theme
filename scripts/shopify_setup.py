#!/usr/bin/env python3
"""
Pet Supply USA — Idempotent Shopify Admin GraphQL Setup & Parity Audit
Python 3 standard library only. Defaults to --dry-run (no mutations).
Never prints or logs SHOPIFY_ADMIN_TOKEN.

Usage:
  python scripts/shopify_setup.py --dry-run
  python scripts/shopify_setup.py --apply

Collections are audited read-only against CANONICAL_TRUTH.lock.json. Shopify is the
source of truth for collection membership; this script never creates collections.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SNAPSHOT_DIR = ROOT / "data" / "snapshots"

PRODUCT_METAFIELDS = [
    {
        "namespace": "pet_supply",
        "key": "best_for",
        "name": "Best For (Size & Chew Strength)",
        "description": "Ideal dog/cat size, breed, or chew strength shown above the fold on PDPs.",
        "type": "single_line_text_field",
        "ownerType": "PRODUCT",
        "pin": True,
    },
    {
        "namespace": "pet_supply",
        "key": "materials_ingredients",
        "name": "Materials / Ingredients",
        "description": "Core material or single-ingredient list shown above the fold on PDPs.",
        "type": "single_line_text_field",
        "ownerType": "PRODUCT",
        "pin": True,
    },
    {
        "namespace": "pet_supply",
        "key": "care_washability",
        "name": "Care / Washability",
        "description": "Dishwasher or machine-wash care instructions shown above the fold on PDPs.",
        "type": "single_line_text_field",
        "ownerType": "PRODUCT",
        "pin": True,
    },
]

ARTICLE_METAFIELDS = [
    {
        "namespace": "guides",
        "key": "quick_verdict",
        "name": "Buying Guide Quick Verdict",
        "description": "150-250 word top summary box for Pet Buying Guides (SEO + GEO).",
        "type": "multi_line_text_field",
        "ownerType": "ARTICLE",
        "pin": True,
    },
    {
        "namespace": "guides",
        "key": "featured_products",
        "name": "Guide Featured Products",
        "description": "2-4 product references rendered inline by sections/guide-product-embed.liquid.",
        "type": "list.product_reference",
        "ownerType": "ARTICLE",
        "pin": True,
    },
    {
        "namespace": "guides",
        "key": "faq",
        "name": "Guide FAQ JSON List",
        "description": "JSON array of {question, answer} objects powering FAQ accordion + FAQPage JSON-LD.",
        "type": "json",
        "ownerType": "ARTICLE",
        "pin": True,
    },
]

LOCK_PATH = ROOT / "CANONICAL_TRUTH.lock.json"


def load_locked_collection_handles() -> list[str]:
    """Collection handles come from the human-owned lock. Shopify owns membership;
    this script never creates collections or writes collection rules."""
    lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    handles = lock["catalog_and_content_architecture"]["canonical_collection_handles"]
    if not handles or not all(isinstance(h, str) and h for h in handles):
        raise SystemExit(f"ERROR: canonical_collection_handles missing or invalid in {LOCK_PATH.name}")
    return list(handles)


def load_env(env_path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if env_path.exists():
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            values[k.strip()] = v.strip().strip('"').strip("'")
    # Environment variables take precedence over .env file
    for key in ("SHOPIFY_SHOP", "SHOPIFY_ADMIN_TOKEN", "SHOPIFY_API_VERSION"):
        if os.environ.get(key):
            values[key] = os.environ[key]
    return values


class ShopifyGraphQLClient:
    def __init__(self, shop: str, token: str, api_version: str) -> None:
        self.shop = shop.replace("https://", "").replace("http://", "").strip("/")
        self.token = token
        self.api_version = api_version
        self.endpoint = f"https://{self.shop}/admin/api/{self.api_version}/graphql.json"

    def query(self, gql: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = json.dumps({"query": gql, "variables": variables or {}}).encode("utf-8")
        req = urllib.request.Request(
            self.endpoint,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "X-Shopify-Access-Token": self.token,
                "User-Agent": "PetSupplyUSA-Setup/1.0",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")[:300]
            raise RuntimeError(f"Shopify Admin API HTTP {exc.code}: {detail}") from exc
        if body.get("errors"):
            raise RuntimeError(f"GraphQL errors: {json.dumps(body['errors'])}")
        return body.get("data", {})


def print_dry_run_plan(shop: str, api_version: str) -> None:
    print("=== Pet Supply USA — Shopify Admin Setup (DRY RUN) ===")
    print(f"Target Store : {shop}")
    print(f"API Version  : {api_version}")
    print("Mode         : DRY RUN (no live Admin mutations executed)")
    print()
    print("[1] Planned Product Metafield Definitions (pet_supply namespace):")
    for d in PRODUCT_METAFIELDS:
        print(f"  - {d['namespace']}.{d['key']} ({d['type']}, pinned={d['pin']}, PUBLIC_READ)")
    print("  - Verify existing: reviews.rating, reviews.rating_count (aggregateRating hook in seo-json-ld.liquid)")
    print()
    print("[2] Planned Article Metafield Definitions (guides namespace):")
    for d in ARTICLE_METAFIELDS:
        print(f"  - {d['namespace']}.{d['key']} ({d['type']}, pinned={d['pin']}, PUBLIC_READ)")
    print()
    print("[3] Planned Page Provisioning:")
    print("  - /pages/accessibility | title='Accessibility Statement' | templateSuffix='accessibility' | published=true")
    print()
    print("[4] Locked Collections to Audit (read-only; from CANONICAL_TRUTH.lock.json):")
    for handle in load_locked_collection_handles():
        print(f"  - /collections/{handle}")
    print()
    print("[5] Store Parity Checks:")
    print("  - Discount code WELCOME10 (10% off first entire order, no minimum, active)")
    print("  - US Shipping rates: calculated at checkout (1-business-day processing, 12:00 PM noon cutoff)")
    print("  - Return policy: 30-day window, prior approval required, 15% restocking fee")
    print()
    print("To run live against Shopify Admin:")
    print("  1. Copy .env.example to .env")
    print("  2. Set SHOPIFY_ADMIN_TOKEN=shpat_... (see docs/SHOPIFY_ADMIN_RUNBOOK.md)")
    print("  3. Run: python scripts/shopify_setup.py --apply")


def ensure_metafield_definition(client: ShopifyGraphQLClient, defn: dict[str, Any], apply_changes: bool) -> str:
    check_q = """
    query($ownerType: MetafieldOwnerType!, $namespace: String!, $key: String!) {
      metafieldDefinitions(first: 1, ownerType: $ownerType, namespace: $namespace, key: $key) {
        nodes { id namespace key name type { name } pinnedPosition access { storefront } }
      }
    }
    """
    data = client.query(
        check_q,
        {"ownerType": defn["ownerType"], "namespace": defn["namespace"], "key": defn["key"]},
    )
    nodes = data.get("metafieldDefinitions", {}).get("nodes", [])
    if nodes:
        existing = nodes[0]
        return f"[OK] {defn['ownerType']} {defn['namespace']}.{defn['key']} exists (type={existing['type']['name']}, storefront={existing['access']['storefront']})"

    if not apply_changes:
        return f"[PLAN] Would create {defn['ownerType']} {defn['namespace']}.{defn['key']} ({defn['type']})"

    create_m = """
    mutation($definition: MetafieldDefinitionInput!) {
      metafieldDefinitionCreate(definition: $definition) {
        createdDefinition { id namespace key type { name } }
        userErrors { field message code }
      }
    }
    """
    payload = {
        "namespace": defn["namespace"],
        "key": defn["key"],
        "name": defn["name"],
        "description": defn["description"],
        "type": defn["type"],
        "ownerType": defn["ownerType"],
        "pin": defn["pin"],
        "access": {"storefront": "PUBLIC_READ"},
    }
    res = client.query(create_m, {"definition": payload})["metafieldDefinitionCreate"]
    if res["userErrors"]:
        raise RuntimeError(f"Failed creating {defn['namespace']}.{defn['key']}: {res['userErrors']}")
    created = res["createdDefinition"]
    return f"[CREATED] {defn['ownerType']} {created['namespace']}.{created['key']} ({created['id']})"


def audit_reviews_metafields(client: ShopifyGraphQLClient) -> list[str]:
    out = []
    q = """
    query($namespace: String!, $key: String!) {
      metafieldDefinitions(first: 1, ownerType: PRODUCT, namespace: $namespace, key: $key) {
        nodes { namespace key type { name } access { storefront } }
      }
    }
    """
    for key in ("rating", "rating_count"):
        nodes = client.query(q, {"namespace": "reviews", "key": key}).get("metafieldDefinitions", {}).get("nodes", [])
        if nodes:
            n = nodes[0]
            out.append(f"[OK] PRODUCT reviews.{key} found (type={n['type']['name']}, storefront={n['access']['storefront']})")
        else:
            out.append(f"[WARN] PRODUCT reviews.{key} definition not found (install a reviews app or create it to enable aggregateRating JSON-LD)")
    return out


def ensure_accessibility_page(client: ShopifyGraphQLClient, apply_changes: bool) -> str:
    q = """
    query {
      pages(first: 5, query: "handle:accessibility") {
        nodes { id title handle templateSuffix isPublished }
      }
    }
    """
    nodes = client.query(q).get("pages", {}).get("nodes", [])
    matching = [n for n in nodes if n["handle"] == "accessibility"]
    body_html = (
        "<p>Pet Supply USA is committed to WCAG 2.2 Level AA conformance. "
        "This page renders with the native <code>page.accessibility</code> template. "
        "For assistance, contact <a href='mailto:accessibility@petssupplyusa.com'>accessibility@petssupplyusa.com</a> "
        "(response within 2 business days).</p>"
    )
    if matching:
        page = matching[0]
        if page["templateSuffix"] == "accessibility" and page["isPublished"]:
            return f"[OK] /pages/accessibility exists (template=page.{page['templateSuffix']}, published=True)"
        if not apply_changes:
            return f"[PLAN] Would update /pages/accessibility (current template={page['templateSuffix']}, published={page['isPublished']})"
        upd_m = """
        mutation($id: ID!, $page: PageUpdateInput!) {
          pageUpdate(id: $id, page: $page) {
            page { id handle templateSuffix isPublished }
            userErrors { field message }
          }
        }
        """
        res = client.query(upd_m, {"id": page["id"], "page": {"templateSuffix": "accessibility", "isPublished": True}})["pageUpdate"]
        if res["userErrors"]:
            raise RuntimeError(f"Failed updating /pages/accessibility: {res['userErrors']}")
        return "[UPDATED] /pages/accessibility assigned templateSuffix='accessibility' and published"

    if not apply_changes:
        return "[PLAN] Would create /pages/accessibility titled 'Accessibility Statement' (templateSuffix='accessibility')"

    create_m = """
    mutation($page: PageCreateInput!) {
      pageCreate(page: $page) {
        page { id handle templateSuffix isPublished }
        userErrors { field message }
      }
    }
    """
    res = client.query(
        create_m,
        {
            "page": {
                "title": "Accessibility Statement",
                "handle": "accessibility",
                "body": body_html,
                "templateSuffix": "accessibility",
                "isPublished": True,
            }
        },
    )["pageCreate"]
    if res["userErrors"]:
        raise RuntimeError(f"Failed creating /pages/accessibility: {res['userErrors']}")
    return f"[CREATED] /pages/accessibility ({res['page']['id']})"


def audit_collections(client: ShopifyGraphQLClient) -> list[str]:
    """Read-only: report whether each locked collection handle exists in Shopify."""
    out = []
    q = """
    query($handle: String!) {
      collectionByHandle(handle: $handle) { id title handle productsCount { count } }
    }
    """
    for handle in load_locked_collection_handles():
        col = client.query(q, {"handle": handle}).get("collectionByHandle")
        if col:
            cnt = (col.get("productsCount") or {}).get("count", "?")
            out.append(f"[OK] /collections/{handle} ('{col['title']}', {cnt} products)")
        else:
            out.append(
                f"[MISSING] /collections/{handle} is in CANONICAL_TRUTH.lock.json but not in Shopify "
                "(human: restore it in Shopify Admin or update the lock)"
            )
    return out


def audit_promo_shipping_returns(client: ShopifyGraphQLClient) -> list[str]:
    out = []
    # Discount WELCOME10
    d_q = """
    query {
      codeDiscountNodeByCode(code: "WELCOME10") {
        id
        codeDiscount {
          __typename
          ... on DiscountCodeBasic {
            title
            status
            customerGets {
              value {
                __typename
                ... on DiscountPercentage { percentage }
              }
            }
          }
        }
      }
    }
    """
    node = client.query(d_q).get("codeDiscountNodeByCode")
    if not node:
        out.append("[WARN] Discount code WELCOME10 not found")
    else:
        cd = node.get("codeDiscount", {})
        status = cd.get("status", "?")
        pct = (cd.get("customerGets") or {}).get("value", {}).get("percentage")
        pct_str = f"{pct * 100:.0f}%" if isinstance(pct, (int, float)) else str(pct)
        out.append(f"[OK] WELCOME10 status={status}, value={pct_str}")

    # Delivery profiles
    s_q = """
    query {
      deliveryProfiles(first: 5) {
        nodes {
          name
          profileLocationGroups {
            locationGroupZones(first: 10) {
              nodes {
                zone { name }
                methodDefinitions(first: 10) {
                  nodes {
                    name
                    active
                    rateProvider {
                      __typename
                      ... on DeliveryRateDefinition {
                        price { amount currencyCode }
                      }
                    }
                  }
                }
              }
            }
          }
        }
      }
    }
    """
    profiles = client.query(s_q).get("deliveryProfiles", {}).get("nodes", [])
    rates_seen = []
    for p in profiles:
        for grp in p.get("profileLocationGroups", []):
            for z in grp.get("locationGroupZones", {}).get("nodes", []):
                zname = z["zone"]["name"]
                for m in z.get("methodDefinitions", {}).get("nodes", []):
                    rp = m.get("rateProvider") or {}
                    price = rp.get("price") or {}
                    if m.get("active"):
                        rates_seen.append(f"{zname}: {m['name']} ({price.get('amount', 'calc')} {price.get('currencyCode', '')})")
    if rates_seen:
        out.append("[INFO] Active shipping rates:")
        for r in rates_seen:
            out.append(f"       - {r}")
        out.append("       Verify checkout-calculated US shipping parity (no hardcoded $49 threshold in theme/JSON-LD).")
    else:
        out.append("[WARN] No active flat shipping rates returned (check Shipping & Delivery in Shopify Admin)")

    # Policies
    p_q = """
    query {
      shop {
        shopPolicies { type title url }
      }
    }
    """
    policies = client.query(p_q).get("shop", {}).get("shopPolicies", [])
    pol_types = [p["type"] for p in policies]
    out.append(f"[INFO] Configured shop policies: {', '.join(pol_types) if pol_types else 'none'}")
    if "REFUND_POLICY" not in pol_types:
        out.append("[WARN] REFUND_POLICY missing — configure 30-day return policy to match seo-json-ld.liquid")
    return out


def capture_pre_mutation_snapshot(client: ShopifyGraphQLClient) -> dict[str, Any]:
    """Capture read-only pre-change state for all mutable Shopify Admin targets."""
    mf_q = """
    query($ownerType: MetafieldOwnerType!, $namespace: String!, $key: String!) {
      metafieldDefinitions(first: 1, ownerType: $ownerType, namespace: $namespace, key: $key) {
        nodes { id namespace key name type { name } pinnedPosition access { storefront } }
      }
    }
    """
    mf_snapshots: list[dict[str, Any]] = []
    for defn in PRODUCT_METAFIELDS + ARTICLE_METAFIELDS:
        nodes = (
            client.query(
                mf_q,
                {"ownerType": defn["ownerType"], "namespace": defn["namespace"], "key": defn["key"]},
            )
            .get("metafieldDefinitions", {})
            .get("nodes", [])
        )
        if nodes:
            existing = nodes[0]
            mf_snapshots.append(
                {
                    "ownerType": defn["ownerType"],
                    "namespace": defn["namespace"],
                    "key": defn["key"],
                    "existed": True,
                    "id": existing["id"],
                    "name": existing.get("name"),
                    "type": (existing.get("type") or {}).get("name"),
                    "pinnedPosition": existing.get("pinnedPosition"),
                    "storefront": (existing.get("access") or {}).get("storefront"),
                }
            )
        else:
            mf_snapshots.append(
                {
                    "ownerType": defn["ownerType"],
                    "namespace": defn["namespace"],
                    "key": defn["key"],
                    "existed": False,
                    "id": None,
                }
            )

    page_q = """
    query {
      pages(first: 5, query: "handle:accessibility") {
        nodes { id title handle templateSuffix isPublished body }
      }
    }
    """
    page_nodes = client.query(page_q).get("pages", {}).get("nodes", [])
    matching = [n for n in page_nodes if n.get("handle") == "accessibility"]
    if matching:
        p = matching[0]
        page_snapshot: dict[str, Any] = {
            "existed": True,
            "id": p["id"],
            "title": p.get("title"),
            "handle": p.get("handle"),
            "templateSuffix": p.get("templateSuffix"),
            "isPublished": p.get("isPublished"),
            "body": p.get("body"),
        }
    else:
        page_snapshot = {"existed": False, "handle": "accessibility", "id": None}

    return {
        "schema_version": "1.0.0",
        "script": "shopify_setup",
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "shop": client.shop,
        "api_version": client.api_version,
        "metafield_definitions": mf_snapshots,
        "accessibility_page": page_snapshot,
    }


def save_snapshot(snapshot: dict[str, Any], snapshot_dir: Path) -> Path:
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = snapshot_dir / f"shopify_setup_{ts}.json"
    out_path.write_text(json.dumps(snapshot, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return out_path


def rollback_from_snapshot(client: ShopifyGraphQLClient, snapshot_path: Path) -> int:
    if not snapshot_path.exists():
        print(f"ERROR: Snapshot file not found: {snapshot_path}", file=sys.stderr)
        return 1
    try:
        snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"ERROR: Invalid snapshot JSON ({snapshot_path}): {exc}", file=sys.stderr)
        return 1

    if snapshot.get("script") != "shopify_setup" or "metafield_definitions" not in snapshot or "accessibility_page" not in snapshot:
        print(f"ERROR: Snapshot {snapshot_path} is not a valid shopify_setup snapshot.", file=sys.stderr)
        return 1

    print(f"=== Pet Supply USA — Shopify Admin Rollback ===")
    print(f"Snapshot: {snapshot_path}")
    print(f"Captured: {snapshot.get('created_at', 'unknown')} | Store: {client.shop}\n")

    mf_lookup_q = """
    query($ownerType: MetafieldOwnerType!, $namespace: String!, $key: String!) {
      metafieldDefinitions(first: 1, ownerType: $ownerType, namespace: $namespace, key: $key) {
        nodes { id namespace key }
      }
    }
    """
    mf_delete_m = """
    mutation($id: ID!) {
      metafieldDefinitionDelete(id: $id) {
        deletedDefinitionId
        userErrors { field message code }
      }
    }
    """
    for entry in snapshot["metafield_definitions"]:
        label = f"{entry['ownerType']} {entry['namespace']}.{entry['key']}"
        if entry.get("existed"):
            print(f"  [KEEP] {label} existed pre-apply; no rollback needed")
            continue
        nodes = (
            client.query(
                mf_lookup_q,
                {"ownerType": entry["ownerType"], "namespace": entry["namespace"], "key": entry["key"]},
            )
            .get("metafieldDefinitions", {})
            .get("nodes", [])
        )
        if not nodes:
            print(f"  [OK] {label} not present; nothing to delete")
            continue
        res = client.query(mf_delete_m, {"id": nodes[0]["id"]})["metafieldDefinitionDelete"]
        if res["userErrors"]:
            raise RuntimeError(f"Failed deleting metafield definition {label}: {res['userErrors']}")
        print(f"  [ROLLED BACK] Deleted {label} ({res['deletedDefinitionId']})")

    page_snap = snapshot["accessibility_page"]
    page_lookup_q = """
    query {
      pages(first: 5, query: "handle:accessibility") {
        nodes { id handle templateSuffix isPublished }
      }
    }
    """
    current_nodes = client.query(page_lookup_q).get("pages", {}).get("nodes", [])
    current = next((n for n in current_nodes if n.get("handle") == "accessibility"), None)

    if not page_snap.get("existed"):
        if not current:
            print("  [OK] /pages/accessibility not present; nothing to delete")
        else:
            page_del_m = """
            mutation($id: ID!) {
              pageDelete(id: $id) {
                deletedPageId
                userErrors { field message }
              }
            }
            """
            res = client.query(page_del_m, {"id": current["id"]})["pageDelete"]
            if res["userErrors"]:
                raise RuntimeError(f"Failed deleting /pages/accessibility: {res['userErrors']}")
            print(f"  [ROLLED BACK] Deleted /pages/accessibility ({res['deletedPageId']})")
    else:
        target_id = page_snap["id"]
        page_upd_m = """
        mutation($id: ID!, $page: PageUpdateInput!) {
          pageUpdate(id: $id, page: $page) {
            page { id handle templateSuffix isPublished }
            userErrors { field message }
          }
        }
        """
        restore_payload = {
            "templateSuffix": page_snap.get("templateSuffix") or "",
            "isPublished": bool(page_snap.get("isPublished")),
        }
        res = client.query(page_upd_m, {"id": target_id, "page": restore_payload})["pageUpdate"]
        if res["userErrors"]:
            raise RuntimeError(f"Failed restoring /pages/accessibility: {res['userErrors']}")
        print(
            f"  [ROLLED BACK] Restored /pages/accessibility "
            f"(templateSuffix={restore_payload['templateSuffix']!r}, isPublished={restore_payload['isPublished']})"
        )

    print("\nRollback complete.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Idempotent Shopify Admin setup for Pet Supply USA")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Print planned changes without mutating (default)")
    mode.add_argument("--apply", action="store_true", help="Execute live Admin GraphQL mutations")
    mode.add_argument("--rollback", metavar="SNAPSHOT", help="Rollback live Admin state from a pre-mutation snapshot JSON")
    parser.add_argument("--snapshot-dir", default=str(DEFAULT_SNAPSHOT_DIR), help="Directory for pre-mutation snapshots")
    parser.add_argument("--env-file", default=str(ROOT / ".env"), help="Path to .env file")
    args = parser.parse_args()

    apply_changes = bool(args.apply)
    rollback_path = Path(args.rollback) if args.rollback else None
    env = load_env(Path(args.env_file))
    shop = env.get("SHOPIFY_SHOP", "petssupplyusa.myshopify.com")
    api_version = env.get("SHOPIFY_API_VERSION", "2025-01")
    token = env.get("SHOPIFY_ADMIN_TOKEN", "")

    if rollback_path is not None:
        if not token:
            print("ERROR: SHOPIFY_ADMIN_TOKEN is missing. Cannot run --rollback without Admin API access.", file=sys.stderr)
            return 1
        client = ShopifyGraphQLClient(shop, token, api_version)
        return rollback_from_snapshot(client, rollback_path)

    if not token:
        if apply_changes:
            print("ERROR: SHOPIFY_ADMIN_TOKEN is missing. Copy .env.example to .env and add your Custom App token.", file=sys.stderr)
            return 1
        print_dry_run_plan(shop, api_version)
        return 0

    client = ShopifyGraphQLClient(shop, token, api_version)
    print(f"=== Pet Supply USA — Shopify Admin Setup ({'APPLY' if apply_changes else 'DRY RUN'}) ===")
    print(f"Store: {shop} | API: {api_version}\n")

    if apply_changes:
        snapshot = capture_pre_mutation_snapshot(client)
        snapshot_file = save_snapshot(snapshot, Path(args.snapshot_dir))
        print(f"[SNAPSHOT] Saved pre-mutation state to {snapshot_file}")
        print(f"[SNAPSHOT] Rollback command: python scripts/shopify_setup.py --rollback {snapshot_file}\n")

    print("[1] Product Metafield Definitions (pet_supply)")
    for d in PRODUCT_METAFIELDS:
        print(" ", ensure_metafield_definition(client, d, apply_changes))
    for line in audit_reviews_metafields(client):
        print(" ", line)

    print("\n[2] Article Metafield Definitions (guides)")
    for d in ARTICLE_METAFIELDS:
        print(" ", ensure_metafield_definition(client, d, apply_changes))

    print("\n[3] Accessibility Statement Page (/pages/accessibility)")
    print(" ", ensure_accessibility_page(client, apply_changes))

    print("\n[4] Locked Collections Audit (read-only)")
    for line in audit_collections(client):
        print(" ", line)

    print("\n[5] Promo, Shipping & Return Parity Audit")
    for line in audit_promo_shipping_returns(client):
        print(" ", line)

    print("\nDone.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
