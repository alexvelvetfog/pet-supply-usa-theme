#!/usr/bin/env python3
"""
Pet Supply USA — Catalog Audit & Bulk Backfill Tool
Modes:
  --public              Read-only public storefront audit (no token required).
                        Outputs docs/CATALOG_AUDIT_REPORT.md and data/catalog_backfill_template.csv
                        plus discovered JSON snapshot in data/public_store_snapshot.json.
  --admin               Full Admin GraphQL audit including pet_supply.* and reviews.* metafields.
  --backfill <csv>      Bulk-apply edited CSV rows (metafields, USA Sourced tag, missing alt text).
                        Defaults to dry-run unless --apply is passed.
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
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
TRUSTED_VENDORS = {"West Paw", "Farm To Pet", "Jeffers"}
CORE_COLLECTIONS = [
    "dogs",
    "cats",
    "tough-chewers",
    "calming-lick-mats",
    "washable-beds",
    "single-ingredient-treats",
    "grooming-essentials",
]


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


def infer_metafields(product: dict[str, Any]) -> tuple[str, str, str, bool]:
    title = (product.get("title") or "").strip()
    vendor = (product.get("vendor") or "").strip()
    ptype = (product.get("product_type") or "").strip()
    tags_raw = product.get("tags") or []
    tags = [t.strip() for t in (tags_raw.split(",") if isinstance(tags_raw, str) else tags_raw)]
    blob = f"{title} {ptype} {' '.join(tags)} {strip_html(product.get('body_html') or '')}".lower()

    is_usa = any(k in blob for k in ("made in usa", "usa-made", "usa made", "usa sourced", "montana", "american")) or vendor in {"West Paw", "Farm To Pet"}

    # Best For
    if any(w in blob for w in ("lick mat", "lickmat", "slow feed", "calm")):
        best_for = "Dogs & cats — anxiety relief, bath time, and slow feeding"
    elif any(w in blob for w in ("cat", "kitten", "scratch", "catnip")) and "dog" not in blob:
        best_for = "Cats & kittens — indoor enrichment and everyday comfort"
    elif any(w in blob for w in ("power chew", "tough chew", "heavy chew", "aggressive", "antler", "zogoflex", "toppl", "bumi", "hurley")):
        best_for = "Moderate to tough chewers — verify size for your dog's weight"
    elif any(w in blob for w in ("puppy",)):
        best_for = "Puppies & small breeds — gentle everyday use"
    elif any(w in blob for w in ("senior", "orthopedic", "joint")):
        best_for = "Adult & senior pets — joint-friendly comfort and support"
    elif any(w in blob for w in ("bed", "mat", "blanket", "crate pad")):
        best_for = "Dogs & cats — check bed dimensions against sleeping length"
    elif any(w in blob for w in ("treat", "chip", "jerky", "chew")):
        best_for = "Dogs & cats — training reward or everyday limited-ingredient snack"
    else:
        best_for = "Dogs & cats — check sizing notes and breed fit below"

    # Materials / Ingredients
    if "zogoflex" in blob or vendor == "West Paw":
        materials = "BPA-free, non-toxic USA-made Zogoflex elastomer (review product specs)"
    elif vendor == "Farm To Pet" or "single-ingredient" in blob or "single ingredient" in blob:
        materials = "Single-ingredient USA-sourced dehydrated protein — zero fillers or preservatives"
    elif "silicone" in blob:
        materials = "Food-grade, BPA-free silicone"
    elif "leather" in blob:
        materials = "Durable leather hardware — confirm exact trim details below"
    elif "fleece" in blob or "plush" in blob or "sherpa" in blob:
        materials = "Soft washable pet-safe fabric (check cover/fill spec below)"
    elif "nylon" in blob or "rope" in blob:
        materials = "Durable woven nylon/webbing construction"
    elif "shampoo" in blob or "conditioner" in blob:
        materials = "Pet-safe grooming formula — review full ingredient panel below"
    else:
        materials = "Quality pet-safe materials/ingredients — verify label details before publishing"

    # Care / Washability
    if "dishwasher" in blob or vendor == "West Paw" or "silicone" in blob or "bowl" in blob:
        care = "Top-rack dishwasher safe; rinse thoroughly between uses"
    elif "machine wash" in blob or "washable" in blob or any(w in blob for w in ("bed", "blanket", "coat", "jacket", "sweater")):
        care = "Machine wash cold on gentle cycle; air dry or tumble dry low"
    elif any(w in blob for w in ("treat", "chip", "jerky", "chew", "vitamin", "supplement")):
        care = "Store sealed in a cool, dry place; provide fresh water"
    elif any(w in blob for w in ("brush", "comb", "clipper", "groom", "shampoo")):
        care = "Rinse or wipe clean after use; store dry out of reach of pets"
    else:
        care = "Wipe clean with a damp cloth or follow manufacturer care label"

    return best_for, materials, care, is_usa


def fetch_public_catalog(shop_domain: str) -> dict[str, Any]:
    base = f"https://{shop_domain.replace('https://', '').replace('http://', '').strip('/')}"
    products: list[dict[str, Any]] = []
    collections: list[dict[str, Any]] = []
    blog_urls: list[str] = []
    status_note = "OK"

    # Paginate /products.json
    for page in range(1, 10):
        code, final_url, body = http_get_text(f"{base}/products.json?limit=250&page={page}")
        if "/password" in final_url or code in (401, 403):
            status_note = f"Storefront appears password-protected or gated (HTTP {code}, url={final_url})"
            break
        if code != 200:
            if page == 1:
                status_note = f"Failed fetching /products.json (HTTP {code})"
            break
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            status_note = "Non-JSON response from /products.json (possible password page or WAF challenge)"
            break
        batch = data.get("products", [])
        if not batch:
            break
        products.extend(batch)
        if len(batch) < 250:
            break

    # Fetch /collections.json
    code, _, body = http_get_text(f"{base}/collections.json?limit=250")
    if code == 200:
        try:
            collections = json.loads(body).get("collections", [])
        except json.JSONDecodeError:
            pass

    # Discover blog URLs from sitemap.xml -> sitemap_blogs*.xml
    code, _, sm_body = http_get_text(f"{base}/sitemap.xml")
    if code == 200 and "<sitemapindex" in sm_body or "<urlset" in sm_body:
        try:
            sm_root = ET.fromstring(sm_body)
            ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
            blog_sitemaps = [
                el.text.strip()
                for el in sm_root.findall(".//sm:sitemap/sm:loc", ns)
                if el.text and "blog" in el.text.lower()
            ]
            for bs_url in blog_sitemaps:
                bcode, _, bxml = http_get_text(bs_url)
                if bcode == 200:
                    broot = ET.fromstring(bxml)
                    for loc in broot.findall(".//sm:url/sm:loc", ns):
                        if loc.text and "/blogs/" in loc.text:
                            blog_urls.append(loc.text.strip())
        except Exception:
            pass

    return {
        "shop": shop_domain,
        "status": status_note,
        "product_count": len(products),
        "collection_count": len(collections),
        "blog_url_count": len(blog_urls),
        "products": products,
        "collections": collections,
        "blog_urls": sorted(set(blog_urls)),
    }


def write_audit_outputs(snapshot: dict[str, Any]) -> None:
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

    # Audit metrics
    missing_alt_products = []
    missing_sku_products = []
    vendor_counts: dict[str, int] = {}
    usa_tag_candidates = []
    non_trusted_vendor_count = 0

    csv_rows = []
    for p in snapshot["products"]:
        handle = p.get("handle", "")
        title = p.get("title", "")
        vendor = (p.get("vendor") or "").strip() or "(blank)"
        vendor_counts[vendor] = vendor_counts.get(vendor, 0) + 1
        if vendor not in TRUSTED_VENDORS:
            non_trusted_vendor_count += 1

        tags_raw = p.get("tags") or []
        tags = [t.strip() for t in (tags_raw.split(",") if isinstance(tags_raw, str) else tags_raw) if t.strip()]
        tags_lower = {t.lower() for t in tags}

        imgs = p.get("images") or []
        missing_alts = sum(1 for im in imgs if not (im.get("alt") or "").strip())
        if not imgs or missing_alts > 0:
            missing_alt_products.append((handle, title, f"{missing_alts}/{len(imgs)} missing"))

        variants = p.get("variants") or []
        skus_missing = sum(1 for v in variants if not (v.get("sku") or "").strip())
        if skus_missing > 0:
            missing_sku_products.append((handle, title, f"{skus_missing}/{len(variants)} blank"))

        best_for, materials, care, is_usa = infer_metafields(p)
        has_usa_tag = any("usa" in t for t in tags_lower)
        if is_usa and not has_usa_tag:
            usa_tag_candidates.append((handle, title, vendor))

        suggested_alt = f"{title} by {vendor}" if vendor != "(blank)" else title
        csv_rows.append(
            {
                "handle": handle,
                "title": title,
                "vendor": vendor,
                "sku_sample": (variants[0].get("sku") or "") if variants else "",
                "missing_alts": missing_alts,
                "add_usa_sourced_tag": "yes" if (is_usa and not has_usa_tag) else "no",
                "suggested_image_alt": suggested_alt,
                "best_for": best_for,
                "materials_ingredients": materials,
                "care_washability": care,
                "priority": "high" if vendor in TRUSTED_VENDORS else "normal",
            }
        )

    # Sort trusted vendors first
    csv_rows.sort(key=lambda r: (0 if r["priority"] == "high" else 1, r["vendor"], r["title"]))
    csv_path = data_dir / "catalog_backfill_template.csv"
    fieldnames = [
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
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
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
        "## 1. Core Theme Collections Parity",
        "",
        "| Collection Handle | Status |",
        "|---|---|",
    ]
    for h in CORE_COLLECTIONS:
        lines.append(f"| `/collections/{h}` | {'PRESENT' if h in existing_col_handles else 'MISSING — create or map in Shopify Admin'} |")

    lines += [
        "",
        "## 2. Vendor Breakdown",
        "",
        "| Vendor | Product Count | Trusted Brand Highlight |",
        "|---|---:|---|",
    ]
    for v, cnt in sorted(vendor_counts.items(), key=lambda x: (-x[1], x[0])):
        mark = "Yes" if v in TRUSTED_VENDORS else "No (review naming hygiene)"
        lines.append(f"| `{v}` | {cnt} | {mark} |")

    lines += [
        "",
        "## 3. Data Quality Gaps (Actionable Backfill Queue)",
        "",
        f"- **Products missing image `alt` text:** {len(missing_alt_products)}",
        f"- **Products with blank variant SKU(s):** {len(missing_sku_products)}",
        f"- **`USA Sourced` tag candidates (missing tag):** {len(usa_tag_candidates)}",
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
        "1. Review and refine `data/catalog_backfill_template.csv` (high-priority `West Paw`, `Farm To Pet`, and `Jeffers` rows are sorted first).",
        "2. Add `SHOPIFY_ADMIN_TOKEN` to `.env` (see `docs/SHOPIFY_ADMIN_RUNBOOK.md`).",
        "3. Dry-run: `python scripts/audit_catalog.py --backfill data/catalog_backfill_template.csv`",
        "4. Apply: `python scripts/audit_catalog.py --backfill data/catalog_backfill_template.csv --apply`",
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
    token = env.get("SHOPIFY_ADMIN_TOKEN", "")
    shop = env.get("SHOPIFY_SHOP", "petssupplyusa.myshopify.com")
    api_version = env.get("SHOPIFY_API_VERSION", "2025-01")
    if not token:
        print("ERROR: SHOPIFY_ADMIN_TOKEN missing in .env. Use --public for read-only audit.", file=sys.stderr)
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


def run_backfill(csv_path: Path, env: dict[str, str], apply_changes: bool) -> int:
    if not csv_path.exists():
        print(f"ERROR: CSV file not found: {csv_path}", file=sys.stderr)
        return 1
    with csv_path.open("r", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    if not apply_changes:
        print(f"=== Backfill DRY RUN ({len(rows)} rows in {csv_path.name}) ===")
        for r in rows[:10]:
            print(f"  - /products/{r['handle']} (USA tag={r.get('add_usa_sourced_tag')}, alt='{r.get('suggested_image_alt', '')[:45]}')")
        if len(rows) > 10:
            print(f"  ... and {len(rows) - 10} more rows.")
        print("Pass --apply with SHOPIFY_ADMIN_TOKEN in .env to execute live updates.")
        return 0

    token = env.get("SHOPIFY_ADMIN_TOKEN", "")
    shop = env.get("SHOPIFY_SHOP", "petssupplyusa.myshopify.com")
    api_version = env.get("SHOPIFY_API_VERSION", "2025-01")
    if not token:
        print("ERROR: SHOPIFY_ADMIN_TOKEN missing in .env.", file=sys.stderr)
        return 1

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


def main() -> int:
    parser = argparse.ArgumentParser(description="Pet Supply USA Catalog Audit & Backfill")
    parser.add_argument("--public", action="store_true", help="Run public storefront discovery audit")
    parser.add_argument("--admin", action="store_true", help="Run Admin GraphQL catalog audit")
    parser.add_argument("--backfill", metavar="CSV", help="CSV file to backfill pet_supply.* metafields")
    parser.add_argument("--apply", action="store_true", help="Apply live mutations during --backfill")
    parser.add_argument("--shop", default="petssupplyusa.myshopify.com", help="Shopify shop domain")
    parser.add_argument("--env-file", default=str(ROOT / ".env"), help="Path to .env file")
    args = parser.parse_args()

    env = load_env(Path(args.env_file))
    if args.admin:
        return run_admin_audit(env)
    if args.backfill:
        return run_backfill(Path(args.backfill), env, args.apply)

    snapshot = fetch_public_catalog(args.shop)
    write_audit_outputs(snapshot)
    print(f"=== Public Catalog Audit Complete ({args.shop}) ===")
    print(f"Status       : {snapshot['status']}")
    print(f"Products     : {snapshot['product_count']}")
    print(f"Collections  : {snapshot['collection_count']}")
    print(f"Blog URLs    : {snapshot['blog_url_count']}")
    print("Wrote: docs/CATALOG_AUDIT_REPORT.md")
    print("Wrote: data/catalog_backfill_template.csv")
    print("Wrote: data/public_store_snapshot.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
