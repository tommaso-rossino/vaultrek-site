#!/usr/bin/env python3
"""Measures the weight of the home page and writes PESO.md (T1451). Run it through tools/peso.sh.

Counts what the home page downloads: index.html, the css, the js (libraries and ours), the fonts and the photos.
Text files are measured raw, with gzip -9 and with brotli -q 11 (what Cloudflare serves); fonts and webp are
already compressed, so their transfer weight is the file size. If dist/ exists (tools/pack.py) the published
bundles are measured too. Exit 1 when a budget is broken.
With --check (used by tools/premerge.sh) it prints only the budget table and does not rewrite PESO.md.
"""
import datetime
import gzip
import os
import re
import subprocess
import sys

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
IMG_BUDGET_KB = 650
# T1585 (replaces the 55 KB brotli of T1451): gzip, measured on the published package when dist/ exists
JS_INITIAL_BUDGET_KB = 40  # what the page runs before anything else: core.js (GSAP, Lenis, config, site, hero)
JS_TOTAL_BUDGET_KB = 70  # core.js + near.js + far.js
CHUNKS = ["near", "far"]  # <script data-chunk data-src> lists, loaded by js/site.js after the page (T1585)
FIRST_BUDGET_KB = 300  # first screen, marketing/site/PUBBLICAZIONE-SITO.md 3.2
LANG_PAGES = ["it", "es"]  # written by tools/build-lang.py (T1455)
DAY_BUDGET_KB = 30  # T1539: "A day of editing" may add at most 30 KB of JS + CSS


def brotli(data):
    res = subprocess.run(["brotli", "-q", "11", "-c"], input=data, capture_output=True, check=True)
    return len(res.stdout)


def measure(paths, text):
    raw = gz = br = 0
    for path in paths:
        data = open(path, "rb").read()
        raw += len(data)
        gz += len(gzip.compress(data, 9)) if text else len(data)
        br += brotli(data) if text else len(data)
    return raw, gz, br


def kb(n):
    return "%.1f KB" % (n / 1024)


def row(label, files, sizes):
    return "| %s | %d | %s | %s | %s |" % (label, files, kb(sizes[0]), kb(sizes[1]), kb(sizes[2]))


def add(*sizes):
    return tuple(sum(s[i] for s in sizes) for i in range(3))


def site(*parts):
    return os.path.join(SITE, *parts)


