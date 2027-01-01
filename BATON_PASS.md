# BATON_PASS.md

## 1. Current Git Commit
- Workspace: `c:\petstoreusaweb`
- Branch: `main` (`HEAD` and `origin/main` synced at `e4b07d3`).
- Uncommitted (Slice 31 — full 18-guide live sync to Shopify Admin `pet-guides`):
  `BATON_PASS.md` only.
- Local/gitignored: `.env` (never read, printed, or logged) and `data/snapshots/`.
- `CANONICAL_TRUTH.lock.json` and `DETERMINISTIC_ENGINEERING_STANDARD.md`: untouched.

## 2. Last Verified Passing Gates
- `python scripts/migrate_buying_guides.py --apply`: exit `0` (`Migrated 18 Buying Guide(s).`, blog `gid://shopify/Blog/94150983739`).
- Live Shopify Admin readback (read-only): exit `0` (`ALL LIVE READBACK CHECKS PASSED.`):
  - `18/18` canonical `pet-guides` articles: `published=True`, exact match on `title`, `summary`, `body`, `guides.quick_verdict`, `guides.faq`, and `guides.featured_products` count.
  - `58/58` distinct featured product handles in `data/buying_guides_18.json` are `ACTIVE`, published, and `totalInventory > 0`.
  - `Count-phrase hits: 0`, `Old drafted-handle hits: 0`.
- `python scripts/validate_theme.py`: exit `0` (`Summary: 56 passed, 0 failed`).
- `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (`Validation summary: 18 guides, 0 errors, 0 warnings`).
- `python -m unittest discover -s tests -p "test_*.py"`: exit `0` (`Ran 78 tests in 2.466s`, `OK`).

## 3. Changes & Quarantined Items
- Slice 31 changes:
  - Ran full 18-guide live sync (`python scripts/migrate_buying_guides.py --apply`); all 18 `pet-guides` articles updated/synced against `data/buying_guides_18.json`.
  - Verified full live parity (`18/18` guides matching, `58/58` active in-stock handles, `0` count-phrase hits, `0` drafted-handle hits).
- Rollback snapshots (gitignored):
  `data/snapshots/shopify_setup_20261231T000229Z.json`, `data/snapshots/migrate_buying_guides_20261231T000419Z.json`, `data/snapshots/migrate_buying_guides_20261231T002717Z.json`, `data/snapshots/about_page_20270101T090236Z.json`, `data/snapshots/migrate_buying_guides_20270101T091017Z.json`, `data/snapshots/migrate_buying_guides_20270101T091249Z.json`, `data/snapshots/migrate_buying_guides_20270101T095356Z.json`.
- Open Admin/live notes (unmutated):
  - 2 non-guide drafted products remain untouched in Admin: `pet-treat-molds`, `45-rolls-675-count-dog-waste-bags-disposable-dog-poop-bags-with-dispenser-leakproof-unscented`.
- Quarantined: `128` rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`).

## 4. Single Next Scoped Task
- **Human Operator:** run `git status` / `git diff`, commit & push `BATON_PASS.md`, preview & publish staging theme in Shopify Admin, complete DNS/`/llms.txt` cutover per `docs/CLOUDFLARE_SHOPIFY_SETUP.md`, then run `python scripts/verify_live_cutover.py --strict`.
