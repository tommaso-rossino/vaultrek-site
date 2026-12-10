#!/usr/bin/env python3
"""Proof of 404.html (T1472): served for a missing address, photographed, still with reduced motion.

Starts serve.sh on its own port (never the always-on preview of port 8800), then:
- asks for an address that does not exist, two folders deep: status 404, body = 404.html, and every file it links answers 200;
- takes 4 photos (1440x900 and 390x844, light and dark) into prove/404/ with tools/snap-url.swift: no JS error,
  no request to another host, fonts loaded from our site;
- reads the computed styles with tools/eval-url.swift: with #reduced nothing is animated and the still state is the cut
  one (blade drawn, halves apart, both buttons on screen); without it the blade and the halves do have their entrance.
Usage: python3 -I sito-web/tools/proof-404.py      (ends with "all good" or exit 1)
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PORT = 8812
BASE = "http://localhost:%d" % PORT
MISSING = BASE + "/no-such-page/deeper/clip.html"
OUT = os.path.join(SITE, "prove", "404")
FONTS = {"Archivo Black", "Inter"}

STATE = (
    "JSON.stringify({"
    "anim:[].map.call(document.querySelectorAll('.nfblade,.nfh'),function(e){return getComputedStyle(e).animationName}),"
    "running:document.getAnimations().length,"
    "top:getComputedStyle(document.querySelector('.nfh.top')).transform,"
    "bot:getComputedStyle(document.querySelector('.nfh.bot')).transform,"
    "blade:getComputedStyle(document.querySelector('.nfblade')).clipPath,"
    "red:getComputedStyle(document.querySelector('.nfblade')).backgroundColor,"
    "buttons:[].map.call(document.querySelectorAll('.nfgo a'),function(a){var r=a.getBoundingClientRect();"
    "return {text:a.textContent,href:a.getAttribute('href'),w:Math.round(r.width),bottom:Math.round(r.bottom)}}),"
    "h1:document.querySelector('h1').textContent,"
    "scrollX:document.documentElement.scrollWidth-innerWidth,"
    "title:document.title,lang:document.documentElement.lang"
    "})"
)


def get(url):
    try:
        with urllib.request.urlopen(url, timeout=5) as res:
            return res.status, res.read()
    except urllib.error.HTTPError as err:
        return err.code, err.read()


def evaluate(url, width, height):
    res = subprocess.run(["swift", os.path.join(SITE, "tools", "eval-url.swift"), url, str(width), str(height), STATE],
                         capture_output=True, text=True, timeout=300)
    line = [l for l in res.stdout.splitlines() if l.startswith("eval: ")]
    if not line:
        sys.exit("eval-url gave no answer for %s: %s %s" % (url, res.stdout[-300:], res.stderr[-300:]))
    first = json.loads(line[0][len("eval: "):])[0]
    return json.loads(first) if isinstance(first, str) else first


def main():
    os.makedirs(OUT, exist_ok=True)
    failed = []
    server = subprocess.Popen(["bash", os.path.join(SITE, "serve.sh"), str(PORT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(40):
            try:
                urllib.request.urlopen(BASE + "/index.html", timeout=1).read()
                break
            except OSError:
                time.sleep(0.25)
        else:
            sys.exit("serve.sh did not start on port %d" % PORT)

        # 1. a missing address answers 404 with our page, and everything the page links is there
        source = open(os.path.join(SITE, "404.html"), "rb").read()
        status, body = get(MISSING)
        print("request %s -> %d, %d bytes, same as 404.html: %s" % (MISSING, status, len(body), body == source))
        if status != 404 or body != source:
            failed.append("a missing address does not answer 404 with 404.html (status %d)" % status)
        status, _ = get(BASE + "/support.html")
        if status != 200:
            failed.append("an existing page answers %d" % status)
        refs = sorted(set(re.findall(r'(?:href|src)="(/[^"#]*)', source.decode("utf-8"))))
        for ref in refs:
            status, _ = get(BASE + ref)
            if status != 200:
                failed.append("link %s answers %d" % (ref, status))
        print("links  %d addresses from the site root, all asked: %s" % (len(refs), " ".join(refs)))

        # 2. photos
        for theme in ("light", "dark"):
            for width, height in ((1440, 900), (390, 844)):
                prefix = os.path.join(OUT, "%d-%s" % (width, theme))
                res = subprocess.run(["swift", os.path.join(SITE, "tools", "snap-url.swift"), MISSING + "#snap", str(width), str(height), theme, prefix, "0"],
                                     capture_output=True, text=True, timeout=300)
                line = [l for l in res.stdout.splitlines() if l.startswith("report: ")]
                if not line or not os.path.exists(prefix + "-0.png"):
                    failed.append("%d %s: no photo (%s)" % (width, theme, (res.stdout + res.stderr).strip()[-300:]))
                    continue
                os.replace(prefix + "-0.png", prefix + ".png")
                report = json.loads(line[0][len("report: "):])
                if report["errors"]:
                    failed.append("%d %s: JS errors %s" % (width, theme, report["errors"]))
                if report["external"]:
                    failed.append("%d %s: external requests %s" % (width, theme, report["external"]))
                missing = FONTS - {f.strip('"') for f in report["fontsLoaded"]}
                if missing:
                    failed.append("%d %s: fonts not loaded %s" % (width, theme, sorted(missing)))
                print("photo  %s.png (%d resources, fonts %s)" % (prefix, len(report["resources"]), sorted(set(report["fontsLoaded"]))))

        # 3. reduced motion is still, the still state is the cut one; with motion the entrance exists
        for width, height in ((1440, 900), (390, 844)):
            still = evaluate(MISSING + "#reduced", width, height)
            moving = evaluate(MISSING, width, height)
            print("state  %d reduced: %s" % (width, json.dumps(still)))
            print("state  %d motion:  anim=%s" % (width, moving["anim"]))
            if set(still["anim"]) != {"none"} or still["running"] != 0:
                failed.append("%d: something is animated with reduced motion: %s" % (width, still["anim"]))
            if moving["anim"] != ["nf-part", "nf-part", "nf-blade"]:
                failed.append("%d: the entrance is not there with motion allowed: %s" % (width, moving["anim"]))
            if "matrix" not in still["top"] or "matrix" not in still["bot"] or still["top"] == still["bot"]:
                failed.append("%d: the two halves are not apart in the still state" % width)
            if not still["blade"].startswith("polygon") or still["red"] != "rgb(207, 42, 36)":
                failed.append("%d: the blade is not drawn (%s, %s)" % (width, still["blade"], still["red"]))
            wanted = [("Back to home", "/"), ("Contact support", "/support.html")]
            if [(b["text"], b["href"]) for b in still["buttons"]] != wanted:
                failed.append("%d: buttons are %s" % (width, still["buttons"]))
            if any(b["w"] < 44 or b["bottom"] > height for b in still["buttons"]):
                failed.append("%d: a button is not on the first screen: %s" % (width, still["buttons"]))
            if still["scrollX"] > 0:
                failed.append("%d: the page scrolls sideways by %d px" % (width, still["scrollX"]))
            if still["lang"] != "en" or "not found" not in still["title"].lower() or still["h1"] != "This cut didn’t make it.":
                failed.append("%d: lang / title / h1 are wrong: %s | %s | %s" % (width, still["lang"], still["title"], still["h1"]))
    finally:
        server.terminate()

    # 4. the system setting is handled in the css, and the page is kept out of search engines
    css = open(os.path.join(SITE, "css", "legal.css"), encoding="utf-8").read()
    if not re.search(r"@media \(prefers-reduced-motion: reduce\)\{\s*\*,\*::before,\*::after\{transition:none !important;animation:none !important\}", css):
        failed.append("css/legal.css lost the prefers-reduced-motion: reduce rule")
    if re.search(r"@media \(prefers-reduced-motion: no-preference\)\{[^@]*\.nfblade\{animation", css) is None:
        failed.append("the 404 entrance is not inside prefers-reduced-motion: no-preference")
    if "404" in open(os.path.join(SITE, "sitemap.xml"), encoding="utf-8").read():
        failed.append("sitemap.xml lists the 404 page")
    if b'<meta name="robots" content="noindex">' not in source:
        failed.append("404.html has no meta robots noindex")

    print("FAILED:\n  " + "\n  ".join(failed) if failed else "all good: 404 served for a missing address, 4 photos, still with reduced motion, noindex, not in the sitemap")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
