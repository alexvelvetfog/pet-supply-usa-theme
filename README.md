# Pet Supply USA — Shopify Online Store 2.0 Theme

Native Shopify Online Store 2.0 Custom Liquid theme engineered for **Technical SEO**, **Generative Engine Optimization (GEO)**, and **WCAG 2.2 Level AA** compliance — built with zero headless subdomains, zero SPA routing, zero render-blocking external font CDNs, and zero third-party accessibility overlay widgets.

## Store Identity
- **Brand:** Pet Supply USA
- **Shopify Origin:** `petssupplyusa.myshopify.com`
- **Canonical Domain:** `https://petssupplyusa.com`
- **Customer Support:** `support@petssupplyusa.com`
- **ADA / Accessibility Coordinator:** `accessibility@petssupplyusa.com`

## Architecture Highlights
- **Design Tokens (`assets/base.css`, `config/settings_schema.json`):** High-contrast "Everyday Trust & Value" palette verified for WCAG 2.2 AA (`#0F2537` Deep Navy, `#334155` Slate, `#1D4ED8` Trust Royal Blue, `#C2410C` Burnt Orange CTA, `#15803D` Verified Green badges).
- **Native WCAG 2.2 Level AA:** Skip-to-content link, single `<main>` landmark, strict heading hierarchy, `scroll-padding-top`/`scroll-padding-bottom` (2.4.11), `44x44px` minimum interactive targets (2.5.8), `autocomplete` tokens (3.3.7/3.3.8), focus-trapped Cart Drawer and mobile menu with Escape handling, `#CartLiveRegion` aria-live announcements, `prefers-reduced-motion` support, and `/pages/accessibility`.
- **Technical SEO & GEO:** Canonical lock to `https://petssupplyusa.com`, clean `/products/{{ handle }}` URLs, native Liquid JSON-LD (`Organization`, `WebSite`, `Product`, `BreadcrumbList`, `Article`, `FAQPage`), AI-crawler-friendly `templates/robots.txt.liquid`, and `docs/llms.txt`.
- **Pet-Commerce Conversion UX:** Trust bar with `WELCOME10`, Dog vs. Cat split pathway, Shop-by-Need pills, `1:1` product cards, PDP metafield callouts, sticky mobile Add-to-Cart bar, and Shoppable Buying Guides with Quick Verdict box and semantic comparison tables.

## Local Validation
```bash
python scripts/validate_theme.py
python scripts/migrate_buying_guides.py --dry-run
python -m unittest tests/test_rollback_snapshots.py
```

When Node.js is installed:
```bash
npm install
npm run lint:theme
npx playwright install chromium
npm run test:a11y
```

## Deployment & Operations
- Push to `main` to sync via Shopify's native GitHub integration.
- Follow [docs/SHOPIFY_ADMIN_RUNBOOK.md](docs/SHOPIFY_ADMIN_RUNBOOK.md) for Custom App scopes, metafield provisioning, catalog audit/backfill, and `/blogs/pet-guides/*` migration.
- Follow [docs/CLOUDFLARE_SHOPIFY_SETUP.md](docs/CLOUDFLARE_SHOPIFY_SETUP.md) for DNS (gray cloud), Bot Fight Mode / AI crawler allow rules, Email Routing, `/llms.txt` serving, and `python scripts/verify_live_cutover.py --strict`.
