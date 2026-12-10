# sito-web: the Vaultrek site

Static site (HTML, CSS, JS, no build step for the source). Italian notes for Tommaso: `LEGGIMI.md`, `ANTEPRIMA.md`.

## Open the preview at home

```
bash sito-web/serve.sh 8800
```

Then open **http://localhost:8800/#cine** (the cinematic chapter) or scroll the home page: the chapter comes after
"A day of editing" and before the pricing. It serves the folder as it is, so every change shows after a reload.
Stop it with Ctrl-C. If the always-on preview is already running (`bash sito-web/tools/install-preview.sh`), skip the
command: http://localhost:8800 is already there. On an iPhone on the same Wi-Fi the script prints the address to use.

Address flags for the chapter (add them after `#`, join with a comma):

| Flag | What it does |
|---|---|
| `#reduced` | same as "Reduce motion": ONE frame, no pin, no reserved scroll space |
| `#slow` | pretends a 3g line: 720 files, one frame out of two |
| `#phone` | pretends a 390 px screen: 720 files |

## Cinematic chapter (T1567)

- Markup `#cine` in `index.html` (and `it/`, `es/`, written by `tools/build-lang.py`), style `css/cine.css`, glue `js/cine.js`,
  engine `js/scroll-sequence.js` (T1493, T1497, T1500).
- The chapter is a stage of `100svh` pinned for 300% of scroll while the frames play on a canvas. The scroll space is
  reserved in the CSS before anything loads, so the pin appearing moves nothing below it.
- The engine starts one screen before the chapter shows up. The preloader percentage is bytes received / bytes expected
  of the first group of frames (declared by `img/seq/manifest.json`); it never goes back and the preloader leaves
  once the first group is on the canvas.
- Light and dark follow `prefers-color-scheme` through the tokens of `css/site.css`; the stylesheet has no colour of its own.
- With reduced motion (system setting or `#reduced`) the engine downloads and draws ONE frame and creates no pin.
- The frames are the 14 phone photos of the site (`img/clip/g01-g14.webp`) until the real sequence exists. To swap them:
  put the frames in a folder, then
  `python3 -I sito-web/tools/make-sequence-manifest.py sito-web/img/seq/manifest.json "../seq/{size}/f{n}.webp" 1080=<folder> 720=<folder>`
  (frame paths in the manifest are relative to the manifest; `pack.py` copies `img/seq/manifest.json` with the photos).

## Scripts in three pieces (T1585)

Budget: **under 40 KB gzip at start, under 70 KB gzip in all** (published package, checked by `tools/peso.sh` inside `tools/premerge.sh`).

| Piece | Files | When the browser gets it |
|---|---|---|
| start (`core.js`) | GSAP, Lenis, `config.js`, `site.js`, `hero.js` | `<script src defer>` in the page |
| `near` | ScrollTrigger, `girato.js`, `story.js`, `end.js` | as soon as the page is parsed |
| `far` | `ai.js`, `giorno.js`, `scroll-sequence.js`, `cine.js` | when `#ai` is two screens away, before a link to a section below `#ai`, at the first Tab key, at once with `#snap` / `#reduced` or an address below `#ai` |

- `near` and `far` are lists of `<script data-chunk="near|far" data-src="js/...">` in `index.html`: they run nothing on
  their own, `js/site.js` (`window.VaultrekChunk(name)`) loads them in order. `tools/pack.py` makes one file per piece
  (`v/<hash>/js/core.js`, `near.js`, `far.js`).
- A new script goes in one of the lists (a scene below `#ai` in `far`), then `tools/build-lang.py` and `tools/pack.py`
  (`SCRIPTS` counts the files).
- `end.js` is in `near`, not `far`: it also drives the red progress bar of the whole page, the phone tilt of the hero
  and the store link of the hero button.

## Checks

```
python3 -I sito-web/tools/proof-cine.py     # the chapter: pages, manifest, frames, preloader, pin, reduced motion (ends with "all good")
bash sito-web/tools/check-links.sh          # every local link, section order
node --test sito-web/tools/test-scroll-sequence.js
python3 -I sito-web/tools/pack.py           # the package to publish, dist/ (see DEPLOY-CLOUDFLARE.md)
bash sito-web/tools/peso.sh                 # weight and budgets (writes PESO.md)
node sito-web/scripts/check-seo.mjs         # SEO of dist/: title, description, canonical, hreflang, Open Graph, sitemap, noindex (see SEO.md)
bash sito-web/tools/premerge.sh             # before a merge: pack.py, peso.sh --check, check-seo.mjs (ends with "PREMERGE OK")
```

The premerge fails when the JS at start (`core.js`) reaches 40 KB gzip or the three pieces together reach 70 KB gzip
(`JS_INITIAL_BUDGET_KB` and `JS_TOTAL_BUDGET_KB` in `tools/peso.py`; numbers in `prove/budget-js/dopo.md`).
