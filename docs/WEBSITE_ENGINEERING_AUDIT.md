# Website Engineering Audit — UMBA DIVE

**Repository:** `ivonexauce/UMBA-DIVE`
**Branch:** `feat/website-engineering-redesign`
**Baseline audited:** `9729b07ce8b90ae90a61f3048e6df22731ccfb81` (`rebrand/umba-dive`)
**Production URL:** https://dive.umbaconsulting.com
**Audit date:** 2026-12-22
**Scope:** the static Hostinger site in `docs/` — 21 published HTML pages, shared `style.css`, `site.js`, `.htaccess`, `robots.txt`, `sitemap.xml`, `llms.txt`, and all referenced assets.

## 1. Executive summary

The baseline site was already operational: all 21 routes returned HTTP 200, release links and security configuration were intact, and there were no console errors, duplicate IDs, missing image `alt` attributes, missing image dimensions, or horizontal overflows across the 21 routes × 7 required widths. There were **no P0 blockers** and no evidence of invented Windows or Linux downloads.

The audit found gaps concentrated in presentation, accessibility semantics and contrast, documentation wayfinding, touch-target sizing, asset strategy, and metadata consistency:

- The homepage hero used a generic browser-window frame around one static PNG instead of showing the real confirmation/popover workflow. The baseline at `9729b07` did **not** contain an oversized shield illustration; the only shield glyph was a 14px inline icon inside a floating chip. Hero imagery was nevertheless constrained and replaced with two real product screens with fixed aspect ratios.
- The v0.3.0 download was buried among six equal-weight release cards on the homepage, weakening the primary conversion path.
- There were **no skip links** and **no `id="main"`** on any page; footers used `<h4>` headings (105 instances), producing heading-level jumps on **14 of 21 routes**.
- Two baseline colour tokens failed WCAG 2.2 AA contrast: `--muted-soft` measured **3.03:1** on the light background (needs 4.5:1 for normal text), and the focus ring `#08b9ed` measured **2.14–2.29:1** on light surfaces (needs at least 3:1 for non-text UI).
- The mobile menu button was **42×42 px** on all 21 pages, below the 44×44 px touch-target standard used by this project.
- Six guide articles lacked in-page tables of contents; the docs search forced matched list items to `display:block`, overriding the list layout.
- Critical homepage imagery loaded a **917,553-byte** PNG eagerly, and only **1 of 44** images across the site was lazy-loaded.
- Metadata was inconsistent: the homepage lacked font preload and `theme-color`, Twitter images existed on only 9 of 21 pages, the About title omitted the product name, and the 404 page had no social metadata.

All findings below were addressed on `feat/website-engineering-redesign` and verified with the existing and extended automated tests plus a full visual screenshot matrix.

## 2. Severity definitions

| Level | Meaning |
|---|---|
| **P0** | Release integrity, security, routing, or data-loss blocker. Must be fixed before any merge. |
| **P1** | Major usability, accessibility, or brand/conversion defect affecting a primary journey. |
| **P2** | Noticeable responsive, performance, SEO, or consistency defect with a clear workaround. |
| **P3** | Polish or maintainability improvement. |

## 3. Baseline measurements

| Metric | Baseline `9729b07` | Current branch |
|---|---:|---:|
| Published HTML pages | 21 | 21 |
| `style.css` lines / bytes | 993 / 58,688 | 1,297 / 82,475 |
| `style.css` gzip bytes | 11,850 | 15,307 |
| Total HTML bytes (21 pages) | 260,739 | 296,765 |
| Total HTML gzip bytes | 37,715 | 43,496 |
| Console errors across 21 routes | 0 | 0 |
| Duplicate-ID routes | 0 | 0 |
| Routes with a heading-level jump | 14 | 0 |
| Routes with skip link / `<main id="main">` | 0 / 0 | 21 / 21 |
| Footer `<h4>` / `<h2>` headings | 105 / 0 | 0 / 105 |
| Header active `aria-current` pages | 3 | 9 |
| Pages with font preload / `theme-color` | 20 / 20 | 21 / 21 |
| Pages with `twitter:image` | 9 | 21 |
| Images lazy-loaded | 1 of 44 | 33 of 56 |
| Mobile menu button | 42×42 px | 44×44 px |
| Horizontal overflow, 21 routes × 7 widths | 0 | 0 |

