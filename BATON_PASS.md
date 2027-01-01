# BATON_PASS.md

## 1. Current Git Commit
- Workspace: `c:\petstoreusaweb`
- Branch: `main` (`HEAD` and `origin/main` synced at `d0ed077` prior to this checkpoint).
- Files in Slice 35 checkpoint: `docs/LAUNCH_VALIDATION_REPORT.md`, `BATON_PASS.md`.
- Local/gitignored: `.env` (never read, printed, or logged) and `data/snapshots/`.
- `CANONICAL_TRUTH.lock.json` and `DETERMINISTIC_ENGINEERING_STANDARD.md`: untouched.

## 2. Last Verified Passing Gates
- `python scripts/verify_live_cutover.py --strict --report docs/LAUNCH_VALIDATION_REPORT.md`: exit `0` (`Summary: 23 PASS, 0 WARN, 0 FAIL (HTTP 0: 0)`, `Strict mode (--strict): PASS (exit 0)`).
  - DNS & Email Routing: `5/5 PASS` (`A`, `www CNAME`, `MX`, `SPF`, `DMARC`, `Proxied: 0`).
  - Redirects: `3/3 PASS` (`http://`, `https://www.`, and `.myshopify.com` -> `301 https://petssupplyusa.com/`).
  - `robots.txt` & AI WAF: `8/8 PASS` (all 7 AI crawlers + canonical sitemap present and unblocked).
  - `/llms.txt`: `PASS` (`HTTP 200`, `18/18` guides served natively via `templates/llms.txt.liquid`).
  - Live SEO / Canonical / JSON-LD: `6/6 PASS` (Home, Collection, Filtered Collection `noindex,follow`, Accessibility Page, Buying Guide, Collection-Scoped PDP canonical).
- `python scripts/validate_theme.py`: exit `0` (`Summary: 57 passed, 0 failed`).
- `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (`Validation summary: 18 guides, 0 errors, 0 warnings`).
- `python -m unittest discover -s tests -p "test_*.py"`: exit `0` (`Ran 81 tests in 2.206s`, `OK`).
- `npm run lint:theme`: exit `0` (`82 files inspected with no offenses found.`).

## 3. Changes & Quarantined Items
- Completed live slices: Slice 31 (`5c2ef52`, 18/18 guides synced live), Slice 32 (`f46b6e9`, fixed `https:/` canonical/JSON-LD scheme bug), Slice 33 (Cloudflare DNS + Email Routing live), Slice 34 (`d0ed077`, native `templates/llms.txt.liquid`), Slice 35 (recorded `23/23 PASS` launch report).
- Rollback snapshots (gitignored):
  `data/snapshots/shopify_setup_20261231T000229Z.json`, `data/snapshots/migrate_buying_guides_20261231T000419Z.json`, `data/snapshots/migrate_buying_guides_20261231T002717Z.json`, `data/snapshots/about_page_20270101T090236Z.json`, `data/snapshots/migrate_buying_guides_20270101T091017Z.json`, `data/snapshots/migrate_buying_guides_20270101T091249Z.json`, `data/snapshots/migrate_buying_guides_20270101T095356Z.json`, `data/snapshots/cloudflare_dns_20270101T103543Z.json`.
- Open Admin/live notes (unmutated):
  - 2 non-guide drafted products remain untouched in Admin: `pet-treat-molds`, `45-rolls-675-count-dog-waste-bags-disposable-dog-poop-bags-with-dispenser-leakproof-unscented`.
- Quarantined: `128` rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`).

## 4. Single Next Scoped Task
- **Full live verification & defect fix pass on `https://petssupplyusa.com`:**
  1. Run `STORE_PREVIEW_URL=https://petssupplyusa.com npx playwright test tests/a11y.spec.ts` (desktop + mobile 320px WCAG 2.2 AA / axe-core).
  2. Visually & functionally inspect live storefront pages (Home, Collections + filters, PDPs + variant/gallery/ATC, Cart Drawer, `/blogs/pet-guides/*`, `/pages/about`, `/pages/accessibility`, `/robots.txt`, `/llms.txt`) for console/network errors, broken images/links, and layout issues.
  3. Re-verify `python scripts/verify_live_cutover.py --strict` and fix any defects found with regression tests.
