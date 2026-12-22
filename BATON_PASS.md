# BATON_PASS.md

## 1. Current Git Commit
- `HEAD` on branch `slice-6-rollback-snapshots`: `b474cf3` (Slice 6 — pre-mutation rollback snapshots).
- Slice 7 working-tree changes awaiting human `git commit`: `M BATON_PASS.md`, `M README.md`, `M docs/CLOUDFLARE_SHOPIFY_SETUP.md`, `M docs/SHOPIFY_ADMIN_RUNBOOK.md`.

## 2. Last Verified Passing Gates
- `python scripts/validate_theme.py`: exit `0` (`42 passed, 0 failed`).
- `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (`18 guides, 0 errors, 0 warnings`).
- `python -m unittest tests/test_rollback_snapshots.py`: exit `0` (`Ran 5 tests ... OK` against in-memory `FakeShopifyAdmin` double).
- Not run in this sandbox (`npm` / `npx` not installed): `npm run lint:theme`, `npx playwright test tests/a11y.spec.ts`.

## 3. Known Open Defects & Quarantined Items
- Quarantined: 121 rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`). `--backfill` hard-blocks until human-verified outside `drafts/`.
- `scripts/audit_catalog.py` still uses hardcoded `TRUSTED_VENDORS` (West Paw, Farm To Pet, Jeffers) while `trusted_brands` is unverified in `CANONICAL_TRUTH.lock.json`; `audit_catalog.py` also lacks pre-mutation rollback snapshots.
- `docs/CATALOG_AUDIT_REPORT.md` and `docs/LAUNCH_VALIDATION_REPORT.md` still reflect pre-Slice 2/4 counts and old handles (point-in-time reports).
- Pending human confirmation in lock: `shipping_and_returns`, `trusted_brands`; also `data/buying_guides_18.json` article handles differ from `canonical_article_handles` in `CANONICAL_TRUTH.lock.json`.

## 4. Single Next Scoped Task
- **Slice 8 — `scripts/audit_catalog.py` Pre-Mutation Rollback Snapshots & Vendor Lock Alignment:** add pre-mutation rollback snapshots (`--rollback`) to `scripts/audit_catalog.py --backfill --apply` (with unit tests), and remove/gate hardcoded `TRUSTED_VENDORS` heuristics once `trusted_brands` is human-confirmed in `CANONICAL_TRUTH.lock.json`.
