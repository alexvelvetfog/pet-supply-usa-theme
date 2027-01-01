import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, '..');
const assetsDir = path.join(rootDir, 'assets');
const port = Number(process.env.PORT || 4173);

const mimeTypes = {
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.json': 'application/json',
};

function renderShell({ title, bodyClass, mainHtml, jsonLd, canonical }) {
  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${title} | Pet Supply USA</title>
  <link rel="canonical" href="${canonical}">
  <link rel="stylesheet" href="/assets/base.css">
  <script type="application/ld+json">${JSON.stringify(jsonLd)}</script>
  <script src="/assets/accessibility.js" defer></script>
  <script src="/assets/cart-drawer.js" defer></script>
</head>
<body class="${bodyClass}">
  <a class="skip-to-content-link" href="#MainContent">Skip to main content</a>
  <div class="site-header-wrapper">
    <div class="trust-bar surface-dark" role="region" aria-label="Store announcements and trust highlights" data-trust-bar>
      <div class="container trust-bar__inner">
        <ul class="trust-bar__items">
          <li class="trust-bar__item"><span>US Shipping &bull; 1-Business-Day Processing</span></li>
          <li class="trust-bar__item"><span>Curated Dog &amp; Cat Essentials &bull; Updated Live</span></li>
          <li class="trust-bar__item"><span>Save 10% with code</span> <strong class="trust-bar__promo">WELCOME10</strong></li>
        </ul>
        <button type="button" class="icon-btn trust-bar__dismiss" data-trust-bar-dismiss aria-label="Dismiss announcement bar">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" aria-hidden="true"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
        </button>
      </div>
    </div>
    <header class="site-header" role="banner">
      <div class="container site-header__inner">
        <button type="button" class="icon-btn mobile-menu-toggle" data-mobile-menu-open aria-controls="MobileMenuDrawer" aria-expanded="false" aria-label="Open navigation menu">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><line x1="3" y1="6" x2="21" y2="6"></line><line x1="3" y1="12" x2="21" y2="12"></line><line x1="3" y1="18" x2="21" y2="18"></line></svg>
        </button>
        <a href="/" class="site-header__brand"><span>Pet Supply USA</span></a>
        <form action="/search" method="get" role="search" class="site-header__search">
          <label for="HeaderSearchInput" class="visually-hidden">Search products and buying guides</label>
          <input id="HeaderSearchInput" type="search" name="q" class="site-header__search-input" placeholder="Search treats, toys, beds, brands...">
          <button type="submit" class="btn btn--primary">Search</button>
        </form>
        <div class="site-header__actions">
          <button type="button" class="cart-trigger" data-cart-drawer-open aria-controls="CartDrawer" aria-expanded="false" aria-label="Open shopping cart, 1 item">
            <span>Cart</span><span class="cart-trigger__count" data-cart-count>1</span>
          </button>
        </div>
      </div>
      <nav class="site-header__nav" aria-label="Primary navigation">
        <div class="container">
          <ul class="site-header__nav-list">
            <li><a href="/collections/dog-beds" class="site-header__nav-link">Dog Beds</a></li>
            <li><a href="/collections/all" class="site-header__nav-link">All Products</a></li>
            <li><a href="/blogs/pet-guides" class="site-header__nav-link">Buying Guides</a></li>
            <li><a href="/pages/accessibility" class="site-header__nav-link">Accessibility</a></li>
          </ul>
        </div>
      </nav>
    </header>
  </div>
  <main id="MainContent" class="main-content" role="main" tabindex="-1">${mainHtml}</main>
  <footer class="site-footer surface-dark" role="contentinfo">
    <div class="container">
      <div class="site-footer__grid">
        <div>
          <h2>Pet Supply USA</h2>
          <p>Support: <a href="mailto:info.petsupplyusa@gmail.com">info.petsupplyusa@gmail.com</a></p>
        </div>
        <nav aria-label="Accessibility and policies">
          <h3>Accessibility</h3>
          <ul class="site-footer__list">
            <li><a href="/pages/accessibility">Accessibility Statement (WCAG 2.2 AA)</a></li>
            <li><a href="mailto:info.petsupplyusa@gmail.com">info.petsupplyusa@gmail.com</a></li>
          </ul>
        </nav>
      </div>
      <div class="site-footer__bottom"><p class="mb-0">&copy; 2026 Pet Supply USA</p></div>
    </div>
  </footer>
  <div id="CartDrawerBackdrop" class="drawer-backdrop" hidden></div>
  <div id="CartDrawer" class="drawer" role="dialog" aria-modal="true" aria-labelledby="CartDrawerHeading" tabindex="-1" hidden>
    <div class="drawer__header">
      <h2 id="CartDrawerHeading" class="drawer__title">Your Cart (<span data-cart-drawer-count>1</span>)</h2>
      <button type="button" class="icon-btn" data-drawer-close data-autofocus aria-label="Close shopping cart">Close</button>
    </div>
    <div class="drawer__body" data-cart-drawer-body>
      <div class="cart-item" data-cart-line="1">
        <div class="cart-item__img" aria-hidden="true"></div>
        <div>
          <a href="/products/toppl" class="cart-item__title">West Paw Toppl Fillable Dog Puzzle Toy</a>
          <p class="mb-0"><strong>$22.95</strong></p>
          <div class="cart-item__controls">
            <div class="qty-stepper">
              <button type="button" class="qty-stepper__btn" data-cart-qty-change data-line="1" data-qty="0" data-title="West Paw Toppl" aria-label="Decrease quantity">&minus;</button>
              <span class="qty-stepper__input" style="display:inline-flex;align-items:center;justify-content:center;">1</span>
              <button type="button" class="qty-stepper__btn" data-cart-qty-change data-line="1" data-qty="2" data-title="West Paw Toppl" aria-label="Increase quantity">+</button>
            </div>
            <button type="button" class="btn btn--secondary" data-cart-qty-change data-line="1" data-qty="0" data-title="West Paw Toppl">Remove</button>
          </div>
        </div>
      </div>
    </div>
    <div class="drawer__footer">
      <a href="/checkout" class="btn btn--cta btn--full">Proceed to Checkout</a>
    </div>
  </div>
  <div id="MobileMenuBackdrop" class="drawer-backdrop" hidden></div>
  <div id="MobileMenuDrawer" class="drawer drawer--left" role="dialog" aria-modal="true" aria-labelledby="MobileMenuHeading" tabindex="-1" hidden>
    <div class="drawer__header">
      <h2 id="MobileMenuHeading" class="drawer__title">Menu</h2>
      <button type="button" class="icon-btn" data-drawer-close data-autofocus aria-label="Close navigation menu">Close</button>
    </div>
    <div class="drawer__body">
      <nav aria-label="Mobile navigation">
        <ul class="site-footer__list">
          <li><a href="/collections/dog-beds" class="site-header__nav-link">Dog Beds</a></li>
          <li><a href="/pages/accessibility" class="site-header__nav-link">Accessibility Statement</a></li>
        </ul>
      </nav>
    </div>
  </div>
  <div id="CartLiveRegion" class="visually-hidden" aria-live="polite" aria-atomic="true"></div>
</body>
</html>`;
}

const routes = {
  '/': () => renderShell({
    title: 'Everyday Trust & Value',
    bodyClass: 'template-index',
    canonical: 'https://petssupplyusa.com/',
    jsonLd: { '@context': 'https://schema.org', '@type': 'Organization', name: 'Pet Supply USA', url: 'https://petssupplyusa.com' },
    mainHtml: `<section class="hero-pathway section-pad" aria-labelledby="HeroHeading" data-pet-pathway>
      <div class="container">
        <h1 id="HeroHeading">Everyday Trust &amp; Value for Dogs and Cats</h1>
        <p class="hero-pathway__lead">Curated, vet-smart essentials for dogs and cats.</p>
        <div class="pet-toggle" role="group" aria-label="Filter shopping pathway by pet type">
          <button type="button" class="pet-toggle__btn" data-pet-toggle="all" aria-pressed="true">All Pets</button>
          <button type="button" class="pet-toggle__btn" data-pet-toggle="dog" aria-pressed="false">Shop Dog</button>
          <button type="button" class="pet-toggle__btn" data-pet-toggle="cat" aria-pressed="false">Shop Cat</button>
        </div>
        <div class="pathway-grid">
          <article class="pathway-card" data-pet-card="dog"><h2>Shop Dog</h2><a href="/collections/all" class="btn btn--cta">Shop All Products</a></article>
          <article class="pathway-card" data-pet-card="cat"><h2>Shop Cat</h2><a href="/collections/all" class="btn btn--primary">Shop All Products</a></article>
        </div>
      </div>
    </section>
    <section class="section-pad" aria-labelledby="TrustedBrandsHeading-mock">
      <div class="container">
        <div class="section-header">
          <div>
            <h2 id="TrustedBrandsHeading-mock" class="mb-0">Brands We Carry</h2>
            <p class="mb-0">Automatically synced with our live catalog &mdash; browse every brand currently in stock.</p>
          </div>
        </div>
        <ul class="brand-directory" aria-label="Active store brands">
          <li class="brand-directory__item"><a href="/collections/all" class="brand-pill">Brand A</a></li>
          <li class="brand-directory__item"><a href="/collections/all" class="brand-pill">Brand B</a></li>
        </ul>
      </div>
    </section>`,
  }),
  '/collections/dog-beds': () => renderShell({
    title: 'Dog Beds',
    bodyClass: 'template-collection',
    canonical: 'https://petssupplyusa.com/collections/dog-beds',
    jsonLd: { '@context': 'https://schema.org', '@type': 'BreadcrumbList', itemListElement: [] },
    mainHtml: `<section class="section-pad"><div class="container">
      <h1>Dog Beds</h1>
      <form method="get" action="/collections/dog-beds" class="filter-bar" aria-label="Filter products">
        <div class="filter-bar__groups">
          <details class="filter-group" open>
            <summary class="filter-group__summary"><span>Brand</span><span class="badge badge--navy">1</span></summary>
            <div class="filter-group__panel">
              <fieldset class="variant-fieldset mb-0">
                <legend class="visually-hidden">Brand</legend>
                <ul class="filter-list">
                  <li><label for="Filter-brand-1" class="filter-check"><input id="Filter-brand-1" type="checkbox" name="filter.p.vendor" value="West Paw" checked><span>West Paw (8)</span></label></li>
                  <li><label for="Filter-brand-2" class="filter-check"><input id="Filter-brand-2" type="checkbox" name="filter.p.vendor" value="Farm To Pet"><span>Farm To Pet (5)</span></label></li>
                </ul>
              </fieldset>
            </div>
          </details>
        </div>
        <div class="filter-bar__actions">
          <button type="submit" class="btn btn--primary">Apply Filters</button>
          <a href="/collections/dog-beds" class="btn btn--secondary">Clear all filters</a>
        </div>
      </form>
      <div class="active-filters" role="region" aria-label="Active filters">
        <a href="/collections/dog-beds" class="filter-chip" aria-label="Remove filter: Brand: West Paw"><span>Brand: West Paw</span><span aria-hidden="true">&times;</span></a>
      </div>
      <ul class="product-grid">
        <li><article class="product-card">
          <a href="/products/toppl" class="product-card__media" tabindex="-1" aria-hidden="true">
            <div class="product-card__placeholder"><span>West Paw Toppl</span></div>
            <div class="product-card__badges"><span class="badge badge--verified">In Stock</span></div>
          </a>
          <div class="product-card__body">
            <span class="product-card__vendor">West Paw</span>
            <h2 class="product-card__title"><a href="/products/toppl">West Paw Toppl Fillable Dog Puzzle Toy</a></h2>
            <div class="product-card__price">$22.95</div>
            <button type="button" class="btn btn--cta btn--full">Quick Add</button>
          </div>
        </article></li>
      </ul>
    </div></section>`,
  }),
  '/products/toppl': () => renderShell({
    title: 'West Paw Toppl Fillable Dog Puzzle Toy',
    bodyClass: 'template-product',
    canonical: 'https://petssupplyusa.com/products/toppl',
    jsonLd: { '@context': 'https://schema.org', '@type': 'Product', name: 'West Paw Toppl Fillable Dog Puzzle Toy' },
    mainHtml: `<section class="section-pad"><div class="container">
      <div class="pdp-grid">
        <div class="pdp-media__main"><div class="product-card__placeholder"><span>West Paw Toppl Image</span></div></div>
        <div class="pdp-info">
          <span class="badge badge--verified">In Stock</span>
          <h1>West Paw Toppl Treat Toy</h1>
          <p class="pdp-price">$22.95</p>
          <div class="pdp-callouts"><ul class="pdp-callouts__list">
            <li class="pdp-callouts__item"><span class="pdp-callouts__label">Best For</span><span class="pdp-callouts__value">Moderate to tough chewers</span></li>
            <li class="pdp-callouts__item"><span class="pdp-callouts__label">Material</span><span class="pdp-callouts__value">USA-made Zogoflex elastomer</span></li>
            <li class="pdp-callouts__item"><span class="pdp-callouts__label">Care</span><span class="pdp-callouts__value">Top-rack dishwasher safe</span></li>
          </ul></div>
          <button type="button" class="btn btn--cta btn--full">Add to Cart</button>
        </div>
      </div>
      <section id="ProductReviewsRegion" class="accessible-app-wrapper" role="region" aria-label="Customer Reviews">
        <h2>Customer Reviews</h2><p class="mb-0">Questions? Email <a href="mailto:info.petsupplyusa@gmail.com">info.petsupplyusa@gmail.com</a>.</p>
      </section>
    </div></section>
    <div class="sticky-atc" role="region" aria-label="Quick add to cart bar">
      <div class="sticky-atc__inner"><div class="sticky-atc__info"><div class="sticky-atc__title">West Paw Toppl</div><div class="sticky-atc__price">$22.95</div></div>
      <button type="button" class="btn btn--cta">Add to Cart</button></div>
    </div>`,
  }),
  '/blogs/pet-guides/elk-antler-vs-bully-stick': () => renderShell({
    title: 'Elk Antler vs. Bully Stick: Natural Dog Chews Compared',
    bodyClass: 'template-article',
    canonical: 'https://petssupplyusa.com/blogs/pet-guides/elk-antler-vs-bully-stick',
    jsonLd: { '@context': 'https://schema.org', '@type': 'Article', headline: 'Elk Antler vs. Bully Stick: Natural Dog Chews Compared' },
    mainHtml: `<article class="section-pad"><div class="container article-shell">
      <h1>Elk Antler vs. Bully Stick: Natural Dog Chews Compared</h1>
      <aside class="quick-verdict"><h2>Quick Verdict &amp; Key Takeaways</h2><p class="mb-0">Choose naturally shed elk antlers for long supervised gnawing or digestible bully sticks for softer everyday chewing.</p></aside>
      <div class="table-scroll" tabindex="0" role="region" aria-label="Product comparison table">
        <table class="comparison-table">
          <caption>Top Recommended Picks</caption>
          <thead><tr><th scope="col">Product</th><th scope="col">Best For</th><th scope="col">Material</th></tr></thead>
          <tbody><tr><th scope="row"><a href="/products/elk-antler-dog-chews-all-natural-whole-and-split-elk-antler-chews-for-dogs">Farm To Pet Elk Antler Dog Chews</a></th><td>Long-lasting supervised adult chewing</td><td>Naturally shed elk antler</td></tr></tbody>
        </table>
      </div>
      <section class="mt-3" aria-labelledby="GuideFaqHeading">
        <h2 id="GuideFaqHeading">Buying Guide FAQs</h2>
        <div class="faq-list">
          <details class="faq-item">
            <summary>Whole vs. split elk antlers: which lasts longer?</summary>
            <div class="faq-item__answer"><p class="mb-0">Whole elk antlers last longer because the dense outer wall protects the interior marrow.</p></div>
          </details>
          <details class="faq-item">
            <summary>Are bully sticks more digestible than antlers?</summary>
            <div class="faq-item__answer"><p class="mb-0">Yes. Bully sticks soften with saliva and break down gradually as a single-ingredient beef chew.</p></div>
          </details>
        </div>
      </section>
      <script type="application/ld+json">${JSON.stringify({
        '@context': 'https://schema.org',
        '@type': 'FAQPage',
        mainEntity: [
          {
            '@type': 'Question',
            name: 'Whole vs. split elk antlers: which lasts longer?',
            acceptedAnswer: { '@type': 'Answer', text: 'Whole elk antlers last longer because the dense outer wall protects the interior marrow.' },
          },
          {
            '@type': 'Question',
            name: 'Are bully sticks more digestible than antlers?',
            acceptedAnswer: { '@type': 'Answer', text: 'Yes. Bully sticks soften with saliva and break down gradually as a single-ingredient beef chew.' },
          },
        ],
      })}</script>
    </div></article>`,
  }),
  '/pages/accessibility': () => renderShell({
    title: 'Accessibility Statement',
    bodyClass: 'template-page',
    canonical: 'https://petssupplyusa.com/pages/accessibility',
    jsonLd: { '@context': 'https://schema.org', '@type': 'WebPage', name: 'Accessibility Statement' },
    mainHtml: `<section class="section-pad"><div class="container"><div class="card-surface prose">
      <h1>Accessibility Statement</h1>
      <p>Pet Supply USA is committed to <strong>WCAG 2.2 Level AA</strong> conformance. Contact <a href="mailto:info.petsupplyusa@gmail.com">info.petsupplyusa@gmail.com</a> (response within 2 business days).</p>
    </div></div></section>`,
  }),
  '/account/login': () => renderShell({
    title: 'Sign In',
    bodyClass: 'template-customers-login',
    canonical: 'https://petssupplyusa.com/account/login',
    jsonLd: { '@context': 'https://schema.org', '@type': 'WebPage', name: 'Sign In' },
    mainHtml: `<section class="section-pad"><div class="container"><div class="form-card">
      <h1>Sign In</h1>
      <form method="post" action="/account/login" novalidate>
        <div class="form-field">
          <label for="CustomerEmail" class="form-label">Email address</label>
          <input id="CustomerEmail" type="email" name="customer[email]" class="form-input" autocomplete="email" inputmode="email" required aria-required="true">
        </div>
        <div class="form-field">
          <label for="CustomerPassword" class="form-label">Password</label>
          <input id="CustomerPassword" type="password" name="customer[password]" class="form-input" autocomplete="current-password" required aria-required="true">
        </div>
        <button type="submit" class="btn btn--cta btn--full">Sign In</button>
      </form>
    </div></div></section>`,
  }),
};

const server = http.createServer((req, res) => {
  const urlPath = (req.url || '/').split('?')[0];
  if (urlPath.startsWith('/assets/')) {
    const filePath = path.join(assetsDir, path.basename(urlPath));
    if (fs.existsSync(filePath)) {
      const ext = path.extname(filePath);
      res.writeHead(200, { 'Content-Type': mimeTypes[ext] || 'application/octet-stream' });
      fs.createReadStream(filePath).pipe(res);
      return;
    }
  }
  const handler = routes[urlPath];
  if (handler) {
    res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
    res.end(handler());
    return;
  }
  res.writeHead(404, { 'Content-Type': 'text/plain' });
  res.end('Not found');
});

server.keepAliveTimeout = 1000;

function shutdown() {
  const timer = setTimeout(() => process.exit(0), 1000);
  timer.unref?.();
  server.closeAllConnections?.();
  server.close(() => {
    clearTimeout(timer);
    process.exit(0);
  });
}

process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);

server.listen(port, '127.0.0.1', () => {
  console.log(`Mock preview server listening at http://127.0.0.1:${port}`);
});
