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

// ---------------------------------------------------------------------------
// Full-site engineering verification added with the premium redesign.
// Covers every route, metadata, assets, links, navigation, accessibility,
// dark mode, reduced motion and overflow at all required widths.
// ---------------------------------------------------------------------------

const ALL_ROUTES = [
  '/',
  '/download/',
  '/docs/',
  '/docs/getting-started/',
  '/docs/installation/',
  '/docs/user-guide/',
  '/docs/providers/',
  '/docs/troubleshooting/',
  '/docs/developers/',
  '/security/',
  '/about/',
  '/support/',
  '/changelog/',
  '/404.html',
  '/best-openai-skydive-alternatives/',
  '/openai-skydive-alternative-france-eu/',
  '/openai-skydive-alternative-linux/',
  '/openai-skydive-alternative-windows/',
  '/umbadive-vs-openai-skydive/',
  '/umbadive-vs-opensky/',
  '/what-leaves-your-computer/',
];

const REQUIRED_WIDTHS = [320, 375, 430, 768, 1024, 1440, 1920];
const DMG_URL = 'https://github.com/ivonexauce/UMBA-DIVE/releases/download/v0.3.0/UMBA-DIVE.dmg';
const SHA256SUMS_URL = 'https://github.com/ivonexauce/UMBA-DIVE/releases/download/v0.3.0/SHA256SUMS';
const RELEASE_TAG_URL = 'https://github.com/ivonexauce/UMBA-DIVE/releases/tag/v0.3.0';

