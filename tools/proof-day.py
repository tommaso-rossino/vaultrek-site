#!/usr/bin/env python3
"""Closing proof of "A day of editing" (#day, T1539, part 3 of 3), written to prove/8-giorno/ as day-*.png + day-check.json.

Adapted from tools/proof-ai.py. The chapter is one sticky screen scrubbed by the scroll, 7 screen-hundredths of scroll
for each of its 100 positions (js/giorno.js), so a position is also the percentage of the chapter.
Photos: 0 / 25 / 50 / 75 / 100 % at 390x844 and 1440x900, dark and light (the same moments as the prototype photos
design/sito-animato/giorno-di-montaggio/foto/prova-390-*.png), plus the reduced-motion page (the five still blocks).
Checks, on /, /it/ and /es/, with motion and with reduced motion:
- the h2 of the section is there; one .skip paragraph holds the words of every scene and stays readable at every
  position (not display:none, not visibility:hidden), and every other text of the section is aria-hidden except the
  last button;
- the red rule of design/sito-animato/CONTRASTI.md (T1386): red text only when large (>= 24 px, or >= 18.66 px bold)
  and at least 3:1 on its background; white on red at least 4.5:1; no other host is asked for anything.
The scenes themselves (positions, scrolling back, the reduced version) are checked by tools/proof-giorno.py.
Usage: python3 -I sito-web/tools/proof-day.py [photos|checks|all]   (default: all)
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(SITE, "prove", "8-giorno")
PORT = 8820  # not 8800-8819: the preview or another proof may be running
URL = "http://localhost:%d/" % PORT
FONTS = {"Archivo Black", "Inter", "JetBrains Mono"}
PER_POSITION = 7  # hundredths of the screen height scrolled for one position (js/giorno.js)
PERCENTS = (0, 25, 50, 75, 100)
SIZES = ((390, 844), (1440, 900))
RED = (207, 42, 36)  # --red of css/site.css
failed = []


def swift(tool, *args):
    res = subprocess.run(["swift", os.path.join(SITE, "tools", tool)] + list(args), capture_output=True, text=True, timeout=300)
    return res.stdout, res.stderr


def line(out, prefix):
    found = [l for l in out.splitlines() if l.startswith(prefix)]
    return json.loads(found[0][len(prefix):]) if found else None


def offset(percent, height):
    return round(percent * PER_POSITION / 100 * height)


def shoot(path, frag, theme, width, height, ys, names):
    prefix = os.path.join(OUT, "tmp-day-%d-%s" % (width, theme))
    out, err = swift("snap-url.swift", URL + path + frag, str(width), str(height), theme, prefix, *ys)
    what = "%s%s %d %s" % (path, frag, width, theme)
    report = line(out, "report: ")
    if report is None:
        failed.append("%s: no report (%s)" % (what, err.strip()[-300:]))
        return
    if report["errors"]:
        failed.append("%s: JS errors %s" % (what, report["errors"]))
    if report["external"]:
        failed.append("%s: external requests %s" % (what, report["external"]))
    missing = FONTS - {f.strip('"') for f in report["fontsLoaded"]}
    if missing:
        failed.append("%s: fonts not loaded %s" % (what, sorted(missing)))
    for y, name in zip(ys, names):
        os.replace("%s-%s.png" % (prefix, y), os.path.join(OUT, name))
    print("photos %-24s errors=%s external=%s" % (what, report["errors"], report["external"]))


def photos():
    for theme in ("dark", "light"):
        for width, height in SIZES:
            ys = ["@day+%d" % offset(p, height) for p in PERCENTS]
            shoot("", "#snap,t=4.2", theme, width, height, ys, ["day-%d-%s-%03d.png" % (width, theme, p) for p in PERCENTS])
    for width, height in SIZES:
        ys = ["@day"] + ["@day+%d" % round(height * 0.9 * i) for i in range(1, 6)]
        shoot("", "#reduced,snap", "dark", width, height, ys, ["day-calm-%d-dark-%d.png" % (width, i + 1) for i in range(6)])
        shoot("", "#reduced,snap", "light", width, height, ["@day"], ["day-calm-%d-light-1.png" % width])


# What a screen reader gets from #day at one position, and the colours of every text in it.
STATE = """(function (at) {
  var day = document.getElementById('day');
  if (at != null) {
    scrollTo(0, day.getBoundingClientRect().top + scrollY + at);
    dispatchEvent(new Event('scroll'));
  }
  var rgb = function (s) { var m = s.match(/[\\d.]+/g); return m ? m.slice(0, 4).map(Number) : [0, 0, 0, 0]; };
  var lum = function (c) { var v = c.slice(0, 3).map(function (x) { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
  var ratio = function (a, b) { var x = lum(a), y = lum(b); return +((Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05)).toFixed(2); };
  var behind = function (el) { for (var e = el; e; e = e.parentElement) { var c = rgb(getComputedStyle(e).backgroundColor); if (c.length < 4 || c[3] > 0.99) return c.slice(0, 3); } return [255, 255, 255]; };
  var shown = function (el) { var s = getComputedStyle(el); return s.display !== 'none' && s.visibility !== 'hidden'; };
  var hidden = function (el) { return !!el.closest('[aria-hidden="true"]'); };
  var skip = day.querySelector('p.skip'), h2 = day.querySelector('h2');
  var spoken = [], texts = [];
  day.querySelectorAll('*').forEach(function (el) {
    var own = [].filter.call(el.childNodes, function (n) { return n.nodeType === 3 && n.textContent.trim(); }).map(function (n) { return n.textContent.trim(); }).join(' ');
    if (!own) return;
    var s = getComputedStyle(el), size = parseFloat(s.fontSize), weight = parseInt(s.fontWeight, 10), color = rgb(s.color);
    texts.push({ tag: el.tagName.toLowerCase(), cls: el.className || el.parentElement.className, text: own.slice(0, 24), size: size, weight: weight,
      color: color.slice(0, 3), bg: behind(el), ratio: ratio(color, behind(el)), large: size >= 24 || (size >= 18.66 && weight >= 700) });
    if (!hidden(el) && el !== skip && el !== h2 && !skip.contains(el)) spoken.push(own);
  });
  return { h2: h2 ? h2.textContent.trim() : '', h2Id: h2 ? h2.id : '', labelled: day.getAttribute('aria-labelledby'),
    skip: skip ? skip.textContent.trim() : '', skipShown: !!skip && shown(skip) && !hidden(skip), spoken: spoken, texts: texts,
    live: day.classList.contains('live'), lang: document.documentElement.lang };
})(%s)"""


def is_red(color):
    return all(abs(a - b) <= 2 for a, b in zip(color, RED))


def checks():
    results = {}
    for path in ("", "it/", "es/"):
        for frag in ("#snap,t=4.2", "#reduced"):
            for width, height in SIZES:
                what = "%s%s %dx%d" % (path or "/", frag, width, height)
                at = [offset(p, height) for p in PERCENTS] if frag.startswith("#snap") else ["null"]
                out, err = swift("eval-url.swift", URL + path + frag, str(width), str(height), *[STATE % a for a in at])
                got = line(out, "eval: ")
                errors = [l for l in out.splitlines() if l.startswith("errors:")]
                if got is None or any(isinstance(g, str) for g in got):
                    failed.append("%s: no answer (%s)" % (what, (out + err).strip()[-300:]))
                    continue
                if errors and errors[0].strip() not in ("errors:", "errors: []"):
                    failed.append("%s: JS %s" % (what, errors[0]))
                names = ["%d%%" % p for p in PERCENTS] if len(got) > 1 else ["calm"]
                results[what] = dict(zip(names, got))
                for name, s in zip(names, got):
                    where = "%s at %s" % (what, name)
                    if not s["h2"] or s["labelled"] != s["h2Id"]:
                        failed.append("%s: the section has no h2 named by aria-labelledby" % where)
                    if len(s["skip"]) < 200 or not s["skipShown"]:
                        failed.append("%s: the .skip paragraph is missing or hidden from screen readers" % where)
                    if len(s["spoken"]) != 1:
                        failed.append("%s: texts read besides .skip: %s (want only the last button)" % (where, s["spoken"]))
                    if frag.startswith("#snap") and not s["live"] or frag == "#reduced" and s["live"]:
                        failed.append("%s: live=%s" % (where, s["live"]))
                    for t in s["texts"]:
                        if is_red(t["color"]) and not (t["large"] and t["ratio"] >= 3):
                            failed.append("%s: red text %s '%s' %.1fpx/%d at %s:1" % (where, t["cls"], t["text"], t["size"], t["weight"], t["ratio"]))
                        if is_red(t["bg"]) and t["ratio"] < 4.5:
                            failed.append("%s: text on red %s '%s' at %s:1" % (where, t["cls"], t["text"], t["ratio"]))
                first = got[0]
                reds = sorted({"%s %.0fpx/%d %s:1" % (t["cls"], t["size"], t["weight"], t["ratio"]) for s in got for t in s["texts"] if is_red(t["color"]) or is_red(t["bg"])})
                print("%-28s h2=%r skip=%d chars spoken=%s red=%s" % (what, first["h2"], len(first["skip"]), first["spoken"], reds))
    with open(os.path.join(OUT, "day-check.json"), "w") as fh:
        json.dump(results, fh, indent=1, ensure_ascii=False)
        fh.write("\n")


def main():
    todo = sys.argv[1] if len(sys.argv) > 1 else "all"
    os.makedirs(OUT, exist_ok=True)
    server = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(PORT), "--directory", SITE, "--bind", "127.0.0.1"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(40):
            try:
                urllib.request.urlopen(URL, timeout=1).read()
                break
            except OSError:
                time.sleep(0.25)
        else:
            sys.exit("the preview server did not start on port %d" % PORT)
        if todo in ("all", "checks"):
            checks()
        if todo in ("all", "photos"):
            photos()
    finally:
        server.terminate()
    print("FAILED:\n  " + "\n  ".join(failed) if failed else "all good")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
