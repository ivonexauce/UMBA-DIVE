# Mobile responsive layout fix — `#features` capabilities bento grid

## Root cause

At `<= 1020px`, `.bento-card.bento-cta` receives `grid-column: span 4` (`.bento-grid` still has multiple tracks at tablet widths). At `<= 720px`, `.bento-grid` becomes one column, but the reset selector only covered:

```css
.bento-card, .bento-card.bento-wide, .bento-card.bento-tall
```

The CTA card kept `grid-column: span 4`, forcing four grid tracks in a one-column grid. The other six cards were squeezed into ~50–99px columns, words wrapped one character per line, and `overflow: hidden` clipped the text. The section grew to ~7,000px tall on mobile.

## Fix

Added `.bento-card.bento-cta` to the existing `<= 720px` reset in `docs/style.css`:

```css
.bento-card, .bento-card.bento-wide, .bento-card.bento-tall, .bento-card.bento-cta {
  grid-column: auto;
  grid-row: auto;
}
```

No other CSS rules were changed.

## Verification

Playwright regression coverage in `docs/playwright-verification.test.js` now includes the 390px viewport and checks the homepage `#features` bento grid at 320, 375, 390, 430, 768, 1024, 1440 and 1920px:

- single column at `<= 720px`, four tracks at 768px, six tracks at `>= 1024px`
- every card (including the CTA) fits its column and the viewport
- no clipped text or card scroll overflow
- no overlapping cards
- CTA is present and document/body widths stay within the viewport

### Before / after metrics (`#features`)

| Viewport | Before grid | After grid | Before min card | After card width | Before clipped text | After clipped text | Before section height | After section height |
|---|---|---|---|---|---|---|---|---|
| 320px | 4 tracks | 1 track | 50px | 288px | 5 | 0 | 7001.0px | 2513.5px |
| 375px | 4 tracks | 1 track | 50px | 343px | 5 | 0 | 6978.1px | 2333.7px |
| 390px | 4 tracks | 1 track | 50px | 358px | 5 | 0 | 6978.1px | 2310.8px |
| 430px | 4 tracks | 1 track | 50px | 390px | 5 | 0 | 6978.1px | 2276.2px |
| 768px | 4 tracks | 4 tracks | 345px | unchanged | 0 | 0 | 1707.7px | 1707.7px |
| 1024px | 6 tracks | 6 tracks | 310.7px | unchanged | 0 | 0 | 1158.7px | 1158.7px |
| 1440px | 6 tracks | 6 tracks | 369.3px | unchanged | 0 | 0 | 1161.2px | 1161.2px |
| 1920px | 6 tracks | 6 tracks | 369.3px | unchanged | 0 | 0 | 1161.2px | 1161.2px |

Desktop/tablet geometry at 768, 1024, 1440 and 1920px is identical before and after, and stabilized full-page homepage screenshots are pixel-identical.

## Screenshots

- `before-mobile-390.png` / `after-mobile-390.png` — 390px viewport at the `#features` section
- `before-mobile-390-full.png` / `after-mobile-390-full.png` — full `#features` section at 390px
- `before-mobile-320.png` / `after-mobile-320.png` through `before-mobile-430.png` / `after-mobile-430.png` — all mobile widths
- `after-desktop-768.png`, `after-desktop-1024.png`, `after-desktop-1440.png`, `after-desktop-1920.png` — desktop/tablet regression captures

## Local checks run

- Playwright suite: `25 passed (1.4m)` from `docs/playwright.config.js` against local static server
- Playwright focused bento regression: passed at all 8 widths
- Broader route/viewport audit: 168 route/viewport checks across 21 routes and 8 widths, 0 failures (no horizontal overflow, clipped text, broken image scaling, card overflow or console/page errors)
- Python site facts / CI gate checks: passed
- Static site has no production build step; `docs/` is served directly
