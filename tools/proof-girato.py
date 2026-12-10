#!/usr/bin/env python3
"""Proof photos, checks and weight of scene A "From footage to first cut" (T1556), written to prove/7-girato/.

Modelled on tools/proof-ai.py, on the proof page prove/7-girato/ (the scene alone, not linked to the home page yet).
Photos: 6 points of the scroll (cloud, clips, picked, kept, cut, end) at 1440x900 and 390x844, dark and light, for the
live canvas (#live) and for the webp fallback of iPhones (#iphone); the calm page (#reduced).
Checks (check-js.swift + eval-url.swift): JS errors, requests to other hosts, no ScrollSmoother, reduced motion standing
still, which version each address picks, how long one canvas frame takes (60 fps needs well under 16.7 ms).
Weight: what the scene adds (js + css brotli, colour photos, cut photos, webp frames), budget 1.5 MB.
Usage: python3 -I sito-web/tools/proof-girato.py [photos|checks|weight|all]   (default: all)
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(SITE, "prove", "7-girato")
PORT = 8828
URL = "http://localhost:%d/prove/7-girato/" % PORT
FONTS = {"Archivo Black", "Inter", "JetBrains Mono"}
NAMES = ["1-cloud", "2-clips", "3-picked", "4-kept", "5-cut", "6-end"]
STEPS = [0.04, 0.27, 0.42, 0.60, 0.82, 0.97]
# width, height, scroll inside the section in screens (desktop 450vh -> 3.5, phone 420vh -> 3.2)
SIZES = ((1440, 900, 3.5), (390, 844, 3.2))
BUDGET_KB = 1536
failed = []
results = {}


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
        failed.append("%s: no report (%s)" % (what, (out + err).strip()[-300:]))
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
    print("photos %-34s errors=%s external=%s" % (what, report["errors"], report["external"]))


def photos():
    for frag, tag in (("#live,snap,t=4.2", "live"), ("#iphone,snap", "iphone")):
        for theme in ("dark", "light"):
            for width, height, screens in SIZES:
                ys = ["@girato+%d" % round(q * screens * height) for q in STEPS]
                shoot(frag, theme, width, height, ys, ["%s-%d-%s-%s.png" % (tag, width, theme, n) for n in NAMES])
    for theme in ("dark", "light"):
        shoot("#reduced,snap", theme, 1440, 900, ["@girato"], ["reduced-1440-%s.png" % theme])
        shoot("#reduced,snap", theme, 390, 844, ["@girato", "@girato+500"], ["reduced-390-%s.png" % theme, "reduced-390-%s-b.png" % theme])


def checks():
    for frag in ("", "#iphone", "#reduced"):
        for width, height in ((1440, 900), (390, 844)):
            what = "%dx%d%s" % (width, height, " " + frag[1:] if frag else "")
            out, err = swift("check-js.swift", URL + frag, str(width), str(height))
            report = line(out, "check: ")
            if report is None:
                failed.append("check %s: no report (%s)" % (what, (out + err).strip()[-300:]))
                continue
            results["check " + what] = report
            print("check %-20s %s" % (what, json.dumps(report)))
            if report["js"]:
                failed.append("check %s: JS errors %s" % (what, report["js"]))
            if report["external"]:
                failed.append("check %s: external requests %s" % (what, report["external"]))
            if report["scrollSmoother"]:
                failed.append("check %s: ScrollSmoother is loaded" % what)
            if report["gsapProps"]:
                failed.append("check %s: GSAP tweens %s (the scene draws by hand)" % (what, report["gsapProps"]))
            if frag == "#reduced":
                moving = [k for k in ("gsapTweens", "scrollTriggers", "pins", "lenis", "cssRunning", "stylesChangedByScroll") if report[k]
                          # the 0.3 s opacity fade of #story/#ultra stays in reduced mode (css/story.css, same rule as proof-story.py):
                          # an off-screen web view never advances it, so it can be caught at t=0 when its block came in late (T1585)
                          and not (k == "cssRunning" and set(report[k]) <= {"opacity"})]
                if moving or not report["rm"]:
                    failed.append("check %s: reduced motion still has %s" % (what, moving or "no rm class"))
    # which version each address picks, and the cost of one canvas frame
    mode = "(function(){var s=document.getElementById('girato');return s.girato.mode+'/'+s.girato.why})()"
    for frag, width, height, want in (("", 1440, 900, "live/fast"), ("#iphone", 390, 844, "still/iphone"),
                                      ("#reduced", 1440, 900, "calm/reduced"), ("#still", 1440, 900, "still/forced")):
        out, err = swift("eval-url.swift", URL + frag, str(width), str(height), mode)
        got = line(out, "eval: ")
        got = got[0] if got else None
        results["mode %s %d" % (frag or "default", width)] = got
        print("mode %-10s %4d %s" % (frag or "default", width, got))
        if got != want:
            failed.append("mode %s at %d: %s, expected %s" % (frag or "default", width, got, want))
    bench = "document.getElementById('girato').girato.bench(60)"
    for width, height in ((1440, 900), (1920, 1080), (390, 844)):
        # the scene loads its photos only on screen (T1562): load them first, the bench runs 0.7 s later
        out, err = swift("eval-url.swift", URL + "#live", str(width), str(height), "document.getElementById('girato').girato.loadAll()", bench)
        got = line(out, "eval: ")
        ms = got[1] if got else None
        results["frame ms %dx%d" % (width, height)] = ms
        print("frame %dx%d: %s ms" % (width, height, ms))
        if ms is None or ms < 0 or ms > 8:
            failed.append("frame %dx%d: %s ms (budget 8 ms for 60 fps with room to spare)" % (width, height, ms))


def weight():
    def size(rel, text):
        data = open(os.path.join(SITE, rel), "rb").read()
        if not text:
            return len(data)
        res = subprocess.run(["brotli", "-q", "11", "-c"], input=data, capture_output=True, check=True)
        return len(res.stdout)
    code = size("js/girato.js", True) + size("css/girato.css", True)
    colours = sum(size("img/clip/%s.webp" % n, False) for n in
                  ["m%02d" % i for i in range(1, 15)] + ["q%02d" % i for i in (1, 3, 5, 7, 9, 11, 13, 15, 17, 19)])
    cut = sum(size("img/clip/g%02d.webp" % i, False) for i in range(1, 8))
    stills = {p: sum(size("img/girato/%s-%s.webp" % (p, k), False) for k in ("cloud", "grid", "kept")) for p in ("d", "m")}
    paths = {
        "live (canvas)": code + colours + cut,
        "still desktop (fps fallback)": code + cut + stills["d"],
        "still phone (iPhone)": code + cut + stills["m"],
        "calm (reduced motion)": code + size("img/clip/g01.webp", False),
        "everything in the repo": code + colours + cut + stills["d"] + stills["m"],
    }
    kb = lambda b: round(b / 1024, 1)
    results["weight KB"] = {"js+css brotli": kb(code), "colour photos": kb(colours), "cut photos": kb(cut),
                            "frames desktop": kb(stills["d"]), "frames phone": kb(stills["m"]),
                            "paths": {k: kb(v) for k, v in paths.items()}}
    for k, v in paths.items():
        print("weight %-30s %7.1f KB" % (k, v / 1024))
        if v / 1024 > BUDGET_KB:
            failed.append("weight %s: %.1f KB > %d KB" % (k, v / 1024, BUDGET_KB))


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
        if todo in ("all", "weight"):
            weight()
    finally:
        server.terminate()
    if results:
        with open(os.path.join(OUT, "check-%s.json" % todo), "w") as fh:
            json.dump(results, fh, indent=2)
            fh.write("\n")
    print("FAILED:\n  " + "\n  ".join(failed) if failed else "all good")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