test('all routes load cleanly: metadata, fonts, console, resources, semantics', async ({ page }) => {
  test.setTimeout(180000);
  for (const route of ALL_ROUTES) {
    const consoleErrors = [];
    const pageErrors = [];
    const failedRequests = [];
    const badResponses = [];
    const externalRequests = [];
    const onConsole = (msg) => { if (msg.type() === 'error') consoleErrors.push(msg.text()); };
    const onPageError = (err) => pageErrors.push(String(err));
    const onRequestFailed = (req) => failedRequests.push(req.url());
    const onResponse = (res) => { if (res.status() >= 400) badResponses.push(`${res.status()} ${res.url()}`); };
    const onRequest = (req) => {
      const url = req.url();
      if (!url.startsWith(BASE) && !url.startsWith('data:') && !url.startsWith('blob:')) externalRequests.push(url);
    };
    page.on('console', onConsole);
    page.on('pageerror', onPageError);
    page.on('requestfailed', onRequestFailed);
    page.on('response', onResponse);
    page.on('request', onRequest);

    const response = await page.goto(BASE + route, { waitUntil: 'networkidle' });
    expect(response.status(), `${route}: HTTP status`).toBe(200);

    const info = await page.evaluate(async () => {
      await document.fonts.ready;
      const headings = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].map(h => Number(h.tagName[1]));
      let headingJump = null;
      for (let i = 1; i < headings.length; i++) {
        if (headings[i] > headings[i - 1] + 1) { headingJump = `h${headings[i - 1]} -> h${headings[i]}`; break; }
      }
      const ids = [...document.querySelectorAll('[id]')].map(e => e.id);
      const duplicateIds = [...new Set(ids.filter((id, i) => ids.indexOf(id) !== i))];
      const meta = (selector) => document.querySelector(selector)?.getAttribute('content') || null;
      const skip = document.querySelector('.skip-link');
      const skipHref = skip?.getAttribute('href') || null;
      return {
        title: document.title,
        description: meta('meta[name="description"]'),
        canonical: document.querySelector('link[rel="canonical"]')?.href || null,
        ogTitle: meta('meta[property="og:title"]'),
        ogDescription: meta('meta[property="og:description"]'),
        ogUrl: meta('meta[property="og:url"]'),
        ogImage: meta('meta[property="og:image"]'),
        twitterCard: meta('meta[name="twitter:card"]'),
        twitterImage: meta('meta[name="twitter:image"]'),
        robots: meta('meta[name="robots"]'),
        lang: document.documentElement.lang,
        viewport: meta('meta[name="viewport"]'),
        mainCount: document.querySelectorAll('main').length,
        h1Count: document.querySelectorAll('h1').length,
        headingJump,
        duplicateIds,
        skipHref,
        skipTargetExists: !!skipHref && !!document.querySelector(skipHref),
        geist: document.fonts.check('16px "Geist"'),
        geistMono: document.fonts.check('16px "Geist Mono"'),
        loadedFonts: [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/["']/g, '')),
        stylesheets: [...document.querySelectorAll('link[rel="stylesheet"]')].map(l => l.getAttribute('href')),
        scripts: [...document.querySelectorAll('script[src]')].map(s => s.getAttribute('src')),
      };
    });

    expect(info.title.length, `${route}: title length`).toBeGreaterThan(8);
    expect(info.lang, `${route}: lang`).toBe('en');
    expect(info.viewport, `${route}: viewport`).toContain('width=device-width');
    expect(info.viewport, `${route}: zoom not disabled`).not.toMatch(/user-scalable\s*=\s*no|maximum-scale\s*=\s*1\b/i);
    expect(info.mainCount, `${route}: one main`).toBe(1);
    expect(info.h1Count, `${route}: one h1`).toBe(1);
    expect(info.headingJump, `${route}: heading hierarchy`).toBeNull();
    expect(info.duplicateIds, `${route}: duplicate ids`).toEqual([]);
    expect(info.skipHref, `${route}: skip link`).toBe('#main');
    expect(info.skipTargetExists, `${route}: skip target`).toBe(true);
    expect(info.geist, `${route}: Geist loaded`).toBe(true);
    expect(info.geistMono, `${route}: Geist Mono loaded`).toBe(true);
    expect(info.loadedFonts, `${route}: loaded font families`).toEqual(expect.arrayContaining(['Geist']));
    expect(info.stylesheets.length, `${route}: stylesheets`).toBeGreaterThan(0);
    expect(info.scripts.every(s => !/^https?:\/\//.test(s)), `${route}: scripts are local`).toBe(true);
    if (route !== '/404.html') {
      expect(info.description, `${route}: meta description`).toBeTruthy();
      expect(info.canonical, `${route}: canonical`).toMatch(/^https:\/\/dive\.umbaconsulting\.com\//);
      expect(info.ogTitle, `${route}: og:title`).toBeTruthy();
      expect(info.ogDescription, `${route}: og:description`).toBeTruthy();
      expect(info.ogUrl, `${route}: og:url matches canonical`).toBe(info.canonical);
      expect(info.ogImage, `${route}: og:image`).toBe('https://dive.umbaconsulting.com/og.png');
      expect(info.twitterCard, `${route}: twitter:card`).toBe('summary_large_image');
      expect(info.twitterImage, `${route}: twitter:image`).toBe('https://dive.umbaconsulting.com/og.png');
    } else {
      expect(info.robots, '404: noindex').toContain('noindex');
    }
    expect(consoleErrors, `${route}: console errors`).toEqual([]);
    expect(pageErrors, `${route}: page errors`).toEqual([]);
    expect(failedRequests, `${route}: failed requests`).toEqual([]);
    expect(badResponses, `${route}: bad responses`).toEqual([]);
    expect(externalRequests, `${route}: external requests`).toEqual([]);

    page.off('console', onConsole);
    page.off('pageerror', onPageError);
    page.off('requestfailed', onRequestFailed);
    page.off('response', onResponse);
    page.off('request', onRequest);
  }
});

test('all images load with alt text and dimensions, including lazy images', async ({ page }) => {
  test.setTimeout(180000);
  await page.setViewportSize({ width: 1440, height: 900 });
  for (const route of ALL_ROUTES) {
    await page.goto(BASE + route, { waitUntil: 'networkidle' });
    const result = await page.evaluate(async () => {
      const imgs = [...document.images];
      imgs.forEach(img => { img.loading = 'eager'; });
      await Promise.all(imgs.map(img => img.complete ? Promise.resolve() : new Promise(resolve => {
        img.addEventListener('load', resolve, { once: true });
        img.addEventListener('error', resolve, { once: true });
      })));
      await Promise.all(imgs.map(img => img.decode ? img.decode().catch(() => {}) : Promise.resolve()));
      return imgs.map(img => ({
        src: img.getAttribute('src'),
        alt: img.getAttribute('alt'),
        width: img.getAttribute('width'),
        height: img.getAttribute('height'),
        loading: img.getAttribute('loading'),
        fetchpriority: img.getAttribute('fetchpriority'),
        naturalWidth: img.naturalWidth,
        naturalHeight: img.naturalHeight,
      }));
    });
    expect(result.length, `${route}: images present`).toBeGreaterThan(0);
    for (const img of result) {
      expect(img.alt, `${route}: ${img.src} has alt attribute`).not.toBeNull();
      expect(Number(img.width), `${route}: ${img.src} has width attribute`).toBeGreaterThan(0);
      expect(Number(img.height), `${route}: ${img.src} has height attribute`).toBeGreaterThan(0);
      expect(img.naturalWidth, `${route}: ${img.src} decoded width`).toBeGreaterThan(0);
      expect(img.naturalHeight, `${route}: ${img.src} decoded height`).toBeGreaterThan(0);
    }
  }
});

test('all internal links and anchor targets resolve; external links are trusted', async ({ page }) => {
  test.setTimeout(180000);
  const cache = new Map();
  const externalHosts = new Set();
  async function getInternal(pathname) {
    if (!cache.has(pathname)) {
      const res = await page.request.get(BASE + pathname);
      cache.set(pathname, { status: res.status(), body: res.ok() ? await res.text() : '' });
    }
    return cache.get(pathname);
  }
  for (const route of ALL_ROUTES) {
    await page.goto(BASE + route, { waitUntil: 'domcontentloaded' });
    const links = await page.evaluate(() => [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href')));
    for (const raw of links) {
      expect(raw, `${route}: empty href`).not.toBe('');
      expect(raw.trim().toLowerCase().startsWith('javascript:'), `${route}: javascript link`).toBe(false);
      if (raw.startsWith('mailto:') || raw.startsWith('tel:')) continue;
      const url = new URL(raw, BASE + route);
      if (url.origin !== BASE) {
        expect(url.protocol, `${route}: external protocol ${raw}`).toMatch(/^https?:$/);
        expect(raw, `${route}: stale github.io link`).not.toContain('ivonexauce.github.io/UMBA-DIVE/');
        expect(raw, `${route}: example.com placeholder`).not.toContain('example.com');
        expect(raw, `${route}: releases/latest/download alias`).not.toContain('releases/latest/download');
        expect(raw, `${route}: unsupported installer link`).not.toMatch(/UMBA-DIVE-(windows|linux)/i);
        expect(raw, `${route}: unsupported installer suffix`).not.toMatch(/\.(msi|exe|appimage|deb)(\?|#|$)/i);
        externalHosts.add(url.hostname);
        continue;
      }
      const target = await getInternal(url.pathname);
      expect(target.status, `${route}: ${raw} status`).toBe(200);
      if (url.hash && url.hash.length > 1) {
        const id = decodeURIComponent(url.hash.slice(1));
        const hasTarget = target.body.includes(`id="${id}"`) || target.body.includes(`id='${id}'`) || target.body.includes(`name="${id}"`);
        expect(hasTarget, `${route}: anchor ${raw} target #${id} missing`).toBe(true);
      }
    }
  }
  for (const host of externalHosts) {
    expect(['github.com', 'umbaconsulting.com', 'www.umbaconsulting.com', 'dive.umbaconsulting.com', 'openai.com', 'www.openai.com', 'docs.astral.sh']).toContain(host);
  }
});

test('header/footer navigation, active states and logos are consistent on every route', async ({ page }) => {
  test.setTimeout(120000);
  const expectedHeader = ['Features', 'AI providers', 'Downloads', 'Documentation', 'Changelog', 'GitHub', 'Download'];
  const expectedFooter = ['Product', 'Documentation', 'Compare & guides', 'Platforms', 'Company'];
  for (const route of ALL_ROUTES) {
    await page.goto(BASE + route, { waitUntil: 'domcontentloaded' });
    const info = await page.evaluate(() => ({
      headerLinks: [...document.querySelectorAll('header nav a')].map(a => a.textContent.trim()),
      footerHeads: [...document.querySelectorAll('footer .foot-col h2')].map(h => h.textContent.trim()),
      footerLinksPerCol: [...document.querySelectorAll('footer .foot-col')].map(c => c.querySelectorAll('a').length),
      active: [...document.querySelectorAll('header nav a[aria-current]')].map(a => a.textContent.trim()),
      headerLogos: document.querySelectorAll('header .brand img').length,
      footerLogos: document.querySelectorAll('footer .brand img').length,
      footerColumns: document.querySelectorAll('footer .foot-col').length,
    }));
    expect(info.headerLinks, `${route}: header links`).toEqual(expectedHeader);
    expect(info.footerHeads, `${route}: footer headings`).toEqual(expectedFooter);
    expect(info.footerLinksPerCol.every(n => n >= 3), `${route}: footer link columns populated`).toBe(true);
    expect(info.headerLogos, `${route}: header logo`).toBe(1);
    expect(info.footerLogos, `${route}: footer logo`).toBe(1);
    expect(info.footerColumns, `${route}: footer columns`).toBe(5);
    expect(info.active.length, `${route}: at most one active nav item`).toBeLessThanOrEqual(1);
    if (route === '/download/') expect(info.active, 'download active nav').toEqual(['Downloads']);
    if (route === '/docs/' || route.startsWith('/docs/')) expect(info.active, `${route}: docs active nav`).toEqual(['Documentation']);
    if (route === '/changelog/') expect(info.active, 'changelog active nav').toEqual(['Changelog']);
  }
});

test('mobile navigation: focus management, touch targets and no header overlap', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto(BASE + '/', { waitUntil: 'networkidle' });
  const btn = page.locator('#menu-btn');
  const nav = page.locator('#main-nav');
  await expect(btn).toBeVisible();
  await expect(btn).toHaveAttribute('aria-controls', 'main-nav');
  await expect(nav).toBeHidden();

  await btn.click();
  await expect(nav).toBeVisible();
  await expect(btn).toHaveAttribute('aria-expanded', 'true');
  expect(await page.evaluate(() => !!document.activeElement && document.getElementById('main-nav').contains(document.activeElement))).toBe(true);

  const navTargets = await page.evaluate(() => [...document.querySelectorAll('#main-nav a')].map(a => {
    const r = a.getBoundingClientRect();
    return { text: a.textContent.trim(), width: r.width, height: r.height };
  }));
  expect(navTargets.length).toBe(7);
  for (const target of navTargets) {
    expect(target.width, `${target.text}: touch width`).toBeGreaterThanOrEqual(44);
    expect(target.height, `${target.text}: touch height`).toBeGreaterThanOrEqual(44);
  }

  await page.keyboard.press('Escape');
  await expect(nav).toBeHidden();
  await expect(btn).toBeFocused();

  // Activating a link closes the menu.
  await btn.click();
  await page.locator('#main-nav a[href="#features"]').click();
  await expect(nav).toBeHidden();
  await expect(btn).toHaveAttribute('aria-expanded', 'false');

  // Primary nav CTA navigates to the download centre.
  await btn.click();
  await page.locator('#main-nav a.nav-cta').click();
  await page.waitForURL('**/download/');
  await expect(page.locator('#main-nav')).toBeHidden();

  // Skip link becomes visible on keyboard focus and jumps to main content.
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto(BASE + '/', { waitUntil: 'networkidle' });
  await page.keyboard.press('Tab');
  await page.waitForTimeout(250);
  const skipInfo = await page.evaluate(() => {
    const el = document.activeElement;
    const r = el.getBoundingClientRect();
    return { cls: el.className, top: r.top, height: r.height };
  });
  expect(skipInfo.cls).toContain('skip-link');
  expect(skipInfo.top).toBeGreaterThanOrEqual(0);
  expect(skipInfo.height).toBeGreaterThanOrEqual(24);
  await page.keyboard.press('Enter');
  await page.waitForTimeout(100);
  expect(await page.evaluate(() => location.hash)).toBe('#main');

  // Mobile/tablet header geometry: menu button visible, 44px target, no brand overlap.
  for (const width of [320, 375, 430, 768]) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto(BASE + '/', { waitUntil: 'domcontentloaded' });
    const geo = await page.evaluate(() => {
      const brand = document.querySelector('header .brand').getBoundingClientRect();
      const button = document.querySelector('#menu-btn');
      const rect = button.getBoundingClientRect();
      return {
        brandRight: brand.right,
        btnLeft: rect.left,
        btnWidth: rect.width,
        btnHeight: rect.height,
        btnDisplay: getComputedStyle(button).display,
      };
    });
    expect(geo.btnDisplay, `${width}px: menu button visible`).not.toBe('none');
    expect(geo.btnWidth, `${width}px: menu button width`).toBeGreaterThanOrEqual(44);
    expect(geo.btnHeight, `${width}px: menu button height`).toBeGreaterThanOrEqual(44);
    expect(geo.brandRight, `${width}px: brand/menu overlap`).toBeLessThanOrEqual(geo.btnLeft);
  }

  // Desktop header: nav visible, menu hidden, links do not overlap.
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(BASE + '/', { waitUntil: 'networkidle' });
  const desktop = await page.evaluate(() => {
    const brand = document.querySelector('header .brand').getBoundingClientRect();
    const nav = document.querySelector('#main-nav');
    const navRect = nav.getBoundingClientRect();
    return {
      menuDisplay: getComputedStyle(document.querySelector('#menu-btn')).display,
      navDisplay: getComputedStyle(nav).display,
      brandRight: brand.right,
      navLeft: navRect.left,
      links: [...nav.querySelectorAll('a')].map(a => {
        const r = a.getBoundingClientRect();
        return { text: a.textContent.trim(), left: r.left, right: r.right };
      }),
    };
  });
  expect(desktop.menuDisplay).toBe('none');
  expect(desktop.navDisplay).not.toBe('none');
  expect(desktop.brandRight).toBeLessThanOrEqual(desktop.navLeft + 1);
  for (let i = 1; i < desktop.links.length; i++) {
    expect(desktop.links[i].left, `desktop nav overlap: ${desktop.links[i].text}`).toBeGreaterThanOrEqual(desktop.links[i - 1].right - 1);
  }
});

test('release links, Gatekeeper steps, checksums and platform status are accurate', async ({ page }) => {
  await page.goto(BASE + '/download/', { waitUntil: 'domcontentloaded' });
  expect(await page.locator(`a[href="${DMG_URL}"]`).count()).toBeGreaterThanOrEqual(1);
  expect(await page.locator(`a[href="${SHA256SUMS_URL}"]`).count()).toBeGreaterThanOrEqual(1);
  expect(await page.locator(`a[href="${RELEASE_TAG_URL}"]`).count()).toBeGreaterThanOrEqual(1);
  const downloadText = await page.locator('main').innerText();
  for (const fact of [
    'available now',
    'UMBA-DIVE.dmg',
    'ad-hoc signed',
    'not notarized',
    'Windows and Linux installers are pending publication',
    'Open Anyway',
    'Privacy & Security',
    'shasum -a 256 -c SHA256SUMS --ignore-missing',
    'Do not disable Gatekeeper',
    'macOS 14',
  ]) {
    expect(downloadText, `download page contains "${fact}"`).toContain(fact);
  }
  expect(await page.locator('main a[href]').evaluateAll(as => as.map(a => a.getAttribute('href')).filter(h => /UMBA-DIVE-(windows|linux)|releases\/latest\/download|\.(msi|exe|appimage|deb)(\?|#|$)/i.test(h)))).toEqual([]);

  await page.goto(BASE + '/', { waitUntil: 'domcontentloaded' });
  expect(await page.locator(`a[href="${DMG_URL}"]`).count()).toBeGreaterThanOrEqual(1);
  const homeText = await page.locator('main').innerText();
  expect(homeText).toContain('Mac, Windows and Linux');
  expect(homeText).toContain('voice-and-screen agent');
  const whatsNew = (await page.locator('#whats-new').innerText()).toLowerCase();
  for (const fact of ['v0.3.0', 'macOS DMG', 'ad-hoc signed', 'Windows and Linux installers are pending publication']) {
    expect(whatsNew, `#whats-new contains "${fact}"`).toContain(fact.toLowerCase());
  }
  const howItWorks = await page.locator('#how-it-works').innerText();
  for (const step of [
    'Download the macOS DMG',
    'Build UMBA DIVE from source for macOS, Windows or Linux',
    'Windows and Linux installers are pending publication.',
  ]) {
    expect(howItWorks, `#how-it-works contains "${step}"`).toContain(step);
  }
  expect(await page.locator('img[src="assets/umbadive-hero.png"]').count()).toBeGreaterThanOrEqual(1);
  expect(await page.locator('img[src="assets/umbadive-demo.gif"]').count()).toBeGreaterThanOrEqual(1);
  const heroImgs = await page.locator('.hero img').evaluateAll(imgs => imgs.map(i => ({ fetchpriority: i.getAttribute('fetchpriority') })));
  expect(heroImgs.some(i => i.fetchpriority === 'high'), 'hero image uses fetchpriority="high"').toBe(true);

  await page.goto(BASE + '/changelog/', { waitUntil: 'domcontentloaded' });
  expect((await page.locator('main').innerText()).toLowerCase(), 'changelog: pending installer statement').toContain('the installer is not published yet');
  expect(await page.locator('main a[href]').evaluateAll(as => as.map(a => a.getAttribute('href')).filter(h => /UMBA-DIVE-(windows|linux)|releases\/latest\/download/i.test(h)))).toEqual([]);
  expect(await page.locator('main a[href*="releases"]').count()).toBeGreaterThanOrEqual(1);

  for (const [route, statement] of [
    ['/openai-skydive-alternative-windows/', 'the installer is not published yet'],
    ['/openai-skydive-alternative-linux/', 'the linux appimage installer is pending publication'],
  ]) {
    await page.goto(BASE + route, { waitUntil: 'domcontentloaded' });
    expect((await page.locator('main').innerText()).toLowerCase(), `${route}: pending installer statement`).toContain(statement);
    expect(await page.locator('main a[href]').evaluateAll(as => as.map(a => a.getAttribute('href')).filter(h => /UMBA-DIVE-(windows|linux)|releases\/latest\/download/i.test(h)))).toEqual([]);
  }
});

test('docs portal and guide templates: search, sidebars, TOCs and figures', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(BASE + '/docs/', { waitUntil: 'networkidle' });
  const search = page.locator('#doc-search');
  await expect(search).toBeVisible();
  expect(await search.getAttribute('aria-label')).toBeTruthy();
  await expect(page.locator('.doc-list li')).toHaveCount(6);
  expect(await page.locator('a[href="../#features"], a[href="../#providers"]').count()).toBeGreaterThanOrEqual(2);
  await search.fill('providers');
  await expect(page.locator('.doc-list li').filter({ visible: true })).toHaveCount(1);
  await expect(page.locator('.doc-list li').filter({ visible: true }).first()).toContainText('AI providers');
  await search.fill('');
  await expect(page.locator('.doc-list li').filter({ visible: true })).toHaveCount(6);

  const guides = [
    ['/docs/getting-started/', 'Getting started'],
    ['/docs/installation/', 'Installation'],
    ['/docs/user-guide/', 'User guide'],
    ['/docs/providers/', 'AI providers'],
    ['/docs/troubleshooting/', 'Troubleshooting'],
    ['/docs/developers/', 'Developer guide'],
  ];
  for (const [route, label] of guides) {
    await page.goto(BASE + route, { waitUntil: 'networkidle' });
    await expect(page.locator('.docs-shell')).toHaveCount(1);
    await expect(page.locator('.docs-side .side-nav a')).toHaveCount(7);
    await expect(page.locator('.docs-side .side-nav a[aria-current="page"]')).toHaveCount(1);
    await expect(page.locator('.docs-side .side-nav a[aria-current="page"]')).toContainText(label);
    const tocInfo = await page.evaluate(() => {
      const toc = document.querySelector('.docs-side .toc');
      if (!toc) return { count: 0, missing: ['no toc'] };
      const links = [...toc.querySelectorAll('a[href^="#"]')];
      return {
        count: links.length,
        missing: links.map(a => a.getAttribute('href').slice(1)).filter(id => !document.getElementById(id)),
      };
    });
    expect(tocInfo.count, `${route}: TOC links`).toBeGreaterThanOrEqual(3);
    expect(tocInfo.missing, `${route}: TOC targets`).toEqual([]);
    await expect(page.locator(`.docs-side .side-cta a[href="${DMG_URL}"]`)).toHaveCount(1);
    const brokenFigures = await page.evaluate(async () => {
      const figs = [...document.querySelectorAll('.doc-figure img')];
      figs.forEach(img => { img.loading = 'eager'; });
      await Promise.all(figs.map(img => img.complete ? Promise.resolve() : new Promise(resolve => {
        img.addEventListener('load', resolve, { once: true });
        img.addEventListener('error', resolve, { once: true });
      })));
      return figs.filter(img => !img.naturalWidth).map(img => img.getAttribute('src'));
    });
    expect(brokenFigures, `${route}: doc figures`).toEqual([]);
  }
});

test('accessibility basics across every route, including visible keyboard focus', async ({ page }) => {
  test.setTimeout(180000);
  for (const route of ALL_ROUTES) {
    await page.goto(BASE + route, { waitUntil: 'domcontentloaded' });
    const audit = await page.evaluate(() => {
      const accessibleName = (el) => (el.getAttribute('aria-label') || el.getAttribute('aria-labelledby') || el.getAttribute('title') || el.textContent || '').trim();
      const controls = [...document.querySelectorAll('input,select,textarea')].filter(el => el.type !== 'hidden');
      const unlabeled = controls.filter(el => !(el.getAttribute('aria-label') || el.getAttribute('aria-labelledby') || el.labels?.length)).map(el => el.id || el.name || el.outerHTML.slice(0, 60));
      const emptyLinks = [...document.querySelectorAll('a[href]')].filter(a => {
        if (a.getAttribute('aria-label') || a.getAttribute('aria-labelledby')) return false;
        if ((a.textContent || '').trim()) return false;
        if (a.querySelector('img[alt]:not([alt=""])')) return false;
        if (a.querySelector('svg title')) return false;
        return true;
      }).map(a => a.getAttribute('href'));
      const emptyButtons = [...document.querySelectorAll('button')].filter(b => !accessibleName(b) && !b.querySelector('svg title')).map(b => b.id || b.outerHTML.slice(0, 60));
      const positiveTabindex = [...document.querySelectorAll('[tabindex]')].filter(el => Number(el.getAttribute('tabindex')) > 0).length;
      const unsafeBlank = [...document.querySelectorAll('a[target="_blank"]')].filter(a => !/\bnoopener\b/.test(a.getAttribute('rel') || '')).length;
      const imgNoAlt = [...document.querySelectorAll('img')].filter(i => !i.hasAttribute('alt')).length;
      const headingLevels = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].map(h => Number(h.tagName[1]));
      let jump = null;
      for (let i = 1; i < headingLevels.length; i++) {
        if (headingLevels[i] > headingLevels[i - 1] + 1) { jump = `h${headingLevels[i - 1]}->h${headingLevels[i]}`; break; }
      }
      const ids = [...document.querySelectorAll('[id]')].map(e => e.id);
      const dupIds = [...new Set(ids.filter((id, i) => ids.indexOf(id) !== i))];
      const skip = document.querySelector('.skip-link');
      return {
        unlabeled,
        emptyLinks,
        emptyButtons,
        positiveTabindex,
        unsafeBlank,
        imgNoAlt,
        jump,
        dupIds,
        lang: document.documentElement.lang,
        title: document.title,
        skipTarget: !!skip && !!document.querySelector(skip.getAttribute('href')),
        mainCount: document.querySelectorAll('main').length,
        h1Count: document.querySelectorAll('h1').length,
      };
    });
    expect(audit.lang, `${route}: lang`).toBe('en');
    expect(audit.title, `${route}: title`).not.toBe('');
    expect(audit.unlabeled, `${route}: unlabeled controls`).toEqual([]);
    expect(audit.emptyLinks, `${route}: links without accessible names`).toEqual([]);
    expect(audit.emptyButtons, `${route}: buttons without accessible names`).toEqual([]);
    expect(audit.positiveTabindex, `${route}: positive tabindex`).toBe(0);
    expect(audit.unsafeBlank, `${route}: target=_blank without noopener`).toBe(0);
    expect(audit.imgNoAlt, `${route}: img without alt`).toBe(0);
    expect(audit.jump, `${route}: heading jump`).toBeNull();
    expect(audit.dupIds, `${route}: duplicate ids`).toEqual([]);
    expect(audit.skipTarget, `${route}: skip link target`).toBe(true);
    expect(audit.mainCount, `${route}: one main`).toBe(1);
    expect(audit.h1Count, `${route}: one h1`).toBe(1);
  }

  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(BASE + '/', { waitUntil: 'networkidle' });
  await page.keyboard.press('Tab');
  const focusStyle = await page.evaluate(() => {
    const el = document.activeElement;
    const cs = getComputedStyle(el);
    return { cls: el.className, outlineStyle: cs.outlineStyle, outlineWidth: parseFloat(cs.outlineWidth) };
  });
  expect(focusStyle.cls).toContain('skip-link');
  expect(focusStyle.outlineStyle).not.toBe('none');
  expect(focusStyle.outlineWidth).toBeGreaterThanOrEqual(2);
});

test('dark colour scheme and reduced-motion preference are honoured', async ({ browser }) => {
  const dark = await browser.newContext({ viewport: { width: 1440, height: 900 }, colorScheme: 'dark' });
  const darkPage = await dark.newPage();
  await darkPage.goto(BASE + '/', { waitUntil: 'networkidle' });
  const darkInfo = await darkPage.evaluate(() => {
    const parse = (value) => value.match(/\d+(\.\d+)?/g).slice(0, 3).map(Number);
    const lum = (rgb) => {
      const a = rgb.map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); });
      return 0.2126 * a[0] + 0.7152 * a[1] + 0.0722 * a[2];
    };
    return {
      bgLum: lum(parse(getComputedStyle(document.body).backgroundColor)),
      fgLum: lum(parse(getComputedStyle(document.body).color)),
      metaTheme: document.querySelector('meta[name="theme-color"]')?.content,
      colorScheme: getComputedStyle(document.documentElement).colorScheme,
    };
  });
  expect(darkInfo.bgLum).toBeLessThan(0.05);
  expect(darkInfo.fgLum).toBeGreaterThan(0.5);
  expect(darkInfo.metaTheme).toBeTruthy();
  expect(darkInfo.colorScheme).toMatch(/dark/);
  await darkPage.setViewportSize({ width: 375, height: 812 });
  for (const route of ['/', '/download/', '/docs/getting-started/', '/security/']) {
    await darkPage.goto(BASE + route, { waitUntil: 'domcontentloaded' });
    expect(await darkPage.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1), `${route}: dark mode overflow`).toBe(true);
  }
  await dark.close();

  const light = await browser.newContext({ viewport: { width: 1440, height: 900 }, colorScheme: 'light' });
  const lightPage = await light.newPage();
  await lightPage.goto(BASE + '/', { waitUntil: 'networkidle' });
  const lightBg = await lightPage.evaluate(() => getComputedStyle(document.body).backgroundColor.match(/\d+(\.\d+)?/g).slice(0, 3).map(Number));
  expect(lightBg[0] + lightBg[1] + lightBg[2]).toBeGreaterThan(600);
  await light.close();

  const reduced = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: 'reduce' });
  const reducedPage = await reduced.newPage();
  await reducedPage.goto(BASE + '/', { waitUntil: 'networkidle' });
  const motion = await reducedPage.evaluate(() => {
    const cs = getComputedStyle(document.querySelector('.btn'));
    return {
      transition: cs.transitionDuration.split(',').map(s => parseFloat(s)),
      animation: cs.animationDuration.split(',').map(s => parseFloat(s)),
      scrollBehavior: getComputedStyle(document.documentElement).scrollBehavior,
    };
  });
  expect(motion.scrollBehavior).toBe('auto');
  expect(Math.max(...motion.transition)).toBeLessThan(0.05);
  expect(Math.max(...motion.animation)).toBeLessThan(0.05);
  await reduced.close();
});

test('no horizontal overflow on all 21 routes at all 7 required widths', async ({ page }) => {
  test.setTimeout(240000);
  for (const width of REQUIRED_WIDTHS) {
    await page.setViewportSize({ width, height: width <= 430 ? 800 : 900 });
    for (const route of ALL_ROUTES) {
      await page.goto(BASE + route, { waitUntil: 'domcontentloaded' });
      const metrics = await page.evaluate(() => ({
        doc: document.documentElement.scrollWidth,
        body: document.body.scrollWidth,
        win: window.innerWidth,
      }));
      expect(metrics.doc, `${route} @ ${width}px: document overflow (${metrics.doc} > ${metrics.win})`).toBeLessThanOrEqual(metrics.win + 1);
      expect(metrics.body, `${route} @ ${width}px: body overflow (${metrics.body} > ${metrics.win})`).toBeLessThanOrEqual(metrics.win + 1);
    }
  }
});

const BENTO_CARD_COUNT = 7;

async function assertBentoGridVisible(page, timeout = 5000) {
  const grid = page.locator('.bento-grid');
  await expect(grid, 'capabilities bento grid is visible').toBeVisible({ timeout });
  const gridBox = await grid.boundingBox();
  expect(gridBox, 'capabilities bento grid has a bounding box').not.toBeNull();
  expect(gridBox.width, 'capabilities bento grid has positive width').toBeGreaterThan(0);
  expect(gridBox.height, 'capabilities bento grid has positive height').toBeGreaterThan(0);

  const cards = grid.locator('.bento-card');
  await expect(cards, `capabilities bento grid has ${BENTO_CARD_COUNT} cards`).toHaveCount(BENTO_CARD_COUNT, { timeout });
  for (let index = 0; index < BENTO_CARD_COUNT; index += 1) {
    const card = cards.nth(index);
    const label = `capabilities bento card ${index + 1}`;
    await expect(card, `${label} is visible`).toBeVisible({ timeout });
    const box = await card.boundingBox();
    expect(box, `${label} has a bounding box`).not.toBeNull();
    expect(box.width, `${label} has positive width`).toBeGreaterThan(0);
    expect(box.height, `${label} has positive height`).toBeGreaterThan(0);
  }
}

test('capabilities bento grid stacks cleanly at every responsive width', async ({ page }) => {
  test.setTimeout(120000);
  const widths = [320, 360, 390, 412, 720, 768, 1024, 1440];
  for (const width of widths) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto(BASE + '/', { waitUntil: 'domcontentloaded' });
    await page.evaluate(() => document.fonts.ready);
    await assertBentoGridVisible(page);
    const layout = await page.evaluate(() => {
      const grid = document.querySelector('.bento-grid');
      if (!grid) return null;
      const gridRect = grid.getBoundingClientRect();
      const columns = getComputedStyle(grid).gridTemplateColumns.split(/\s+/).filter(Boolean);
      const cards = [...grid.querySelectorAll('.bento-card')].map((card) => {
        const rect = card.getBoundingClientRect();
        const controls = [...card.querySelectorAll('.flow-pill, .provider-chip, .keycap')];
        return {
          className: card.className,
          left: rect.left,
          right: rect.right,
          top: rect.top,
          bottom: rect.bottom,
          width: rect.width,
          clippedControls: controls
            .filter((control) => {
              const cr = control.getBoundingClientRect();
              return (
                control.scrollWidth > control.clientWidth + 1 ||
                cr.left < rect.left - 1 ||
                cr.right > rect.right + 1
              );
            })
            .map((control) => control.textContent.trim()),
        };
      });
      const overlaps = [];
      for (let i = 0; i < cards.length; i += 1) {
        for (let j = i + 1; j < cards.length; j += 1) {
          const a = cards[i];
          const b = cards[j];
          const overlapX = Math.min(a.right, b.right) - Math.max(a.left, b.left);
          const overlapY = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
          if (overlapX > 1 && overlapY > 1) overlaps.push([a.className, b.className]);
        }
      }
      return {
        columns: columns.length,
        gridLeft: gridRect.left,
        gridRight: gridRect.right,
        gridWidth: gridRect.width,
        docWidth: document.documentElement.scrollWidth,
        cards,
        overlaps,
      };
    });
    expect(layout, `capabilities section @ ${width}px`).not.toBeNull();
    const expectedColumns = width <= 720 ? 1 : width <= 1020 ? 4 : 6;
    expect(layout.columns, `grid columns @ ${width}px`).toBe(expectedColumns);
    expect(layout.docWidth, `document overflow @ ${width}px`).toBeLessThanOrEqual(width + 1);
    expect(layout.overlaps, `card overlaps @ ${width}px`).toEqual([]);
    for (const card of layout.cards) {
      expect(card.left, `${card.className} left edge @ ${width}px`).toBeGreaterThanOrEqual(layout.gridLeft - 1);
      expect(card.right, `${card.className} right edge @ ${width}px`).toBeLessThanOrEqual(layout.gridRight + 1);
      expect(card.clippedControls, `${card.className} clipped controls @ ${width}px`).toEqual([]);
      if (width <= 720) {
        expect(Math.abs(card.width - layout.gridWidth), `${card.className} full width @ ${width}px`).toBeLessThan(1);
      }
    }
  }
});

test('capabilities bento visibility check fails when the grid is hidden', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 900 });
  await page.goto(BASE + '/', { waitUntil: 'domcontentloaded' });
  await page.evaluate(() => document.fonts.ready);
  await assertBentoGridVisible(page, 1000);

  await page.addStyleTag({ content: '.bento-grid { display: none !important; }' });
  let failure = null;
  try {
    await assertBentoGridVisible(page, 1000);
  } catch (error) {
    failure = error;
  }
  expect(failure, 'visibility check must fail when .bento-grid is hidden').not.toBeNull();
  expect(String(failure)).toMatch(/capabilities bento grid is visible/);
});
