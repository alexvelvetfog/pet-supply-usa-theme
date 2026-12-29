# Shopify Admin Setup & Migration Runbook — Pet Supply USA

- **Origin Store:** `petssupplyusa.myshopify.com`
- **Primary Domain:** `https://petssupplyusa.com`
- **Theme Repo:** `https://github.com/alexvelvetfog/pet-supply-usa-theme` (`main`)
- **Admin API Version:** `2025-01`

---

## 1. Create a Shopify Dev Dashboard App & Configure `.env`

1. In **Shopify Dev Dashboard** (`dev.shopify.com`), open or create your app (`Pet Supply USA Theme Ops`).
2. Under **Versions → Access scopes**, enable these scopes:
   - `read_products`, `write_products` (catalog audit, `pet_supply.*` metafield definitions & backfill, `USA Sourced` tags, read-only collection parity)
   - `read_content`, `write_content` (`/pages/accessibility`, `guides.*` metafield definitions, `pet-guides` blog & articles)
   - `read_online_store_navigation`, `write_online_store_navigation` (legacy 301 `urlRedirectCreate` / `urlRedirectDelete` in `migrate_buying_guides.py`)
   - `read_discounts` (audit `WELCOME10`)
   - `read_shipping` (audit delivery profiles / shipping rates)
   - `read_legal_policies` (audit `REFUND_POLICY` parity)
3. **Release** the app version and **Install** the app on `petssupplyusa.myshopify.com`.
4. Under **Settings**, copy your **Client ID** and **Client Secret** (`shpss_...`).
5. Locally (never committed to Git), copy `.env.example` to `.env`:
   ```powershell
   Copy-Item .env.example .env
   ```
   Set:
   ```env
   SHOPIFY_SHOP=petssupplyusa.myshopify.com
   SHOPIFY_API_VERSION=2025-01
   SHOPIFY_CLIENT_ID=<your Client ID>
   SHOPIFY_CLIENT_SECRET=<your shpss_... Client Secret>
   SHOPIFY_ADMIN_TOKEN=
   ```
   Scripts automatically exchange `SHOPIFY_CLIENT_ID` + `SHOPIFY_CLIENT_SECRET` via `POST https://petssupplyusa.myshopify.com/admin/oauth/access_token` (`grant_type=client_credentials`) for a short-lived Admin API access token in memory. *(Legacy Admin-created custom apps can still leave Client ID/Secret blank and set `SHOPIFY_ADMIN_TOKEN=shpat_...` instead.)*
6. Confirm `.env` is ignored by running `git status`.

---

## 2. Run Idempotent Setup, Audit & Guide Migration Scripts

Execute in order from the repo root:

```powershell
# 1. Dry-run schema, /pages/accessibility, collections, WELCOME10, shipping & return parity
python scripts/shopify_setup.py --dry-run

# 2. Provision metafield definitions (pet_supply.*, guides.*) and /pages/accessibility
python scripts/shopify_setup.py --apply

# Collections are audited read-only against CANONICAL_TRUTH.lock.json. Shopify owns
# collection membership; no script creates collections. Fix any [MISSING] line in Shopify Admin
# or update the lock.

# 3. Admin catalog audit (counts missing pet_supply.* metafields, image altText, and variant SKUs)
python scripts/audit_catalog.py --admin

# 4. Backfill human-verified rows only (review_status=verified + verified_source, outside drafts/).
#    Writes pet_supply.* metafields and the "USA Sourced" tag only (does NOT write image alt text).
#    Rows in drafts/quarantine_catalog_review.csv are blocked by the quarantine gate.
python scripts/audit_catalog.py --backfill data/catalog_backfill_verified.csv --apply

# 5. Validate all 18 canonical Buying Guides & planned 301 redirects
python scripts/migrate_buying_guides.py --dry-run

# 6. Upsert all 18 Buying Guides, metafields, featured product references & legacy 301 redirects
python scripts/migrate_buying_guides.py --apply
```

> Every script defaults to `--dry-run` and never logs your `SHOPIFY_ADMIN_TOKEN`.

---

## 3. Connect GitHub Theme Integration (Staging First)

1. Go to **Shopify Admin → Online Store → Themes → Add theme → Connect from GitHub**.
2. Authorize GitHub and select **`alexvelvetfog/pet-supply-usa-theme`**, branch **`main`**.
3. Keep the newly connected theme **Unpublished** as your staging preview theme.
4. Click **Preview** and verify:
   - Homepage Dog/Cat pathway toggle, trust bar, featured brands, buying guide cards
   - Collection filters & sorting
   - PDP `pet_supply.*` callout bullets, variant radios, quantity stepper, sticky mobile ATC
   - Cart Drawer focus trap, `Escape` close & live announcements
   - `/pages/accessibility` renders with template **`page.accessibility`**
   - `/blogs/pet-guides/<handle>` renders `quick_verdict`, single comparison table, inline featured products, and matching FAQ accordion + single `FAQPage` JSON-LD
5. Only click **Publish** after live QA sign-off, then run `python scripts/verify_live_cutover.py --strict`.

---

## 4. Configure Shopify Search & Discovery Storefront Filters

The collection grid template (`sections/main-collection-product-grid.liquid`) renders `collection.filters` natively.

1. Install/open **Shopify Search & Discovery** (free Shopify app) → **Filters**.
2. Enable and order these storefront filters:
   - **Availability** (`filter.v.availability`)
   - **Brand / Vendor** (`filter.p.vendor`)
   - **Price** (`filter.v.price`)
   - **Pet Type** (product tag/metafield filter, e.g., `Dog`, `Cat`)
   - **Chew Strength** (product metafield/tag filter, e.g., `Gentle`, `Moderate`, `Tough / Power Chewer`)
3. Save and verify filters appear on canonical collections such as `/collections/dog-beds` and `/collections/cat-beds`.
4. Verify filtered URLs (e.g., `/collections/dog-beds?filter.v.availability=1`) emit `<meta name="robots" content="noindex, follow">` (enforced by `snippets/seo-meta.liquid`).

---

## 5. Verify Promo, Shipping & Return Policy Parity

> Note: `CANONICAL_TRUTH.lock.json` (`shipping_and_returns.status = verified_locked`) locks these live policy values. Do not overwrite `/policies/shipping-policy` or `/policies/refund-policy` body text; keep theme copy, JSON-LD, and `docs/llms.txt` aligned with Shopify Admin checkout terms.

Values emitted by `snippets/seo-json-ld.liquid` and `docs/llms.txt` must match live Shopify Admin settings:

| Setting | Required Value | Shopify Admin Location |
|---|---|---|
| First-order promo code | `WELCOME10` (10% off entire first order, no minimum, 1 use/new customer, non-combining, Active) | **Discounts** |
| US shipping rates | Calculated dynamically at checkout by destination/weight/method (no flat `$49` threshold or flat `$5.95` rate); 1-business-day processing (12:00 PM noon cutoff) | **Settings → Shipping and delivery** |
| Return policy window & fees | **30 days** after delivery, prior support approval required, return by mail (supplier label), **15% restocking fee** | **Settings → Policies → Return and refund policy** |
| Policy support channel | `/pages/contact` or `alexfleisch53@yahoo.com` (`Attention SUPPORT`) | **Settings → General / Pages** |
| Accessibility email | `accessibility@petssupplyusa.com` | **Theme Settings → Store SEO & Contact** |

If you change the return window in Shopify Admin, update `return_window_days` in **Theme Settings** (`snippets/seo-json-ld.liquid`) and `CANONICAL_TRUTH.lock.json`.
