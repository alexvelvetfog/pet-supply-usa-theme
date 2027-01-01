# BATON_PASS.md

## 1. Current Git Commit
- Workspace: `c:\petstoreusaweb`
- Branch: `main` (`HEAD` and `origin/main` synced at `0eff205`).
- Uncommitted (Slice 30 — live `/pages/about` count removal & guide handle replacement):
  `data/buying_guides_18.json`, `BATON_PASS.md`.
- Local/gitignored: `.env` (never read, printed, or logged) and `data/snapshots/`.
- `CANONICAL_TRUTH.lock.json` and `DETERMINISTIC_ENGINEERING_STANDARD.md`: untouched.

## 2. Last Verified Passing Gates
- `python scripts/validate_theme.py`: exit `0` (`Summary: 56 passed, 0 failed`).
- `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (`Validation summary: 18 guides, 0 errors, 0 warnings`).
- `python -m unittest discover -s tests -p "test_*.py"`: exit `0` (`Ran 78 tests`, `OK`).
- Live Shopify Admin readback: exit `0` (`ALL LIVE READBACK CHECKS PASSED.`):
  - `58/58` distinct product handles in `data/buying_guides_18.json` are `ACTIVE`, published, and `totalInventory > 0`.
  - All 5 synced live guides (`how-to-choose-fetch-toys-for-active-dogs`, `how-to-pick-a-puzzle-toy-for-your-dog`, `lick-mat-vs-slow-feeder-bowl`, `new-dog-essentials-checklist`, `new-puppy-checklist-essential-supplies`): `published=True`, `featured_products=4`, `quick_verdict_match=True`.
  - All 18 live `pet-guides` articles: `count_hits=0`, `old_drafted_handle_hits=0`, `updated_errors=0`.
  - Live `/pages/about`: `isPublished=True`, `count_hits=0`, `has_18_published=False`.

## 3. Changes & Quarantined Items
- Slice 30 changes:
  - Live `/pages/about` (`gid://shopify/Page/117656846395`): replaced `blog has 18 published articles on choosing products` with `blog has practical articles on choosing products`.
  - `data/buying_guides_18.json` (4 guides): replaced drafted handles using verified live Admin specs — `dog-fetch-balls` -> `hurley`; `dog-lick-mats` -> `lotus-design-emat-enrichment-lick-mat-for-dogs-and-cats-with-suction-cups-usa-made` (TPE); `lick-mats-for-cats-and-small-dogs` -> `mandala-etray-shallow-slow-feeder-dog-bowl-for-enrichment-usa-made` (polypropylene); `slow-feeder-dog-bowls` -> `honeycomb-ebowl-deep-slow-feeder-dog-bowl-for-enrichment-usa-made` (polypropylene).
  - Synced all 4 updated guides + stale live `new-puppy-checklist-essential-supplies` (which still linked to `dog-fetch-balls` and `slow-feeder-dog-bowls`) via `migrate_buying_guides.py --apply --handles ...`.
- Rollback snapshots (gitignored):
  `data/snapshots/shopify_setup_20261231T000229Z.json`, `data/snapshots/migrate_buying_guides_20261231T000419Z.json`, `data/snapshots/migrate_buying_guides_20261231T002717Z.json`, `data/snapshots/about_page_20270101T090236Z.json`, `data/snapshots/migrate_buying_guides_20270101T091017Z.json`, `data/snapshots/migrate_buying_guides_20270101T091249Z.json`.
- Open Admin/live notes (unmutated):
  - 11 older live articles in `pet-guides` (last updated `2026-12-01` to `2026-12-06`) have not yet been synced from `data/buying_guides_18.json` (`0` drafted-handle hits, `0` count-phrase hits).
  - 2 non-guide drafted products remain untouched in Admin: `pet-treat-molds`, `45-rolls-675-count-dog-waste-bags-disposable-dog-poop-bags-with-dispenser-leakproof-unscented`.
- Quarantined: `128` rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`).

## 4. Single Next Scoped Task
- **Human Operator:** run `git status` / `git diff`, commit & push Slice 30; optionally run a full 18-guide sync if desired; preview & publish staging theme, then run `python scripts/verify_live_cutover.py --strict`.
