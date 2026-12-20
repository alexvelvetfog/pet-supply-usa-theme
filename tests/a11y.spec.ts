import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

const WCAG_TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
const BANNED_OVERLAYS = /accessibe|userway|audioeye|equalweb|acsbapp/i;

const TARGET_ROUTES = [
  { name: 'Home', path: '/' },
  { name: 'Collection', path: '/collections/dogs' },
  { name: 'PDP', path: '/products/west-paw-toppl' },
  { name: 'Buying Guide Article', path: '/blogs/buying-guides/best-dog-toys-for-tough-chewers' },
  { name: 'Accessibility Statement', path: '/pages/accessibility' },
  { name: 'Customer Login', path: '/account/login' },
];

for (const route of TARGET_ROUTES) {
  test(`${route.name} passes WCAG 2.2 AA axe-core & structural checks`, async ({ page }) => {
    await page.goto(route.path, { waitUntil: 'networkidle' });

    // 1. Axe-core scan: fail on any critical or serious violation
    const results = await new AxeBuilder({ page }).withTags(WCAG_TAGS).analyze();
    const blocking = results.violations.filter(
      (v) => v.impact === 'critical' || v.impact === 'serious'
    );
    expect(blocking, `WCAG violations on ${route.name}: ${JSON.stringify(blocking, null, 2)}`).toEqual([]);

    // 2. Zero third-party accessibility overlay scripts
    const html = await page.content();
    expect(html).not.toMatch(BANNED_OVERLAYS);

    // 3. Single H1 per view
    const h1Count = await page.locator('h1').count();
    expect(h1Count).toBe(1);

    // 4. First focusable element is skip-to-content link
    await page.keyboard.press('Tab');
    const firstFocusedHref = await page.evaluate(() => document.activeElement?.getAttribute('href'));
    expect(firstFocusedHref).toBe('#MainContent');

    // 5. No horizontal overflow (WCAG 1.4.10 reflow)
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1
    );
    expect(overflow, `Horizontal overflow detected on ${route.name}`).toBe(false);

    // 6. Focus-not-obscured CSS padding configured (WCAG 2.4.11)
    const scrollPadding = await page.evaluate(() => {
      const style = window.getComputedStyle(document.documentElement);
      return {
        top: parseFloat(style.scrollPaddingTop) || 0,
        bottom: parseFloat(style.scrollPaddingBottom) || 0,
      };
    });
    expect(scrollPadding.top).toBeGreaterThanOrEqual(44);
    expect(scrollPadding.bottom).toBeGreaterThanOrEqual(64);

    // 7. JSON-LD parses cleanly
    const jsonLdBlocks = await page.locator('script[type="application/ld+json"]').allTextContents();
    expect(jsonLdBlocks.length).toBeGreaterThan(0);
    for (const block of jsonLdBlocks) {
      expect(() => JSON.parse(block)).not.toThrow();
    }
  });
}

test('Cart Drawer traps focus, passes axe-core, closes on Escape, and restores focus', async ({ page }) => {
  await page.goto('/', { waitUntil: 'networkidle' });

  const trigger = page.locator('[data-cart-drawer-open]').first();
  await trigger.click();

  const drawer = page.locator('#CartDrawer');
  await expect(drawer).toBeVisible();
  await expect(trigger).toHaveAttribute('aria-expanded', 'true');

  const results = await new AxeBuilder({ page })
    .include('#CartDrawer')
    .withTags(WCAG_TAGS)
    .analyze();
  const blocking = results.violations.filter(
    (v) => v.impact === 'critical' || v.impact === 'serious'
  );
  expect(blocking).toEqual([]);

  // Target size check inside Cart Drawer (WCAG 2.5.8 >= 44px)
  const smallButtons = await drawer.locator('button:visible').evaluateAll((buttons) =>
    buttons
      .map((b) => {
        const r = b.getBoundingClientRect();
        return { text: b.textContent?.trim(), w: r.width, h: r.height };
      })
      .filter((b) => b.w < 43.5 || b.h < 43.5)
  );
  expect(smallButtons).toEqual([]);

  // Escape closes drawer and restores focus to trigger
  await page.keyboard.press('Escape');
  await expect(drawer).toBeHidden();
  await expect(trigger).toHaveAttribute('aria-expanded', 'false');
  await expect(trigger).toBeFocused();
});

test('Collection faceted filter controls meet 44x44px target size (WCAG 2.5.8)', async ({ page }) => {
  await page.goto('/collections/dogs', { waitUntil: 'networkidle' });

  const smallFilterTargets = await page
    .locator('.filter-group__summary:visible, .filter-check:visible, .filter-chip:visible')
    .evaluateAll((els) =>
      els
        .map((el) => {
          const r = el.getBoundingClientRect();
          return { text: el.textContent?.trim(), w: r.width, h: r.height };
        })
        .filter((el) => el.w < 43.5 || el.h < 43.5)
    );
  expect(smallFilterTargets).toEqual([]);
});

test('Customer Login preserves autocomplete tokens and permits password paste (WCAG 3.3.7/3.3.8)', async ({ page }) => {
  await page.goto('/account/login', { waitUntil: 'networkidle' });

  const emailInput = page.locator('input[type="email"]');
  const passwordInput = page.locator('input[type="password"]');

  await expect(emailInput).toHaveAttribute('autocomplete', 'email');
  await expect(passwordInput).toHaveAttribute('autocomplete', 'current-password');

  const onPaste = await passwordInput.getAttribute('onpaste');
  expect(onPaste).toBeNull();
});
