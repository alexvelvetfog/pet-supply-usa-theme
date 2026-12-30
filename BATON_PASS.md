# BATON_PASS.md

## 1. Current Git Commit
- Worktree: `C:\Users\alexf\.gemini\antigravity\scratch\pet-supply-usa-theme-slice-10`
- Branch: `slice-10-dynamic-live-brands` (HEAD `1301006`; `main` and `origin/main` synced at `1301006`; Slice 26 uncommitted PDP gallery fix + regression test ready for human review/commit).
- Modified/new files (Slice 26 — PDP Product Image Gallery Fix, theme-only):
  `sections/main-product.liquid`, `assets/product-form.js`, `tests/test_pdp_gallery.py` (new), `BATON_PASS.md`.
- Local/gitignored: `.env` untouched (never read, printed, or logged).
- `CANONICAL_TRUTH.lock.json` and `DETERMINISTIC_ENGINEERING_STANDARD.md`: untouched.
- **Zero Shopify store mutations executed** (products, inventory, drafts, and menus untouched).

## 2. Last Verified Passing Gates
- `python scripts/validate_theme.py`: exit `0` (`Summary: 56 passed, 0 failed`).
- `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (`Validation summary: 18 guides, 0 errors, 0 warnings`).
- `python -m unittest discover -s tests -p "test_*.py" -v`: exit `0` (`Ran 70 tests in 2.031s`, `OK`; includes 3 new tests in `tests/test_pdp_gallery.py` with built-in poison pills).

## 3. Changes & Quarantined Items
- Fixed broken PDP thumbnail gallery rotation:
  - Root cause: `assets/product-form.js` only changed `mainImg.src` without updating/removing `mainImg.srcset`, so browsers kept showing the initial `srcset` image; init also relied solely on `DOMContentLoaded`.
  - `sections/main-product.liquid`: uses `initial_media = current_variant.featured_media | default: product.featured_media`, sets matching initial `aria-current="true"`, and emits `data-media-id` and `data-image-srcset` on each `[data-pdp-thumb]`.
  - `assets/product-form.js`: adds `selectThumb(root, btn)` updating `src`, `srcset` (`setAttribute`/`removeAttribute`), `alt`, and `aria-current`; syncs variant `featured_media`/`featured_image`; adds `psuBound` guards, `document.readyState` check, and `shopify:section:load` listener.
  - `tests/test_pdp_gallery.py`: permanent regression + poison-pill tests.
- Quarantined: `128` rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`).

## 4. Single Next Scoped Task
- **Human Operator Checkpoint -> Review, Commit, & Push `main`:** review `git status` / `git diff`, confirm push for Slice 26 to preview the fixed PDP gallery in the Unpublished Shopify theme. Phase 2 `--apply` remains held pending preview sign-off.
