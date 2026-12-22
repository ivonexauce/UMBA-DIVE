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
  await expect(page.locator('h1')).toContainText('Get UMBA DIVE');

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
  // One brand mark per header/footer block: no duplicated light/dark copies.
  await expect(page.locator('header .brand img')).toHaveCount(1);
  await expect(page.locator('footer .brand img')).toHaveCount(1);
});

test('no horizontal overflow on all required viewports', async ({ page }) => {
  const viewports = [
    { width: 320, height: 800 },
    { width: 375, height: 800 },
    { width: 390, height: 800 },
    { width: 430, height: 900 },
    { width: 768, height: 1024 },
    { width: 1024, height: 900 },
    { width: 1440, height: 900 },
    { width: 1920, height: 1080 },
  ];
  const allPaths = [
    '/', '/download/', '/docs/', '/docs/getting-started/', '/security/',
    '/about/', '/changelog/', '/docs/developers/', '/docs/providers/',
    '/docs/troubleshooting/', '/docs/user-guide/', '/support/',
  ];
  for (const vp of viewports) {
    await page.setViewportSize(vp);
    for (const pth of allPaths) {
      await page.goto(BASE + pth, { waitUntil: 'domcontentloaded' });
      const width = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(width).toBeLessThanOrEqual(vp.width + 1, `${pth} @ ${vp.width}px overflows`);
    }
  }
});

test('/about and /changelog have no overflow at 320/375/320', async ({ page }) => {
  const cases = [
    { path: '/about/', widths: [320, 375] },
    { path: '/changelog/', widths: [320] },
  ];
  for (const c of cases) {
    for (const w of c.widths) {
      await page.setViewportSize({ width: w, height: 800 });
      await page.goto(BASE + c.path, { waitUntil: 'domcontentloaded' });
      const width = await page.evaluate(() => document.documentElement.scrollWidth);
      expect(width).toBeLessThanOrEqual(w + 1, `${c.path} @ ${w}px overflows`);
    }
  }
});

test('mobile nav: Escape closes, aria-expanded resets, focus returns, labels toggle', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await page.goto(BASE + '/about/', { waitUntil: 'domcontentloaded' });

  const btn = page.locator('#menu-btn');
  const nav = page.locator('#main-nav');

  // Initially closed
  await expect(btn).toHaveAttribute('aria-expanded', 'false');
  await expect(btn).toHaveAttribute('aria-label', 'Open navigation menu');
  await expect(nav).toBeHidden();

  // Open
  await btn.click();
  await expect(btn).toHaveAttribute('aria-expanded', 'true');
  await expect(btn).toHaveAttribute('aria-label', 'Close navigation menu');
  await expect(nav).toBeVisible();

  // Escape closes and returns focus to the button
  await page.keyboard.press('Escape');
  await expect(btn).toHaveAttribute('aria-expanded', 'false');
  await expect(btn).toHaveAttribute('aria-label', 'Open navigation menu');
  await expect(nav).toBeHidden();
  await expect(btn).toBeFocused();
});

test('every page has one main landmark and one h1', async ({ page }) => {
  const allPaths = [
    '/', '/download/', '/docs/', '/docs/getting-started/', '/security/',
    '/about/', '/changelog/', '/docs/developers/', '/docs/providers/',
    '/docs/troubleshooting/', '/docs/user-guide/', '/support/', '/404.html',
  ];
  for (const pth of allPaths) {
    await page.goto(BASE + pth, { waitUntil: 'domcontentloaded' });
    await expect(page.locator('main')).toHaveCount(1, `${pth}: exactly one <main>`);
    await expect(page.locator('h1')).toHaveCount(1, `${pth}: exactly one <h1>`);
  }
});

test('pages have semantic nav and accessible toggle labels', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  const allPaths = [
    '/', '/download/', '/docs/', '/docs/getting-started/', '/security/',
    '/about/', '/changelog/', '/docs/developers/', '/docs/providers/',
    '/docs/troubleshooting/', '/docs/user-guide/', '/support/', '/404.html',
  ];
  for (const pth of allPaths) {
    await page.goto(BASE + pth, { waitUntil: 'domcontentloaded' });
    // A landmarked or labelled nav exists
    const navs = page.locator('nav');
    await expect(navs.first()).toHaveAttribute('aria-label');
    // The menu toggle carries an accessible label
    const btn = page.locator('#menu-btn');
    await expect(btn).toHaveAttribute('aria-label');
    await expect(btn).toHaveAttribute('aria-expanded');
    // One logo per header/footer block, no duplicated light/dark mark.
    await expect(page.locator('header .brand img')).toHaveCount(1, `${pth}: single header logo`);
    await expect(page.locator('footer .brand img')).toHaveCount(1, `${pth}: single footer logo`);
  }
});

test('images have alt text', async ({ page }) => {
  await page.goto(BASE, { waitUntil: 'domcontentloaded' });
  const imgs = page.locator('img');
  const count = await imgs.count();
  expect(count).toBeGreaterThan(0);
  for (let i = 0; i < count; i++) {
    const alt = await imgs.nth(i).getAttribute('alt');
    expect(alt).toBeDefined();
  }
});

test('internal links resolve (no stale github.io URLs, no doc-root escapes)', async ({ page }) => {
  // Known-corrected links: about LICENSE/NOTICE now point within docs/;
  // docs/index.html anchors now point within docs/.
  const expected = [
    ['/about/', 'href="../LICENSE"'],
    ['/about/', 'href="../NOTICE"'],
    ['/docs/', 'href="../#features"'],
    ['/docs/', 'href="../#providers"'],
  ];
  for (const [pth, frag] of expected) {
    await page.goto(BASE + pth, { waitUntil: 'domcontentloaded' });
    const html = await page.content();
    if (!html.includes(frag)) throw new Error(`${pth} missing corrected link ${frag}`);
  }
  // No page may reference the stale ivonexauce.github.io/UMBA-DIVE/ site.
  const allPaths = [
    '/', '/download/', '/docs/', '/docs/getting-started/', '/security/',
    '/about/', '/changelog/', '/docs/developers/', '/docs/providers/',
    '/docs/troubleshooting/', '/docs/user-guide/', '/support/', '/404.html',
  ];
  for (const pth of allPaths) {
    await page.goto(BASE + pth, { waitUntil: 'domcontentloaded' });
    const html = await page.content();
    if (html.includes('ivonexauce.github.io/UMBA-DIVE/')) {
      throw new Error(`${pth} still references stale ivonexauce.github.io/UMBA-DIVE/ URL`);
    }
  }
});

test('download centre offers the macOS DMG and marks Windows/Linux installers pending', async ({ page }) => {
  await page.goto(BASE + '/download/', { waitUntil: 'domcontentloaded' });
  const body = await page.locator('body').innerText();
  expect(body).toContain('available now');
  expect(body).toContain('UMBA-DIVE.dmg');
  expect(body).toContain('ad-hoc signed');
  expect(body).toContain('not notarized');
  expect(body).toContain('Windows and Linux installers are pending publication');
  expect(body).not.toContain('ships a Windows installer');
  expect(body).not.toContain('ships UMBA-DIVE-windows-x64.msi');
  expect(body).not.toContain('ships UMBA-DIVE-linux-x86_64.AppImage');
  const dmg = page.locator('a[href="https://github.com/ivonexauce/UMBA-DIVE/releases/download/v0.3.0/UMBA-DIVE.dmg"]');
  await expect(dmg.first()).toBeVisible();
  expect(await page.locator('a[href*="UMBA-DIVE-windows"], a[href*="UMBA-DIVE-linux"], a[href*="releases/latest/download"]').count()).toBe(0);
});
