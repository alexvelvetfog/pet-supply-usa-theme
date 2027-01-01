# BATON_PASS.md

## 1. Current Git Commit
- Workspace: `c:\petstoreusaweb`
- Branch: `main` (`HEAD` and `origin/main` synced at `7417319` prior to this checkpoint).
- Pending changes for this slice: `layout/theme.liquid` (Google Merchant Center `google-site-verification` meta tag), `BATON_PASS.md`.
- Pre-existing unstaged file (untouched): `tests/mock-server.mjs`.
- Local/gitignored: `.env` (never read, printed, or logged) and `data/snapshots/`.
- `CANONICAL_TRUTH.lock.json` and `DETERMINISTIC_ENGINEERING_STANDARD.md`: untouched.

## 2. Last Verified Passing Gates
- `python scripts/validate_theme.py`: exit `0` (`Summary: 57 passed, 0 failed`).
- `python -m unittest discover -s tests -p "test_*.py"`: exit `0` (`Ran 81 tests in 1.366s`, `OK`).
- `npm run lint:theme`: exit `0` (`82 files inspected with no offenses found.`).
- Prior checkpoint `7417319` (unre-run in this slice):
  - `python scripts/verify_live_cutover.py --strict --report docs/LAUNCH_VALIDATION_REPORT.md`: exit `0` (`Summary: 23 PASS, 0 WARN, 0 FAIL (HTTP 0: 0)`, `Strict mode (--strict): PASS (exit 0)`).
  - `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (`Validation summary: 18 guides, 0 errors, 0 warnings`).

## 3. Changes & Quarantined Items
- Added `<meta name="google-site-verification" content="FfToI6NHI54tzg1dZOZnnvh1rUfwoQ4lYiIX8Mk6BNc" />` in `layout/theme.liquid` `<head>` (after `theme-color`, before `{% render 'seo-meta' %}`).
- Completed live slices: Slice 31 (`5c2ef52`, 18/18 guides synced live), Slice 32 (`f46b6e9`, fixed `https:/` canonical/JSON-LD scheme bug), Slice 33 (Cloudflare DNS + Email Routing live), Slice 34 (`d0ed077`, native `templates/llms.txt.liquid`), Slice 35 (`7417319`, recorded `23/23 PASS` launch report).
- Rollback snapshots (gitignored):
  `data/snapshots/shopify_setup_20261231T000229Z.json`, `data/snapshots/migrate_buying_guides_20261231T000419Z.json`, `data/snapshots/migrate_buying_guides_20261231T002717Z.json`, `data/snapshots/about_page_20270101T090236Z.json`, `data/snapshots/migrate_buying_guides_20270101T091017Z.json`, `data/snapshots/migrate_buying_guides_20270101T091249Z.json`, `data/snapshots/migrate_buying_guides_20270101T095356Z.json`, `data/snapshots/cloudflare_dns_20270101T103543Z.json`.
- Open Admin/live notes (unmutated):
  - 2 non-guide drafted products remain untouched in Admin: `pet-treat-molds`, `45-rolls-675-count-dog-waste-bags-disposable-dog-poop-bags-with-dispenser-leakproof-unscented`.
- Quarantined: `128` rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`).

## 4. Single Next Scoped Task
- Commit and push `layout/theme.liquid` and `BATON_PASS.md` to `main` so Shopify's GitHub integration syncs the Google Merchant Center verification meta tag live.
- Confirm the `<meta name="google-site-verification" ... />` tag appears in `https://petssupplyusa.com` source and click Verify in Google Merchant Center.
- Then resume the full live verification & defect fix pass on `https://petssupplyusa.com` (`tests/a11y.spec.ts`, visual/functional checks, and `verify_live_cutover.py --strict`).