The HTML and CSS grew because the redesign added semantic landmarks, richer components, documentation sidebars/TOCs, figures, and metadata. That growth is offset on the critical path by replacing the eagerly loaded 917 KB hero PNG with two compressed WebP screens totalling **42,880 bytes** (a 95.3% reduction for above-the-fold imagery).

## 4. Findings

### P0 — Blockers

**None found.** The following baseline facts were verified and preserved:

- DMG link: `https://github.com/ivonexauce/UMBA-DIVE/releases/download/v0.3.0/UMBA-DIVE.dmg`
- Checksums link: `https://github.com/ivonexauce/UMBA-DIVE/releases/download/v0.3.0/SHA256SUMS`
- Release notes link: `https://github.com/ivonexauce/UMBA-DIVE/releases/tag/v0.3.0`
- No `releases/latest/download` alias and no fabricated Windows/Linux installer links.
- Gatekeeper first-open instructions, SHA-256 verification commands, ad-hoc signing/not-notarized disclosure, and pending Windows/Linux status are accurate.
- `.htaccess` retains `ErrorDocument 404 /404.html` and the existing security headers/CSP.
- `docs/UMBA-DIVE.dmg` is not present in the repository or staged for commit.

### P1 — Major findings

#### AUD-01 · P1 · Hero and product visual system

**Evidence (baseline):** The homepage hero wrapped a single 1408×704 screenshot in decorative browser chrome (`.visual-window` / `.visual-toolbar`) with floating chips positioned at negative offsets (`left:-22px`, `right:-16px`). It did not show the actual confirmation and popover surfaces, and the feature area had no product imagery in the deployed `docs/` output.

**Impact:** The most important screen on the site looked like a generic template and did not demonstrate the product's core safety interaction (plan → confirm → act).

**Resolution:** New `.hero-stage` layers two real product screenshots (`umbadive-app-confirm-light.webp` and `umbadive-app-popover-dark.webp`) with fixed aspect ratios, bounded positioning, and explanatory chips. Below the fold, the required `umbadive-hero.png` and `umbadive-demo.gif` remain present and lazy-loaded, and the modes feature uses a WebP screenshot. All images retain explicit `width`/`height` attributes and meaningful alt text.

#### AUD-02 · P1 · Release and download hierarchy

**Evidence (baseline):** The homepage `#whats-new` section presented six equal `.release-card` items. The published v0.3.0 DMG was one card among six and had no direct download button inside the release section.

**Impact:** Visitors had to hunt for the only currently downloadable artifact, weakening the primary conversion path.

**Resolution:** New `.release-feature-grid` gives the v0.3.0 macOS DMG a prominent feature card with version/size/platform metadata and a direct download button, while secondary release notes remain as compact cards. The download centre uses a structured `.download-ticket`, status panel, platform grid, Gatekeeper section, checksum section, source-build section, and post-install section, preserving every required fact and URL.

#### AUD-03 · P1 · Accessibility semantics, heading hierarchy, and contrast

**Evidence (baseline):**

- 0/21 pages had a skip link or `<main id="main">`.
- All 21 pages used `<h4>` for footer column headings (105 headings), causing heading-level jumps on 14 routes when a page ended at `h2` or `h3`.
- `--muted-soft: #7e91a4` on `#f3f8fc` = **3.03:1**, failing WCAG 2.2 AA 1.4.3 (4.5:1 normal text).
- Focus ring `#08b9ed` on `#f3f8fc` = **2.14:1** and on white = **2.29:1**, failing WCAG 2.2 AA 1.4.11 (3:1 non-text contrast).
- Only 3 pages marked the active top-level navigation item with `aria-current`.

