# BATON_PASS.md

## 1. Current Git Commit
- Worktree: `C:\Users\alexf\.gemini\antigravity\scratch\pet-supply-usa-theme-slice-10`
- Branch: `slice-10-dynamic-live-brands` (parent `27601b4`, Slice 10 checkpoint).
- Modified/added files (Slice 10 — Dynamic Live Brands & Pre-Upload Live-Store Parity Gate):
  `CANONICAL_TRUTH.lock.json`, `sections/trusted-brands.liquid`, `assets/base.css`, `templates/index.json`,
  `sections/hero-pet-pathway.liquid`, `sections/featured-collection.liquid`, `sections/trust-bar.liquid`,
  `sections/header-group.json`, `sections/footer.liquid`, `snippets/seo-json-ld.liquid`, `snippets/seo-meta.liquid`,
  `docs/llms.txt`, `tests/mock-server.mjs`, `scripts/validate_theme.py`, `scripts/audit_catalog.py`,
  `tests/test_audit_catalog_rollback.py`, `tests/test_dynamic_brands_and_store_parity.py`, `BATON_PASS.md`.

## 2. Last Verified Passing Gates
- `python -m py_compile scripts/shopify_setup.py scripts/migrate_buying_guides.py scripts/validate_theme.py scripts/verify_live_cutover.py scripts/audit_catalog.py`: exit `0`.
- `python scripts/validate_theme.py`: exit `0` (`48 passed, 0 failed`, incl. `check_trusted_brands_grounding`).
- `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (`18 guides, 0 errors, 0 warnings`).
- `python -m unittest discover -s tests -p "test_*.py" -v`: exit `0` (`29 tests`, `OK`).
- Poison-pill calibration (reverted byte-for-byte; re-verified exit `0`, `48 passed, 0 failed`):
  - Inject `West Paw` into `sections/footer.liquid`: `validate_theme.py` exit `1`.
  - Replace `shop.vendors` with `shop.missing_vendors` in `sections/trusted-brands.liquid`: `validate_theme.py` exit `1`.
- Not run in this sandbox (`npm` / `npx` not installed): `npm run lint:theme`, `npx playwright test tests/a11y.spec.ts`.

## 3. Pre-Upload Live Store Parity Check (`petssupplyusa.myshopify.com`)
- `python scripts/audit_catalog.py --verify-store` (read-only, zero files written): exit `1` (`4 PASS, 0 WARN, 1 FAIL`):
  - `[PASS]` Storefront Reachability: `active_products=130` (grew from 121)
  - `[PASS]` Live Vendors / Dynamic Brands: `live_vendors=47` (grew from 43), `lock_status='verified_locked'`, `strategy='dynamic_live_shop_vendors'`
  - `[PASS]` Collections Parity: `16/16` locked handles match live store
  - `[PASS]` Buying Guides Live Article Parity: `18/18` locked `/pet-guides/` handles match live sitemap (after fixing `sitemap_articles_1.xml` discovery)
  - `[FAIL]` Buying Guides Product Handle Parity: `1/61` handle missing on live store — `grenade-dog-waste-bag-dispenser` (referenced by `compostable-dog-poop-bags`).

## 4. Known Open Defects & Quarantined Items
- Pre-upload parity blocker: `grenade-dog-waste-bag-dispenser` is missing from live `petssupplyusa.myshopify.com` (referenced in `data/buying_guides_18.json` under `compostable-dog-poop-bags`).
- Quarantined: `121` rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`). `--backfill` hard-blocks until human-verified outside `drafts/`.
- `docs/CATALOG_AUDIT_REPORT.md` and `drafts/quarantine_catalog_review.csv` reflect the prior 121-product / 43-vendor snapshot (live store now has 130 products / 47 vendors).

## 5. Single Next Scoped Task
- **Slice 11 — Reconcile Live Catalog Drift:** decide whether to replace/remove `grenade-dog-waste-bag-dispenser` in `data/buying_guides_18.json` (`compostable-dog-poop-bags`) or restore it in Shopify, and optionally refresh `python scripts/audit_catalog.py --public` for the 130-product / 47-vendor catalog.
