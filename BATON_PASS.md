# BATON_PASS.md

## 1. Current Git Commit
- `HEAD` on local `main`: `c8d8b16` (Slice 4 — blog handle grounding; not pushed to `origin/main`).
- Slice 5 (Fail-Closed Live Cutover Gate) working-tree changes awaiting human `git commit`: `M BATON_PASS.md`, `M scripts/verify_live_cutover.py`.

## 2. Last Verified Passing Gates
- `python scripts/validate_theme.py`: exit `0` (42 passed, 0 failed).
- `python -m py_compile scripts/verify_live_cutover.py`: exit `0`.
- `evaluate_exit_code()` assertions: exit `0` (`PASS`-only -> 0; `FAIL>0` -> 1; `strict + WARN>0` -> 1; `strict + HTTP_0>0` -> 1; non-strict `WARN>0` -> 0).
- Offline poison-pill calibration on `scripts/verify_live_cutover.py`:
  - `--report=""` (non-strict): exit `0` (`0 PASS, 23 WARN, 0 FAIL (HTTP 0: 18)`).
  - `--strict --report=""`: exit `1` (`Strict mode (--strict): FAIL-CLOSED (exit 1)`).
- Not run in this sandbox (`npm` / `npx` not installed): `npm run lint:theme`, `npx playwright test tests/a11y.spec.ts`.

## 3. Known Open Defects & Quarantined Items
- Quarantined: 121 rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`). `--backfill` hard-blocks until human-verified outside `drafts/`.
- `scripts/audit_catalog.py` still uses hardcoded `TRUSTED_VENDORS` (West Paw, Farm To Pet, Jeffers) while `trusted_brands` is unverified in `CANONICAL_TRUTH.lock.json`.
- `docs/CATALOG_AUDIT_REPORT.md` and `docs/LAUNCH_VALIDATION_REPORT.md` still reflect pre-Slice 2/4 counts and old handles (point-in-time reports).
- Pending human confirmation in lock: `shipping_and_returns`, `trusted_brands`; also `data/buying_guides_18.json` article handles differ from `canonical_article_handles` in `CANONICAL_TRUTH.lock.json`.
- Doc drift: `README.md`, `docs/CLOUDFLARE_SHOPIFY_SETUP.md`, `docs/SHOPIFY_ADMIN_RUNBOOK.md` (scopes, alt-text claim, orphaned "Step 5", old `/blogs/buying-guides/<handle>` example).
- Missing pre-mutation rollback snapshots in `shopify_setup.py`, `audit_catalog.py`, `migrate_buying_guides.py`.

## 4. Single Next Scoped Task
- **Slice 6 — Pre-Mutation Rollback Snapshots:** add automatic timestamped pre-mutation rollback snapshots (and rollback path) to `scripts/shopify_setup.py` and `scripts/migrate_buying_guides.py` per `DETERMINISTIC_ENGINEERING_STANDARD.md` §6.2.
