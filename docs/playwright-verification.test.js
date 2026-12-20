// UMBA DIVE mobile and responsive verification
// Tests all seven required viewports against the locally served docs/ site.
const { test, expect } = require('@playwright/test');

const BASE = 'http://localhost:8877';

const viewports = [
  { name: 'small-mobile', width: 320, height: 568 },
  { name: 'standard-mobile', width: 375, height: 812 },
  { name: 'large-mobile', width: 430, height: 932 },
  { name: 'tablet-portrait', width: 768, height: 1024 },
  { name: 'tablet-landscape', width: 1024, height: 768 },
  { name: 'laptop', width: 1440, height: 900 },
  { name: 'large-desktop', width: 1920, height: 1080 },
];

const pages = [
  { name: 'homepage', path: '/' },
  { name: 'download-centre', path: '/download/' },
  { name: 'docs-homepage', path: '/docs/' },
  { name: 'docs-article', path: '/docs/getting-started/' },
  { name: 'security-page', path: '/security/' },
];

test('responsive screenshots across all viewports', async ({ page }) => {
  // Ensure server is reachable
  await page.goto(BASE, { waitUntil: 'domcontentloaded' });
  await expect(page).toHaveTitle(/UMBA DIVE/);

  for (const vp of viewports) {
    await page.setViewportSize({ width: vp.width, height: vp.height });
    for (const pg of pages) {
      await page.goto(BASE + pg.path, { waitUntil: 'domcontentloaded' });
      await page.screenshot({
        path: `screenshots/${pg.name}-${vp.name}.png`,
        fullPage: true,
      });
    }
  }
});

test('mobile navigation opens and closes', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto(BASE, { waitUntil: 'domcontentloaded' });

  // Hamburger menu should exist
  const menuBtn = page.locator('#menu-btn');
  await expect(menuBtn).toBeVisible();

  // Click to open
  await menuBtn.click();
  const nav = page.locator('#main-nav');
  await expect(nav).toHaveClass(/open/);

  // Click a link to close
  await page.locator('nav a').first().click();
  await expect(nav).not.toHaveClass(/open/);
});

test('documentation search works', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto(BASE + '/docs/', { waitUntil: 'domcontentloaded' });

  const search = page.locator('#doc-search');
  await expect(search).toBeVisible();

  // All 6 guide items visible initially
  await expect(page.locator('.doc-list li')).toHaveCount(6);

  // Type 'installation' - should filter down (not all 6)
  await search.fill('installation');
  await page.waitForTimeout(100);
  const visible = page.locator('.doc-list li').filter({ visible: true });
  await expect(visible).toHaveCount(2);
  await expect(visible.first()).toContainText('Installation');

  // Clear search - all items back
  await search.fill('');
  await page.waitForTimeout(100);
  await expect(page.locator('.doc-list li').filter({ visible: true })).toHaveCount(6);
});

test('download buttons point to genuine assets', async ({ page }) => {
  await page.goto(BASE + '/download/', { waitUntil: 'domcontentloaded' });

  // Verify download centre header
  await expect(page.locator('h1')).toContainText('Download UMBA DIVE');

  // All buttons should resolve to real URLs or transparent states
  const buttons = page.locator('.btn');
  const count = await buttons.count();
  expect(count).toBeGreaterThan(0);

  for (let i = 0; i < count; i++) {
    const btn = buttons.nth(i);
    const href = await btn.getAttribute('href');
    if (href && href.startsWith('http')) {
      // External link - just verify it's not a placeholder
      expect(href).not.toContain('example.com');
    }
  }
});

test('no horizontal overflow on mobile', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 568 });
  await page.goto(BASE, { waitUntil: 'domcontentloaded' });
  await page.goto(BASE + '/download/', { waitUntil: 'domcontentloaded' });
  await page.goto(BASE + '/docs/getting-started/', { waitUntil: 'domcontentloaded' });

  const bodyWidth = await page.evaluate(() => document.body.scrollWidth);
  expect(bodyWidth).toBeLessThanOrEqual(320);
});

test('logo variants render', async ({ page }) => {
  await page.goto(BASE, { waitUntil: 'domcontentloaded' });
  const logo = page.locator('.brand img');
  await expect(logo.first()).toBeVisible();
});
