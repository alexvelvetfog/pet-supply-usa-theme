# BATON_PASS.md

## 1. Current Git Commit
- `HEAD` on local `main`: `f94a18d` (Slice 3a — collections grounding; not pushed to `origin/main`).
- Slice 3 (Gate Honesty) working-tree changes awaiting human `git commit`: `M BATON_PASS.md`, `M scripts/validate_theme.py`.

## 2. Last Verified Passing Gates
- `python scripts/validate_theme.py`: exit `0` (41 passed, 0 failed) — parses `:root` CSS vars from `assets/base.css` and `current` tokens from `config/settings_data.json` against `CANONICAL_TRUTH.lock.json` `wcag_22_aa_palette`, computes contrast from parsed hexes, and suppresses contradictory `[PASS]` after `[FAIL]` in all loops.
- Slice 3 poison-pill calibration: 6/6 expected (`assets/base.css` `#FF8800`, `config/settings_data.json` `#3B82F6`, `snippets/seo-json-ld.liquid` missing `FAQPage`, `templates/robots.txt.liquid` missing `GPTBot`, `sections/footer.liquid` invalid schema JSON, `docs/CLOUDFLARE_SHOPIFY_SETUP.md` missing `23.227.38.65` all exit `1` with no contradictory `[PASS]`, then reverted byte-identical).
- `python -m py_compile scripts/validate_theme.py`: exit `0`.
- Not run in this sandbox (`npm` / `npx` not installed): `npm run lint:theme`, `npx playwright test tests/a11y.spec.ts`.

## 3. Known Open Defects & Quarantined Items
- Quarantined: 121 rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`). `--backfill` hard-blocks until human-verified outside `drafts/`.
- `scripts/audit_catalog.py` still uses hardcoded `TRUSTED_VENDORS` (West Paw, Farm To Pet, Jeffers) while `trusted_brands` is unverified in `CANONICAL_TRUTH.lock.json`.
- `docs/CATALOG_AUDIT_REPORT.md` still reflects pre-Slice 2/3a counts and old collection handles (generated report; regenerate needs network).
- `scripts/verify_live_cutover.py` has no `--strict` fail-closed mode and still checks `/blogs/buying-guides/*` instead of `pet-guides`.
- Architecture drift vs. lock: theme links, `docs/llms.txt`, `scripts/migrate_buying_guides.py`, `data/buying_guides_18.json`, `tests/a11y.spec.ts`, `tests/mock-server.mjs` still reference `/blogs/buying-guides/*` instead of `pet-guides`.
- Pending human confirmation in lock: `shipping_and_returns`, `trusted_brands`.
- Doc drift: `README.md`, `docs/CLOUDFLARE_SHOPIFY_SETUP.md`, `docs/SHOPIFY_ADMIN_RUNBOOK.md` (scopes, alt-text claim, orphaned "Step 5").
- Missing pre-mutation rollback snapshots in `shopify_setup.py`, `audit_catalog.py`, `migrate_buying_guides.py`.

## 4. Single Next Scoped Task
- **Slice 4 — Blog Handle Grounding (`buying-guides` -> `pet-guides`):** align theme, `docs/llms.txt`, `data/buying_guides_18.json`, `scripts/migrate_buying_guides.py`, `scripts/verify_live_cutover.py`, and tests with `CANONICAL_TRUTH.lock.json` `canonical_blog_handle` (`pet-guides`), add blog-handle grounding check + poison-pill proof in `scripts/validate_theme.py`.
