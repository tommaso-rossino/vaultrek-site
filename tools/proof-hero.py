#!/usr/bin/env python3
"""Proof photos and checks of the hero (T1447), written to prove/2-hero/.

Photos (snap-url.swift, address #snap,t=4.2 like the prototype photos): 1440x900 and 390x844, dark and light,
at the top and in the middle of the scroll, plus the reduced-motion page. Checks (check-js.swift): the live page
and the #reduced page at both sizes. Fails on any JS error, request to another host or missing font,
on a pin / animation / Lenis under reduced motion, and on ScrollSmoother anywhere.
Usage: python3 -I sito-web/tools/proof-hero.py [photos|checks]   (default: both)
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(SITE, "prove", "2-hero")
PORT = 8800
URL = "http://localhost:%d/" % PORT
FONTS = {"Archivo Black", "Inter", "JetBrains Mono"}
# width, height, scroll positions, photo names. 620 px = 69 % of the pinned scroll, the point of the prototype photo.
SIZES = ((1440, 900, ["0", "450", "620"], ["hero", "half", "scroll"]), (390, 844, ["0", "640"], ["hero", "scroll"]))
# Only these may be animated (stroke-dashoffset = the red lines drawing themselves).
ALLOWED = {"autoAlpha", "xPercent", "yPercent", "x", "y", "opacity", "scale", "scaleX", "scaleY", "rotation", "skewX", "strokeDashoffset", "q", "chars", "picked", "snap",  # plain numbers of story.js and ai.js
           "count", "rotationX", "rotationY"}  # end.js: pricing counters and phone tilt (transform)
failed = []


def swift(tool, *args):
    res = subprocess.run(["swift", os.path.join(SITE, "tools", tool)] + list(args), capture_output=True, text=True, timeout=300)
    return res.stdout, res.stderr


def line(out, prefix):
    found = [l for l in out.splitlines() if l.startswith(prefix)]
    return json.loads(found[0][len(prefix):]) if found else None


def photos():
    shots = [("#snap,t=4.2", theme, size, "") for theme in ("dark", "light") for size in SIZES]
    shots += [("#reduced,snap", "dark", SIZES[0], "reduced-"), ("#reduced,snap", "light", SIZES[1], "reduced-")]
    for frag, theme, (width, height, ys, names), lead in shots:
        prefix = os.path.join(OUT, "tmp-%d-%s" % (width, theme))
        out, err = swift("snap-url.swift", URL + frag, str(width), str(height), theme, prefix, *ys)
        what = "%s%d %s" % (lead, width, theme)
        report = line(out, "report: ")
        if report is None:
            failed.append("%s: no report (%s)" % (what, err.strip()[-300:]))
            continue
        if report["errors"]:
            failed.append("%s: JS errors %s" % (what, report["errors"]))
        if report["external"]:
            failed.append("%s: external requests %s" % (what, report["external"]))
        missing = FONTS - {f.strip('"') for f in report["fontsLoaded"]}
        if missing:
            failed.append("%s: fonts not loaded %s" % (what, sorted(missing)))
        for y, name in zip(ys, names):
            target = os.path.join(OUT, "%s%s-%d-%s.png" % (lead, name, width, theme))
            os.replace("%s-%s.png" % (prefix, y), target)
        print("photos %-22s errors=%s external=%s" % (what, report["errors"], report["external"]))


def checks():
    results = {}
    for frag in ("", "#reduced"):
        for width, height in ((1440, 900), (390, 844)):
            what = "%d%s" % (width, " reduced" if frag else "")
            out, err = swift("check-js.swift", URL + frag, str(width), str(height))
            report = line(out, "check: ")
            if report is None:
                failed.append("check %s: no report (%s)" % (what, err.strip()[-300:]))
                continue
            results[what] = report
            print("check %-13s %s" % (what, json.dumps(report)))
            if report["js"]:
                failed.append("check %s: JS errors %s" % (what, report["js"]))
            if report["external"]:
                failed.append("check %s: external requests %s" % (what, report["external"]))
            if report["scrollSmoother"]:
                failed.append("check %s: ScrollSmoother is loaded" % what)
            extra = set(report["gsapProps"]) - ALLOWED
            if extra:
                failed.append("check %s: GSAP animates %s" % (what, sorted(extra)))
            if frag:
                moving = [k for k in ("gsapTweens", "scrollTriggers", "pins", "lenis", "customCursor", "cssRunning", "stylesChangedByScroll") if report[k]
                          # the 0.3 s opacity fade of #story/#ultra stays in reduced mode (css/story.css, same rule as proof-story.py):
                          # an off-screen web view never advances it, so it can be caught at t=0 when its block came in late (T1585)
                          and not (k == "cssRunning" and set(report[k]) <= {"opacity"})]
                if moving or not report["rm"]:
                    failed.append("check %s: reduced motion still has %s" % (what, moving or "no rm class"))
            elif report["pins"] < (1 if width >= 900 else 0):  # later sections add their own pins
                failed.append("check %s: %d pins" % (what, report["pins"]))
    with open(os.path.join(OUT, "check-js.json"), "w") as fh:
        json.dump(results, fh, indent=2)
        fh.write("\n")


def main():
    todo = sys.argv[1] if len(sys.argv) > 1 else "both"
    os.makedirs(OUT, exist_ok=True)
    server = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(PORT), "--directory", SITE, "--bind", "0.0.0.0"],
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
        if todo in ("both", "photos"):
            photos()
        if todo in ("both", "checks"):
            checks()
    finally:
        server.terminate()
    print("FAILED:\n  " + "\n  ".join(failed) if failed else "all good")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
