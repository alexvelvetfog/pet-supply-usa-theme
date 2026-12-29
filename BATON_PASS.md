# BATON_PASS.md

## 1. Current Git Commit
- Worktree: `C:\Users\alexf\.gemini\antigravity\scratch\pet-supply-usa-theme-slice-10`
- Branch: `slice-10-dynamic-live-brands` (HEAD `da44f43`; Slice 16 uncommitted fixes ready for human review/commit).
- Remote/main sync: `main` and `origin/main` at `da44f43` (synced prior to Slice 16).
- Modified/added files (Slice 16 — Shopify GitHub Upload Validation Fixes + Regression Gate):
  `snippets/seo-json-ld.liquid`, `config/settings_schema.json`, `sections/trusted-brands.liquid`, `scripts/validate_theme.py`, `tests/test_shopify_upload_compatibility.py`, `BATON_PASS.md`.
- Local/gitignored: `.env` untouched (never read, printed, or logged).
- `CANONICAL_TRUTH.lock.json` and `DETERMINISTIC_ENGINEERING_STANDARD.md`: read unmodified.
- **Zero Shopify store mutations executed** (products, inventory, drafts, and menus untouched).

## 2. Last Verified Passing Gates
- `python scripts/validate_theme.py`: exit `0` (`Summary: 56 passed, 0 failed`; includes 3 new Shopify upload compatibility checks).
- `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (`Validation summary: 18 guides, 0 errors, 0 warnings`).
- `python -m unittest discover -s tests -p "test_*.py" -v`: exit `0` (`Ran 64 tests in 2.431s`, `OK`; includes 6 new `TestShopifyUploadCompatibility` tests).
- Poison-pill proof: temporarily re-injected `"default": ""` on `excluded_vendors` in `sections/trusted-brands.liquid` -> `python scripts/validate_theme.py` exited `1` (`[FAIL] Shopify upload blank schema default(s): sections/trusted-brands.liquid setting id='excluded_vendors' has blank default`, `Summary: 55 passed, 1 failed`), then reverted.

## 3. Defects Fixed & Quarantined Items
- Fixed 3 Shopify GitHub upload validation errors that blocked `templates/index.json` (causing empty homepage body / missing products & photos in preview):
  1. `snippets/seo-json-ld.liquid`: moved `'/search?q={search_term_string}'` out of `{{ ... }}` into `{%- capture search_url_template -%}`.
  2. `config/settings_schema.json`: changed `theme_support_url` from `mailto:support@petssupplyusa.com` to `https://petssupplyusa.com/pages/contact`.
  3. `sections/trusted-brands.liquid`: removed `"default": ""` from `excluded_vendors` textarea setting (unblocks `templates/index.json` cascade).
- Quarantined: `128` rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`). `--backfill` hard-blocks until human-verified outside `drafts/`.

## 4. Single Next Scoped Task
- **Human Operator Checkpoint -> Commit, Push `main`, & Re-Verify Unpublished Preview:** review `git status` / `git diff`, commit Slice 16, fast-forward & push `main` to `origin/main` so Shopify Admin syncs all theme files cleanly (0 failed) for Unpublished preview QA (confirm homepage **Bestsellers Pet Parents Love** renders 4 live products with photos). Phase 2 `--apply` remains held pending preview approval.
