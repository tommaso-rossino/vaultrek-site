# dist-sito-controllo.md (T85, 23/11/2026)

There is no folder called `dist-sito`: the site is `sito-web` (source) and `sito-web/dist` (package from `tools/pack.py`). Both checks were run on both.

Added in T85: `favicon.ico` (48x48, built from favicon-48.png), `site.webmanifest`, `<link rel="icon" href="favicon.ico">` and `<link rel="manifest">` in the three home pages (en, it, es), both files in `ROOT_FILES` of `tools/pack.py`. Already present before: robots.txt, sitemap.xml (8 addresses), canonical + hreflang, favicon.svg, favicon-48.png, apple-touch-icon.png. Domain stays the placeholder `https://example.invalid` (one place: `seo.config.json`).

## pack.py
dist/ ready: 118 files, 2163 KB; links: 0 broken

## check-seo (dist)
check-seo OK: 8 indexable pages + 16 utility pages, sitemap 8 addresses, SITE_URL=https://example.invalid SITE_INDEXABLE=false, noindex on 24/24 pages, robots.txt Disallow: /

## check-sito (source, node scripts/check-sito.mjs)
check-sito OK: weight, external requests, meta tags, links, reduced motion and accessibility are all fine.
- whole site 1884.5 / 2200 KB (mobile), 1884.5 / 4000 KB (desktop)
- home (en/it/es): code 112.7 / 250 KB (desktop), images 1130 / 2000 KB, fonts 96.4 / 250 KB
- external requests: 0, broken links: 0

## check-sito (dist, --dir=dist)
check-sito OK (same message); whole site 465.1 / 4000 KB desktop.

## Big problems
None found.
