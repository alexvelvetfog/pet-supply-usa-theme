# BATON_PASS.md

## 1. Current Git Commit
- Workspace: `c:\petstoreusaweb`
- Branch: `main` (`HEAD` and `origin/main` synced at `edab7eb`).
- Uncommitted (Slice 29 — third-party validator cleanup):
  `assets/accessibility.js`, `assets/base.css`, `tests/mock-server.mjs`, `BATON_PASS.md`.
- Local/gitignored: `.env` (never read, printed, or logged) and `data/snapshots/`.
- `CANONICAL_TRUTH.lock.json` and `DETERMINISTIC_ENGINEERING_STANDARD.md`: untouched.

## 2. Last Verified Passing Gates
- `assets/accessibility.js` size: `9329` bytes (< `10000` byte `AssetSizeJavaScript` threshold; down from `10900` bytes).
- `node --check assets/accessibility.js` & `node --check tests/mock-server.mjs`: exit `0`.
- `npx esbuild assets/base.css assets/accessibility.js assets/cart-drawer.js assets/product-form.js --outdir=<scratch>/esbuild_verify --log-level=info`: exit `0` (`base.css` `41.0kb`, `accessibility.js` `8.6kb`, `product-form.js` `7.5kb`, `cart-drawer.js` `7.4kb`, 0 warnings).
- `npm run lint:theme`: exit `0` (`76 files inspected with no offenses found.`).
- `npx shopify theme check --config theme-check:recommended`: exit `0` (`76 files inspected with no offenses found.`).
- `npx shopify theme check --config theme-check:all`: exit `0` (`76 files inspected with no offenses found.`).
- `STORE_PREVIEW_URL=http://127.0.0.1:4173 npx playwright test tests/a11y.spec.ts --reporter=list`: exit `0` (`18 passed (8.2s)`).
- Full-severity `@axe-core/playwright` (`wcag2a/aa`, `wcag21a/aa`, `wcag22aa`, `best-practice`, 6 routes x 2 viewports `1280x720`/`320x720`): exit `0` (`0` WCAG violations, `0` best-practice violations, `0` incomplete).
- `python scripts/validate_theme.py`: exit `0` (`Summary: 56 passed, 0 failed`).
- `python scripts/migrate_buying_guides.py --dry-run`: exit `0` (`Validation summary: 18 guides, 0 errors, 0 warnings`).
- `python -m unittest discover -s tests -p "test_*.py"`: exit `0` (`Ran 78 tests in 0.958s`, `OK`).

## 3. Changes & Quarantined Items
- Slice 29 cleanup changes (zero product/inventory/draft/collection/menu/page mutations, zero `:root` token changes):
  - `assets/accessibility.js`: modernized ES5 boilerplate to readable ES6+ (`9329` bytes) while preserving all behavior, `window.PetSupplyA11y` APIs, and `tests/test_pet_pathway_toggle.py` required tokens.
  - `assets/base.css`: replaced `.hero-pathway` `linear-gradient(...)` with solid `background-color: var(--color-surface-tint);` to eliminate axe-core's `incomplete` `color-contrast` check on `#HeroHeading` and `.hero-pathway__lead` (`14.40:1` primary, `9.51:1` secondary, `4.61:1` accent badge on `#EFF6FF`).
  - `tests/mock-server.mjs`: added `keepAliveTimeout = 1000` and graceful `SIGINT`/`SIGTERM` shutdown (`closeAllConnections?.()`, `close()`, `unref()` fallback timer).
- Rollback snapshots (gitignored): `data/snapshots/shopify_setup_20261231T000229Z.json`, `data/snapshots/migrate_buying_guides_20261231T000419Z.json`, `data/snapshots/migrate_buying_guides_20261231T002717Z.json`.
- Open Admin/live notes (unmutated):
  - Live Shopify page `/pages/about` (*About Pet Supply USA*) still mentions `18 published` guides.
  - All 6 previously qty-0 products are now `DRAFT` (`publishedAt=None`) in Shopify Admin: `dog-fetch-balls`, `dog-lick-mats`, `lick-mats-for-cats-and-small-dogs`, `slow-feeder-dog-bowls`, `pet-treat-molds`, `45-rolls-675-count-dog-waste-bags-disposable-dog-poop-bags-with-dispenser-leakproof-unscented`. The first 4 are referenced by 4 guides in `data/buying_guides_18.json`.
- Quarantined: `128` rows in `drafts/quarantine_catalog_review.csv` (`review_status=quarantine_review`).

## 4. Single Next Scoped Task
- **Human Operator:** run `git status` / `git diff`, commit & push Slice 29; optionally run `tests/a11y.spec.ts` against a live Shopify preview URL (`STORE_PREVIEW_URL`).
