# Production Deployment Visual Regression Investigation — UMBA DIVE

- **Live website:** https://dive.umbaconsulting.com/
- **Repository:** `ivonexauce/UMBA-DIVE`
- **Investigation date:** 2026-12-22
- **Branch:** `fix/stale-css-cache-busting` (PR #13, open against `rebrand/umba-dive`)
- **Status:** Root cause identified, fix implemented and verified locally; **not merged or deployed** — owner review, merge and deployment required.

## 1. Exact root cause

This was **not a design, build, asset or deployment-directory difference**. The live origin was serving the approved HTML, CSS, JavaScript, fonts and product images correctly.

The failure was **stale cached CSS in the visitor's browser/CDN**:

- `style.css` and `site.js` were referenced with fixed, unversioned URLs on all 21 pages.
- Hostinger serves static files with `Cache-Control: public, max-age=604800` (**7 days**), so a returning visitor's browser does not revalidate `style.css` during that window.
- HTML is served dynamically (`x-hcdn-cache-status: DYNAMIC`), so the browser received the **new HTML** immediately after the 2026-12-22 deploy while continuing to apply an **older cached stylesheet** from a previous design (the pre-PR #7 light design, matching `e7a73f5:docs/style.css`).
- The new HTML depends on new classes (`.hero-stage`, `.stage-chip svg`, `.skip-link`, `.hero-facts`, etc.) that did not exist in the cached stylesheet. Without those rules:
  - the hero fell back to the old centered, light layout;
  - the skip link was always visible;
  - hero metadata spans concatenated inline;
  - inline SVG icons had no width constraint, so the shield icon expanded to **716×716 px**;
  - the layered hero screenshots rendered as large unconstrained images.

This is why the site looked correct in the coding browser (fresh cache) and in a clean browser, but broken in the owner's browser (cached old stylesheet). The same failure would affect any returning visitor who had visited before the deploy.

## 2. Phase 1 — Source of truth

| Item | Verified value |
|---|---|
| Investigation branch | `feat/website-engineering-redesign` @ `43c6db2e985b032834981448bc238c54bb4761ad` (PR #12, merged) |
| Tested / approved commit | `43c6db2e985b032834981448bc238c54bb4761ad` |
| Production content | **Byte-identical to `43c6db2`** for all 21 HTML pages, `style.css` and `site.js`; tree-identical to `rebrand/umba-dive` @ `f37dfc5` |
| Deployment timestamp | `Tue, 22 Dec 2026 13:18:22 GMT` (from live `Last-Modified`) |
| Canonical branch | `rebrand/umba-dive` @ `f37dfc55e197983588aba3891c37db41ca840aab` — PR #12 squash-merged at `2026-12-22T13:11:42Z`, tree identical to `43c6db2` |
| Fix branch | `fix/stale-css-cache-busting` — PR #13, **open, not merged or deployed** |
| `main` | `97bdffc764100834fa61bcadc671f95a2fdd89cc` (unchanged) |
| Build command | **None** — plain static HTML/CSS/JS; no build step |
| Build output directory | `docs/` |
| Uploaded to Hostinger `public_html` | Contents of `docs/`: 21 HTML pages, `style.css`, `site.js`, `.htaccess`, `robots.txt`, `sitemap.xml`, `llms.txt`, and `assets/` (fonts, WebP, PNG, SVG, favicons) |

Because Hostinger exposes file content rather than Git metadata, the production commit was established by byte-comparing every route and asset against `43c6db2`. PR #12 was squash-merged into `rebrand/umba-dive` as `f37dfc5` at `2026-12-22T13:11:42Z` (tree-identical to `43c6db2`); the production upload at `13:18:22 GMT` therefore matches the canonical branch tree.

### Live vs tested build comparison

| Asset class | Result |
|---|---|
| HTML pages | **21/21 byte-identical** to `43c6db2` (`/`, `/download/`, `/docs/`, all 6 docs guides, `/security/`, `/about/`, `/support/`, `/changelog/`, 7 comparison/guide pages, `/404.html`) |
| `style.css` | **82,475 bytes, byte-identical** (same SHA-256, 540 CSS rules parsed in Chrome) |
| `site.js` | **2,627 bytes, byte-identical** |
| Fonts (4 WOFF2) | **4/4 byte-identical** |
| Product WebPs (7) | **7/7 byte-identical** |
| SVG assets | Byte-identical |
| PNG assets (logo/mark/hero) | Bytes differ, **pixels identical** — Hostinger CDN losslessly recompresses PNGs (for example `umbadive-hero.png` 917,553 → 697,647 bytes, `umba-mark-light.png` 68,935 → 68,853 bytes; PIL pixel comparison returned no differences) |

At the time of investigation and after the fix was committed, live still served the pre-fix HTML (without `?v=` query strings). The cache-busting fix described below is on PR #13 but **not yet merged or uploaded**.

## 3. Phase 2 — Screenshot comparison

### Method

- Browser: system Google Chrome headless via Playwright, device scale factor 1.
- Fresh browser contexts (no cache) for both live and local production build.
- Viewports: **390, 430, 768, 1440 and 1920 px** wide.
- Compared: hero, product screenshots, typography, spacing, backgrounds/gradients, responsive layout, console and network.

### Fresh-browser live vs local build

A clean browser loading the live Hostinger site renders **the approved design** and matches the local approved build:

- 5/5 widths: HTTP 200, no horizontal overflow, no console errors, no failed requests, no 4xx/5xx responses.
- 7/7 images load after scrolling (including lazy images); 1 `<h1>`, 1 `<main>`; Geist and Geist Mono loaded.
- Top-viewport pixel comparison: layout, typography, spacing, backgrounds and hero screenshots match. Residual differences are limited to:
  - logo PNG anti-aliasing of **max 2/255** across 199 pixels at 1920/1440/768/390 (Hostinger CDN lossless PNG recompression);
  - minor async image decode/resampling differences in the hero screenshot at 430 px (max 16/255 across 132 pixels);
  - full-page differences from the animated demo GIF being captured on a different frame.
- No structural, color, font, asset or layout difference was found.

### Reproducing the owner's screenshots

The owner's screenshots show a white 60 px header, cyan accent, centered 56 px hero, visible “Skip to content”, concatenated hero facts, “Listening · ‘Find Jev in Directory’”, and a giant navy shield icon. Rendering the **new HTML** with the older **`e7a73f5:docs/style.css`** stylesheet (13,520 bytes, pre-PR #7 light design) reproduced all of those symptoms:

| Measurement | Stale cached CSS (`e7a73f5`) | Approved build |
|---|---:|---:|
| Header background | `rgb(255, 255, 255)` | dark translucent navy |
| Header height | 60 px | 72 px |
| Accent | `rgb(8, 185, 237)` (old cyan button) | current cyan CTA |
| Hero alignment | centered | two-column editorial |
| Hero H1 | 56 px | 64–76 px responsive |
| `.skip-link` | static (always visible) | fixed, off-screen until focused |
| Shield SVG | **716×716 px** | 16 px icon |
| `.hero-stage` | 1,602 px tall unconstrained stack | 560×500 px at 1920 |

The owner's browser appears to be at ~125% zoom/display scaling, which scales the same 60 px header and 56 px hero to the sizes in the attached screenshots. The reproduction is saved at:

- `../reports/production-visual-regression/before-cached-css-1920-top.png`
- `../reports/production-visual-regression/before-cached-css-1920-shield.png`

### Before / after evidence

| State | Screenshot |
|---|---|
| Before — new HTML + old cached CSS (reproduced failure) | `../reports/production-visual-regression/before-cached-css-1920-top.png`, `../reports/production-visual-regression/before-cached-css-1920-shield.png` |
| After — fixed build, 1920 px | `../reports/production-visual-regression/after-fixed-local-1920-top.png` |
| After — fixed build with old CSS still cached at unversioned URL (simulation) | `../reports/production-visual-regression/after-fixed-stale-cache-sim-1920-top.png` |
| Live fresh browser — 390 px | `../reports/production-visual-regression/live-fresh-390-top.png` |
| Live fresh browser — 430 px | `../reports/production-visual-regression/live-fresh-430-top.png` |
| Live fresh browser — 768 px | `../reports/production-visual-regression/live-fresh-768-top.png` |
| Live fresh browser — 1440 px | `../reports/production-visual-regression/live-fresh-1440-top.png` |
| Live fresh browser — 1920 px | `../reports/production-visual-regression/live-fresh-1920-top.png` |

The two “after” 1920 screenshots are byte-identical (same SHA-256), proving the versioned URL loads the correct stylesheet even when the old URL is still cached.

## 4. Phase 3 — Investigation results

| Check | Result |
|---|---|
| Missing CSS/JS files | **None** — all 200, correct bytes |
| Incorrect asset paths | **None** |
| Stale HTML | **None** — 21/21 routes byte-identical to `43c6db2` |
| Stale hashed assets | **Root cause** — `style.css`/`site.js` are unversioned; browser holds old CSS for up to 7 days |
| Browser / CDN caching | `style.css` and `site.js`: `Cache-Control: public, max-age=604800`, `Expires` +7 days. HTML: `x-hcdn-cache-status: DYNAMIC` (not cached). Hostinger CDN keys on the query string (probe: unique `?cb=` request was a separate MISS/HIT pair), so versioned URLs bypass stale entries. |
| Hostinger image optimisation | Lossless PNG recompression only; WebPs/fonts byte-identical; pixels of PNGs identical |
| CSS minification / build differences | None — no build step, live CSS byte-identical |
| Deployment directory | Correct — site root serves `docs/` |
| Old files in `public_html` | No stale referenced files found; all fetched assets match the approved build |
| Font loading / layout shift | Fonts byte-identical, preloaded, Geist + Geist Mono loaded; no layout shift observed |
| Console errors / failed requests | 0 console errors, 0 failed requests, 0 4xx/5xx across all five widths |

## 5. Phase 4 — Fix implemented

No design, branding, copy or product images were changed.

### 1. Cache-busted asset URLs on all 21 pages

Every page now references content-hash versioned URLs:

- `style.css?v=5576966e887b` — first 12 hex of SHA-256 of `docs/style.css` (`5576966e887b31e4784ffbe6d3ed8f22cecd2e304340fc2f485dd8563abdf2d0`)
- `site.js?v=4ed594530ac4` — first 12 hex of SHA-256 of `docs/site.js` (`4ed594530ac4f8905d3af7c19ddcd6a30208f9af4f1b9819bfc2676bae6c6a63`)

The new HTML requests a URL that has never been cached, forcing an immediate fresh CSS/JS fetch for every returning visitor and every CDN edge. The old `style.css` cache entry is never requested by the new HTML.

### 2. HTML revalidation header

`docs/.htaccess` now adds:

```apache
<FilesMatch "\.html$">
  Header set Cache-Control "no-cache, must-revalidate"
</FilesMatch>
```

This makes HTML revalidate so pages pick up future version bumps immediately. Existing routing and security headers were preserved.

### 3. Tests and deployment runbook

- Added `tests/test_site_facts.py::test_static_asset_urls_are_cache_busted_to_current_content` — fails if any page's `?v=` does not match the current CSS/JS content hash.
- Added `.gitattributes` (`docs/style.css text eol=lf`, `docs/site.js text eol=lf`) and `test_static_assets_keep_lf_line_endings` so Windows checkouts keep LF bytes and compute the same SHA-256 versions as macOS/Linux.
- Updated `tests/test_site_facts.py::test_download_link_targets_exist` to strip cache-bust query strings before resolving local targets.
- Updated `tests/test_security_config.py` 404 root-absolute assertions to accept `?v=` and added an assertion for the HTML `Cache-Control` header.
- Updated `docs/HOSTINGER_DEPLOYMENT.md` with the cache-busting procedure, CDN purge steps, post-deploy verification commands and troubleshooting.

### 4. Verification of the fix

- Hostinger CDN probe confirmed query strings are part of the cache key.
- Live versioned URLs already return the current files even before the new HTML is uploaded:
  - `https://dive.umbaconsulting.com/style.css?v=5576966e887b` → 200, bytes match local `docs/style.css`
  - `https://dive.umbaconsulting.com/site.js?v=4ed594530ac4` → 200, bytes match local `docs/site.js`
- Simulated returning-visitor test: served the fixed HTML while intercepting `/style.css` (unversioned) with the old `e7a73f5` stylesheet. The page requested only `style.css?v=5576966e887b`, rendered the approved design, had **zero oversized SVGs**, `.skip-link` fixed, and `.hero-stage` 560×500 px. Screenshot is byte-identical to the fixed local build.

## 6. Phase 5 — Verification results

### Automated tests

| Command | Result |
|---|---|
| `python3 -m pytest tests/test_site_facts.py tests/test_security_config.py -o addopts='' -q` | **31 passed in 0.76s** |
| `npx playwright test --config docs/playwright.config.js --reporter=line` | **24 passed (1.1m)** |

### Live fresh-browser verification (before owner deployment of the fix)

| Width | Status | Overflow | Images loaded | Console errors | Failed requests | Bad responses | H1 / Main |
|---:|---:|---|---:|---:|---:|---:|---|
| 390 | 200 | none | 7/7 | 0 | 0 | 0 | 1 / 1 |
| 430 | 200 | none | 7/7 | 0 | 0 | 0 | 1 / 1 |
| 768 | 200 | none | 7/7 | 0 | 0 | 0 | 1 / 1 |
| 1440 | 200 | none | 7/7 | 0 | 0 | 0 | 1 / 1 |
| 1920 | 200 | none | 7/7 | 0 | 0 | 0 | 1 / 1 |

### Local fixed build verification

- Same five widths captured and compared with live fresh renders; layout/typography/spacing/backgrounds match.
- Playwright suite confirms all routes, links, download/release facts, mobile navigation, images, fonts, accessibility basics, dark mode, reduced motion and overflow at 320/375/430/768/1024/1440/1920.

### Post-deploy verification (owner action required)

The fix is **not yet live**; the live site still serves the pre-fix HTML. After uploading and purging the CDN, verify:

```bash
curl -s https://dive.umbaconsulting.com/ | grep -o 'style.css?v=[0-9a-f]*'
# expected: style.css?v=5576966e887b

curl -s https://dive.umbaconsulting.com/ | grep -o 'site.js?v=[0-9a-f]*'
# expected: site.js?v=4ed594530ac4

curl -sI https://dive.umbaconsulting.com/ | grep -i cache-control
# expected (if Hostinger honours .htaccess): cache-control: no-cache, must-revalidate

curl -s https://dive.umbaconsulting.com/style.css?v=5576966e887b | shasum -a 256
# expected: 5576966e887b31e4784ffbe6d3ed8f22cecd2e304340fc2f485dd8563abdf2d0
```

Then open a private window (or hard-refresh once with `Cmd+Shift+R`) and check the homepage and subpages at 390, 430, 768, 1440 and 1920 px.

## 7. Files changed for this fix

- `.gitattributes`: pins `docs/style.css` and `docs/site.js` to LF so raw-byte hashes match on Windows, macOS and Linux.
- `docs/*.html` (all 21 pages): versioned `style.css` and `site.js` URLs.
- `docs/.htaccess`: HTML revalidation header.
- `docs/HOSTINGER_DEPLOYMENT.md`: cache-busting, CDN purge and troubleshooting runbook.
- `tests/test_site_facts.py`, `tests/test_security_config.py`: regression coverage.
- `reports/production-visual-regression/`: before/after and live verification screenshots.
- `docs/PRODUCTION_VISUAL_REGRESSION_REPORT.md`: this report.

`docs/style.css`, `docs/site.js`, product images, fonts, branding, copy and the release workflow were **not modified**.

## 8. Manual deployment instructions (owner)

Do not deploy from `main`. Recommended order:

1. **Merge PR #13** (`fix/stale-css-cache-busting` → `rebrand/umba-dive`) so the fix is on the canonical branch. PR #12 is already merged as `f37dfc5`; production is traceable to `rebrand/umba-dive`.
2. In Hostinger hPanel, open the website/subdomain for `dive.umbaconsulting.com`.
3. Upload the **entire contents of `docs/`** to `public_html` (or the subdomain document root), **overwriting existing files**. Include hidden `.htaccess`, all HTML pages, `style.css`, `site.js`, `robots.txt`, `sitemap.xml`, `llms.txt` and the complete `assets/` directory. Do not upload `docs/UMBA-DIVE.dmg` (it is not in the repository).
4. **Purge Hostinger CDN cache:** hPanel → Websites → Manage → Performance → CDN → Purge/Clear cache. If LiteSpeed Cache is enabled, purge it too.
5. Hard-refresh the owner's browser once (`Cmd+Shift+R`) to clear any pre-deploy cached HTML. New HTML bypasses old CSS/JS caches automatically via `?v=`.
6. Run the post-deploy verification commands in §6 and check the site in a private window at 390, 430, 768, 1440 and 1920 px.
7. Confirm `/download/`, `/docs/`, `/changelog/`, `/security/`, `/about/`, `/support/`, a comparison page and the custom 404 all render with the dark editorial hero and normal-sized icons.

## 9. Limitations and residual risks

- **The fix has not been deployed.** Live currently still serves the pre-fix HTML; clean browsers already look correct, but returning visitors with old CSS need the new HTML + `?v=` URLs. Owner merge, upload and CDN purge are required.
- **PR #12 was merged externally during the investigation.** It was open when the audit began and squash-merged as `f37dfc5` at `2026-12-22T13:11:42Z`; the live upload at `13:18:22 GMT` matches that tree. This agent did not merge it. The cache-busting fix is PR #13, left open for owner review.
- **`.htaccess` HTML cache header may be overridden by Hostinger CDN.** The versioned URLs are the primary fix and do not depend on the header.
- **Future CSS/JS changes require a version bump.** The new pytest test fails if any page's `?v=` does not match the current file hash; the update snippet is in `docs/HOSTINGER_DEPLOYMENT.md`.
- **Hostinger PNG recompression is lossless** (pixel-identical), but byte hashes of PNGs differ from the repository copies; do not use raw PNG byte hashes to verify deployment.
- **Browser coverage:** verification used system Chrome headless. The owner's browser cache was the trigger; after deployment, verify in the owner's actual browser/profile as well.
