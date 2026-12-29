# BATON_PASS.md

## 1. Current Git Commit
- Worktree: `C:\Users\alexf\.gemini\antigravity\scratch\pet-supply-usa-theme-slice-10`
- Branch: `slice-10-dynamic-live-brands` (HEAD `0178438`; Slice 15B uncommitted checkpoint ready for human commit).
- Remote/main sync: `main` and `origin/main` at `d049fc6` (behind `HEAD` by `ef7f933`, `0178438`, + uncommitted Slice 15B).
- Modified/added files (Slice 15B — Dev Dashboard OAuth Auth + Draft Product Mirroring in Buying Guides):
  `scripts/shopify_auth.py`, `scripts/shopify_setup.py`, `scripts/migrate_buying_guides.py`, `scripts/audit_catalog.py`, `tests/test_shopify_auth.py`, `.env.example`, `docs/SHOPIFY_ADMIN_RUNBOOK.md`, `data/buying_guides_18.json`, `BATON_PASS.md`.
- Local/gitignored: `.env` configured with valid `SHOPIFY_CLIENT_ID` + `SHOPIFY_CLIENT_SECRET` (`shpss_...`).
- `CANONICAL_TRUTH.lock.json` and `DETERMINISTIC_ENGINEERING_STANDARD.md`: read unmodified.
- **Zero Shopify store mutations executed** (products, inventory, drafts, and menus untouched).

## 2. Last Verified Passing Gates
- `python scripts/audit_catalog.py --verify-store --strict`: exit `0` (`5 PASS, 0 WARN, 0 FAIL`; `131` active products, `48` live vendors, `16/16` locked collections, `58/58` guide product handles, `18/18` live `/pet-guides/` articles).
- `python scripts/shopify_setup.py --dry-run`: exit `0` (live OAuth exchange verified; `9/9` scopes confirmed live).
- `python scripts/validate_theme.py`: exit `0` (`53 passed, 0 failed`).
- `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (`18 guides, 0 errors, 0 warnings`).
- `python -m unittest discover -s tests -p "test_*.py" -v`: exit `0` (`Ran 58 tests`, `OK`).
- Draft handle check in `data/buying_guides_18.json`: 0 remaining hits for `bubbles-feast-mat` or `jeffers-rolled-leather-dog-leash`.

## 3. Reconciled Active Swaps & Quarantined Items
- Replaced 2 `DRAFT` store references in `data/buying_guides_18.json` (store unchanged):
  - `lick-mat-vs-slow-feeder-bowl`: `bubbles-feast-mat` -> active `toppl` (`West Paw Toppl Fillable Puzzle Toy`, in `food-bowls-and-lick-mats`).
  - `new-dog-essentials-checklist`: `jeffers-rolled-leather-dog-leash-with-hand-strap-handle-6-ft-long` -> active `fido-n-feline-6-ft-padded-rope-dog-leash-for-medium-and-large-dogs-green` (`Fido N Feline 6 ft Padded Rope Leash`, in `leashes`).
- Quarantined: `128` rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`). `--backfill` hard-blocks until human-verified outside `drafts/`.

## 4. Single Next Scoped Task
- **Human Operator Checkpoint -> Commit & Private Staging Preview:** commit Slice 15B (`git status` / `git diff` / `git commit`), fast-forward & push `main` to `origin/main`, and preview `alexvelvetfog/pet-supply-usa-theme` (`main`) as an **Unpublished** theme in Shopify Admin before authorizing any `--apply`.
