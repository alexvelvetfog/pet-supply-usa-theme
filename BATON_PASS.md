# BATON_PASS.md

## 1. Current Git Commit
- `HEAD` on local `main`: `d0b1889` (Slice 2; not pushed to `origin/main`).
- Slice 3a (Collections Grounding) working-tree changes awaiting human `git commit`: `M BATON_PASS.md`, `M data/buying_guides_18.json`, `M docs/SHOPIFY_ADMIN_RUNBOOK.md`, `M docs/llms.txt`, `M scripts/audit_catalog.py`, `M scripts/shopify_setup.py`, `M scripts/validate_theme.py`, `M scripts/verify_live_cutover.py`, `M sections/footer.liquid`, `M sections/header.liquid`, `M sections/hero-pet-pathway.liquid`, `M sections/shop-by-need.liquid`, `M templates/article.json`, `M templates/index.json`, `M tests/a11y.spec.ts`, `M tests/mock-server.mjs`.

## 2. Last Verified Passing Gates
- `python scripts/validate_theme.py`: exit `0` (40 passed, 0 failed) — includes new `check_collection_grounding()` across 77 theme/data/script/test files.
- Collection grounding poison-pill calibration: 5/5 expected (`sections/footer.liquid`, `templates/index.json`, `sections/hero-pet-pathway.liquid`, `scripts/verify_live_cutover.py`, `data/buying_guides_18.json` all exit `1` naming the bad handle, then reverted byte-identical).
- `python -m py_compile scripts/validate_theme.py scripts/shopify_setup.py scripts/audit_catalog.py scripts/verify_live_cutover.py`: exit `0`.
- `python scripts/shopify_setup.py --dry-run`: exit `0` (audits 16 locked collections read-only; no collection creation).
- Not run in this sandbox (`npm` / `npx` not installed): `npm run lint:theme`, `npx playwright test tests/a11y.spec.ts`.

## 3. Known Open Defects & Quarantined Items
- Quarantined: 121 rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`). `--backfill` hard-blocks until human-verified outside `drafts/`.
- `scripts/audit_catalog.py` still uses hardcoded `TRUSTED_VENDORS` (West Paw, Farm To Pet, Jeffers) while `trusted_brands` is unverified in `CANONICAL_TRUTH.lock.json`.
- `docs/CATALOG_AUDIT_REPORT.md` still reflects pre-Slice 2/3a counts and old collection handles (generated report; regenerate needs network).
- `scripts/verify_live_cutover.py` has no `--strict` fail-closed mode and still checks `/blogs/buying-guides/*` instead of `pet-guides`.
- Architecture drift vs. lock: theme links, `docs/llms.txt`, `scripts/migrate_buying_guides.py`, `data/buying_guides_18.json`, `tests/a11y.spec.ts`, `tests/mock-server.mjs` still reference `/blogs/buying-guides/*`.
- Gate integrity: `scripts/validate_theme.py` still uses hardcoded contrast hex pairs and prints unconditional `ok()` after `fail()` in `check_seo_and_geo()`.
- Pending human confirmation in lock: `shipping_and_returns`, `trusted_brands`.
- Doc drift: `README.md`, `docs/CLOUDFLARE_SHOPIFY_SETUP.md`, `docs/SHOPIFY_ADMIN_RUNBOOK.md` (scopes, alt-text claim, orphaned "Step 5").
- Missing pre-mutation rollback snapshots in `shopify_setup.py`, `audit_catalog.py`, `migrate_buying_guides.py`.

## 4. Single Next Scoped Task
- **Slice 3 — Gate Honesty in `scripts/validate_theme.py`:** replace hardcoded contrast hex pairs with values parsed from real `assets/base.css` / `config/settings_data.json` checked against `CANONICAL_TRUTH.lock.json` `wcag_22_aa_palette`; remove the unconditional `ok()` after `fail()` in `check_seo_and_geo()`; record poison-pill proof for each edited check.