**Resolution:** Added skip links and `<main id="main">` to all 21 pages; converted footer headings to `<h2>`; set `aria-current="page"` on the active header link and docs sidebar link; changed tokens to `--muted-soft: #586d81` (**4.98:1** on `#f4f7fa`), `--link: #076e8c` (**5.40:1** on `#f4f7fa`, **5.80:1** on white), `--accent-deep: #076e8c` (**5.26:1** on `#e4f7fd`), and `--focus-ring: #087a9b` (**4.58:1** on `#f4f7fa`, **4.92:1** on white) with `#7fe4ff` on dark surfaces (**13.66:1** on `#040a12`). Automated heading-jump and contrast checks now report zero issues.

### P2 — Noticeable findings

#### AUD-04 · P2 · Documentation wayfinding and search behaviour

**Evidence (baseline):** The six documentation guides had a back link and article prose but no in-page TOC or consistent guide sidebar. `site.js` set matching `.doc-list li` items to `display:block`, overriding their list/grid layout when a search query was entered.

**Impact:** Long guides were harder to scan, and docs search results could lose their intended card layout.

**Resolution:** Added `.docs-shell` with sticky `.docs-side` guide navigation, an "On this page" `.toc` with validated anchor targets on all six guides, and a `.side-cta` download card. Fixed search filtering to reset `display` to `''` rather than `'block'`. Added `.page-layout` + `.page-rail` with page summaries and TOCs to the security and comparison/guide pages that benefit from them.

#### AUD-05 · P2 · Mobile touch target

**Evidence (baseline):** `#menu-btn` measured **42×42 px** on every route at 320/375/430/768px. (This passes WCAG 2.2 AA 2.5.8's 24×24 px minimum, but fails the project's 44×44 px usability target and Apple HIG guidance.)

**Resolution:** Enlarged the button to **44×44 px**, adjusted its top offset at desktop and ≤720px breakpoints, and added geometry tests that confirm no overlap with the brand and no overlap among desktop nav links.

#### AUD-06 · P2 · Image weight and loading strategy

**Evidence (baseline):** Only 1 image across 21 pages used `loading="lazy"`. The homepage hero eagerly loaded `umbadive-hero.png` (917,553 bytes), and the 1.32 MB demo GIF was the only lazy image. Product screenshots used for richer storytelling were not deployed in `docs/`.

**Resolution:** Created seven compressed WebP derivatives from the repository's product screenshots in `assets/`, deployed them under `docs/assets/`, and added lazy loading/async decoding below the fold while keeping the hero screens eager with `fetchpriority="high"`. See the asset table in §8.

#### AUD-07 · P2 · Metadata and SEO consistency

**Evidence (baseline):** The homepage lacked `rel="preload"` for the Geist font and `theme-color`; `twitter:image` was present on only 9 of 21 pages; `/about/` used `About UMBA Consulting Engineers` as its `<title>` and `og:title` without the product name; `/404.html` lacked Open Graph and Twitter metadata; `sitemap.xml` lastmod dates were a mix of 2026-12-15/17/20.

**Resolution:** Standardised font preload, `theme-color`, Twitter card/image, Open Graph, canonical (all non-404 pages), skip link, and `<main id="main">` across all pages. Updated the About title to include `UMBA DIVE`. Added social metadata to 404 while keeping `noindex` and root-absolute URLs. Updated all 20 sitemap `lastmod` dates to `2026-12-22`. Preserved JSON-LD on the seven comparison/guide pages that already had it.

#### AUD-08 · P2 · Container, spacing, and component consistency

**Evidence (baseline):** `.wrap` and `.wide` both resolved to 1200px; article width was 880px; spacing was largely hard-coded per selector; and sections used one-off card styles. There were no reusable spacing/container tokens for reading vs standard vs wide layouts.

**Resolution:** Introduced `--wrap: 1200px`, `--wrap-wide: 1320px`, `--wrap-reading: 760px`, a 4–96px spacing scale (`--space-1`…`--space-9`), radius/shadow/colour tokens, and reusable section components. Documentation prose and article layouts now use a 760px reading measure with a 260px rail; wide page sections can use 1320px. Desktop gutters are 32px and contract at mobile breakpoints.

### P3 — Polish findings

#### AUD-09 · P3 · Footer consistency and heading semantics

