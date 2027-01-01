# BATON_PASS.md

## 1. Current Git Commit
- Workspace: `c:\petstoreusaweb`
- Branch: `main` (`HEAD` and `origin/main` synced at `f46b6e9`).
- Uncommitted (Slice 34 — add native `templates/llms.txt.liquid` for Shopify `/llms.txt`):
  `templates/llms.txt.liquid`, `BATON_PASS.md`.
- Local/gitignored: `.env` (never read, printed, or logged) and `data/snapshots/`.
- `CANONICAL_TRUTH.lock.json` and `DETERMINISTIC_ENGINEERING_STANDARD.md`: untouched.

## 2. Last Verified Passing Gates
- `python scripts/validate_theme.py`: exit `0` (`Summary: 57 passed, 0 failed`).
- `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (`Validation summary: 18 guides, 0 errors, 0 warnings`).
- `python -m unittest discover -s tests -p "test_*.py"`: exit `0` (`Ran 81 tests in 2.206s`, `OK`).
- `npm run lint:theme`: exit `0` (`82 files inspected with no offenses found.`).
- Live cutover probe (`https://petssupplyusa.com`, pre-push of Slice 34): exit `0` (`Summary: 22 PASS, 1 WARN, 0 FAIL (HTTP 0: 0)`) — DNS, Email Routing, all 3 redirects, `robots.txt` (7 AI bots + sitemap), all 7 AI WAF checks, and all 6 Live SEO/canonical/JSON-LD checks `PASS`; only `/llms.txt` (`0/18` guides) remains `WARN` until Slice 34 is pushed.

## 3. Changes & Quarantined Items
- Slice 34 changes:
  - Added `templates/llms.txt.liquid` (byte-identical copy of `docs/llms.txt`, SHA-256 `98408C1A49F97C58D406D87E88A9602B154DF028649603C67DB8D63C2004D499`). Shopify natively serves `/llms.txt` with `HTTP 200` ("Agent Instructions") and ignores URL redirects on that path; `templates/llms.txt.liquid` overrides it cleanly with zero Admin steps.
- Rollback snapshots (gitignored):
  `data/snapshots/shopify_setup_20261231T000229Z.json`, `data/snapshots/migrate_buying_guides_20261231T000419Z.json`, `data/snapshots/migrate_buying_guides_20261231T002717Z.json`, `data/snapshots/about_page_20270101T090236Z.json`, `data/snapshots/migrate_buying_guides_20270101T091017Z.json`, `data/snapshots/migrate_buying_guides_20270101T091249Z.json`, `data/snapshots/migrate_buying_guides_20270101T095356Z.json`, `data/snapshots/cloudflare_dns_20270101T103543Z.json`.
- Open Admin/live notes (unmutated):
  - 2 non-guide drafted products remain untouched in Admin: `pet-treat-molds`, `45-rolls-675-count-dog-waste-bags-disposable-dog-poop-bags-with-dispenser-leakproof-unscented`.
- Quarantined: `128` rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`).

## 4. Single Next Scoped Task
- **Human Operator:** commit & push Slice 34 (`templates/llms.txt.liquid` + `BATON_PASS.md`), then run `python scripts/verify_live_cutover.py --strict --report docs/LAUNCH_VALIDATION_REPORT.md` to confirm `23/23 PASS` on `https://petssupplyusa.com`.
