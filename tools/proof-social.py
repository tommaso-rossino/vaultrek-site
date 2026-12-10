#!/usr/bin/env python3
"""Proof of "Post it. Plan it. See how it did." (#social, T1571 design, T1572 texts, T1573 home) on the packed site.

Serves dist/ (run tools/build-lang.py and tools/pack.py first) with tools/serve-dist.py and opens it in WebKit
(the engine of Safari) at 1440x900 and 390x844, on /, /it/ and /es/. Checks, written to prove/social/checks.json:
- no JS error, no request to another host, the section sits between #cine and #pricing, the heading is the one of the language;
- motion: the section is live, its pinned stage is exactly one screen high (100svh), the pin is +=200% (desktop) / +=190% (phone);
- no layout shift: the page below the section does not move when the four screens load, and every screen is decoded;
- the screens come from the versioned folder of the package, also on /it/ and /es/ (srcset of <picture> gets ../);
- reduced motion (#reduced): nothing pinned, the three screens in a row, all three steps on, the plan line visible;
- the whole page scrolls top to bottom without an error.
Photos (6, prove/social/): en/it/es x 1440/390, light and dark, motion and calm.
Usage: python3 -I sito-web/tools/proof-social.py      (ends with "all good" or exit 1)
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(SITE, "prove", "social")
PORT = 8835  # 8834 is the design prototype of the section (T1571)
URL = "http://127.0.0.1:%d/" % PORT
HEADINGS = {"": "Post it. Plan it. See how it did.", "it/": "Pubblicalo. Programmalo. Guarda com'è andato.",
            "es/": "Publícalo. Prográmalo. Mira cómo te fue."}
SIZES = ((1440, 900, 2.0), (390, 844, 1.9))
failed = []
facts = {}

HELPERS = (
    "(window.S={"
    "sec:function(){return document.getElementById('social')},"
    # js/site.js loads the scenes from #ai down (the "far" chunk, T1585) only when #ai comes near; their pins make the
    # page longer, so every measure waits for it: S.far() asks for it and says whether it is in and measured
    "far:function(){if(!S.asked&&window.VaultrekChunk){S.asked=1;VaultrekChunk('far').then(function(){S.farIn=true})}return !!S.farIn},"
    "st:function(){var s=S.sec();return window.ScrollTrigger?ScrollTrigger.getAll().filter(function(t){return t.pin&&t.trigger===s})[0]:null},"
    "go:function(y){scrollTo(0,y);dispatchEvent(new Event('scroll'));if(window.ScrollTrigger){ScrollTrigger.update();for(var i=0;i<6;i++)gsap.ticker.tick()}return Math.round(scrollY)},"
    "at:function(f){var t=S.st();return S.go(t?t.start+(t.end-t.start)*f:S.sec().getBoundingClientRect().top+scrollY)},"
    "below:function(){return Math.round(document.getElementById('pricing').getBoundingClientRect().top+scrollY)},"
    "imgs:function(){return [].map.call(S.sec().querySelectorAll('img'),function(i){return {src:i.currentSrc.replace(location.origin,''),w:i.naturalWidth,done:i.complete}})},"
    "state:function(){var s=S.sec(),p=s.querySelector('.xpin'),t=S.st(),vis=function(e){return e.offsetWidth>0&&getComputedStyle(e).display!=='none'};"
    "return {live:s.classList.contains('live'),pinH:p.offsetHeight,vh:innerHeight,pin:t?Math.round((t.end-t.start)/innerHeight*100)/100:0,"
    "order:[].map.call(document.querySelectorAll('main>section,body>section,section[id]'),function(e){return e.id}).filter(function(v,i,a){return v&&a.indexOf(v)===i}).join(' '),"
    "h:s.querySelector('h2').innerHTML.replace(/<br>/g,' ').replace(/<[^>]+>/g,'').replace(/\\s+/g,' ').trim(),lang:document.documentElement.lang,"
    "shots:[].filter.call(s.querySelectorAll('.xw'),vis).length,phone:vis(s.querySelector('.xpw')),"
    "steps:[].map.call(s.querySelectorAll('.xb'),function(e){return +getComputedStyle(e).opacity}),"
    "one:+getComputedStyle(s.querySelector('.xone')).opacity,wide:document.documentElement.scrollWidth<=innerWidth,"
    "text:[Math.round(s.querySelector('.xl').getBoundingClientRect().top),Math.round(s.querySelector('.xl').getBoundingClientRect().bottom),"
    "Math.round(document.getElementById('top').getBoundingClientRect().bottom)]}},"
    "all:function(){var h=document.documentElement.scrollHeight;for(var y=0;y<=h;y+=Math.round(innerHeight/2))S.go(y);S.go(h);return Math.round(scrollY)}"
    "},1)"
)


def swift(tool, *args):
    res = subprocess.run(["swift", os.path.join(SITE, "tools", tool)] + list(args), capture_output=True, text=True, timeout=400)
    return res.stdout + res.stderr


def expect(name, ok, value):
    facts[name] = {"ok": bool(ok), "value": value}
    print("%s %s: %s" % ("ok  " if ok else "FAIL", name, json.dumps(value, ensure_ascii=False)[:300]))
    if not ok:
        failed.append(name)


def run_eval(page, frag, width, height, exprs):
    out = swift("eval-url.swift", URL + page + frag, str(width), str(height), HELPERS, *exprs)
    found = [l for l in out.splitlines() if l.startswith("eval: ")]
    errs = [l for l in out.splitlines() if l.startswith("errors: ")]
    if not found:
        expect("%s%s %d: page answered" % (page, frag, width), False, out.strip()[-300:])
        return None, None
    return json.loads(found[0][6:])[1:], json.loads(errs[0][8:]) if errs else None


FAR_WAIT = ["S.far()"] * 4  # 0.7 s apart: the last one must say the "far" chunk is in


def far_in(what, values):
    """Drops the FAR_WAIT answers; None (and a FAIL) when the "far" chunk never came in."""
    if not values[len(FAR_WAIT) - 1]:
        expect(what + ': the "far" chunk is loaded before measuring', False, values[:len(FAR_WAIT)])
        return None
    return values[len(FAR_WAIT):]


def checks():
    for page in ("", "it/", "es/"):
        for width, height, pin in SIZES:
            what = "/%s %d" % (page, width)
            v, errs = run_eval(page, "", width, height, FAR_WAIT + [
                "S.below()", "S.imgs()",
                "S.go(S.sec().getBoundingClientRect().top+scrollY-700)", "S.imgs()", "S.imgs()", "S.below()",
                "S.at(0.5),S.state()", "S.all()",
            ])
            if v:
                v = far_in(what, v)
            if v:
                st = v[6]
                expect(what + ": no JS error while scrolling the whole page", errs == [], errs)
                expect(what + ": section between #cine and #pricing", " cine social pricing " in " %s " % st["order"], st["order"])
                expect(what + ": heading in the language of the page", st["h"] == HEADINGS[page] and st["lang"] == (page[:2] or "en"), [st["h"], st["lang"]])
                expect(what + ": live, pinned stage = one screen (100svh)", st["live"] and st["pinH"] == st["vh"], [st["live"], st["pinH"], st["vh"]])
                expect(what + ": pin length %s screens" % pin, abs(st["pin"] - pin) < 0.02, st["pin"])
                expect(what + ": nothing wider than the screen", st["wide"], st["wide"])
                if width >= 900:
                    expect(what + ": text column between the header and the bottom", st["text"][0] >= st["text"][2] and st["text"][1] <= height, st["text"])
                expect(what + ": screens not loaded before the section is near (lazy)", sum(1 for i in v[1] if i["w"]) == 0, v[1])
                expect(what + ": four screens loaded from the versioned folder", len(v[4]) == 4 and all(i["w"] == 564 and "/v/" in i["src"] and "/img/social/" in i["src"] for i in v[4]), v[4])
                expect(what + ": no layout shift when the screens load (#pricing does not move)", v[0] == v[5], [v[0], v[5]])
            if width >= 900:
                # short desktop screens: the Italian and Spanish titles take 4 lines, the column is scaled to fit (T1573)
                for w, h in ((1280, 720), (1024, 700)):
                    v2, _ = run_eval(page, "", w, h, FAR_WAIT + ["S.at(0.3),S.state()", "S.at(0.95),S.state()"])
                    if v2:
                        v2 = far_in("/%s %dx%d" % (page, w, h), v2)
                    if v2:
                        expect("/%s %dx%d: text column between the header and the bottom" % (page, w, h),
                               all(s["text"][0] >= s["text"][2] and s["text"][1] <= h for s in v2), [s["text"] for s in v2])
            v, errs = run_eval(page, "#reduced", width, height, ["S.go(S.sec().getBoundingClientRect().top+scrollY-200),S.state()", "S.all()"])
            if v:
                st = v[0]
                expect(what + " reduced: no JS error", errs == [], errs)
                expect(what + " reduced: nothing pinned, no phone, three screens in a row, steps and plan line on",
                       not st["live"] and st["pin"] == 0 and not st["phone"] and st["shots"] == 3 and st["steps"] == [1, 1, 1] and st["one"] == 1, st)


def photos():
    # page, width, height, theme, hash, fraction of the pinned scroll (None = calm, top of the section), name
    plan = [
        ("", 1440, 900, "light", "", 0.53, "en-1440-light-plan"),
        ("", 390, 844, "dark", "", 0.27, "en-390-dark-connected"),
        ("it/", 1440, 900, "dark", "", 0.83, "it-1440-dark-results"),
        ("it/", 390, 844, "light", "", 0.99, "it-390-light-included"),
        ("es/", 1440, 900, "dark", "#reduced", None, "es-1440-dark-calm"),
        ("es/", 390, 844, "light", "", 0.53, "es-390-light-plan"),
    ]
    for page, width, height, theme, frag, f, name in plan:
        out = os.path.join(OUT, name + ".png")
        go = "S.at(%s)" % f if f is not None else "S.go(S.sec().getBoundingClientRect().top+scrollY+60)"
        # first the "far" chunk (its pins move the section), then near the section (the screens start loading
        # 1000 px before), then the moment
        res = swift("snap-js.swift", URL + page + frag, str(width), str(height), theme,
                    out + ".far.png", HELPERS + ",S.far()", out + ".pre.png",
                    "S.far()&&S.go(S.sec().getBoundingClientRect().top+scrollY-600)", out, go)
        report = [l for l in res.splitlines() if l.startswith("report: ")]
        rep = json.loads(report[0][8:]) if report else None
        far = [l for l in res.splitlines() if l.startswith("ok " + out + ".pre.png ")]
        for extra in (".far.png", ".pre.png"):
            if os.path.exists(out + extra):
                os.remove(out + extra)
        if not (far and far[0].split()[-1] not in ("false", "0")):
            expect('photo %s: the "far" chunk is loaded before the photo' % name, False, far or res.strip()[-300:])
        expect("photo %s" % name, rep is not None and rep["errors"] == [] and rep["external"] == [] and os.path.exists(out), rep or res.strip()[-300:])


def main():
    if not os.path.exists(os.path.join(SITE, "dist", "index.html")):
        sys.exit("dist/ is missing: run tools/build-lang.py and tools/pack.py first")
    os.makedirs(OUT, exist_ok=True)
    server = subprocess.Popen([sys.executable, "-I", os.path.join(SITE, "tools", "serve-dist.py"), str(PORT)],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(40):
            try:
                urllib.request.urlopen(URL, timeout=1)
                break
            except OSError:
                time.sleep(0.25)
        todo = sys.argv[1] if len(sys.argv) > 1 else "all"
        if todo in ("all", "checks"):
            checks()
        if todo in ("all", "photos"):
            photos()
    finally:
        server.terminate()
    with open(os.path.join(OUT, "checks.json"), "w") as fh:
        json.dump(facts, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    if failed:
        print("FAILED: %d\n  %s" % (len(failed), "\n  ".join(failed)))
        sys.exit(1)
    print("all good")


if __name__ == "__main__":
    main()
