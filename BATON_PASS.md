# BATON_PASS.md

## 1. Current Git Commit
- Worktree: `C:\Users\alexf\.gemini\antigravity\scratch\pet-supply-usa-theme-slice-10`
- Branch: `slice-10-dynamic-live-brands` (HEAD `508fd58`; Slice 18 uncommitted Universal Card/Link Photography slice ready for human review/commit).
- Remote/main sync: `main` and `origin/main` at `508fd58` (Slice 17 Dog/Cat pathway photo tiles pushed).
- Modified/added files (Slice 18 — Universal Card/Link Photography When Available, theme-only):
  `snippets/card-thumb.liquid`, `sections/shop-by-need.liquid`, `sections/main-list-collections.liquid`, `sections/featured-guides.liquid`, `sections/main-blog.liquid`, `sections/main-search.liquid`, `sections/trusted-brands.liquid`, `assets/base.css`, `BATON_PASS.md`.
- Local/gitignored: `.env` untouched (never read, printed, or logged).
- `CANONICAL_TRUTH.lock.json`, `DETERMINISTIC_ENGINEERING_STANDARD.md`, and `templates/index.json`: untouched.
- **Zero Shopify store mutations executed** (products, inventory, drafts, and menus untouched).

## 2. Last Verified Passing Gates
- `python scripts/validate_theme.py`: exit `0` (`Summary: 56 passed, 0 failed`; includes Shopify upload compatibility, WCAG, live-store grounding, and `<img>` alt checks).
- `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (`Validation summary: 18 guides, 0 errors, 0 warnings`).
- `python -m unittest discover -s tests -p "test_*.py" -v`: exit `0` (`Ran 64 tests in 1.319s`, `OK`).

## 3. Changes & Quarantined Items
- Added reusable `snippets/card-thumb.liquid` (`4:3`, `#f6f6f7`, responsive `srcset`, `alt=""` inside labeled card links, zero output when blank) and shared `.card-thumb*` / `.need-card__body` / `.product-card--padded` styles in `assets/base.css` (all 10 `:root` palette tokens untouched).
- Wired deterministic image resolution (custom `image_picker` override when supported -> `collection.image` / `article.image` -> first available product `featured_image` / first featured guide product image; omit cleanly when unavailable) across:
  - `sections/shop-by-need.liquid` (homepage **Shop by Pet Need**)
  - `sections/main-list-collections.liquid` (`/collections`)
  - `sections/featured-guides.liquid` (homepage **Pet Buying Guides**)
  - `sections/main-blog.liquid` (`/blogs/pet-guides`)
  - `sections/main-search.liquid` (article/page search results)
  - `sections/trusted-brands.liquid` (optional spotlight `brand` blocks only; `shop.vendors` directory untouched)
- Quarantined: `128` rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`). `--backfill` hard-blocks until human-verified outside `drafts/`.

## 4. Single Next Scoped Task
- **Human Operator Checkpoint -> Review, Commit, & Push `main`:** review `git status` / `git diff`, commit Slice 18, fast-forward & push `main` to `origin/main` for Unpublished staging preview QA (reconnect GitHub once in Shopify Admin if `/` still serves 404 from the earlier skipped `templates/index.json`). Phase 2 `--apply` remains held pending preview sign-off.
