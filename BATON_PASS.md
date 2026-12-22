# BATON_PASS.md

## 1. Current Git Commit
- `HEAD` on branch `slice-6-rollback-snapshots`: `47575dd` (Slice 5 — fail-closed live cutover gate).
- Slice 6 working-tree changes awaiting human `git commit`: `M .gitignore`, `M BATON_PASS.md`, `M scripts/shopify_setup.py`, `M scripts/migrate_buying_guides.py`, `?? tests/test_rollback_snapshots.py`.

## 2. Last Verified Passing Gates
- `python -m py_compile scripts/shopify_setup.py scripts/migrate_buying_guides.py tests/test_rollback_snapshots.py`: exit `0`.
- `python -m unittest tests/test_rollback_snapshots.py`: exit `0` (`Ran 5 tests ... OK` against in-memory `FakeShopifyAdmin` double).
- `python scripts/shopify_setup.py --dry-run`: exit `0`.
- `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (`18 guides, 0 errors, 0 warnings`).
- `python scripts/validate_theme.py`: exit `0` (`42 passed, 0 failed`).
- Not run in this sandbox (`npm` / `npx` not installed): `npm run lint:theme`, `npx playwright test tests/a11y.spec.ts`.

## 3. Known Open Defects & Quarantined Items
- Quarantined: 121 rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`). `--backfill` hard-blocks until human-verified outside `drafts/`.
- `scripts/audit_catalog.py` still uses hardcoded `TRUSTED_VENDORS` (West Paw, Farm To Pet, Jeffers) while `trusted_brands` is unverified in `CANONICAL_TRUTH.lock.json`; `audit_catalog.py` also lacks pre-mutation rollback snapshots.
- `docs/CATALOG_AUDIT_REPORT.md` and `docs/LAUNCH_VALIDATION_REPORT.md` still reflect pre-Slice 2/4 counts and old handles (point-in-time reports).
- Pending human confirmation in lock: `shipping_and_returns`, `trusted_brands`; also `data/buying_guides_18.json` article handles differ from `canonical_article_handles` in `CANONICAL_TRUTH.lock.json`.
- Doc drift: `README.md`, `docs/CLOUDFLARE_SHOPIFY_SETUP.md`, `docs/SHOPIFY_ADMIN_RUNBOOK.md` (scopes, alt-text claim, orphaned "Step 5", old `/blogs/buying-guides/<handle>` example).

## 4. Single Next Scoped Task
- **Slice 7 — Doc & Lock Alignment / `audit_catalog.py` Cleanup:** reconcile `README.md`, `docs/CLOUDFLARE_SHOPIFY_SETUP.md`, and `docs/SHOPIFY_ADMIN_RUNBOOK.md` drift (or add pre-mutation rollback snapshots to `scripts/audit_catalog.py` once `trusted_brands` / quarantined rows are human-resolved).
