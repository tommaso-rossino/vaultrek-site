#!/usr/bin/env python3
"""Proof photos and checks of "A day of editing" (T1537, part 1 of 3), written to prove/8-giorno/.

Adapted from tools/proof-ai.py. The chapter is one sticky screen scrubbed by the scroll: 7 screen-hundredths of
scroll for each timeline position (the prototype has 100 positions over 700svh; this part plays 0-60).
Photos: positions 0, 25 and 50 (0 / 25 / 50 % of the prototype scroll: scenes 1, 2, 3) plus 38 (the 4 picks)
and 60 (the sunset is the page), at 1440x900 and 390x844, dark and light; Italian and Spanish at 390;
the reduced-motion page.
Checks: check-js.swift (JS errors, other hosts, what GSAP animates, reduced motion standing still) and
eval-url.swift (the scene at each position, and scrolling back to 25 gives the very same state as before).
Usage: python3 -I sito-web/tools/proof-giorno.py [photos|checks|all]   (default: all)
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(SITE, "prove", "8-giorno")
PORT = 8819  # not 8800-8818: the preview or another proof may be running
URL = "http://localhost:%d/" % PORT
FONTS = {"Archivo Black", "Inter", "JetBrains Mono"}
END = 100         # positions played by js/giorno.js (T1538: scenes 4 and 5), so a position is also the scroll percentage
PER_POSITION = 7  # hundredths of the screen height scrolled for one position
POSITIONS = [(0, "1-dark"), (25, "2-clips"), (38, "2b-picked"), (50, "3-zoom"), (60, "3b-page"),
             (65, "4-cut"), (75, "4-rhythm-75"), (83, "4-post"), (100, "5-end-100")]
SIZES = ((1440, 900), (390, 844))
# transform and opacity only; chars / count are the typed letters and the counter (numbers); the rest belongs to the other sections
ALLOWED = {"x", "y", "opacity", "scale", "scaleX", "scaleY", "rotation", "skewX", "strokeDashoffset", "chars", "picked", "snap", "q",
           "count", "rotationX", "rotationY", "xPercent", "yPercent", "autoAlpha", "visibility"}
failed = []


def swift(tool, *args):
    res = subprocess.run(["swift", os.path.join(SITE, "tools", tool)] + list(args), capture_output=True, text=True, timeout=300)
    return res.stdout, res.stderr


def line(out, prefix):
    found = [l for l in out.splitlines() if l.startswith(prefix)]
    return json.loads(found[0][len(prefix):]) if found else None


def offset(position, height):
    return round(position * PER_POSITION / 100 * height)


def shoot(path, frag, theme, width, height, ys, names):
    prefix = os.path.join(OUT, "tmp-%d-%s" % (width, theme))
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
    print("photos %-30s errors=%s external=%s" % (what, report["errors"], report["external"]))


def photos():
    for theme in ("dark", "light"):
        for width, height in SIZES:
            ys = ["@day+%d" % offset(p, height) for p, _ in POSITIONS]
            shoot("", "#snap,t=4.2", theme, width, height, ys, ["%d-%s-%s.png" % (width, theme, n) for _, n in POSITIONS])
    for code in ("it", "es"):
        some = [(0, "1-dark"), (25, "2-clips"), (38, "2b-picked"), (65, "4-cut"), (75, "4-rhythm-75"), (83, "4-post"), (100, "5-end-100")]
        ys = ["@day+%d" % offset(p, 844) for p, _ in some]
        shoot(code + "/", "#snap,t=4.2", "dark", 390, 844, ys, ["%s-390-%s.png" % (code, n) for _, n in some])
    for width, height in SIZES:
        ys = ["@day"] + ["@day+%d" % round(height * 0.9 * i) for i in range(1, 6)]
        shoot("", "#reduced,snap", "dark", width, height, ys, ["reduced-%d-dark-%s.png" % (width, n) for n in "abcdef"])
    shoot("", "#reduced,snap", "light", 390, 844, ["@day"], ["reduced-390-light-a.png"])


STATE = """(function (at) {
  var day = document.getElementById('day'), g = function (id) { return document.getElementById(id); };
  if (at != null) {
    scrollTo(0, day.getBoundingClientRect().top + scrollY + at);
    dispatchEvent(new Event('scroll'));
  }
  var o = function (el) { return +(+getComputedStyle(el).opacity).toFixed(2); };
  var box = function (el) { var r = el.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)]; };
  return {
    live: day.classList.contains('live'), count: g('dayN').textContent, line: o(g('dayOne')), capA: o(g('dayCapA')), capB: o(g('dayCapB')),
    phone: box(g('dayPhone')), phoneOn: o(g('dayPhone')), reel: o(g('dayReel')), ticks: [].map.call(day.querySelectorAll('.dok'), function (e) { return Math.round(e.getBoundingClientRect().width); }),
    words: [o(g('dayW1')), o(g('dayW2')), o(g('dayW3'))], shade: o(g('dayShade')), end: o(g('dayEnd')),
    endSeen: getComputedStyle(g('dayEnd')).visibility, go: o(g('dayGo')), href: day.querySelector('.dbtn').getAttribute('href'),
    target: !!document.querySelector(day.querySelector('.dbtn').getAttribute('href')),
    below: Math.round(day.getBoundingClientRect().bottom - innerHeight), gap: Math.round(day.nextElementSibling.getBoundingClientRect().top - day.getBoundingClientRect().bottom),
    blocks: day.querySelectorAll('.dsc').length, blockHeights: [].map.call(day.querySelectorAll('.dsc'), function (e) { return Math.round(e.getBoundingClientRect().height); }),
    triggers: window.ScrollTrigger ? ScrollTrigger.getAll().filter(function (t) { return t.trigger && day.contains(t.trigger); }).length : 0,
    allTriggers: window.ScrollTrigger ? ScrollTrigger.getAll().filter(function (t) { return !(t.trigger && t.trigger.closest && t.trigger.closest('#cine')); }).length : 0, /* the cinematic chapter (T1567) starts its own pin when it comes near */ animations: document.getAnimations().filter(function (a) { return a.effect && a.effect.target && day.contains(a.effect.target); }).length,
    pageAnimations: document.getAnimations().length, // right after loading, #story and #ultra still fade their reveals in (T1448)
    stage: box(day.querySelector('.dstage')), wide: document.documentElement.scrollWidth <= innerWidth,
    order: [].map.call(document.querySelectorAll('main > section'), function (s) { return s.id; }).join(' ')
  };
})(%s)"""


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
            if "giorno.js" not in report["vendor"]:
                failed.append("check %s: js/giorno.js was not requested" % what)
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

    # the scene at each position, then back up: the state at 25 must be the same before and after going to 50
    for width, height in SIZES:
        what = "scroll %dx%d" % (width, height)
        walk = [0, 25, 50, 60, 65, 75, 83, 100, 75, 25, 0]
        out, err = swift("eval-url.swift", URL + "#snap,t=4.2", str(width), str(height), *[STATE % offset(p, height) for p in walk])
        got = line(out, "eval: ")
        errors = [l for l in out.splitlines() if l.startswith("errors:")]
        if got is None or any(isinstance(g, str) for g in got):
            failed.append("%s: no answer (%s)" % (what, (out + err).strip()[-300:]))
            continue
        if errors and errors[0].strip() not in ("errors:", "errors: []"):
            failed.append("%s: JS %s" % (what, errors[0]))
        results[what] = dict(zip(["%d%s" % (p, "" if i < 8 else " back") for i, p in enumerate(walk)], got))
        s0, s25, s50, s60, s65, s75, s83, s100, b75, b25, b0 = got
        for p, s in zip(walk, got):
            print("%s at %3d: count=%s line=%s capA=%s capB=%s phone=%s reel=%s words=%s shade=%s end=%s/%s go=%s below=%s gap=%s" % (
                what, p, s["count"], s["line"], s["capA"], s["capB"], s["phone"], s["reel"], s["words"], s["shade"], s["end"], s["endSeen"], s["go"], s["below"], s["gap"]))
        rules = [
            (s0["order"].split()[s0["order"].split().index("day") - 1:][:3] == ["ai", "day", "cine"], "#day is not between #ai and #cine: " + s0["order"]),
            (all(s["live"] and s["wide"] for s in got), "not live, or the page scrolls sideways"),
            (all(0 <= s["stage"][1] <= 1 and s["stage"][3] == height for s in got), "the screen is not stuck to the top"),
            (s0["count"] == "0" and s0["line"] == 1 and s0["phone"][1] >= height and s0["capA"] == 0, "position 0 is not scene 1"),
            (0 < int(s25["count"]) < 24 and s25["line"] == 0 and s25["capA"] == 1 and s25["phone"][1] < height / 2 and max(s25["ticks"]) == 0, "position 25 is not scene 2"),
            (s50["count"] == "24" and s50["capB"] == 0 and min(s50["ticks"]) > 0 and s50["phone"][3] > s25["phone"][3] * 1.1 and s50["reel"] == 0, "position 50 is not scene 3"),
            (s60["reel"] == 1 and s60["phoneOn"] == 0 and s60["phone"][2] >= width and s60["phone"][3] >= height, "position 60: the sunset does not cover the page"),
            (s60["words"] == [0, 0, 0] and s60["endSeen"] == "hidden", "position 60: scene 4 or 5 already shows"),
            (s65["words"][0] == 1 and s65["words"][1:] == [0, 0] and s65["shade"] == 0.5, "position 65 is not CUT."),
            (s75["words"] == [0, 1, 0] and s75["end"] == 0, "position 75 is not RHYTHM."),
            (s83["words"] == [0, 0, 1], "position 83 is not POST."),
            (s100["words"] == [0, 0, 0] and s100["end"] == 1 and s100["endSeen"] == "visible" and s100["go"] == 1 and s100["shade"] == 0.93, "position 100 is not scene 5"),
            (s100["below"] == 0 and all(s["gap"] == 0 for s in got), "empty space under scene 5: below=%s gap=%s" % (s100["below"], s100["gap"])),
            (s100["href"] == "#download" and s100["target"], "the last button points to %s" % s100["href"]),
            (b75 == s75, "back at 75 the state differs: %s / %s" % (s75, b75)),
            (b25 == s25, "back at 25 the state differs: %s / %s" % (s25, b25)),
            (b0 == s0, "back at 0 the state differs: %s / %s" % (s0, b0)),
        ]
        for ok, message in rules:
            if not ok:
                failed.append("%s: %s" % (what, message))

    # reduced motion and Italian page: the section is there, still, with its end state
    for path, frag in (("", "#reduced"), ("it/", "#snap"), ("es/", "#snap")):
        out, err = swift("eval-url.swift", URL + path + frag, "390", "844", STATE % "null")
        got = line(out, "eval: ")
        what = "state %s%s" % (path, frag)
        if not got or isinstance(got[0], str):
            failed.append("%s: no answer (%s)" % (what, (out + err).strip()[-300:]))
            continue
        s = got[0]
        results[what] = s
        print("%s: live=%s count=%s order=%s" % (what, s["live"], s["count"], s["order"]))
        if " ai day cine " not in " %s " % s["order"]:  # #social follows #cine since T1573
            failed.append("%s: #day is not between #ai and #cine" % what)
        if frag == "#reduced" and (s["live"] or s["count"] != "24" or s["reel"] != 1 or not s["wide"]):
            failed.append("%s: the end state is not shown" % what)
        if frag == "#reduced":
            print("%s: blocks=%s heights=%s triggers=%s (page %s) animations=%s (page, while loading: %s) gap=%s" % (
                what, s["blocks"], s["blockHeights"], s["triggers"], s["allTriggers"], s["animations"], s["pageAnimations"], s["gap"]))
            if s["blocks"] != 5 or min(s["blockHeights"]) < 100 or s["triggers"] or s["allTriggers"] or s["animations"] or s["gap"]:
                failed.append("%s: want 5 still blocks, 0 triggers, 0 animations, no gap" % what)
    with open(os.path.join(OUT, "check.json"), "w") as fh:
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
