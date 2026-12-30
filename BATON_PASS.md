# BATON_PASS.md

## 1. Current Git Commit
- Worktree: `C:\Users\alexf\.gemini\antigravity\scratch\pet-supply-usa-theme-slice-10`
- Branch: `slice-10-dynamic-live-brands` (parent HEAD `3b738b1`; Slice 21 committed & pushed to `main` / `origin/main` in this slice).
- Scope (Slice 21 — Unified Support, Policy & Accessibility Email):
  Replaced `support@petssupplyusa.com`, `alexfleisch53@yahoo.com`, and `accessibility@petssupplyusa.com` with `info.petsupplyusa@gmail.com` across `CANONICAL_TRUTH.lock.json` (human-approved), `config/settings_data.json`, `config/settings_schema.json`, `templates/index.json`, `sections/` (`accessibility-statement.liquid`, `collection-faq.liquid`, `footer.liquid`, `main-password.liquid`, `main-product.liquid`), `snippets/seo-json-ld.liquid`, `scripts/` (`shopify_setup.py`, `validate_theme.py`, `verify_live_cutover.py`), `docs/` (`CLOUDFLARE_SHOPIFY_SETUP.md`, `LAUNCH_VALIDATION_REPORT.md`, `MANUAL_A11Y_SIGN_OFF.md`, `SHOPIFY_ADMIN_RUNBOOK.md`, `llms.txt`), `README.md`, `tests/` (`mock-server.mjs`, `test_shopify_upload_compatibility.py`), and `BATON_PASS.md`.
- Local/gitignored: `.env` untouched (never read, printed, or logged).
- `DETERMINISTIC_ENGINEERING_STANDARD.md`: untouched.
- **Zero Shopify store mutations executed** (products, inventory, drafts, and menus untouched).

## 2. Last Verified Passing Gates
- Zero-residue grep (`support@petssupplyusa\.com|alexfleisch53@yahoo\.com|accessibility@petssupplyusa\.com`): exit `0` (0 matches).
- Poison-pill calibration (`docs/CLOUDFLARE_SHOPIFY_SETUP.md` temporarily set to `poison-pill@invalid.example`): `python scripts/validate_theme.py` exit `1` (`[FAIL] Cloudflare doc missing required token: info.petsupplyusa@gmail.com`, `Summary: 55 passed, 1 failed`), then reverted.
- `python scripts/validate_theme.py`: exit `0` (`Summary: 56 passed, 0 failed`).
- `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (`Validation summary: 18 guides, 0 errors, 0 warnings`).
- `python -m unittest discover -s tests -p "test_*.py" -v`: exit `0` (`Ran 64 tests in 1.353s`, `OK`).

## 3. Changes & Quarantined Items
- All customer support, return-policy FAQ, accessibility coordinator, JSON-LD, script, and doc email references now use `info.petsupplyusa@gmail.com`.
- DMARC example updated to `rua=mailto:info.petsupplyusa@gmail.com`; preserved `23.227.38.65`, `shops.myshopify.com`, `DNS Only`, `GPTBot`, `PerplexityBot`, and all 10 locked WCAG 2.2 AA `:root` palette tokens.
- Quarantined: `128` rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`). `--backfill` hard-blocks until human-verified outside `drafts/`.

## 4. Single Next Scoped Task
- **Human Operator Checkpoint -> Preview QA & Phase 2 Approval:** verify the synced Unpublished Shopify theme on `main` (`90s` brand ribbon, universal buying guide photos, and `info.petsupplyusa@gmail.com` links/copy). Phase 2 `shopify_setup.py --apply` and targeted 2-guide `migrate_buying_guides.py --apply` remain held pending explicit operator preview approval.
