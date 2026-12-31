# BATON_PASS.md

## 1. Current Git Commit
- Worktree: `C:\Users\alexf\.gemini\antigravity\scratch\pet-supply-usa-theme-slice-10`
- Branch: `slice-10-dynamic-live-brands` (`HEAD`, `main`, and `origin/main` synced at `9702b4e`).
- Uncommitted (Slice 28 — sold-out filtering, PDP availability sync, & guide count removal):
  `sections/featured-collection.liquid`, `sections/featured-guides.liquid`, `sections/guide-product-embed.liquid`, `sections/main-collection-product-grid.liquid`, `templates/collection.json`, `sections/main-product.liquid`, `assets/product-form.js`, `data/buying_guides_18.json`, `docs/llms.txt`, `scripts/validate_theme.py`, `tests/test_live_store_source_of_truth.py`, `tests/test_sold_out_filtering.py` (new), `BATON_PASS.md`.
- Local/gitignored: `.env` (never read, printed, or logged) and `data/snapshots/`.
- `CANONICAL_TRUTH.lock.json` and `DETERMINISTIC_ENGINEERING_STANDARD.md`: untouched.

## 2. Last Verified Passing Gates
- `python scripts/validate_theme.py`: exit `0` (`Summary: 56 passed, 0 failed`; `Zero hardcoded buying guide counts or Liquid articles_count prefixes across 69 files`).
- `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (`Validation summary: 18 guides, 0 errors, 0 warnings`).
- `python -m unittest discover -s tests -p "test_*.py" -v`: exit `0` (`Ran 78 tests in 1.903s`, `OK`; includes poison-pill tests in `tests/test_sold_out_filtering.py` and `tests/test_live_store_source_of_truth.py`).
- Live 2-guide resync (`migrate_buying_guides.py --apply --handles compostable-dog-poop-bags portable-dog-mats-for-place-training`): exit `0` + `verify_live_readback.py` exit `0` + 18-article live scan (`0` count-phrase hits).
- `python scripts/audit_catalog.py --verify-store --strict`: exit `1` (`4 PASS, 0 WARN, 1 FAIL` — 4/58 guide product handles are now `DRAFT` in Shopify Admin; see Section 3).

## 3. Changes & Quarantined Items
- Slice 28 changes (zero product/inventory/draft/collection/menu/page mutations):
  - Sold-out hiding on Homepage Bestsellers (`featured-collection.liquid`), Guide embeds (`guide-product-embed.liquid`), and Collection grids (`main-collection-product-grid.liquid` / `collection.json` w/ `hide_sold_out` + `filter.v.availability=0` override) + PDP `data-pdp-availability` badge & `unavailable` combo sync (`main-product.liquid`, `product-form.js`).
  - Removed all guide count labels/numbers from `featured-guides.liquid`, `guide-product-embed.liquid`, `data/buying_guides_18.json` (18 occurrences), `docs/llms.txt`, and the 2 live articles updated in Slice 27; hardened `validate_theme.py` to block hardcoded counts and Liquid `articles_count`.
- Rollback snapshots (gitignored): `data/snapshots/shopify_setup_20261231T000229Z.json`, `data/snapshots/migrate_buying_guides_20261231T000419Z.json`, `data/snapshots/migrate_buying_guides_20261231T002717Z.json`.
- Open Admin/live notes (unmutated):
  - Live Shopify page `/pages/about` (*About Pet Supply USA*) still mentions `18 published` guides.
  - All 6 previously qty-0 products are now `DRAFT` (`publishedAt=None`) in Shopify Admin: `dog-fetch-balls`, `dog-lick-mats`, `lick-mats-for-cats-and-small-dogs`, `slow-feeder-dog-bowls`, `pet-treat-molds`, `45-rolls-675-count-dog-waste-bags-disposable-dog-poop-bags-with-dispenser-leakproof-unscented`. The first 4 are referenced by 4 guides in `data/buying_guides_18.json`.
- Quarantined: `128` rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`).

## 4. Single Next Scoped Task
- **Human Operator:** run `git status` / `git diff`, commit & push Slice 28; optionally remove `18 published` from `/pages/about` in Shopify Admin; decide whether to replace the 4 drafted Farm To Pet handles in `data/buying_guides_18.json` (or wait for restock); preview & publish theme, then run `python scripts/verify_live_cutover.py --strict`.