**Evidence (baseline):** Footers across all 21 pages used `<h4>` column headings, and heading levels were inconsistent with page structure.

**Resolution:** All 21 footers now share five `<h2>`-headed link columns (Product, Documentation, Compare & guides, Platforms, Company) plus the brand block, matching the header and footer consistency tests.

#### AUD-10 · P3 · 404 page utility and metadata

**Evidence (baseline):** The custom 404 page was minimal and had no Open Graph or Twitter metadata (only `noindex`).

**Resolution:** Rebuilt the 404 page with clear recovery actions (home, download, docs), preserved `noindex`, kept all URLs root-absolute so nested missing paths resolve, and added consistent social metadata. It intentionally has no canonical link or meta description.

#### AUD-11 · P3 · Sitemap freshness

**Evidence (baseline):** `sitemap.xml` had mixed lastmod dates from earlier content changes.

**Resolution:** Updated all 20 sitemap URLs to `2026-12-22`; the 404 page remains excluded. `robots.txt` and `llms.txt` were preserved.

## 5. Items verified as already sound at baseline

- All 21 routes loaded with HTTP 200 and zero console errors.
- No horizontal overflow at 320, 375, 430, 768, 1024, 1440, or 1920px.
- Exactly one `<h1>` and one `<main>` per page; no duplicate IDs.
- Every `<img>` already had `alt`, `width`, and `height` attributes.
- No stale release phrases, no `releases/latest/download` aliases, and no unsupported Windows/Linux installer links.
- `.htaccess` already had `ErrorDocument 404 /404.html` and the security headers/CSP.
- The baseline had no oversized shield illustration. The only shield glyph was a 14px inline SVG in a hero chip; the hero image itself was aspect-ratio constrained. The redesign still replaced the decorative hero framing with bounded product screens.

## 6. Route-by-route audit coverage

| Route | Baseline audit observation | Redesign outcome |
|---|---|---|
| `/` | Generic mock-browser hero; 6 equal release cards; 19,402px tall at 375px; missing font preload/theme-color | Layered real app screens, featured v0.3.0 download, bento/features/providers/privacy/platform sections, 19,098px at 375px |
| `/download/` | Status panel and platform cards already accurate; dense meta | Download ticket, status panel, platform grid, Gatekeeper/checksum/source/first-session sections; exact links preserved |
| `/docs/` | Portal list + search; search forced `display:block` | Guide cards with preserved search, fixed layout reset, related links and help CTA |
| `/docs/getting-started/` | Prose only, no TOC/sidebar | Docs shell, sidebar nav, On-this-page TOC, side CTA, figure |
| `/docs/installation/` | Prose + tables, no TOC/sidebar | Docs shell, sidebar, TOC, responsive table wrappers |
| `/docs/user-guide/` | Prose + table, no TOC/sidebar | Docs shell, sidebar, TOC, two guide figures, responsive table wrapper |
| `/docs/providers/` | Provider table/prose, no TOC/sidebar | Docs shell, sidebar, TOC, preserved provider/model tables |
| `/docs/troubleshooting/` | Prose only, no TOC/sidebar | Docs shell, sidebar, TOC, support CTA |
| `/docs/developers/` | Code-heavy prose, no TOC/sidebar | Docs shell, sidebar, TOC, scrollable code blocks |
| `/security/` | Long article, no rail, baseline missing skip/main semantics | Two-column page layout with summary rail, figure, table, disclosure sections |
| `/about/` | Title omitted product name; baseline footer h4; no skip/main semantics | Branded title, mission/product/open-source sections, link list, rail |
| `/support/` | Basic support content; no skip/main semantics | Structured support cards, bug-report checklist, links, rail |
| `/changelog/` | Release facts present; baseline footer h4; release presentation plain | Version summary, release status callout, grouped highlights, platform status, download CTA |
| `/404.html` | Root-absolute links, noindex, no social metadata | Recovery-focused layout, root-absolute links, noindex, social metadata |
| `/best-openai-skydive-alternatives/` | Long comparison page, no rail | Page layout + rail, TOC, preserved answer-first paragraph and JSON-LD |
| `/openai-skydive-alternative-france-eu/` | Long guide, no rail | Page layout + rail, TOC, preserved answer-first paragraph and JSON-LD |
| `/openai-skydive-alternative-linux/` | Long guide, no rail | Page layout + rail, TOC, preserved answer-first paragraph/JSON-LD and pending-installer statement |
| `/openai-skydive-alternative-windows/` | Long guide, no rail | Page layout + rail, TOC, preserved answer-first paragraph/JSON-LD and pending-installer statement |
| `/umbadive-vs-openai-skydive/` | Long comparison, no rail | Page layout + rail, TOC, comparison figure, preserved answer-first paragraph and JSON-LD |
| `/umbadive-vs-opensky/` | Long comparison, no rail | Page layout + rail, TOC, preserved answer-first paragraph and JSON-LD |
| `/what-leaves-your-computer/` | Long privacy guide, no rail | Page layout + rail, TOC, data-flow figure, preserved answer-first paragraph and JSON-LD |

