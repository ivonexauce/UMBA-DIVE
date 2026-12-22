# Website Redesign Report — UMBA DIVE

**Repository:** `ivonexauce/UMBA-DIVE`
**Branch:** `feat/website-engineering-redesign`
**Baseline:** `9729b07ce8b90ae90a61f3048e6df22731ccfb81` (`rebrand/umba-dive`)
**Base for review:** `rebrand/umba-dive` — **not merged, not deployed**
**Date:** 2026-12-22

## 1. Objective and outcome

The goal was a premium, international desktop-software website for UMBA DIVE that preserves the brand, release facts, Hostinger static architecture, and every existing route while fixing the engineering and design issues documented in `docs/WEBSITE_ENGINEERING_AUDIT.md`.

Delivered on the branch:

- A rewritten design system in `docs/style.css` with brand tokens, light/dark schemes, self-hosted Geist typography, container tokens, spacing scale, focus styles, reduced-motion support, and reusable components.
- All 21 HTML pages migrated to the new system with consistent metadata, header/footer, skip link, `<main id="main">`, active navigation states, and five-column footers.
- A product-led homepage hero showing real confirmation and popover screens, clear explanation of what UMBA DIVE is, supported platforms, model/provider flexibility, privacy/local-first positioning, and prominent download/docs actions.
- Rebuilt download, documentation portal, six guide articles, security, about, support, changelog, 404, and seven comparison/guide pages.
- Seven compressed WebP product screenshots added under `docs/assets/` (251,564 bytes total vs 1,848,297 bytes of source PNGs).
- Extended Playwright verification from 14 to 24 tests.
- No changes to release workflows, `.htaccess` routing/security rules, or the published DMG; `docs/UMBA-DIVE.dmg` was not committed.

## 2. Design direction

The visual direction is a restrained, premium desktop-software editorial system rather than a generic AI landing page:

- **Brand preserved:** Dive Cyan `#08B9ED` as the primary accent, Lion Orange `#F45B36` as the secondary accent, deep navy surfaces, and light neutral backgrounds. The original UMBA mark/logo assets remain in use.
- **Typography:** self-hosted Geist and Geist Mono (latin and latin-ext WOFF2), with monospace labels for metadata, version tags, and technical details. No external font requests.
- **Surfaces:** white/soft-neutral cards with fine borders and layered shadows in light mode; deep navy `#060e18`/`#0d1b2a` surfaces in dark mode via `prefers-color-scheme`.
- **Composition:** editorial subpage headers with a subtle grid pattern, generous but controlled section rhythm, dark feature bands for contrast, and product screenshots presented as real app surfaces rather than decorative mockups.
- **Interaction:** visible focus rings, hover elevation limited to a 1px lift, reduced-motion support, and consistent button hierarchy (primary cyan CTA, secondary surface, ghost).

## 3. Design system and tokens

### Containers

| Token | Value | Use |
|---|---:|---|
| `--wrap` | `1200px` | Standard page sections and subpage headers |
| `--wrap-wide` | `1320px` | Wide layouts via `.wide` |
| `--wrap-reading` | `760px` | Documentation prose, docs shell main column, article rail layout |

Desktop `.wrap` padding is 32px per side, reducing at mobile breakpoints. Documentation uses a 220px sidebar + 760px reading column (`.docs-shell`) or 760px content + 260px rail (`.page-layout`). Article pages without a rail cap at 780px; about/support pages cap at 1040px.

### Tokens added

- Spacing scale: `--space-1` 4px through `--space-9` 96px, plus `--section-y: clamp(64px, 7vw, 96px)`.
- Radii: `--radius-sm` 10px, `--radius` 14px, `--radius-lg` 20px.
- Shadows: `--shadow-sm`, `--shadow-md`, `--shadow-lg`.
- Brand and semantic colour tokens for light and dark schemes, including warning/success states, code surfaces, borders, links, and focus rings.
- Contrast-corrected light tokens: `--muted-soft: #586d81`, `--accent-deep: #076e8c`, `--link: #076e8c`, `--focus-ring: #087a9b`; dark focus ring `#7fe4ff`.

### Breakpoints

