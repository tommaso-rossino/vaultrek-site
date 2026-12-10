# Weight of the home page (sito-web/)

Measured on 09/12/2026 by `bash sito-web/tools/peso.sh`. Do not edit by hand: run the script again.
Text files: raw, gzip -9 and brotli -q 11 (Cloudflare serves brotli). Fonts (woff2) and photos (webp) are already compressed: same number in the three columns.

## Whole page, by type

| Type | Files | Raw | gzip | brotli |
|---|---|---|---|---|
| HTML (`index.html`) | 1 | 36.3 KB | 10.0 KB | 8.5 KB |
| CSS (`css/`) | 8 | 65.5 KB | 22.7 KB | 19.4 KB |
| JS libraries (GSAP, ScrollTrigger, Lenis) | 3 | 133.6 KB | 50.6 KB | 45.9 KB |
| JS ours (`js/*.js`) | 10 | 111.5 KB | 40.6 KB | 35.0 KB |
| **JS total** | 13 | 245.1 KB | 91.2 KB | 80.9 KB |
| JS at start (`<script src>`: libraries + config, site, hero) | 5 | 112.2 KB | 41.4 KB | 37.1 KB |
| JS chunk `near` (after the page is parsed) | 4 | 89.0 KB | 34.0 KB | 30.2 KB |
| JS chunk `far` (when `#ai` is near) | 4 | 43.9 KB | 15.8 KB | 13.6 KB |
| Fonts (woff2) | 3 | 96.4 KB | 96.4 KB | 96.4 KB |
| **Photos total** | 52 | 527.8 KB | 527.8 KB | 527.8 KB |
| **Whole page** | 77 | 971.1 KB | 748.1 KB | 733.0 KB |

## Photos

| Group | Files | Weight | When it loads |
|---|---|---|---|
| `g01` (first photo in the phone) | 1 | 16.2 KB | at once, preloaded, `fetchpriority=high` |
| `m` (timeline thumbnails, 84x150) | 14 | 29.4 KB | at once (first screen) |
| `g` (phone photos, 480x854), all 14 | 14 | 370.1 KB | `g02`-`g14` after the `load` event (hero and story); the row of `#ai` is lazy |
| `q` (tiles of `#ai`, 200x200) | 23 | 116.4 KB | lazy: 1000 px before `#ai` reaches the screen |
| `img/ultra/` (photo inside the word ULTRA) | 1 | 11.9 KB | with the page (SVG image) |
| **Total** | **52** | **527.8 KB** | |

## First screen (requested before the `load` event)

HTML + CSS + JS (start + `near`) + 3 fonts + `g01` + the 14 thumbnails: **250.1 KB gzip, 237.2 KB brotli** (raw 445.1 KB).

## Languages (`/`, `/it/`, `/es/`)

The three home pages share every css, js, font and photo file (one copy, cached once): only the HTML differs.

| Page | HTML raw | HTML gzip | HTML brotli | First screen (brotli) |
|---|---|---|---|---|
| `index.html` (en) | 36.3 KB | 10.0 KB | 8.5 KB | 237.2 KB |
| `it/index.html` | 34.5 KB | 10.1 KB | 8.7 KB | 237.4 KB |
| `es/index.html` | 34.7 KB | 10.2 KB | 8.6 KB | 237.2 KB |

## Published package (`dist/`, made by `tools/pack.py`)

| Type | Files | Raw | gzip | brotli |
|---|---|---|---|---|
| HTML (`index.html`, en) | 1 | 33.7 KB | 9.6 KB | 8.2 KB |
| HTML (`it/index.html`) | 1 | 34.5 KB | 10.2 KB | 8.8 KB |
| HTML (`es/index.html`) | 1 | 34.6 KB | 10.2 KB | 8.7 KB |
| CSS (one file) | 2 | 64.9 KB | 15.7 KB | 13.9 KB |
| JS (libraries + ours, minified) | 3 | 181.8 KB | 68.5 KB | 62.0 KB |
| JS `core.js` (at start: GSAP, Lenis, config, site, hero) | 1 | 97.6 KB | 35.6 KB | 32.2 KB |
| JS `near.js` (after the page is parsed: ScrollTrigger, girato, story, end) | 1 | 65.9 KB | 26.0 KB | 23.4 KB |
| JS `far.js` (when `#ai` is near: ai, giorno, scroll-sequence, cine) | 1 | 18.3 KB | 7.0 KB | 6.4 KB |

## A day of editing (`#day`, T1537-T1539)

What the section adds to the page. Source files as they are (not minified): the published package adds less.

| Part | Files | Raw | gzip | brotli |
|---|---|---|---|---|
| CSS (`css/giorno.css`) | 1 | 12.6 KB | 4.2 KB | 3.6 KB |
| JS (`js/giorno.js`) | 1 | 10.5 KB | 3.7 KB | 3.2 KB |
| **JS + CSS** | 2 | 23.0 KB | 7.9 KB | 6.8 KB |
| HTML (`<section id="day">` of `index.html`) | 1 | 6.0 KB | 1.7 KB | 1.4 KB |

No photo, no video, no font of its own: the clips and the sunset are CSS gradients. Remote resources: none.

## Budget

| Budget | Result | |
|---|---|---|
| `#day` JS + CSS <= 30 KB more (brotli, no video, no remote resource) | 6.8 KB brotli, 7.9 KB gzip | ok |
| Photos <= 650 KB | 527.8 KB | ok |
| JS at start < 40 KB gzip (published package) | 35.6 KB gzip, 32.2 KB brotli | ok |
| JS total < 70 KB gzip (published package) | 68.5 KB gzip, 62.0 KB brotli | ok |
| First screen <= 300 KB (brotli), en | 237.2 KB | ok |
| First screen <= 300 KB (brotli), it | 237.4 KB | ok |
| First screen <= 300 KB (brotli), es | 237.2 KB | ok |

- If the photos go over the budget: lower `QUALITY` in `tools/make-webp.py` (never the pixel sizes), then run this script again.
- Only the 16 face-free photos of `design/sito-animato/ORIGINE-IMMAGINI.md` are allowed (51 files in `img/clip/`: same photos in 3 sizes).
- `<link rel=preload>` is only on the title font (Archivo Black) and on `g01`.
- Not counted: `og/og-home.png` and the icons (not loaded by the page itself), the legal pages.
