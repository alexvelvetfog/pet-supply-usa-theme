# BATON_PASS.md

## 1. Current Git Commit
- `HEAD` on local `main`: `ad569a4` (Slice 1; not pushed to `origin/main`).
- Slice 2 working-tree changes awaiting human `git commit`: `M .gitignore`, `M scripts/audit_catalog.py`, `M docs/CATALOG_AUDIT_REPORT.md`, `M docs/SHOPIFY_ADMIN_RUNBOOK.md`, `D data/catalog_backfill_template.csv` (unstaged), `D data/public_store_snapshot.json` (staged via `git rm --cached`; file kept on disk and now ignored), `?? drafts/quarantine_catalog_review.csv`.

## 2. Last Verified Passing Gates
- `python scripts/validate_theme.py`: exit `0` (39 passed, 0 failed) - Slice 2.
- `python -m py_compile scripts/audit_catalog.py`: exit `0` - Slice 2.
- Quarantine gate poison-pill calibration (offline, no `.env`): 13/13 expected; clean verified row exits `0`; TBD, `verify` placeholder, `review_status!=verified`, blank `verified_source`, duplicate handle, invalid USA flag, legacy `ad569a4` CSV, drafts/ path, and `--apply` on the queue all exit `1`; poison file under drafts/ removed.
- Carried from earlier sessions (not re-run in Slice 2): `npm run lint:theme` exit `0`; `npx playwright test tests/a11y.spec.ts` exit `0` (18 passed); `shopify_setup.py --dry-run` and `migrate_buying_guides.py --dry-run` exit `0`.

## 3. Known Open Defects & Quarantined Items
- Quarantined: 121 rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`; `best_for`, `materials_ingredients`, `care_washability`, `add_usa_sourced_tag` blanked; original guessed values remain only in Git history at `ad569a4`). `--backfill` hard-blocks until rows are human-verified and copied outside drafts/.
- `scripts/audit_catalog.py` still uses hardcoded `TRUSTED_VENDORS` (West Paw, Farm To Pet, Jeffers) for review-queue `priority` and report labels, while `trusted_brands` is unverified in the lock. `CORE_COLLECTIONS` still lists the 7 non-existent collections.
- `docs/CATALOG_AUDIT_REPORT.md` body still shows the heuristic-era USA tag candidate count (generated report; regenerate needs network).
- `scripts/verify_live_cutover.py` reads the now-untracked snapshot when present (local only); no `--strict` fail-closed mode (0 PASS, 23 WARN, 0 FAIL exits `0`); checks `/collections/dogs` and `/blogs/buying-guides/*`.
- Architecture drift vs. lock: theme links, `docs/llms.txt`, `scripts/shopify_setup.py`, `scripts/migrate_buying_guides.py`, `data/buying_guides_18.json` reference 7 non-existent collections and `/blogs/buying-guides/*`.
- Gate integrity: `scripts/validate_theme.py` uses hardcoded contrast hex pairs and prints unconditional `ok()` after `fail()` in `check_seo_and_geo()`.
- Pending human confirmation in lock: `shipping_and_returns`, `trusted_brands`.
- Doc drift: `README.md`, `docs/CLOUDFLARE_SHOPIFY_SETUP.md`, `docs/SHOPIFY_ADMIN_RUNBOOK.md` (scopes, alt-text claim, orphaned "Step 5"), `docs/CATALOG_AUDIT_REPORT.md` (missed 18 articles).
- Missing pre-mutation rollback snapshots in `shopify_setup.py`, `audit_catalog.py`, `migrate_buying_guides.py`.

## 4. Single Next Scoped Task
- **Slice 3 - Gate Honesty in `scripts/validate_theme.py`:** replace hardcoded contrast hex pairs with values parsed from real `assets/base.css` / `config/settings_data.json` checked against `CANONICAL_TRUTH.lock.json` `wcag_22_aa_palette`; remove the unconditional `ok()` after `fail()` in `check_seo_and_geo()`; record poison-pill proof for each edited check.