`1080px`, `1020px`, `860px` (matching `site.js`'s `matchMedia('(min-width: 861px)')`), `720px`, and `420px`. The mobile navigation opens below 861px; desktop navigation is shown at 861px and above.

## 4. Reusable components

- **Header/nav:** `.top`, `.wrap.nav-wrap`, `.brand`, `#menu-btn`, `#main-nav`, `.nav-gh`, `.btn.nav-cta`; `aria-current="page"` on the active top-level section.
- **Heroes:** `.hero.hero-premium` with `.hero-stage`, `.stage-back`, `.stage-front`, `.stage-chip`, `.stage-caption`; `.hero.hero-subpage` with `.hero-subpage.is-center` for 404.
- **Release:** `.release-strip`, `.release-feature-grid`, `.release-feature`, `.release-card`, `.release-tag`, `.release-meta`.
- **Product showcase/steps:** `.showcase`, `.showcase-head`, `.showcase-frame`, `.showcase-caption`; `.steps-cards`, `.steps-note`.
- **Features/providers/privacy/platforms:** `.bento-grid` / `.bento-card`, `.provider-chips` / `.provider-chip`, `.privacy-grid` / `.privacy-panel`, `.platform-grid` / `.platform-card` / `.platform-top` / `.platform-status`.
- **Documentation:** `.docs-shell`, `.docs-side`, `.side-label`, `.side-nav`, `.side-cta`, `.toc`, `.docs-article`, `.doc-figure`, `.doc-list`, `.docs-home-grid`.
- **Editorial/rail layouts:** `.page-layout`, `.page-main`, `.page-rail`, `.rail-card`, `.rail-list`, `.rail-facts`, `.rail-cta`, `.verdict`, `.note`, `.related-grid`, `.links`.
- **Downloads:** `.download-hero-grid`, `.download-ticket`, `.download-status`, `.status-panel`, `.status-icon`, `.download-step-card`, `.gatekeeper-note`, `.integrity-grid`, `.platform-grid`.
- **Footer:** five `.foot-col` columns with `<h2>` headings plus `.footer-brand`, `.footer-badges`, `.footer-legal`, `.copy`, `.attrib`.
- **Focus/skip:** `.skip-link`, global `:focus-visible` outline, light-on-dark overrides for header/hero/dark bands/footer.

## 5. Page-by-page changes

| Route | Changes |
|---|---|
| `/` | Rebuilt hero with product screens and clear positioning; featured v0.3.0 release card with direct DMG download; product showcase; demo GIF section; four-step how-it-works; bento feature grid; modes section using `umbadive-feature-modes.webp`; providers table/chips; privacy band; platform cards; docs preview; final CTA; five-column footer. Required `umbadive-hero.png` and `umbadive-demo.gif` retained and lazy-loaded. |
| `/download/` | Rebuilt as a structured download centre: download ticket, available-now status panel, macOS/Windows/Linux platform grid, Gatekeeper first-open section, SHA-256 verification section, source-build section, first-session section, and help CTA. Exact DMG, `SHA256SUMS`, and release-tag links preserved. Added onboarding figure using `umbadive-app-onboarding-light.webp`. |
| `/docs/` | Portal with guide cards, fixed client-side search behaviour, related links, and help CTA. |
| `/docs/getting-started/` | Docs shell, sidebar navigation, On-this-page TOC, side download CTA, figure, and preserved guide content. |
| `/docs/installation/` | Docs shell, sidebar, TOC, responsive tables, preserved macOS/Windows/Linux install instructions and permission/security facts. |
| `/docs/user-guide/` | Docs shell, sidebar, TOC, two guide figures, preserved usage and safety content. |
| `/docs/providers/` | Docs shell, sidebar, TOC, preserved provider/model tables and configuration guidance. |
| `/docs/troubleshooting/` | Docs shell, sidebar, TOC, preserved troubleshooting content, support CTA. |
| `/docs/developers/` | Docs shell, sidebar, TOC, scrollable code blocks, preserved developer instructions. |
| `/security/` | Page layout with summary rail, figure, permission table, data-flow sections, signing limitations, responsible disclosure, and link to the detailed privacy guide. |
| `/about/` | Title updated to `About UMBA Consulting Engineers — UMBA DIVE`; structured product objectives, open-source foundations, independent maintenance, and links sections with rail. |
| `/support/` | Support cards for documentation, bug reports, feature requests, and contributing; bug-report checklist; links and rail. |
| `/changelog/` | Release status callout, v0.3.0 highlights, platform status, download CTA, and preserved `the installer is not published yet` wording. |
| `/404.html` | Recovery-focused 404 with home/download/docs actions; `noindex`; all URLs root-absolute; consistent social metadata. |
| `/best-openai-skydive-alternatives/` | Page layout + rail + TOC; preserved answer-first paragraph, comparison content, and JSON-LD. |
| `/openai-skydive-alternative-france-eu/` | Page layout + rail + TOC; preserved answer-first paragraph, EU/France guidance, and JSON-LD. |
| `/openai-skydive-alternative-linux/` | Page layout + rail + TOC; preserved answer-first paragraph, JSON-LD, and `the Linux AppImage installer is pending publication` wording. |
| `/openai-skydive-alternative-windows/` | Page layout + rail + TOC; preserved answer-first paragraph, JSON-LD, and `the installer is not published yet` wording. |
| `/umbadive-vs-openai-skydive/` | Page layout + rail + TOC + comparison figure; preserved comparison content, answer-first paragraph, and JSON-LD. |
| `/umbadive-vs-opensky/` | Page layout + rail + TOC; preserved comparison content, answer-first paragraph, and JSON-LD. |
| `/what-leaves-your-computer/` | Page layout + rail + TOC + data-flow figure; preserved privacy explanation, answer-first paragraph, and JSON-LD. |

## 6. Global changes across all 21 pages

- Added `<link rel="preload">` for Geist latin WOFF2 and `<meta name="theme-color" content="#040b14">`.
- Added skip link (`<a class="skip-link" href="#main">Skip to content</a>`) and `<main id="main">`.
- Added `aria-current="page"` on the active header item for `/download/`, all `/docs/` routes, and `/changelog/`; docs sidebar marks the current guide.
- Normalized header and footer across all routes; footer column headings changed from `<h4>` to `<h2>`.
- Added Twitter card/image metadata and completed Open Graph metadata where missing; 404 retains `noindex` and root-absolute URLs.
- Updated `docs/sitemap.xml` `lastmod` values to `2026-12-22` for all 20 indexable URLs.
- Fixed `docs/site.js` search filtering to reset list-item display to `''` instead of forcing `block`.
- Added new WebP assets and explicit image dimensions/alt text/loading attributes.

## 7. Responsive behaviour

- Verified at 320, 375, 430, 768, 1024, 1440, and 1920px across all 21 routes: **0 horizontal overflow issues**.
- Mobile navigation opens below 861px, moves focus into the nav, closes on Escape with focus returned to the menu button, closes on link click, outside click, and desktop breakpoint change. Touch targets for all 7 nav links and the menu button are at least 44×44 px.
- Header geometry tests confirm the brand does not overlap the menu button at 320/375/430/768px and desktop nav links do not overlap at 1440px.
- Tables use horizontal scroll wrappers where needed; long code blocks and checksum strings scroll or wrap inside their containers.
- Visual inspection covered 21 routes × 4 widths (375/768/1440/1920), 84 full-page captures, including the new docs TOCs, dark-mode pages, 404, and long comparison pages.

## 8. Accessibility implementation

- Semantic landmarks: one `<main id="main">`, header/nav/footer landmarks, skip link, labelled nav and controls.
- Heading hierarchy: one `<h1>` per page, no skipped levels, footer `<h2>` columns.
- Keyboard: visible focus ring, skip link visible on first Tab, mobile nav focus management and Escape return, no positive `tabindex`.
- Contrast: light `--muted-soft` 4.98:1, `--link` 5.40–5.80:1, `--accent-deep` 5.26:1, `--focus-ring` 4.58–4.92:1; dark focus ring 13.66:1 on navy. Button colours override article link colours so labels stay readable.
- Images: every image has `alt`, `width`, and `height`; decorative marks use empty alt.
- Motion: `prefers-reduced-motion: reduce` disables smooth scrolling and reduces animation/transition durations; verified in Playwright.
- Colour scheme: `prefers-color-scheme: dark` variables tested for dark background/light text and overflow on representative routes.

## 9. Performance and asset optimisation

- Converted seven source PNGs from the repository's `assets/` into WebP files in `docs/assets/`:

| Deployed asset | Dimensions | WebP bytes | Source PNG bytes |
|---|---:|---:|---:|
| `umbadive-app-confirm-light.webp` | 1200×722 | 15,236 | 380,391 |
| `umbadive-app-popover-dark.webp` | 720×762 | 27,644 | 82,077 |
| `umbadive-app-states-dark.webp` | 2308×424 | 36,264 | 320,084 |
| `umbadive-app-onboarding-light.webp` | 1080×800 | 28,434 | 192,863 |
| `umbadive-feature-modes.webp` | 1600×900 | 44,884 | 313,181 |
| `umbadive-feature-how-it-works.webp` | 1600×900 | 59,146 | 311,002 |
| `umbadive-feature-compare.webp` | 1600×900 | 39,956 | 248,699 |
| **Total** | | **251,564** | **1,848,297** |

- Above-the-fold homepage hero screens are 42,880 bytes total vs the baseline 917,553-byte eager hero PNG.
- Required `umbadive-hero.png` and `umbadive-demo.gif` remain in use; both are below the fold and lazy-loaded with `decoding="async"`.
- Lazy loading increased from 1 image to 33 images; every image has explicit dimensions.
- Self-hosted fonts with preload and `font-display: swap`; no third-party scripts/fonts/images; no build framework added.
- Static Hostinger deployment model preserved: plain HTML/CSS/JS and existing `.htaccess`.
- Trade-off disclosed: uncompressed CSS grew 58,688 → 82,475 bytes (gzip 11,850 → 15,307) and HTML grew 260,739 → 296,765 bytes (gzip 37,715 → 43,496) due to richer components and semantics. Critical hero imagery savings far outweigh this on the homepage.

## 10. Release and content integrity

Verified unchanged and accurate:

- DMG: `https://github.com/ivonexauce/UMBA-DIVE/releases/download/v0.3.0/UMBA-DIVE.dmg`
- Checksums: `https://github.com/ivonexauce/UMBA-DIVE/releases/download/v0.3.0/SHA256SUMS`
- Release: `https://github.com/ivonexauce/UMBA-DIVE/releases/tag/v0.3.0`
- v0.3.0 macOS DMG is ad-hoc signed with hardened runtime and **not notarized**; Gatekeeper first-open approval in System Settings > Privacy & Security is documented, with explicit advice not to disable Gatekeeper.
- SHA-256 verification commands (`shasum -a 256 -c SHA256SUMS --ignore-missing` and `sha256sum -c SHA256SUMS --ignore-missing`) remain on the download page.
- Windows and Linux installers are consistently marked pending publication; no Windows/Linux installer URLs were invented.
- `releases/latest/download` is not used anywhere.
- Required stale-fact tests, answer-first comparison paragraphs, changelog wording, and `llms.txt` assertions pass.
- `docs/UMBA-DIVE.dmg` is not committed; release workflow files were not edited.

## 11. Verification results

### Automated tests

| Command | Result |
|---|---|
| `npx playwright test --config docs/playwright.config.js --reporter=line` | **24 passed (1.3m)** |
| `python3 -m pytest tests/test_site_facts.py tests/test_security_config.py -q` | **29 passed** |

The 14 existing Playwright tests were preserved. The 10 added tests cover:

1. All routes load cleanly: metadata, fonts, console, resources, semantics.
2. All images load with alt text and dimensions, including lazy images.
3. All internal links and anchor targets resolve; external links are trusted.
4. Header/footer navigation, active states, and logos are consistent on every route.
5. Mobile navigation: focus management, touch targets, and no header overlap.
6. Release links, Gatekeeper steps, checksums, and platform status are accurate.
7. Docs portal and guide templates: search, sidebars, TOCs, and figures.
8. Accessibility basics across every route, including visible keyboard focus.
9. Dark colour scheme and reduced-motion preference are honoured.
10. No horizontal overflow on all 21 routes at all 7 required widths.

### Visual verification

- 21 routes × 4 widths (375, 768, 1440, 1920) = 84 full-page screenshots generated against the local static server and inspected via contact sheets and detail crops.
- Baseline screenshots and a detached baseline worktree audit were used for before/after comparison.
- No clipped headings, overlapping navigation, off-screen buttons, broken grids, oversized images, or blank lazy images were observed.

### Static checks

- Baseline and current route audits compared all 21 routes: 0 console errors, 0 duplicate IDs, 0 heading jumps, 0 missing image alt/dimensions.
- Contrast token audit completed for light and dark schemes; remaining script false positive was `.btn.nav-cta` on dark header (actual 7.12:1).

## 12. Deployment and review notes

- **Do not merge automatically.** Branch is intended for review against `rebrand/umba-dive`.
- **Do not deploy from this branch automatically.** Hostinger deployment is owner-only; follow `docs/HOSTINGER_DEPLOYMENT.md` after review and merge.
- After deployment, verify live HTTPS/security headers, Hostinger compression/cache behaviour, and the `ErrorDocument 404` handling on a nested missing path.
- Historical reports in `docs/` (`WEBSITE_VISUAL_QA.md`, `FINAL_RELEASE_APPROVAL_REPORT.md`, `FINAL_WEBSITE_AUDIT.md`, `README_AUDIT.md`, `PRODUCTION_DEPLOYMENT_REPORT.md`) were left untouched.
- Untracked user files (`node_modules/`, `package-lock.json`, `package.json`, `qa/`, `screenshots/`, `test-results/`) were not staged.

## 13. Known limitations

- Production Hostinger deployment and live verification were not performed (owner-only, and production is behind a browser challenge).
- DMG remains ad-hoc signed and not notarized; Apple Developer notarization is outside this website task.
- Automated browser verification ran in system Google Chrome headless; Safari/Firefox and real assistive technologies were not tested.
- External release URLs were validated structurally and via exact-string/allowlist tests, not by live network downloads.
- No axe-core/WAVE engine was installed; accessibility verification is scripted DOM/focus/contrast testing plus manual visual review.
- The 84-screenshot matrix was generated locally for inspection and is not part of the committed site.
