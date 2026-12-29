# BATON_PASS.md

## 1. Current Git Commit
- Worktree: `C:\Users\alexf\.gemini\antigravity\scratch\pet-supply-usa-theme-slice-10`
- Branch: `slice-10-dynamic-live-brands` (HEAD `ef7f933`; Slice 15A uncommitted checkpoint ready for human commit).
- Remote/main sync: `main` and `origin/main` at `d049fc6` (behind `HEAD` by `ef7f933` + uncommitted Slice 15A).
- Modified/added files (Slice 15A — Live Shopify Store Source-of-Truth Theme Hardening):
  `sections/featured-guides.liquid`, `sections/featured-collection.liquid`, `sections/footer.liquid`, `sections/guide-product-embed.liquid`, `templates/index.json`, `scripts/validate_theme.py`, `tests/test_live_store_source_of_truth.py`, `BATON_PASS.md`.
- `CANONICAL_TRUTH.lock.json` and `DETERMINISTIC_ENGINEERING_STANDARD.md`: read unmodified.

## 2. Last Verified Passing Gates
- `python scripts/validate_theme.py`: exit `0` (`53 passed, 0 failed`).
- `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (`18 guides, 0 errors, 0 warnings`).
- `python -m unittest discover -s tests -p "test_*.py" -v`: exit `0` (`Ran 50 tests in 0.638s`, `OK`; includes 6 new tests in `tests/test_live_store_source_of_truth.py`).
- `shopify theme check --fail-level error --path ...`: exit `0` (`134 files inspected with no offenses found`).
- `playwright test --config .../playwright.config.ts`: exit `0` (`18 passed (6.4s)`).
- `python scripts/audit_catalog.py --verify-store --strict`: exit `0` (`5 PASS, 0 WARN, 0 FAIL`; `128` active products, `46` live vendors, `16/16` collections, `60/60` guide product handles, `18/18` live `/pet-guides/` articles).
- Poison-pill proof: injected `Explore All 18 Guides` into `sections/featured-guides.liquid` -> `validate_theme.py` exit `1` (`[FAIL] Hardcoded buying guide count(s) found: sections/featured-guides.liquid: 'Explore All 18 Guides'`), reverted cleanly.

## 3. Known Open Defects & Quarantined Items
- Quarantined: `128` rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`). `--backfill` hard-blocks until human-verified outside `drafts/`.
- `.env` absent in this worktree (`ENV_EXISTS=False`): live Shopify Admin checks (`shopify_setup.py --dry-run`) and targeted 2-guide sync (`migrate_buying_guides.py --apply --handles compostable-dog-poop-bags portable-dog-mats-for-place-training`) await human `.env` setup (enable `write_online_store_navigation` per runbook).
- Unpublished Shopify staging theme on `alexvelvetfog/pet-supply-usa-theme` (`main`) awaits push of Slice 14 + 15A and human preview QA.

## 4. Single Next Scoped Task
- **Human Operator Checkpoint -> Slice 15B (Commit, Push, Staging QA & 2-Guide Sync):** run `git status` / `git diff` / `git commit`, fast-forward & push `main` to `origin/main`, connect `alexvelvetfog/pet-supply-usa-theme` (`main`) as an Unpublished staging theme in Shopify Admin, configure `.env` locally, and authorize `python scripts/shopify_setup.py --dry-run` + targeted `migrate_buying_guides.py --apply --handles compostable-dog-poop-bags portable-dog-mats-for-place-training`.
