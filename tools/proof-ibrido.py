#!/usr/bin/env python3
"""Proof photos and checks of scene A inside the home page (T1557), written to prove/8-ibrido/.

Modelled on tools/proof-girato.py, but on the real home page: #girato sits between the hero and "How it works",
as the bridge of design/sito-ibrido/SCHEDA.md (T1554): 360vh (330vh on phones), no logo, no red button, a link to #story.
Photos: 6 scroll positions of the scene at 1440x900 and 390x844, dark and light (live canvas; the iPhone fallback at 390),
the two seams (hero -> scene, scene -> How it works), the reduced-motion page, and the Italian and Spanish pages.
Checks (check-js.swift, eval-url.swift) on /, /it/ and /es/: no JS error, no request to another host, no ScrollSmoother,
one Lenis only, the version picked by each address, the section order, and the translated texts in the page.
Lazy (T1562): nothing of the scene is loaded or drawn at load, and its frame loop runs 0 frames off screen.
Usage: python3 -I sito-web/tools/proof-ibrido.py [photos|checks|lazy]   (default: all)
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(SITE, "prove", "8-ibrido")
PORT = 8830  # not 8800-8829: the preview or another proof may be running
URL = "http://localhost:%d/" % PORT
FONTS = {"Archivo Black", "Inter", "JetBrains Mono"}
NAMES = ["1-cloud", "2-clips", "3-picked", "4-kept", "5-cut", "6-end"]
STEPS = [0.04, 0.27, 0.42, 0.60, 0.82, 0.97]
# width, height, scroll inside the section in screens (desktop 360vh -> 2.6, phone 330vh -> 2.3)
SIZES = ((1440, 900, 2.6), (390, 844, 2.3))
ORDER = "hero girato story ultra ai day cine pricing faq download"
HEADINGS = {"": "Footage in. First cut out.", "it/": "Entra il girato. Esce un primo montaggio.", "es/": "Entra el material. Sale un primer corte."}
failed = []
results = {}


def swift(tool, *args):
    res = subprocess.run(["swift", os.path.join(SITE, "tools", tool)] + list(args), capture_output=True, text=True, timeout=300)
    return res.stdout, res.stderr


def line(out, prefix):
    found = [l for l in out.splitlines() if l.startswith(prefix)]
    return json.loads(found[0][len(prefix):]) if found else None


def shoot(page, frag, theme, width, height, ys, names):
    prefix = os.path.join(OUT, "tmp-%d-%s" % (width, theme))
    out, err = swift("snap-url.swift", URL + page + frag, str(width), str(height), theme, prefix, *ys)
    what = "%s%s %d %s" % (page, frag, width, theme)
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
    print("photos %-36s errors=%s external=%s" % (what, report["errors"], report["external"]))


def steps(width, height, screens, picked=None):
    return ["@girato+%d" % round(q * screens * height) for k, q in enumerate(STEPS) if picked is None or k in picked]


def photos():
    for theme in ("dark", "light"):
        for width, height, screens in SIZES:
            shoot("", "#live,snap,t=4.2", theme, width, height, steps(width, height, screens),
                  ["live-%d-%s-%s.png" % (width, theme, n) for n in NAMES])
        shoot("", "#iphone,snap", theme, 390, 844, steps(390, 844, 2.3), ["iphone-390-%s-%s.png" % (theme, n) for n in NAMES])
        # seams: the last third of the hero with the scene coming in, and the scene leaving for "How it works"
        shoot("", "#live,snap,t=4.2", theme, 1440, 900, ["@girato+-450", "@story+-450", "@story+0"],
              ["seam-1440-%s-%s.png" % (theme, n) for n in ("1-hero-scene", "2-scene-story", "3-story")])
        shoot("", "#live,snap,t=4.2", theme, 390, 844, ["@girato+-420", "@story+-420", "@story+0"],
              ["seam-390-%s-%s.png" % (theme, n) for n in ("1-hero-scene", "2-scene-story", "3-story")])
        shoot("", "#reduced,snap", theme, 1440, 900, ["@girato"], ["reduced-1440-%s.png" % theme])
        shoot("", "#reduced,snap", theme, 390, 844, ["@girato", "@girato+500"], ["reduced-390-%s.png" % theme, "reduced-390-%s-b.png" % theme])
    picked = (0, 3, 5)
    for code in ("it", "es"):
        for theme, (width, height, screens) in (("dark", SIZES[0]), ("light", SIZES[1])):
            shoot(code + "/", "#live,snap,t=4.2", theme, width, height, steps(width, height, screens, picked),
                  ["%s-%d-%s-%s.png" % (code, width, theme, NAMES[k]) for k in picked])


def checks():
    order = "[].map.call(document.querySelectorAll('main > section, body > section'),function(s){return s.id}).join(' ')"
    mode = "(function(){var s=document.getElementById('girato');return s.girato.mode+'/'+s.girato.why})()"
    heading = "document.getElementById('girato-h').textContent"
    for page in ("", "it/", "es/"):
        for frag in ("", "#reduced"):
            for width, height in ((1440, 900), (390, 844)):
                what = "/%s %dx%d%s" % (page, width, height, " " + frag[1:] if frag else "")
                out, err = swift("check-js.swift", URL + page + frag, str(width), str(height))
                report = line(out, "check: ")
                if report is None:
                    failed.append("check %s: no report (%s)" % (what, (out + err).strip()[-300:]))
                    continue
                results["check " + what] = report
                print("check %-24s %s" % (what, json.dumps(report)))
                if report["js"]:
                    failed.append("check %s: JS errors %s" % (what, report["js"]))
                if report["external"]:
                    failed.append("check %s: external requests %s" % (what, report["external"]))
                if report["scrollSmoother"]:
                    failed.append("check %s: ScrollSmoother is loaded" % what)
                if frag:
                    moving = [k for k in ("gsapTweens", "scrollTriggers", "pins", "lenis", "cssRunning", "stylesChangedByScroll") if report[k]
                              # the 0.3 s opacity fade of #story/#ultra stays in reduced mode (css/story.css, same rule as proof-story.py):
                              # an off-screen web view never advances it, so it can be caught at t=0 when its block came in late (T1585)
                              and not (k == "cssRunning" and set(report[k]) <= {"opacity"})]
                    if moving or not report["rm"]:
                        failed.append("check %s: reduced motion still has %s" % (what, moving or "no rm class"))
        out, err = swift("eval-url.swift", URL + page, "1440", "900", order, heading, mode)
        got = line(out, "eval: ") or [None, None, None]
        results["page /%s" % page] = got
        print("page /%-4s %s" % (page, got))
        if got[0] != ORDER:
            failed.append("/%s: sections are %r, expected %r" % (page, got[0], ORDER))
        if got[1] != HEADINGS[page]:
            failed.append("/%s: heading of the scene is %r, expected %r" % (page, got[1], HEADINGS[page]))
        if got[2] != "live/fast":
            failed.append("/%s: the scene runs as %s, expected live/fast" % (page, got[2]))
    # the bridge: height in screens, no logo, no store button, the link goes to "How it works", cut and counter still shown at the end
    bridge = ("(function(){var s=document.getElementById('girato'),a=s.querySelector('a.g-next');"
              "window.scrollTo(0,s.offsetTop+s.offsetHeight-innerHeight-4);window.dispatchEvent(new Event('scroll'));"
              "if(window.ScrollTrigger)ScrollTrigger.update();if(window.gsap)gsap.ticker.tick();"
              "return {vh:+(s.offsetHeight/innerHeight).toFixed(2),logo:!!s.querySelector('.g-logo'),dl:s.querySelectorAll('[data-dl],[data-soon]').length,"
              "href:a&&a.getAttribute('href'),cut:+getComputedStyle(s.querySelector('.g-cut')).opacity,"
              "count:+getComputedStyle(s.querySelector('.g-count')).opacity}})()")
    for width, height, vh in ((1440, 900, 3.6), (390, 844, 3.3)):
        out, err = swift("eval-url.swift", URL, str(width), str(height), bridge)
        got = (line(out, "eval: ") or [None])[0]
        results["bridge %d" % width] = got
        print("bridge %4d %s" % (width, json.dumps(got)))
        if not got or abs(got["vh"] - vh) > 0.02 or got["logo"] or got["dl"] or got["href"] != "#story" or got["cut"] < 0.99 or got["count"] < 0.99:
            failed.append("bridge at %d: %s, expected %svh, no logo, no store button, link to #story, cut and counter shown at the end" % (width, got, vh))
    for frag, width, height, want in (("#iphone", 390, 844, "still/iphone"), ("#reduced", 1440, 900, "calm/reduced"), ("#still", 1440, 900, "still/forced")):
        out, err = swift("eval-url.swift", URL + frag, str(width), str(height), mode)
        got = line(out, "eval: ")
        got = got[0] if got else None
        results["mode %s %d" % (frag, width)] = got
        print("mode %-10s %4d %s" % (frag, width, got))
        if got != want:
            failed.append("mode %s at %d: %s, expected %s" % (frag, width, got, want))


def lazy():
    """T1562: the scene loads nothing and draws nothing before it is needed, and its frame loop stops off screen.
    An off-screen web view never fires requestAnimationFrame, so each frame is a manual gsap.ticker.tick():
    the scene counts the frames its own ticker listener runs (girato.frames), which must stay at 0 off screen."""
    # other sections use the same img/clip/ files, so the scene counts the images it asks for itself (girato.requested);
    # img/girato/ (the iPhone frames) belongs to the scene only and is also read from the resource list
    state = ("(function(){var s=document.getElementById('girato'),g=s.girato||{};"
             "return {files:g.requested||0,stills:performance.getEntriesByType('resource').filter(function(e){return /img\\/girato\\//.test(e.name)}).length,"
             "woken:!!g.woken,canvas:s.querySelector('canvas').width,top:+(s.getBoundingClientRect().top/innerHeight).toFixed(2),"
             "mode:g.mode+'/'+g.why}})()")

    def go(where):
        return ("(function(){var s=document.getElementById('girato');window.scrollTo(0,%s);"
                "window.dispatchEvent(new Event('scroll'));if(window.ScrollTrigger)ScrollTrigger.update();return scrollY})()" % where)
    frames = ("(function(){var g=document.getElementById('girato').girato;if(!g||g.frames==null)return null;"
              "var f=g.frames;for(var i=0;i<30;i++)gsap.ticker.tick();return g.frames-f})()")
    inside = "s.offsetTop+Math.round(s.offsetHeight*0.3)"
    below = "s.offsetTop+s.offsetHeight+innerHeight*2"
    exprs = [state, go("0"), frames, go(inside), frames, state, go(below), frames, go(inside), frames]
    names = ["load", "-", "above", "-", "inside", "after", "-", "below", "-", "back"]
    for frag, width, height in (("", 1440, 900), ("", 390, 844), ("#iphone", 390, 844), ("#reduced", 1440, 900)):
        for page in (("", "it/", "es/") if not frag and width == 1440 else ("",)):
            what = "/%s%s %d" % (page, frag, width)
            out, err = swift("eval-url.swift", URL + page + frag, str(width), str(height), *exprs)
            got = line(out, "eval: ")
            errors = [l for l in out.splitlines() if l.startswith("errors:")]
            if got is None:
                failed.append("lazy %s: no report (%s)" % (what, (out + err).strip()[-300:]))
                continue
            got = {n: v for n, v in zip(names, got) if n != "-"}
            got["js"] = errors[0][len("errors: "):] if errors else "?"
            results["lazy " + what] = got
            print("lazy %-16s %s" % (what, json.dumps(got)))
            if got["js"] != "[]":
                failed.append("lazy %s: JS errors %s" % (what, got["js"]))
            load = got["load"]
            if load["files"] or load["stills"] or load["woken"] or load["canvas"] != 300:
                failed.append("lazy %s: at load the scene already asked for %d webp (%d iPhone frames), woken=%s, canvas width %s (300 = untouched)"
                              % (what, load["files"], load["stills"], load["woken"], load["canvas"]))
            if frag == "#reduced":
                if got["inside"] or got["after"]["files"] or got["after"]["stills"]:
                    failed.append("lazy %s: the calm version runs frames or loads webp: %s" % (what, got))
                continue
            if got["above"] != 0 or got["below"] != 0:  # the frame count off screen must be exactly 0
                failed.append("lazy %s: %s frames above and %s below the scene, expected 0" % (what, got["above"], got["below"]))
            if got["inside"] != 30 or got["back"] != 30:
                failed.append("lazy %s: %s frames inside and %s back inside, expected 30" % (what, got["inside"], got["back"]))
            if not got["after"]["woken"] or not got["after"]["files"]:
                failed.append("lazy %s: inside the scene nothing was loaded: %s" % (what, got["after"]))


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
        if todo in ("all", "lazy"):
            lazy()
    finally:
        server.terminate()
    if results:
        with open(os.path.join(OUT, "check-%s.json" % todo), "w") as fh:
            json.dump(results, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
    print("FAILED:\n  " + "\n  ".join(failed) if failed else "all good")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
