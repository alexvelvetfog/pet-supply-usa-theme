# BATON_PASS.md

## 1. Current Git Commit
- `HEAD` on local `main`: `d172ef2` (Slice 2/3 — not pushed to `origin/main`).
- Slice 4 (Blog Handle Grounding) working-tree changes awaiting human `git commit`: `M BATON_PASS.md`, `M data/buying_guides_18.json`, `M docs/llms.txt`, `M scripts/migrate_buying_guides.py`, `M scripts/validate_theme.py`, `M scripts/verify_live_cutover.py`, `M sections/featured-guides.liquid`, `M sections/footer.liquid`, `M sections/guide-product-embed.liquid`, `M sections/header.liquid`, `M snippets/breadcrumbs.liquid`, `M snippets/seo-json-ld.liquid`, `M templates/index.json`, `M tests/a11y.spec.ts`, `M tests/mock-server.mjs`.

## 2. Last Verified Passing Gates
- `python scripts/validate_theme.py`: exit `0` (42 passed, 0 failed) — includes `check_blog_grounding()` verifying all `/blogs/*` references across 77 theme/data/script/test files match `CANONICAL_TRUTH.lock.json` `canonical_blog_handle` (`pet-guides`).
- Slice 4 poison-pill calibration: 2/2 expected (`sections/footer.liquid` `/blogs/buying-guides` -> exit `1` `[FAIL] Blog handles not matching CANONICAL_TRUTH.lock.json (pet-guides)`; `docs/llms.txt` `wrong-blog` -> exit `1` with 39 passed, 3 failed; both reverted).
- `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (18 guides, 0 errors, 0 warnings).
- `python -m py_compile scripts/validate_theme.py scripts/migrate_buying_guides.py scripts/verify_live_cutover.py`: exit `0`.
- Not run in this sandbox (`npm` / `npx` not installed): `npm run lint:theme`, `npx playwright test tests/a11y.spec.ts`.

## 3. Known Open Defects & Quarantined Items
- Quarantined: 121 rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`). `--backfill` hard-blocks until human-verified outside `drafts/`.
- `scripts/audit_catalog.py` still uses hardcoded `TRUSTED_VENDORS` (West Paw, Farm To Pet, Jeffers) while `trusted_brands` is unverified in `CANONICAL_TRUTH.lock.json`.
- `docs/CATALOG_AUDIT_REPORT.md` and `docs/LAUNCH_VALIDATION_REPORT.md` still reflect pre-Slice 2/4 counts and old handles (point-in-time reports).
- `scripts/verify_live_cutover.py` has no `--strict` fail-closed mode.
- Pending human confirmation in lock: `shipping_and_returns`, `trusted_brands`; also `data/buying_guides_18.json` article handles differ from `canonical_article_handles` in `CANONICAL_TRUTH.lock.json` (addressed at migration/content-reconciliation time).
- Doc drift: `README.md`, `docs/CLOUDFLARE_SHOPIFY_SETUP.md`, `docs/SHOPIFY_ADMIN_RUNBOOK.md` (scopes, alt-text claim, orphaned "Step 5", old `/blogs/buying-guides/<handle>` example).
- Missing pre-mutation rollback snapshots in `shopify_setup.py`, `audit_catalog.py`, `migrate_buying_guides.py`.

## 4. Single Next Scoped Task
- **Slice 5 — Fail-Closed Live Cutover Gate:** add `--strict` fail-closed mode to `scripts/verify_live_cutover.py` (non-zero exit on any `WARN > 0`, `FAIL > 0`, or HTTP 0) + poison-pill proof.
