#!/usr/bin/env python3
"""Proof photos and checks of "The AI proposes" (T1449), written to prove/4-ai/.

Adapted from design/.strumenti-f-lama/prova1427.py: same 4 moments of the pinned scroll (prompt, picks, blade, end)
plus the flight into the row, at 1440x900 and 390x844, dark and light; the end on an iPhone SE (375x667);
the reduced-motion page. Checks (check-js.swift): JS errors, requests to other hosts, what GSAP animates,
pins, reduced motion standing still.
Usage: python3 -I sito-web/tools/proof-ai.py [photos|checks|all]   (default: all)
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(SITE, "prove", "4-ai")
PORT = 8801  # not 8800: another proof may be running
URL = "http://localhost:%d/" % PORT
FONTS = {"Archivo Black", "Inter", "JetBrains Mono"}
NAMES = ["1-prompt", "2-picks", "2b-flight", "3-blade", "4-end"]
STEPS = [0.19, 0.47, 0.545, 0.72, 0.97]  # progress inside the pin, as in the prototype photos (+ the flight)
# width, height, pinned scroll in screens (desktop 280vh -> 1.8, mobile 300vh -> 2.0)
SIZES = ((1440, 900, 1.8), (390, 844, 2.0))
SE = (375, 667, 2.0)
# transform and opacity only; chars / picked are the typed letters and the counter (numbers, with gsap snap);
# q is the progress number of story.js
ALLOWED = {"autoAlpha", "xPercent", "yPercent", "x", "y", "opacity", "scale", "scaleX", "scaleY", "rotation", "skewX", "strokeDashoffset", "chars", "picked", "snap", "q",
           "count", "rotationX", "rotationY"}  # end.js: pricing counters and phone tilt (transform)
failed = []


def swift(tool, *args):
    res = subprocess.run(["swift", os.path.join(SITE, "tools", tool)] + list(args), capture_output=True, text=True, timeout=300)
    return res.stdout, res.stderr


def line(out, prefix):
    found = [l for l in out.splitlines() if l.startswith(prefix)]
    return json.loads(found[0][len(prefix):]) if found else None


def shoot(frag, theme, width, height, ys, names):
    prefix = os.path.join(OUT, "tmp-%d-%s" % (width, theme))
    out, err = swift("snap-url.swift", URL + frag, str(width), str(height), theme, prefix, *ys)
    what = "%s %d %s" % (frag, width, theme)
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
    faces = [u for u in report["resources"] if "_grezze" in u or "_vecchi" in u]
    if faces:
        failed.append("%s: photos from a forbidden folder %s" % (what, faces))
    for y, name in zip(ys, names):
        os.replace("%s-%s.png" % (prefix, y), os.path.join(OUT, name))
    print("photos %-28s errors=%s external=%s" % (what, report["errors"], report["external"]))


def photos():
    for theme in ("dark", "light"):
        for width, height, screens in SIZES:
            ys = ["@ai+%d" % round(q * screens * height) for q in STEPS]
            shoot("#snap,t=4.2", theme, width, height, ys, ["%d-%s-%s.png" % (width, theme, n) for n in NAMES])
    width, height, screens = SE
    ys = ["@ai+%d" % round(q * screens * height) for q in (0.47, 0.72, 0.97)]
    shoot("#snap,t=4.2", "dark", width, height, ys, ["se375-dark-%s.png" % n for n in ("2-picks", "3-blade", "4-end")])
    shoot("#reduced,snap", "dark", 1440, 900, ["@ai"], ["reduced-1440-dark.png"])
    shoot("#reduced,snap", "light", 1440, 900, ["@ai"], ["reduced-1440-light.png"])
    shoot("#reduced,snap", "dark", 390, 844, ["@ai", "@ai+420"], ["reduced-390-dark.png", "reduced-390-dark-b.png"])
    shoot("#reduced,snap", "light", 390, 844, ["@ai", "@ai+420"], ["reduced-390-light.png", "reduced-390-light-b.png"])


def checks():
    results = {}
    for frag in ("", "#reduced"):
        for width, height in ((1440, 900), (390, 844), (375, 667)):
            what = "%dx%d%s" % (width, height, " reduced" if frag else "")
            out, err = swift("check-js.swift", URL + frag, str(width), str(height))
            report = line(out, "check: ")
            if report is None:
                failed.append("check %s: no report (%s)" % (what, err.strip()[-300:]))
                continue
            results[what] = report
            print("check %-18s %s" % (what, json.dumps(report)))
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
            elif report["pins"] < 1:
                failed.append("check %s: #ai is not pinned" % what)
    with open(os.path.join(OUT, "check-js.json"), "w") as fh:
        json.dump(results, fh, indent=2)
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
        if todo in ("all", "photos"):
            photos()
        if todo in ("all", "checks"):
            checks()
    finally:
        server.terminate()
    print("FAILED:\n  " + "\n  ".join(failed) if failed else "all good")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
