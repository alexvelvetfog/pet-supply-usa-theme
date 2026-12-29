# BATON_PASS.md

## 1. Current Git Commit
- Worktree: `C:\Users\alexf\.gemini\antigravity\scratch\pet-supply-usa-theme-slice-10`
- Branch: `slice-10-dynamic-live-brands` (HEAD `c3cf72f`; Slice 20 uncommitted theme updates ready for human review/commit).
- Remote/main sync: `main` and `origin/main` at `c3cf72f` (Slice 19 committed and pushed).
- Modified/new files (Slice 20 — Brand Ribbon Speed + Universal Buying Guide Photos, theme-only):
  `sections/trusted-brands.liquid`, `assets/base.css`, `snippets/guide-thumb.liquid` (new), `sections/featured-guides.liquid`, `sections/main-blog.liquid`, `sections/main-article.liquid`, `sections/main-search.liquid`, `BATON_PASS.md`.
- Local/gitignored: `.env` untouched (never read, printed, or logged).
- `CANONICAL_TRUTH.lock.json`, `DETERMINISTIC_ENGINEERING_STANDARD.md`, and `templates/index.json`: untouched.
- **Zero Shopify store mutations executed** (products, inventory, drafts, and menus untouched).

## 2. Last Verified Passing Gates
- `python scripts/validate_theme.py`: exit `0` (`Summary: 56 passed, 0 failed`).
- `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (`Validation summary: 18 guides, 0 errors, 0 warnings`).
- `python -m unittest discover -s tests -p "test_*.py" -v`: exit `0` (`Ran 64 tests in 1.391s`, `OK`).

## 3. Changes & Quarantined Items
- Slowed rotating brands ribbon (`brand-marquee`) scroll speed by half (`45s` → `90s` default; Theme Editor `rotation_speed` range `40s–180s`, step `5s`) in `sections/trusted-brands.liquid` and `assets/base.css`.
- Added deterministic live photography for all buying guides via new `snippets/guide-thumb.liquid` wired into `featured-guides.liquid`, `main-blog.liquid`, `main-article.liquid` (`variant: 'hero'`), and `main-search.liquid` (`allow_product_lookup: false` for articles):
  - 5-tier cascade: override/`article.image` → `guides.featured_products` → first `/products/<handle>` content link (max 1 lookup/article when enabled) → live collection match (`/collections/` link, tag handleize, or locked topic map with `article.id % pool_size` offset) → `collections['frontpage']` / `collections['all']`.
  - Added `.article-hero-media*` styles in `assets/base.css` using existing tokens; all 10 locked WCAG 2.2 AA `:root` palette tokens untouched.
- Quarantined: `128` rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`). `--backfill` hard-blocks until human-verified outside `drafts/`.

## 4. Single Next Scoped Task
- **Human Operator Checkpoint -> Review, Commit, & Push `main`:** review `git status` / `git diff`, commit Slice 20, fast-forward & push `main` to `origin/main` to preview the slower (`90s`) brand ribbon and universal buying guide photos in the Unpublished Shopify theme. Phase 2 `--apply` remains held pending preview sign-off.
