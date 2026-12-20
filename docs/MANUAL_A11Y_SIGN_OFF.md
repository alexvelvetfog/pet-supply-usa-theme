# Manual Accessibility (WCAG 2.2 AA) & Assistive Technology Sign-Off — Pet Supply USA

- **Storefront:** `https://petssupplyusa.com`
- **Target Standard:** WCAG 2.2 Level AA (Native OS 2.0 HTML/CSS/JS — **zero third-party overlays**)
- **ADA Coordinator:** `accessibility@petssupplyusa.com` (2-business-day SLA)
- **Automated Gate:** `npx playwright test tests/a11y.spec.ts` (`chromium-desktop` & `chromium-mobile-320`)

> Complete this matrix on the live staging/production storefront before final sign-off.
> Update `[ ]` → `[x]`, record the tester initials, date, browser/OS, and any defect links.

## Test Environments

| Environment | Browser / OS | Assistive Tech | Tester | Date |
|---|---|---|---|---|
| Desktop Windows | Chrome latest / Win 11 | Keyboard-only + **NVDA** | _TBD_ | _TBD_ |
| Desktop macOS | Safari latest / macOS | Keyboard-only + **VoiceOver** | _TBD_ | _TBD_ |
| Mobile iOS | Safari / iOS (320–390px) | **VoiceOver** + 200% zoom | _TBD_ | _TBD_ |

---

## Core Interactive Flow Sign-Off Matrix

### 1. Skip-to-Content Link & Landmarks (WCAG 2.4.1, 1.3.1)
- [ ] First `Tab` press from page load lands on **Skip to main content** with high-contrast visible focus ring.
- [ ] Pressing `Enter` moves focus to `<main id="MainContent">` and skips header navigation.
- [ ] Screen reader announces single `banner`, `main`, `contentinfo`, and labeled `navigation` landmarks.
- [ ] Exactly **one `<h1>`** exists per template and heading levels do not skip erratically.

### 2. Trust Bar Dismiss (WCAG 2.1.1, 2.4.7, 2.5.8)
- [ ] Focus reaches dismiss button via `Tab`; yellow `#FACC15` halo ring is clearly visible against dark navy `#0F2537`.
- [ ] Button target area measures at least `44×44px`.
- [ ] `Enter`/`Space` dismisses the trust bar cleanly without stranding keyboard focus.

### 3. Hero Dog / Cat Pathway Toggle (WCAG 4.1.2, 1.4.1)
- [ ] Buttons (`All Pets`, `Shop Dog`, `Shop Cat`) are reachable via `Tab` and operable via `Enter`/`Space`.
- [ ] Screen reader announces `aria-pressed="true"` / `aria-pressed="false"` state transitions accurately.
- [ ] State is distinguished by more than color alone (border/contrast/pressed state).

### 4. Collection Faceted Filters & Active Filter Chips (WCAG 2.1.1, 2.5.8, 4.1.2)
- [ ] Native `<details>` filter group summaries expand/collapse via `Enter`/`Space`.
- [ ] Every filter summary, checkbox label row, and active filter chip is at least `44×44px`.
- [ ] Active filter chips announce clear removal labels (e.g., `Remove filter: Brand: West Paw`).
- [ ] Submitting filters updates the product count inside `role="status"` polite live region.

### 5. PDP Variant Radios & Quantity Steppers (WCAG 1.3.1, 2.1.1, 4.1.2)
- [ ] Variant selectors are wrapped in `<fieldset>` + `<legend>` so NVDA/VoiceOver announce the option group (e.g., `Size`, `Color`).
- [ ] Arrow keys navigate between radio options; price, SKU, and availability update cleanly.
- [ ] `-` / `+` quantity stepper buttons have accessible labels including product name and meet `44×44px`.
- [ ] Direct numeric entry works with `inputmode="numeric"`.

### 6. Sticky Mobile ATC Focus Clearance (WCAG 2.4.11 Focus Not Obscured)
- [ ] On `320×720` and `390×844` mobile viewports, `Tab`ing through PDP content and footer never hides the focused control behind the sticky header or sticky mobile Add to Cart bar.
- [ ] `scroll-padding-top` (`>= 44px`) and `scroll-padding-bottom` (`>= 64px`) keep focused elements fully visible.
- [ ] No horizontal overflow occurs at `320px` CSS width or `200%` browser zoom (WCAG 1.4.10).

### 7. Cart Drawer Focus Trap, Escape & Focus Restoration (WCAG 2.1.2, 2.4.3, 4.1.3)
- [ ] Clicking Cart trigger opens `#CartDrawer`, sets `aria-expanded="true"`, and moves focus into the drawer (`Close` button).
- [ ] `Tab` and `Shift+Tab` cycle strictly inside `#CartDrawer` (background page is inert / unreachable).
- [ ] Adding/updating/removing items announces the updated state via `#CartLiveRegion` (`aria-live="polite"`).
- [ ] Pressing `Escape` closes the drawer, sets `aria-expanded="false"`, and restores focus to the Cart trigger button.
- [ ] Every visible button inside `#CartDrawer` meets `44×44px`.

### 8. Buying Guide Articles & Comparison Tables (WCAG 1.3.1, 1.4.10)
- [ ] Quick Verdict `<aside>` is clearly announced and legible.
- [ ] Comparison table is wrapped in a focusable scroll region (`tabindex="0" role="region"`) with `<caption>`, `<th scope="col">`, and `<th scope="row">`.
- [ ] Native `<details>` FAQ accordions expand/collapse cleanly via `Enter`/`Space` and match `FAQPage` JSON-LD 1:1.

### 9. Newsletter, Search & Customer Login Forms (WCAG 3.3.1, 3.3.7, 3.3.8)
- [ ] Every input has an explicit visible `<label>` (or `.visually-hidden` `<label>` for the header search input).
- [ ] Login form preserves `autocomplete="email"` and `autocomplete="current-password"`.
- [ ] Password pasting (`Ctrl+V` / `Cmd+V`) and password-manager autofill work without restriction (`onpaste` is absent).
- [ ] Validation errors render inline with clear text and `role="alert"` / `aria-invalid` associations.

### 10. Motion, Contrast & Overlay Check (WCAG 1.4.3, 2.3.3)
- [ ] With OS **Reduce motion** enabled (`prefers-reduced-motion: reduce`), transitions/animations stop cleanly.
- [ ] Text, CTA buttons, badges, and links maintain contrast (`>= 4.5:1` normal text, `>= 3:1` UI components/large text).
- [ ] Zero third-party accessibility overlay widgets appear anywhere in DOM or network requests.

---

## Sign-Off

| Role | Name | Decision | Date | Notes |
|---|---|---|---|---|
| Engineering / QA | _TBD_ | ☐ Approved / ☐ Issues Open | _TBD_ | _Attach Playwright HTML report & NVDA/VO notes_ |
| Store Owner / ADA Coordinator | _TBD_ | ☐ Approved / ☐ Issues Open | _TBD_ | `accessibility@petssupplyusa.com` tested & routing verified |