## 7. Accessibility audit detail

| Check | Baseline | Current |
|---|---:|---:|
| Skip link to `#main` | 0/21 | 21/21 |
| `<main id="main">` | 0/21 | 21/21 |
| Heading-level jumps | 14 routes | 0 routes |
| Footer headings at `h2` | 0/21 | 21/21 |
| Active header nav `aria-current` | 3 pages | 9 pages (all applicable top-level sections) |
| Light `--muted-soft` contrast | 3.03:1 | 4.98:1 |
| Light focus ring contrast | 2.14–2.29:1 | 4.58–4.92:1 |
| Dark focus ring contrast | — | 13.66:1 on `#040a12` |
| Mobile menu target | 42×42 px | 44×44 px |
| `prefers-reduced-motion` rule | Present | Present and tested |
| `prefers-color-scheme: dark` tokens | Present | Present, tested for contrast/overflow |
| Images missing `alt` or dimensions | 0 | 0 |

Additional accessibility checks in the Playwright suite cover: labelled controls, accessible names for links/buttons, no positive `tabindex`, `rel="noopener"` on `target="_blank"`, keyboard skip-link visibility, Escape closes mobile nav and returns focus, focus moves into the opened nav, nav links close the menu, and the mobile CTA navigates to `/download/`.

## 8. Performance and asset audit

### Image optimisation

Seven repository product screenshots were converted to WebP and added under `docs/assets/`:

| Asset | Dimensions | Source PNG | WebP | Reduction |
|---|---:|---:|---:|---:|
| `umbadive-app-confirm-light.webp` | 1200×722 | 380,391 B | 15,236 B | 96.0% |
| `umbadive-app-popover-dark.webp` | 720×762 | 82,077 B | 27,644 B | 66.3% |
| `umbadive-app-states-dark.webp` | 2308×424 | 320,084 B | 36,264 B | 88.7% |
| `umbadive-app-onboarding-light.webp` | 1080×800 (cropped from 1080×1004) | 192,863 B | 28,434 B | 85.3% |
| `umbadive-feature-modes.webp` | 1600×900 | 313,181 B | 44,884 B | 85.7% |
| `umbadive-feature-how-it-works.webp` | 1600×900 | 311,002 B | 59,146 B | 81.0% |
| `umbadive-feature-compare.webp` | 1600×900 | 248,699 B | 39,956 B | 83.9% |
| **Total** | | **1,848,297 B** | **251,564 B** | **86.4% (7.35× smaller)** |

- Homepage above-the-fold screens now total **42,880 B** vs the baseline's **917,553 B** eager hero PNG.
- The required `umbadive-hero.png` (917,553 B) and `umbadive-demo.gif` (1,323,145 B) are retained and lazy-loaded below the fold.
- All images have explicit `width`/`height` attributes to prevent layout shift; below-fold images use `loading="lazy" decoding="async"`.
- Fonts remain self-hosted Geist/Geist Mono `.woff2` with `font-display: swap` and preload on every page. No external font, script, or image requests occur.
- The site remains plain static HTML/CSS/JS with no build step or framework runtime, preserving Hostinger compatibility.
- `.htaccess` is unchanged; server-level compression/cache behaviour depends on Hostinger/LiteSpeed and must be checked after deployment. The CSS/HTML gzip sizes above show the payload impact before server compression.