def main():
    html = open(site("index.html"), encoding="utf-8").read()
    css = [site(p) for p in re.findall(r'<link rel="stylesheet" href="([^"]+)"', html)]
    core = [site(p) for p in re.findall(r'<script src="([^"]+)"', html)]
    chunked = {c: [site(p) for p in re.findall(r'<script data-chunk="%s" data-src="([^"]+)"' % c, html)] for c in CHUNKS}
    scripts = core + [p for c in CHUNKS for p in chunked[c]]
    vendor = [p for p in scripts if os.sep + "vendor" + os.sep in p]
    ours = [p for p in scripts if p not in vendor]
    fonts = sorted(site("fonts", f) for f in os.listdir(site("fonts")) if f.endswith(".woff2"))
    clip = sorted(os.listdir(site("img", "clip")))
    group = lambda letter: [site("img", "clip", f) for f in clip if f.startswith(letter)]
    ultra = [site("img", "ultra", f) for f in sorted(os.listdir(site("img", "ultra")))]
    s_html = measure([site("index.html")], True)
    s_css = measure(css, True)
    s_vendor = measure(vendor, True)
    s_ours = measure(ours, True)
    s_js = add(s_vendor, s_ours)
    s_fonts = measure(fonts, False)
    s_g, s_m, s_q, s_u = (measure(group("g"), False), measure(group("m"), False), measure(group("q"), False), measure(ultra, False))
    s_img = add(s_g, s_m, s_q, s_u)
    n_img = len(clip) + len(ultra)
    total = add(s_html, s_css, s_js, s_fonts, s_img)
    # first screen: everything that is requested before the load event ("far" waits for the scroll, T1585)
    s_first_img = add(measure([site("img", "clip", "g01.webp")], False), s_m)
    s_first_js = measure(core + chunked["near"], True)
    first = add(s_html, s_css, s_first_js, s_fonts, s_first_img)

    lines = [
        "# Weight of the home page (sito-web/)",
        "",
        "Measured on %s by `bash sito-web/tools/peso.sh`. Do not edit by hand: run the script again." % datetime.date.today().strftime("%d/%m/%Y"),
        "Text files: raw, gzip -9 and brotli -q 11 (Cloudflare serves brotli). Fonts (woff2) and photos (webp) are already compressed: same number in the three columns.",
        "",
        "## Whole page, by type",
        "",
        "| Type | Files | Raw | gzip | brotli |",
        "|---|---|---|---|---|",
        row("HTML (`index.html`)", 1, s_html),
        row("CSS (`css/`)", len(css), s_css),
        row("JS libraries (GSAP, ScrollTrigger, Lenis)", len(vendor), s_vendor),
        row("JS ours (`js/*.js`)", len(ours), s_ours),
        row("**JS total**", len(scripts), s_js),
        row("JS at start (`<script src>`: libraries + config, site, hero)", len(core), measure(core, True)),
        row("JS chunk `near` (after the page is parsed)", len(chunked["near"]), measure(chunked["near"], True)),
        row("JS chunk `far` (when `#ai` is near)", len(chunked["far"]), measure(chunked["far"], True)),
        row("Fonts (woff2)", len(fonts), s_fonts),
        row("**Photos total**", n_img, s_img),
        row("**Whole page**", 1 + len(css) + len(scripts) + len(fonts) + n_img, total),
        "",
        "## Photos",
        "",
        "| Group | Files | Weight | When it loads |",
        "|---|---|---|---|",
        "| `g01` (first photo in the phone) | 1 | %s | at once, preloaded, `fetchpriority=high` |" % kb(os.path.getsize(site("img", "clip", "g01.webp"))),
        "| `m` (timeline thumbnails, 84x150) | %d | %s | at once (first screen) |" % (len(group("m")), kb(s_m[0])),
        "| `g` (phone photos, 480x854), all 14 | %d | %s | `g02`-`g14` after the `load` event (hero and story); the row of `#ai` is lazy |" % (len(group("g")), kb(s_g[0])),
        "| `q` (tiles of `#ai`, 200x200) | %d | %s | lazy: 1000 px before `#ai` reaches the screen |" % (len(group("q")), kb(s_q[0])),
        "| `img/ultra/` (photo inside the word ULTRA) | %d | %s | with the page (SVG image) |" % (len(ultra), kb(s_u[0])),
        "| **Total** | **%d** | **%s** | |" % (n_img, kb(s_img[0])),
        "",
        "## First screen (requested before the `load` event)",
        "",
        "HTML + CSS + JS (start + `near`) + 3 fonts + `g01` + the %d thumbnails: **%s gzip, %s brotli** (raw %s)." % (len(group("m")), kb(first[1]), kb(first[2]), kb(first[0])),
        "",
    ]

    # languages (T1455): /it/ and /es/ load the same css, js, fonts and photos; only the HTML file changes
    first_by_lang = [("en", first)]
    lines += [
        "## Languages (`/`, `/it/`, `/es/`)",
        "",
        "The three home pages share every css, js, font and photo file (one copy, cached once): only the HTML differs.",
        "",
        "| Page | HTML raw | HTML gzip | HTML brotli | First screen (brotli) |",
        "|---|---|---|---|---|",
        "| `index.html` (en) | %s | %s | %s | %s |" % (kb(s_html[0]), kb(s_html[1]), kb(s_html[2]), kb(first[2])),
    ]
    for code in LANG_PAGES:
        page = site(code, "index.html")
        if not os.path.exists(page):
            sys.exit("%s/index.html is missing: run tools/build-lang.py first" % code)
        s_page = measure([page], True)
        first_page = add(s_page, s_css, s_first_js, s_fonts, s_first_img)
        first_by_lang.append((code, first_page))
        lines.append("| `%s/index.html` | %s | %s | %s | %s |" % (code, kb(s_page[0]), kb(s_page[1]), kb(s_page[2]), kb(first_page[2])))
    lines.append("")

    dist = site("dist")
    s_dist_js = s_dist_core = None
    if os.path.isdir(dist):
        found = {"css": [], "js": []}
        for folder, _, files in os.walk(os.path.join(dist, "v")):
            for name in files:
                ext = name.rsplit(".", 1)[-1]
                if ext in found:
                    found[ext].append(os.path.join(folder, name))
        s_dist_js = measure(sorted(found["js"]), True)
        by_chunk = {os.path.basename(p)[:-3]: measure([p], True) for p in found["js"]}
        if sorted(by_chunk) != sorted(["core"] + CHUNKS):
            sys.exit("dist/ does not hold core.js, near.js and far.js: run tools/pack.py again")
        s_dist_core = by_chunk["core"]
        s_dist_css = measure(sorted(found["css"]), True)
        s_dist_html = measure([os.path.join(dist, "index.html")], True)
        lines += [
            "## Published package (`dist/`, made by `tools/pack.py`)",
            "",
            "| Type | Files | Raw | gzip | brotli |",
            "|---|---|---|---|---|",
            row("HTML (`index.html`, en)", 1, s_dist_html),
        ] + [row("HTML (`%s/index.html`)" % code, 1, measure([os.path.join(dist, code, "index.html")], True))
             for code in LANG_PAGES if os.path.exists(os.path.join(dist, code, "index.html"))] + [
            row("CSS (one file)", len(found["css"]), s_dist_css),
            row("JS (libraries + ours, minified)", len(found["js"]), s_dist_js),
            row("JS `core.js` (at start: GSAP, Lenis, config, site, hero)", 1, by_chunk["core"]),
            row("JS `near.js` (after the page is parsed: ScrollTrigger, girato, story, end)", 1, by_chunk["near"]),
            row("JS `far.js` (when `#ai` is near: ai, giorno, scroll-sequence, cine)", 1, by_chunk["far"]),
            "",
        ]

    # "A day of editing" (#day, T1537-T1539): its own css and js, and its part of index.html.
    # Source files, not minified: an upper bound of what the section adds to the published package.
    day_css, day_js = [site("css", "giorno.css")], [site("js", "giorno.js")]
    day_html = re.search(r'<section id="day".*?</section>', html, re.S).group(0).encode("utf-8")
    s_day_css, s_day_js = measure(day_css, True), measure(day_js, True)
    s_day_html = (len(day_html), len(gzip.compress(day_html, 9)), brotli(day_html))
    s_day_code = add(s_day_css, s_day_js)
    day_text = day_html.decode("utf-8") + "".join(open(p, encoding="utf-8").read() for p in day_css + day_js)
    day_remote = sorted(set(re.findall(r'(?:src|href)=["\']?(https?://[^"\'\s>]+)|url\(["\']?(https?://[^)"\']+)', day_text)))
    day_video = re.findall(r'<video|\.(?:mp4|webm|mov)\b', day_text)
    lines += [
        "## A day of editing (`#day`, T1537-T1539)",
        "",
        "What the section adds to the page. Source files as they are (not minified): the published package adds less.",
        "",
        "| Part | Files | Raw | gzip | brotli |",
        "|---|---|---|---|---|",
        row("CSS (`css/giorno.css`)", 1, s_day_css),
        row("JS (`js/giorno.js`)", 1, s_day_js),
        row("**JS + CSS**", 2, s_day_code),
        row("HTML (`<section id=\"day\">` of `index.html`)", 1, s_day_html),
        "",
        "No photo, no video, no font of its own: the clips and the sunset are CSS gradients. Remote resources: %s." % (len(day_remote) or "none"),
        "",
    ]

    js_final, js_start = (s_dist_js, s_dist_core) if s_dist_js else (s_js, measure(core, True))
    js_where = "published package" if s_dist_js else "source files, not minified"
    checks = [
        ("`#day` JS + CSS <= %d KB more (brotli, no video, no remote resource)" % DAY_BUDGET_KB,
         s_day_code[2] <= DAY_BUDGET_KB * 1024 and not day_remote and not day_video, "%s brotli, %s gzip" % (kb(s_day_code[2]), kb(s_day_code[1]))),
        ("Photos <= %d KB" % IMG_BUDGET_KB, s_img[0] <= IMG_BUDGET_KB * 1024, kb(s_img[0])),
        ("JS at start < %d KB gzip (%s)" % (JS_INITIAL_BUDGET_KB, js_where), js_start[1] < JS_INITIAL_BUDGET_KB * 1024, "%s gzip, %s brotli" % (kb(js_start[1]), kb(js_start[2]))),
        ("JS total < %d KB gzip (%s)" % (JS_TOTAL_BUDGET_KB, js_where), js_final[1] < JS_TOTAL_BUDGET_KB * 1024, "%s gzip, %s brotli" % (kb(js_final[1]), kb(js_final[2]))),
    ]
    checks += [("First screen <= %d KB (brotli), %s" % (FIRST_BUDGET_KB, code), sizes[2] <= FIRST_BUDGET_KB * 1024, kb(sizes[2]))
               for code, sizes in first_by_lang]
    lines += ["## Budget", "", "| Budget | Result | |", "|---|---|---|"]
    lines += ["| %s | %s | %s |" % (name, value, "ok" if ok else "**OVER**") for name, ok, value in checks]
    lines += [
        "",
        "- If the photos go over the budget: lower `QUALITY` in `tools/make-webp.py` (never the pixel sizes), then run this script again.",
        "- Only the 16 face-free photos of `design/sito-animato/ORIGINE-IMMAGINI.md` are allowed (51 files in `img/clip/`: same photos in 3 sizes).",
        "- `<link rel=preload>` is only on the title font (Archivo Black) and on `g01`.",
        "- Not counted: `og/og-home.png` and the icons (not loaded by the page itself), the legal pages.",
        "",
    ]
    if "--check" in sys.argv[1:]:
        # tools/premerge.sh (T1587): only the budget table, PESO.md stays as it is
        print("\n".join(lines[lines.index("## Budget"):]))
    else:
        with open(site("PESO.md"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
        print("\n".join(lines))
    sys.exit(0 if all(ok for _, ok, _ in checks) else 1)


if __name__ == "__main__":
    main()
