# BATON_PASS.md

## 1. Current Git Commit
- `HEAD` on local `main`: `83ee709` (not pushed to `origin/main`).
- Unstaged new root control files awaiting human `git commit`: `DETERMINISTIC_ENGINEERING_STANDARD.md`, `CANONICAL_TRUTH.lock.json`, `BATON_PASS.md`.

## 2. Last Verified Passing Gates
- `npm run lint:theme` (`shopify theme check --fail-level error`): exit `0` (133 files, 0 offenses).
- `python scripts/validate_theme.py`: exit `0` (39 passed, 0 failed).
- `npx playwright test tests/a11y.spec.ts`: exit `0` (18 passed across `chromium-desktop` and `chromium-mobile-320`).
- `python scripts/shopify_setup.py --dry-run`: exit `0`.
- `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (18 guides, 0 errors, 0 warnings).

## 3. Known Open Defects & Quarantined Items
- Heuristic corruption: `scripts/audit_catalog.py` (`infer_metafields()`) guesses `pet_supply.*` fields and `USA Sourced`; corrupted 121 rows in `data/catalog_backfill_template.csv` (e.g., Farm To Pet bowls/mats/bandana tagged as dehydrated protein; treats tagged dishwasher/machine washable).
- Architecture drift vs. `CANONICAL_TRUTH.lock.json`: theme links, `docs/llms.txt`, `scripts/shopify_setup.py`, `scripts/migrate_buying_guides.py`, and `data/buying_guides_18.json` still reference 7 non-existent collections and `/blogs/buying-guides/*` instead of the locked 16 live collections and `/blogs/pet-guides/*`.
- Gate integrity gaps: `scripts/validate_theme.py` uses hardcoded contrast hex pairs and prints unconditional `ok()` after `fail()` in `check_seo_and_geo()`; `scripts/verify_live_cutover.py` exited `0` with `0 PASS, 23 WARN, 0 FAIL` (no `--strict` fail-closed mode); zero poison-pill proofs recorded.
- Repo bloat: 528.6 KB `data/public_store_snapshot.json` is tracked in Git.
- Pending human confirmation in `CANONICAL_TRUTH.lock.json`: `shipping_and_returns` and `trusted_brands`.
- Doc drift: `README.md` (outdated `npm install` / missing `ItemList`/`Blog`/ops links), `docs/CLOUDFLARE_SHOPIFY_SETUP.md` (duplicate Section 5, `guides.faq` metaobject mismatch, `<ORG>/<REPO>` placeholder), `docs/SHOPIFY_ADMIN_RUNBOOK.md` (missing `write_online_store_pages`/`write_online_store_navigation`, alt-text `--backfill` claim mismatch, orphaned `"Step 5"` ref), `docs/CATALOG_AUDIT_REPORT.md` (missed 18 live blog articles).
- Missing pre-mutation rollback snapshots in `scripts/shopify_setup.py`, `scripts/audit_catalog.py`, and `scripts/migrate_buying_guides.py`.

## 4. Single Next Scoped Task
- **Slice 2 — Quarantine & Heuristic Removal:** Remove `infer_metafields()` guessing from `scripts/audit_catalog.py`, move/quarantine all 121 unverified catalog records into `drafts/quarantine_catalog_review.csv` (removing corrupted `data/catalog_backfill_template.csv`), `.gitignore` and untrack `data/public_store_snapshot.json`, and hard-block `--apply` on quarantined or placeholder records.