## 9. SEO and metadata audit

- All non-404 pages have a unique title, meta description, canonical URL, `og:type`, `og:site_name`, `og:title`, `og:description`, `og:url`, `og:image` (`https://dive.umbaconsulting.com/og.png`), `twitter:card`, and `twitter:image`.
- All 21 pages have `lang="en"`, a viewport meta without zoom restrictions, a theme colour, a font preload, and the shared stylesheet/site script.
- The 404 page has `noindex`, social metadata, and root-absolute URLs; it intentionally has no canonical or meta description.
- Structured data (`application/ld+json`) remains on the seven comparison/guide pages that had it at baseline.
- `sitemap.xml` lists the 20 indexable routes with `lastmod` `2026-12-22`; `robots.txt` references it; `llms.txt` is preserved.

## 10. Release, security, and static-hosting audit

- Verified exact v0.3.0 DMG, `SHA256SUMS`, and release-tag URLs on the homepage, download centre, docs side CTAs, and changelog where applicable.
- Verified Windows and Linux are consistently described as pending publication; no `.msi`, `.exe`, `.appimage`, or `.deb` links exist.
- Verified Gatekeeper first-open steps (`System Settings > Privacy & Security` → `Open Anyway`), the instruction not to disable Gatekeeper, and the SHA-256 verification commands.
- Verified `.htaccess` still contains `ErrorDocument 404 /404.html`, HSTS, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, and CSP with `script-src 'self'`.
- Confirmed no release workflow changes and no DMG committed.

## 11. Verification performed

- **Playwright:** `npx playwright test --config docs/playwright.config.js --reporter=line` → **24 passed (1.3m)**.
  - Existing 14 tests preserved.
  - 10 added engineering tests cover all-route metadata/fonts/console/requests, image loading/alt/dimensions including lazy images, internal links and anchor targets, header/footer consistency, mobile nav focus/touch/geometry, release/Gatekeeper/checksum/platform accuracy, docs search/sidebars/TOCs/figures, accessibility basics/focus ring, dark/reduced-motion, and 21 routes × 7 widths overflow.
- **Pytest:** `python3 -m pytest tests/test_site_facts.py tests/test_security_config.py -q` → **29 passed**.
- **Visual matrix:** 21 routes × 4 widths (375, 768, 1440, 1920) = **84 full-page screenshots**, inspected via contact sheets and detail crops; no clipped headings, broken grids, overlapping nav, or oversized imagery observed.
- **Baseline comparison script:** ran the same route audit against a detached baseline worktree at `9729b07` on port 8878 and the current site on port 8877; all numeric comparisons in this report come from those runs.
- **Contrast audit:** token pairs computed in light/dark; the only reported false positive was `.btn.nav-cta` on the dark header (`#032230` on `#08b9ed` = 7.12:1).

## 12. Limitations and residual risks

- **No deployment was performed.** Hostinger hPanel deployment and live verification are owner-only. Production is behind a browser challenge, so live screenshots/header verification were not possible locally.
- **Ad-hoc signing remains unchanged.** The v0.3.0 DMG is still ad-hoc signed and not notarized; the website copy accurately discloses this. Notarization requires Apple Developer credentials outside this website task.
- **Server compression/cache headers were not tested live.** `.htaccess` was intentionally preserved; Hostinger/LiteSpeed should be verified after deploy.
- **External links were validated structurally**, including host allowlist and exact URLs, but were not fetched over the network in the automated suite. The GitHub release links rely on the already-published v0.3.0 prerelease.
- **Browser coverage:** automated verification used system Google Chrome headless via Playwright; Safari and Firefox were not run. No axe-core/WAVE engine was installed; accessibility checks are scripted DOM/focus/contrast tests plus manual review.
- **Screenshot artifacts:** the 84-image matrix was generated locally for inspection and is not committed to the site. Existing untracked user files (`node_modules/`, `package-lock.json`, `package.json`, `qa/`, `screenshots/`, `test-results/`) were preserved and not staged.
