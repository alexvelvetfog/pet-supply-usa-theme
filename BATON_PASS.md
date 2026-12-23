# BATON_PASS.md

## 1. Current Git Commit
- `HEAD` on branch `slice-9-buying-guides-reconciliation`: `4d3fcde` (Lock shipping/returns/promo policy truth, enforce guardrails, and add audit_catalog rollback).
- Working-tree changes (Slice 9 — Buying Guides Handle Reconciliation, live handles kept): `data/buying_guides_18.json`, `docs/llms.txt`, `sections/featured-guides.liquid`, `templates/index.json`, `scripts/verify_live_cutover.py`, `scripts/migrate_buying_guides.py`, `scripts/validate_theme.py` (`check_article_grounding`, lock-grounded `check_seo_and_geo`, `buying_guides_18.json` in `check_policy_guardrails`), `tests/a11y.spec.ts`, `tests/mock-server.mjs`, `tests/test_buying_guides_reconciliation.py`, `BATON_PASS.md`.

## 2. Last Verified Passing Gates
- `python -m py_compile scripts/shopify_setup.py scripts/migrate_buying_guides.py scripts/validate_theme.py scripts/verify_live_cutover.py`: exit `0`.
- `python scripts/validate_theme.py`: exit `0` (`45 passed, 0 failed`, including `check_article_grounding`).
- `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (`18 guides, 0 errors, 0 warnings`).
- `python -m unittest discover -s tests -p "test_*.py" -v`: exit `0` (`17 tests`, `OK`).
- Poison-pill calibration (both reverted byte-for-byte and re-verified exit `0`):
  - `data/buying_guides_18.json` handle `elk-antler-vs-bully-stick` -> `elk-antler-poison-pill`: `validate_theme.py` exit `1`, `migrate_buying_guides.py --dry-run` exit `1`.
  - `sections/featured-guides.liquid` `/blogs/pet-guides/elk-antler-vs-bully-stick` -> `/blogs/pet-guides/ungrounded-poison-pill`: `validate_theme.py` exit `1`.
- Not run in this sandbox (`npm` / `npx` not installed): `npm run lint:theme`, `npx playwright test tests/a11y.spec.ts`.

## 3. Known Open Defects & Quarantined Items
- Quarantined: 121 rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`). `--backfill` hard-blocks until human-verified outside `drafts/`.
- Pending human confirmation in `CANONICAL_TRUTH.lock.json`: `trusted_brands` (`shipping_and_returns` is `verified_locked`).
- `docs/CATALOG_AUDIT_REPORT.md` and `docs/LAUNCH_VALIDATION_REPORT.md` reflect pre-Slice 2/4 point-in-time outputs (historical; untouched in Slice 9).

## 4. Single Next Scoped Task
- **Slice 10 — Trusted Brands Human Review & Lock:** human review of all 43 store vendors to lock `trusted_brands` in `CANONICAL_TRUTH.lock.json` (or begin curating human-verified rows out of `drafts/quarantine_catalog_review.csv` for catalog backfill).
