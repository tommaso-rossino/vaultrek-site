#!/usr/bin/env python3
"""Proof photos and checks of #story and #ultra (T1448), written to prove/3-story-ultra/.

Adapted from design/.strumenti-f-lama/prova1414.py: 8 scroll positions at 1440x900 and 390x844, dark and light
(address #snap,t=4.2: no transitions, scrub without delay), plus the reduced-motion page at both sizes.
Positions follow the T1427 lengths: story pinned for 200 % of the screen height, ULTRA for 60 %.
Checks (check-js.swift): live page and #reduced page at both sizes. Fails on any JS error, request to another host,
missing font, property animated by GSAP outside the allowed list, wrong number of pins, or motion under reduced motion.
Usage: python3 -I sito-web/tools/proof-story.py [photos|checks]   (default: both)
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(SITE, "prove", "3-story-ultra")
PORT = 8800
URL = "http://localhost:%d/" % PORT
FONTS = {"Archivo Black", "Inter", "JetBrains Mono"}
NAMES = ["1-step1-start", "2-step1-chat", "3-step2-cut", "4-step3-look", "5-ultra-enter", "6-ultra-blade", "7-ultra-apart", "8-after"]
# step photos sit at the same progress as the prototype ones (23 %, 60 %, 92 % of the pinned scroll); ULTRA at 37 % and 90 %
SIZES = (
    (1440, 900, ["@story+0", "@story+420", "@story+1080", "@story+1650", "@ultra+-320", "@ultra+200", "@ultra+486", "@ai"]),
    (390, 844, ["@story+0", "@story+394", "@story+1013", "@story+1547", "@ultra+-300", "@ultra+187", "@ultra+456", "@ai"]),
)
REDUCED = (
    (1440, 900, ["@story", "@story+760", "@story+1520", "@ultra"]),
    (390, 844, ["@story", "@story+880", "@story+1790", "@ultra"]),
)
REDUCED_NAMES = ["reduced-1-step1", "reduced-2-step2", "reduced-3-step3", "reduced-4-ultra"]
# Only these may be animated. strokeDashoffset = the red lines of the hero; q = a plain number (story progress), no style.
# chars, picked, snap = plain numbers too, used by js/ai.js (#ai section, another ticket).
ALLOWED = {"autoAlpha", "xPercent", "yPercent", "x", "y", "opacity", "scale", "scaleX", "scaleY", "rotation", "skewX", "strokeDashoffset", "q", "chars", "picked", "snap",
           "count", "rotationX", "rotationY"}  # end.js: pricing counters and phone tilt (transform)
failed = []


def swift(tool, *args):
    res = subprocess.run(["swift", os.path.join(SITE, "tools", tool)] + list(args), capture_output=True, text=True, timeout=600)
    return res.stdout, res.stderr


def line(out, prefix):
    found = [l for l in out.splitlines() if l.startswith(prefix)]
    return json.loads(found[0][len(prefix):]) if found else None


def photos():
    shots = [("#snap,t=4.2", theme, size, NAMES) for theme in ("dark", "light") for size in SIZES]
    shots += [("#reduced,snap", "dark", REDUCED[0], REDUCED_NAMES), ("#reduced,snap", "light", REDUCED[1], REDUCED_NAMES)]
    shots += [("#reduced,snap", "light", REDUCED[0], REDUCED_NAMES), ("#reduced,snap", "dark", REDUCED[1], REDUCED_NAMES)]
    for frag, theme, (width, height, ys), names in shots:
        prefix = os.path.join(OUT, "tmp-%d-%s" % (width, theme))
        out, err = swift("snap-url.swift", URL + frag, str(width), str(height), theme, prefix, *ys)
        what = "%s %d %s" % ("reduced" if "reduced" in frag else "live", width, theme)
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
            os.replace("%s-%s.png" % (prefix, y), os.path.join(OUT, "%s-%d-%s.png" % (name, width, theme)))
        print("photos %-20s errors=%s external=%s" % (what, report["errors"], report["external"]))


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
                moving = [k for k in ("gsapTweens", "scrollTriggers", "pins", "lenis", "customCursor", "stylesChangedByScroll") if report[k]]
                # the only thing allowed to run: the 0.3 s opacity fade of the blocks
                if set(report["cssRunning"]) - {"opacity"}:
                    moving.append("cssRunning %s" % report["cssRunning"])
                if moving or not report["rm"]:
                    failed.append("check %s: reduced motion still has %s" % (what, moving or "no rm class"))
            else:
                # hero pin on desktop only, story and ULTRA pinned at both sizes; later sections may add their own
                want = 3 if width >= 900 else 2
                if report["pins"] < want:
                    failed.append("check %s: %d pins, expected at least %d" % (what, report["pins"], want))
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
