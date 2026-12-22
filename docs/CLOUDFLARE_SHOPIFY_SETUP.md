# Cloudflare + Shopify Cutover & Operations Guide — Pet Supply USA

- **Canonical Production Domain:** `https://petssupplyusa.com`
- **Shopify Origin Store:** `petssupplyusa.myshopify.com`
- **Customer Support Email:** `support@petssupplyusa.com`
- **ADA / Accessibility Coordinator Email:** `accessibility@petssupplyusa.com`

---

## 1. Exact Cloudflare DNS Records (Required for Clean SSL & O2O)

Set both records below to **DNS Only (Gray Cloud)**. Do **not** enable Cloudflare Orange-Cloud proxying in front of Shopify — Shopify already runs Cloudflare Enterprise O2O internally, and double-proxying causes SSL provisioning failures and `ERR_TOO_MANY_REDIRECTS` loops.

| Type | Name | Target / Value | Proxy Status | TTL |
|------|------|----------------|--------------|-----|
| `A` | `@` | `23.227.38.65` | **DNS Only (Gray Cloud)** | Auto |
| `CNAME` | `www` | `shops.myshopify.com` | **DNS Only (Gray Cloud)** | Auto |

> Remove any conflicting legacy `A`, `AAAA`, or `CNAME` records on `@` or `www` before verifying in Shopify Admin.

### Shopify Admin Primary Domain Configuration
1. Go to **Shopify Admin → Settings → Domains**.
2. Click **Connect existing domain** and enter `petssupplyusa.com`.
3. Click **Verify connection**. Wait for TLS/SSL provisioning (usually 5–15 minutes).
4. Set **`https://petssupplyusa.com`** as the **Primary Domain** so `www.petssupplyusa.com` and `petssupplyusa.myshopify.com` automatically 301-redirect to `https://petssupplyusa.com`.

---

## 2. Cloudflare Bot Fight Mode & AI Search / GEO Allowlist

Ensure Google Search, Google Shopping, and Generative AI answer engines can crawl product pages, JSON-LD, and the 18 buying guides without WAF challenges or 403 blocks:

1. In **Cloudflare Dashboard → Security → Bots**:
   - Confirm **Bot Fight Mode** / **Super Bot Fight Mode** does **not** block **Verified Bots** (`Definitely automated` → Allow for verified crawlers).
2. In **Cloudflare Dashboard → Security → WAF → Custom Rules**, verify no rule challenges or blocks these exact User-Agents (matching `templates/robots.txt.liquid`):
   - `Googlebot`
   - `Google-Extended`
   - `GPTBot`
   - `OAI-SearchBot`
   - `ChatGPT-User`
   - `PerplexityBot`
   - `ClaudeBot`
3. After cutover, confirm `https://petssupplyusa.com/robots.txt` returns HTTP `200`, includes those crawler rules, and declares `Sitemap: https://petssupplyusa.com/sitemap.xml`.

---

## 3. Cloudflare Email Routing (`support@` & `accessibility@`)

Forward both customer-facing and ADA compliance email addresses straight to the owner's monitored inbox:

1. In **Cloudflare Dashboard → Email → Email Routing**, click **Get started** and add the destination inbox email address. Click the verification link sent by Cloudflare.
2. Allow Cloudflare to automatically add its **MX** and **SPF (`TXT`)** records (do not proxy email records).
3. Create **Custom Addresses**:
   - `support@petssupplyusa.com` → Route to verified owner inbox.
   - `accessibility@petssupplyusa.com` → Route to verified owner inbox (SLA: respond within **2 business days**).
4. Add a **DMARC** TXT record on `_dmarc`:
   - `v=DMARC1; p=none; rua=mailto:support@petssupplyusa.com`
5. Send test emails to both addresses from an external account to confirm delivery and reply routing.

---

## 4. Serving `/llms.txt` for LLM Ingestion

The canonical Markdown guide lives in [`docs/llms.txt`](llms.txt). Choose either serving method:

### Option A — Shopify Files + URL Redirect (Zero Extra Infrastructure)
1. Upload `docs/llms.txt` under **Shopify Admin → Content → Files** and copy the CDN URL.
2. Go to **Online Store → Navigation → URL Redirects → Create URL redirect**:
   - **Redirect from:** `/llms.txt`
   - **Redirect to:** *(the copied Shopify CDN URL for `llms.txt`)*

### Option B — Cloudflare Worker (Direct `200 OK` Response at `/llms.txt`)
If you later enable a dedicated Cloudflare Worker route strictly on `petssupplyusa.com/llms.txt`:
```js
export default {
  async fetch(request) {
    const res = await fetch('https://raw.githubusercontent.com/<ORG>/<REPO>/main/docs/llms.txt');
    return new Response(await res.text(), {
      status: 200,
      headers: {
        'Content-Type': 'text/markdown; charset=utf-8',
        'Cache-Control': 'public, max-age=3600',
      },
    });
  },
};
```

---

## 5. GitHub Theme Sync & Post-Cutover QA Checklist

1. **Shopify GitHub Integration:**
   - **Shopify Admin → Online Store → Themes → Add theme → Connect from GitHub** → select this repository (`main` branch).
   - Keep GitHub Actions `Pet Supply USA CI Quality Gate` required before merging pull requests.
2. **Create Required Shopify Page & Metafields:**
   - Create Page `/pages/accessibility` titled **Accessibility Statement** and assign template **`page.accessibility`**.
   - Define Product Metafields (`pet_supply` namespace):
     - `pet_supply.best_for` (Single-line text) — Dog/Cat size & chew strength
     - `pet_supply.materials_ingredients` (Single-line text)
     - `pet_supply.care_washability` (Single-line text)
   - Define Article Metafields (`guides` namespace) for the 18 Pet Buying Guides:
     - `guides.quick_verdict` (Multi-line text, 150–250 words)
     - `guides.featured_products` (Product list reference)
     - `guides.faq` (JSON array of `{"question", "answer"}` objects; provisioned automatically by `scripts/shopify_setup.py --apply`)
3. **Post-Cutover Verification:**
   - Verify canonical `<link rel="canonical">` outputs `https://petssupplyusa.com/products/<handle>` even when opened via `/collections/dog-beds/products/<handle>?variant=123`.
   - Validate Homepage, a PDP, and a Buying Guide Article in **Google Rich Results Test**.
   - Set GitHub repository variable `STORE_PREVIEW_URL=https://petssupplyusa.com` and re-run the `wcag-22-aa-playwright-axe` workflow.
   - Submit `https://petssupplyusa.com/sitemap.xml` in Google Search Console and Bing Webmaster Tools.
   - Run `python scripts/verify_live_cutover.py --strict` to verify DNS, `robots.txt`, `/llms.txt`, canonical tags, JSON-LD, and live `/blogs/pet-guides/*` endpoints.
   - Perform manual keyboard-only & screen-reader (NVDA / VoiceOver) smoke tests covering skip link, Dog/Cat toggle, variant selection, Cart Drawer trap/Escape, and newsletter form.
