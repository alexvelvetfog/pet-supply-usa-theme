# BATON_PASS.md

## 1. Current Git Commit
- `HEAD` on branch `slice-6-rollback-snapshots`: `7740e16` (Slice 7 — reconcile README and runbook drift with `CANONICAL_TRUTH.lock.json`).
- Working-tree changes (Slice 8 + Policy Truth Lock & Guardrails): `CANONICAL_TRUTH.lock.json` (`shipping_and_returns: verified_locked`), `snippets/seo-json-ld.liquid`, `sections/trust-bar.liquid`, `sections/header-group.json`, `sections/footer.liquid`, `sections/collection-faq.liquid`, `templates/index.json`, `templates/collection.json`, `config/settings_data.json`, `docs/llms.txt`, `docs/SHOPIFY_ADMIN_RUNBOOK.md`, `scripts/shopify_setup.py`, `scripts/validate_theme.py` (`check_policy_guardrails`), `scripts/audit_catalog.py`, `tests/test_audit_catalog_rollback.py`, `BATON_PASS.md`.

## 2. Last Verified Passing Gates
- `python -m py_compile scripts/shopify_setup.py scripts/migrate_buying_guides.py scripts/validate_theme.py`: exit `0`.
- `python scripts/validate_theme.py`: exit `0` (`44 passed, 0 failed`, including `check_policy_guardrails`).
- `python scripts/shopify_setup.py --dry-run` & `python scripts/migrate_buying_guides.py --dry-run`: exit `0`.
- `python -m unittest tests/test_rollback_snapshots.py tests/test_audit_catalog_rollback.py`: see latest run below.
- Not run in this sandbox (`npm` / `npx` not installed): `npm run lint:theme`, `npx playwright test tests/a11y.spec.ts`.

## 3. Known Open Defects & Quarantined Items
- Quarantined: 121 rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`). `--backfill` hard-blocks until human-verified outside `drafts/`.
- Pending human confirmation in `CANONICAL_TRUTH.lock.json`: `trusted_brands` (`shipping_and_returns` is now `verified_locked`).
- `data/buying_guides_18.json` article handles differ from `canonical_article_handles` in `CANONICAL_TRUTH.lock.json`.
- `docs/CATALOG_AUDIT_REPORT.md` and `docs/LAUNCH_VALIDATION_REPORT.md` reflect pre-Slice 2/4 point-in-time outputs.

## 4. Single Next Scoped Task
- **Slice 9 — Buying Guides Handle Reconciliation:** audit and reconcile `data/buying_guides_18.json` and `scripts/migrate_buying_guides.py` against `canonical_article_handles` in `CANONICAL_TRUTH.lock.json` (plus offline unit test coverage).
