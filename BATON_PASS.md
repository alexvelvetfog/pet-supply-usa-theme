# BATON_PASS.md

## 1. Current Git Commit
- Workspace: `c:\petstoreusaweb`
- Branch: `main` (`HEAD` and `origin/main` synced at `5c2ef52`).
- Uncommitted (Slice 32 — fix `https:/` canonical/JSON-LD scheme corruption & add regression gate):
  `snippets/seo-meta.liquid`, `snippets/seo-json-ld.liquid`, `scripts/validate_theme.py`, `tests/test_canonical_url_hygiene.py`, `BATON_PASS.md`.
- Local/gitignored: `.env` (never read, printed, or logged) and `data/snapshots/`.
- `CANONICAL_TRUTH.lock.json` and `DETERMINISTIC_ENGINEERING_STANDARD.md`: untouched.

## 2. Last Verified Passing Gates
- `python scripts/validate_theme.py`: exit `0` (`Summary: 57 passed, 0 failed`).
- Poison-pill proof (`| remove_last: '/'` restored temporarily in `snippets/seo-meta.liquid`): exit `1` (`Summary: 56 passed, 2 failed`); reverted cleanly.
- `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (`Validation summary: 18 guides, 0 errors, 0 warnings`).
- `python -m unittest discover -s tests -p "test_*.py"`: exit `0` (`Ran 81 tests in 1.922s`, `OK`).
- Live origin probe (`petssupplyusa.myshopify.com`, read-only): published theme live with all 7 AI bots in `robots.txt` (`missing_bots=[]`, `has_sitemap=False`), `noindex,follow` on filtered collections, and full JSON-LD (`Organization`, `WebSite`, `ItemList`, `BreadcrumbList`, `Article`, `FAQPage`, `Product`); caught `https:/petssupplyusa.com/...` canonical bug (fixed locally in Slice 32, pending commit/push).
- Live cutover probe (`petssupplyusa.com`, `--strict`): exit `1` (`0 PASS, 23 WARN, 0 FAIL`, `HTTP 0: 17`) — DNS, `/llms.txt`, and primary domain cutover pending.

## 3. Changes & Quarantined Items
- Slice 32 changes:
  - Replaced `| remove_last: '/'` on `canonical_base` in `snippets/seo-meta.liquid` and `snippets/seo-json-ld.liquid` with `| strip` + `slice: -1, 1` trailing-slash guard so `https://` is never corrupted to `https:/`.
  - Added `check_canonical_base_hygiene()` to `scripts/validate_theme.py` (and `main()`) and unit tests in `tests/test_canonical_url_hygiene.py`.
- Rollback snapshots (gitignored):
  `data/snapshots/shopify_setup_20261231T000229Z.json`, `data/snapshots/migrate_buying_guides_20261231T000419Z.json`, `data/snapshots/migrate_buying_guides_20261231T002717Z.json`, `data/snapshots/about_page_20270101T090236Z.json`, `data/snapshots/migrate_buying_guides_20270101T091017Z.json`, `data/snapshots/migrate_buying_guides_20270101T091249Z.json`, `data/snapshots/migrate_buying_guides_20270101T095356Z.json`.
- Open Admin/live notes (unmutated):
  - 2 non-guide drafted products remain untouched in Admin: `pet-treat-molds`, `45-rolls-675-count-dog-waste-bags-disposable-dog-poop-bags-with-dispenser-leakproof-unscented`.
  - Note: `robots.txt` on origin showed `has_sitemap=False` (re-check after custom domain cutover).
- Quarantined: `128` rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`).

## 4. Single Next Scoped Task
- **Human Operator:** run `git status` / `git diff`, commit & push Slice 32 so Shopify's live GitHub-connected theme pulls the `https://` canonical fix; then publish `/llms.txt`, complete Cloudflare DNS + Primary Domain cutover for `petssupplyusa.com` per `docs/CLOUDFLARE_SHOPIFY_SETUP.md`, and run `python scripts/verify_live_cutover.py --strict --report docs/LAUNCH_VALIDATION_REPORT.md`.
