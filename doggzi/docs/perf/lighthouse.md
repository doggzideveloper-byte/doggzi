# Lighthouse: apps/web speed pass (Nov 2026)

Lighthouse mobile (simulated slow 4G + 4x CPU), cold load, 3 runs per page through the docker-compose gateway
(production nginx build), median by performance score. First visit, so the cookie banner shows. A local run is good
for before/after comparison; field numbers on the real server will differ.

| Page | Performance | All runs | FCP | LCP | TBT | CLS | Transfer (KiB) |
|---|---|---|---|---|---|---|---|
| `/` | **94 → 96** | 93, 94, 96 → 94, 96, 97 | 1.5 s → 1.5 s | 2.4 s → 2.1 s | 200 ms → 180 ms | 0 → 0 | 214 → 227 |
| `/services` | **93 → 95** | 92, 93, 96 → 95, 95, 96 | 2.2 s → 2.1 s | 2.7 s → 2.7 s | 80 ms → 60 ms | 0 → 0 | 277 → 224 |
| `/marketplace` | **88 → 94** | 87, 88, 94 → 92, 94, 94 | 2.4 s → 1.9 s | 2.9 s → 2.7 s | 210 ms → 120 ms | 0 → 0 | 294 → 230 |

Raw medians: `lighthouse-before.json`, `lighthouse-after.json`.

## What changed
- **Fonts:** Atma 700 has no ₹ glyph in any subset, yet every price downloaded its Bengali and Latin-ext files
  (~60 KB) before falling back. U+20B9 is now left out of those two ranges; rendering is identical.
  Font files are served with a one-year immutable cache (they never change under the same name).
- **Below the fold:** `content-visibility: auto` (`.dz-defer`, `.dz-defer-card` in packages/ui global.css) on the
  Services and Marketplace sections after the first screen, product cards and the footer body, so the browser skips
  their layout and paint until they come near the screen.
- **Service animations:** each ServiceScene builds its SVG and animations only within 400 px of the viewport.
- **Code splitting:** booking, checkout, product and filter drawers load in their own chunks once the page is idle;
  the dev-only Tweaks panel and the cookie banner load after first paint.
- **Marketplace grid:** renders as an interruptible (time-sliced) update instead of one long task.

## Already in place (checked, unchanged)
Route-level code splitting; self-hosted, preloaded fonts with `font-display: swap`; images in WebP with width/height
and `loading="lazy"` offscreen (all Lighthouse image audits at 100); nginx gzip, `/assets/*` one year immutable,
`index.html` and SPA routes `no-cache`.

## Remaining Lighthouse notes (not fixed)
- `unused-javascript` (~30 KB): React, React Query and the page-transition engine in the main bundle.
- `color-contrast`, `label-content-name-mismatch`: accessibility items, not speed; worth a separate pass.
- `robots-txt`: there is no robots.txt yet.
