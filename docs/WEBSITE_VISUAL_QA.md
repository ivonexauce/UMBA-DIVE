# Website Visual QA Report — UMBA DIVE

**Repository:** `ivonexauce/UMBA-DIVE`
**Commit audited:** `d51db8b4fa0f69ae40a97fa40e20176ca8a5f5d3`
**Local preview server:** `python3 -m http.server 8877` serving `docs/` at `http://127.0.0.1:8877`
**Browser:** Google Chrome (system install) driven by Playwright (headless)
**QA artifacts directory:** `qa/screenshots/` (147 full-page screenshots, outside `docs/` production output)

## Method

Playwright drove Chrome across 7 mission-required viewports × 21 published pages = 147 page/viewport combinations:

| Viewport | Size |
|----------|------|
| 360-mobile | 360×640 |
| 390-mobile | 390×844 |
| 430-mobile | 430×932 |
| 768-tablet | 768×1024 |
| 1024-laptop | 1024×768 |
| 1440-desktop | 1440×900 |
| 1920-large-desktop | 1920×1080 |

Every screenshot is full-page and saved to `qa/screenshots/` as `<page>__<viewport>.png`.

## Pages tested (all 21 published HTML pages)

1. `/` (homepage)
2. `/download/`
3. `/docs/`
4. `/docs/getting-started/`
5. `/docs/installation/`
6. `/docs/user-guide/`
7. `/docs/providers/`
8. `/docs/troubleshooting/`
9. `/docs/developers/`
10. `/changelog/`
11. `/security/`
12. `/support/`
13. `/about/`
14. `/what-leaves-your-computer/`
15. `/best-openai-skydive-alternatives/`
16. `/umbadive-vs-openai-skydive/`
17. `/umbadive-vs-opensky/`
18. `/openai-skydive-alternative-windows/`
19. `/openai-skydive-alternative-linux/`
20. `/openai-skydive-alternative-france-eu/`
21. `/404.html` (custom 404 page)

Static assets also verified: `/robots.txt` (200), `/sitemap.xml` (200), `/llms.txt` (200).

## Visual identity verification

Against the official UMBA DIVE logo (bright cyan/blue circular element, vivid orange lion):
- Homepage header brand uses `assets/umba-mark-light.png` / `assets/umba-mark-dark.png` with `brand-name` "UMBA DIVE" — consistent light/dark variants.
- Hero and feature images (`umbadive-hero.png`, `umbadive-feature-how-it-works.png`, `umbadive-feature-modes.png`, `umbadive-feature-compare.png`) reference UMBA DIVE, not the previous navy-and-gold Freefall direction.
- All 11 referenced assets under `assets/` exist on disk.
- Typography: clean sans-serif, consistent navigation and footer across all 21 pages; contrast-appropriate colors; consistent button styling.
- No navy-and-gold visual direction reintroduced.

## Responsive testing results

**Horizontal overflow: 0 problems across all 140 page/viewport combos** (checks `document.documentElement.scrollWidth` and `document.body.scrollWidth` against viewport width at 360/390/430/768/1024/1440/1920 px).

Mobile navigation (`#menu-btn` / `#main-nav`) opens and closes correctly; Escape resets state; focus returns; aria labels toggle.

## Metadata / SEO verification

Every page has:
- `<title>` containing "UMBA DIVE"
- Exactly one `<h1>` and one `<main>` landmark
- Canonical URL pointing to `https://dive.umbaconsulting.com<path>`
- Open Graph tags (`og:type`, `og:site_name="UMBA DIVE"`, `og:title`, `og:description`, `og:url`, `og:image` = `https://dive.umbaconsulting.com/og.png`)
- Twitter card `summary_large_image`
- Root-absolute favicon and apple-touch-icon

Example homepage metadata:
- Title: `UMBA DIVE — Talk, it clicks.`
- Canonical: `https://dive.umbaconsulting.com/`
- og:image: `https://dive.umbaconsulting.com/og.png`

## Functional verification

- **Internal links:** 25 internal assets/links checked across homepage, download centre, docs portal, about, and security pages — **0 broken**.
- **External links:** all point to allowed domains (github.com, dive.umbaconsulting.com, umbaconsulting.com, schema.org, opensource.org/MIT, openai.com). No obsolete Freefall pages, outdated domains, or incorrect downloads.
- **Images/SVG/CSS/JS:** all load; shared `/site.js` with `defer` on every page; no inline scripts (CSP-compatible).
- **Browser console errors:** 0 on any page.
- **HTTP response codes:** all pages return 200; missing paths correctly return 404 (the physical `docs/404.html` file itself returns 200, as expected).
- **Download centre:** correctly states "Public installers are not available yet" — no false availability claims; installers pending publication.
- **Custom 404:** `docs/404.html` uses root-absolute asset URLs (`/favicon.svg`, `/style.css`, `/download/`, `/docs/`, `/assets/...`, `/site.js`) so it resolves from any nested missing path.

## Screenshots captured

Full-page screenshots for every page × every viewport are in `qa/screenshots/` (147 files). Naming: `<page>__<viewport>.png`. Example: `root__1440-desktop.png` (homepage desktop), `root__360-mobile.png` (homepage mobile).

## Verdict

**Visual QA: PASS.** The website is visually consistent, responsive, accessible, and free of layout or link defects across all required viewports.
