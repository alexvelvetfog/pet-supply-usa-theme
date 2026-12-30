# BATON_PASS.md

## 1. Current Git Commit
- Worktree: `C:\Users\alexf\.gemini\antigravity\scratch\pet-supply-usa-theme-slice-10`
- Branch: `slice-10-dynamic-live-brands` (HEAD `586e4ea`; Slice 22 uncommitted hero feature image ready for human review/commit).
- Remote/main sync: `main` and `origin/main` at `586e4ea` (Slice 21 committed and pushed).
- Modified files (Slice 22 — Hero Feature Image Beside Header, theme-only):
  `sections/hero-pet-pathway.liquid`, `templates/index.json`, `assets/base.css`, `BATON_PASS.md`.
- Local/gitignored: `.env` untouched (never read, printed, or logged).
- `CANONICAL_TRUTH.lock.json` and `DETERMINISTIC_ENGINEERING_STANDARD.md`: untouched.
- **Zero Shopify store mutations executed** (products, inventory, drafts, and menus untouched).

## 2. Last Verified Passing Gates
- `python scripts/validate_theme.py`: exit `0` (`Summary: 56 passed, 0 failed`).
- `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (`Validation summary: 18 guides, 0 errors, 0 warnings`).
- `python -m unittest discover -s tests -p "test_*.py" -v`: exit `0` (`Ran 64 tests in 1.947s`, `OK`).

## 3. Changes & Quarantined Items
- Added the live storefront's front-page photo (`shopify://shop_images/Hands_Free_leash_in_dessert.jpg`) to the empty space beside the hero heading in `sections/hero-pet-pathway.liquid`:
  - Wrapped `.hero-pathway__header` and `.hero-pathway__media` in `.hero-pathway__top` (`--with-media` 2-column grid on desktop, stacked 1-column on mobile `<= 767px`).
  - Added Theme Editor `hero_image` (`image_picker`) and `hero_image_alt` (`text`) settings with zero blank defaults.
  - Eager responsive `<img>` (`480w/720w/960w/1200w`, `fetchpriority="high"`, `object-fit: cover`, `object-position: center 35%`).
  - All 10 locked WCAG 2.2 AA `:root` palette tokens untouched.
- Quarantined: `128` rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`). `--backfill` hard-blocks until human-verified outside `drafts/`.

## 4. Single Next Scoped Task
- **Human Operator Checkpoint -> Review, Commit, & Push `main`:** review `git status` / `git diff`, confirm push for Slice 22 to preview the hero photo in the Unpublished Shopify theme. Phase 2 `--apply` remains held pending preview sign-off.
