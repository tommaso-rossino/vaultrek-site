#!/usr/bin/env python3
"""Proof photos and checks of pricing, FAQ, DOWNLOAD banner and footer (T1450), written to prove/5-fondo/.

Photos: the 4 blocks at 1440x900 and 390x844, dark and light, plus the whole page with reduced motion (one long png).
Checks: JS errors, requests to other hosts, what GSAP animates, reduced motion standing still (check-js.swift);
texts (no currency, no "privacy choices"), one place for DOWNLOAD_URL; behaviour read from the live page
(eval-url.swift): numbers, band angle, progress bar, entrances, store link, menu anchors.
Usage: python3 -I sito-web/tools/proof-end.py [photos|checks|all]   (default: all)
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(SITE, "prove", "5-fondo")
STACK = os.path.normpath(os.path.join(SITE, "..", "design", ".strumenti-f-lama", "impila.swift"))
PORT = 8805  # not 8800 / 8801: another proof may be running
URL = "http://localhost:%d/" % PORT
FONTS = {"Archivo Black", "Inter", "JetBrains Mono"}
# transform and opacity only; the others are plain numbers: count (pricing rows), chars / picked (ai.js), q (story.js)
ALLOWED = {"autoAlpha", "xPercent", "yPercent", "x", "y", "opacity", "scale", "scaleX", "scaleY", "rotation", "rotationX", "rotationY", "skewX",
           "strokeDashoffset", "count", "chars", "picked", "snap", "q"}
STORE = "https://apps.apple.com/app/id0000000000"
failed = []
facts = {}


def swift(path, *args):
    res = subprocess.run(["swift", path] + list(args), capture_output=True, text=True, timeout=600)
    return res.stdout, res.stderr


def tool(name):
    return os.path.join(SITE, "tools", name)


def line(out, prefix):
    found = [l for l in out.splitlines() if l.startswith(prefix)]
    return json.loads(found[0][len(prefix):]) if found else None


def read_report(out, err, what):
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
    print("photos %-30s errors=%s external=%s" % (what, report["errors"], report["external"]))


def shoot(frag, theme, width, height, ys, names):
    prefix = os.path.join(OUT, "tmp-%d-%s" % (width, theme))
    out, err = swift(tool("snap-url.swift"), URL + frag, str(width), str(height), theme, prefix, *ys)
    read_report(out, err, "%s %d %s" % (frag, width, theme))
    for y, name in zip(ys, names):
        if os.path.exists("%s-%s.png" % (prefix, y)):
            os.replace("%s-%s.png" % (prefix, y), os.path.join(OUT, name))


def whole_page(theme, width, height, header, out_width):
    """Reduced-motion page, shot in steps of one screen minus the fixed header and joined in one png."""
    step = height - header
    ys = [str(step * i) for i in range(70)]
    prefix = os.path.join(OUT, "tmp-page-%d-%s" % (width, theme))
    out, err = swift(tool("snap-url.swift"), URL + "#reduced,snap", str(width), str(height), theme, prefix, *ys)
    read_report(out, err, "whole page %d %s" % (width, theme))
    parts, seen, files = [], set(), []
    for row in out.splitlines():
        p = row.split()
        if len(p) >= 4 and p[0] == "ok" and p[2] == "scrollY":
            files.append(p[1])
            if p[3] not in seen:
                seen.add(p[3])
                parts += [p[1], p[3]]
    name = "reduced-page-%d-%s.png" % (width, theme)
    out, err = swift(STACK, os.path.join(OUT, name), str(out_width), str(header), "2", *parts)
    print("  " + (out.strip() or err.strip()[-300:]))
    if not os.path.exists(os.path.join(OUT, name)):
        failed.append("whole page %d %s: not written" % (width, theme))
    for f in files:
        if os.path.exists(f):
            os.remove(f)


def photos():
    names = ["1-pricing", "2-faq", "3-banner", "3b-banner-entering", "4-footer"]
    for theme in ("dark", "light"):
        for width, height in ((1440, 900), (390, 844)):
            # 3b: the banner one third into the screen (band steeper, word shifted); 4: the bottom of the page
            ys = ["@pricing", "@faq", "@download", "@faq+%d" % round(height * 0.45), "p1"]
            shoot("#snap,t=4.2", theme, width, height, ys, ["%d-%s-%s.png" % (width, theme, n) for n in names])
            shoot("#reduced,snap", theme, width, height, ["@pricing", "@download"],
                  ["reduced-%d-%s-%s.png" % (width, theme, n) for n in ("1-pricing", "3-banner")])
    whole_page("dark", 1440, 900, 92, 720)
    whole_page("light", 1440, 900, 92, 720)
    whole_page("dark", 390, 844, 72, 390)
    whole_page("light", 390, 844, 72, 390)


def js_checks():
    results = {}
    for frag in ("", "#reduced"):
        for width, height in ((1440, 900), (390, 844), (375, 667)):
            what = "%dx%d%s" % (width, height, " reduced" if frag else "")
            out, err = swift(tool("check-js.swift"), URL + frag, str(width), str(height))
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
    with open(os.path.join(OUT, "check-js.json"), "w") as fh:
        json.dump(results, fh, indent=2)
        fh.write("\n")


def text_checks():
    html = open(os.path.join(SITE, "index.html"), encoding="utf-8").read()
    body = re.sub(r"<!--.*?-->", "", html[html.index("<body"):], flags=re.S)
    start = body.index('<section id="pricing"')
    tail = re.sub(r"<[^>]+>", " ", body[start:])
    for bad in ("privacy choices", "sell or share", "free forever", "android", "creator or pro"):
        if bad in body.lower():
            failed.append("text: found %r" % bad)
    money = re.findall(r"[$€£¥]|\b(?:USD|EUR|GBP)\b", tail)
    if money:
        failed.append("text: currency in the last sections %s" % money)
    for legal in ("privacy.html", "terms.html", "support.html", "delete-data.html", "licenses.html"):
        if 'href="%s"' % legal not in body or not os.path.exists(os.path.join(SITE, legal)):
            failed.append("text: footer link %s missing" % legal)
    if len(re.findall(r"<details\b", body)) != 4:
        failed.append("text: the FAQ must have 4 native details")
    # DOWNLOAD_URL is defined in js/config.js only; end.js reads it; no page carries a store address
    owners = []
    for folder, _, files in os.walk(SITE):
        if os.sep + "prove" in folder or os.sep + "vendor" in folder or os.sep + "tools" in folder or os.sep + "dist" in folder:  # dist/ is the packed copy (tools/pack.py)
            continue
        for name in files:
            if name.endswith((".html", ".js", ".css")):
                text = open(os.path.join(folder, name), encoding="utf-8").read()
                if re.search(r"DOWNLOAD_URL\s*:", text) or "apps.apple.com" in text:
                    owners.append(name)
    if owners != ["config.js"]:
        failed.append("text: DOWNLOAD_URL / store address defined in %s (expected config.js only)" % owners)
    facts["text"] = {"details": 4, "currency": money, "downloadUrlDefinedIn": owners}
    print("text   details=4 currency=%s DOWNLOAD_URL in %s" % (money, owners))


HELPERS = (
    "(window.T={"
    "rot:function(s){var m=new DOMMatrix(getComputedStyle(document.querySelector(s)).transform);return Math.round(Math.atan2(m.b,m.a)*1800/Math.PI)/10},"
    "mx:function(s){var m=new DOMMatrix(getComputedStyle(document.querySelector(s)).transform);return {a:Math.round(m.a*1000)/1000,e:Math.round(m.e)}},"
    "counts:function(){return [].map.call(document.querySelectorAll('#pricing .count'),function(e){return e.textContent})},"
    "ops:function(){return [].map.call(document.querySelectorAll('.en'),function(e){return +getComputedStyle(e).opacity})},"
    "top:function(id){return Math.round(document.getElementById(id).getBoundingClientRect().top)},"
    "go:function(y){scrollTo(0,y);dispatchEvent(new Event('scroll'));if(window.ScrollTrigger){ScrollTrigger.update();gsap.ticker.tick()}return Math.round(scrollY)},"
    "at:function(id,off){return T.go(document.getElementById(id).getBoundingClientRect().top+scrollY+(off||0))},"
    "end:function(){return T.go(document.documentElement.scrollHeight-innerHeight)},"
    "tick:function(){gsap.ticker.tick();return 1},"
    "dl:function(){return [].map.call(document.querySelectorAll('a[data-dl]'),function(a){return [a.getAttribute('href'),a.textContent]})},"
    "soon:function(){return [].map.call(document.querySelectorAll('[data-soon]'),function(e){return e.hidden})}"
    "},1)"
)


def run_eval(what, frag, width, height, exprs, pre=None):
    args = [URL + frag, str(width), str(height)]
    if pre:
        args += ["--pre", pre]
    out, err = swift(tool("eval-url.swift"), *(args + [HELPERS] + exprs))
    values = line(out, "eval: ")
    errors = line(out, "errors: ")
    if values is None:
        failed.append("%s: no result (%s)" % (what, err.strip()[-300:]))
        return None
    if errors:
        failed.append("%s: JS errors %s" % (what, errors))
    return values[1:]


def expect(what, ok, got):
    print("%-6s %-58s %s" % ("ok" if ok else "FAIL", what, json.dumps(got)))
    facts[what] = got
    if not ok:
        failed.append("%s: got %s" % (what, json.dumps(got)))


def near(a, b, tol):
    return isinstance(a, (int, float)) and abs(a - b) <= tol


def live_checks():
    for width, height in ((1440, 900), (390, 844)):
        size = "%dx%d" % (width, height)

        # --- reduced motion: end state, nothing follows the scroll ---
        v = run_eval("reduced " + size, "#reduced", width, height, [
            "{counts:T.counts(),band:T.rot('#band'),prog:getComputedStyle(document.querySelector('.prog')).display,ops:T.ops(),open:document.querySelectorAll('#faq details[open]').length}",
            "T.end()",
            "{band:T.rot('#band'),word:T.mx('#bandW').e,blade:T.mx('.fblade').a,counts:T.counts()}",
        ])
        if v:
            expect("reduced %s: numbers at their value" % size, v[0]["counts"] == ["7", "2", "30"] and v[2]["counts"] == ["7", "2", "30"], v[0]["counts"])
            expect("reduced %s: band still at -6 deg" % size, v[0]["band"] == -6 and v[2]["band"] == -6 and v[2]["word"] == 0, [v[0]["band"], v[2]["band"], v[2]["word"]])
            expect("reduced %s: no progress bar, blocks visible" % size, v[0]["prog"] == "none" and set(v[0]["ops"]) == {1}, [v[0]["prog"], v[0]["ops"]])
            expect("reduced %s: footer blade drawn" % size, v[2]["blade"] > 0.99, v[2]["blade"])
            expect("reduced %s: first question open (native details)" % size, v[0]["open"] == 1, v[0]["open"])

        # --- motion: entrances, counters, banner, progress bar ---
        v = run_eval("motion " + size, "", width, height, [
            "gsap.ticker.lagSmoothing(0),{counts:T.counts(),ops:T.ops(),prog:T.mx('.prog').a}",
            "T.at('pricing')",
            "T.tick()",
            "T.tick()",
            "T.tick(),{first:T.counts()[0],head:T.ops()[0]}",
            "T.at('faq',-innerHeight)",  # the bottom of pricing: every row has entered
            "T.tick()",
            "T.tick()",
            "T.tick(),{counts:T.counts(),ops:T.ops().slice(0,5)}",
            "T.at('download',-innerHeight/2),{band:T.rot('#band'),word:T.mx('#bandW').e/innerWidth}",
            "T.at('download'),{band:T.rot('#band'),word:T.mx('#bandW').e/innerWidth,cta:T.mx('.dcta').e}",
            "T.end(),{prog:T.mx('.prog').a,band:T.rot('#band')}",
        ])
        if v:
            expect("motion %s: rows start hidden with 0" % size, v[0]["counts"] == ["0", "0", "0"] and set(v[0]["ops"]) == {0} and v[0]["prog"] == 0, [v[0]["counts"], v[0]["ops"]])
            expect("motion %s: first row counted to 7 once on screen" % size, v[4] == {"first": "7", "head": 1}, v[4])
            expect("motion %s: rows in, numbers counted to 7 / 2 / 30" % size, v[8]["counts"] == ["7", "2", "30"] and set(v[8]["ops"]) == {1}, v[8])
            expect("motion %s: banner half-way in = -8 deg, word +7.5vw" % size, near(v[9]["band"], -8, 0.15) and near(v[9]["word"], 0.075, 0.004), v[9])
            expect("motion %s: banner on screen = -6 deg, word centred, button still" % size, near(v[10]["band"], -6, 0.15) and near(v[10]["word"], 0, 0.004) and v[10]["cta"] == 0, v[10])
            expect("motion %s: progress bar full at the bottom, band within -10..-2" % size, v[11]["prog"] > 0.995 and -6 < v[11]["band"] <= -2, v[11])

    # --- store link: empty config = "Coming soon" to #download; with a link every main button opens it ---
    v = run_eval("config empty", "#reduced", 1440, 900, ["{dl:T.dl(),soon:T.soon()}"])
    if v:
        # 4 main buttons plus "Get early access" of "A day of editing" (T1538); scene A is a bridge with no button (T1554)
        labels = sorted(row[1] for row in v[0]["dl"])
        expect("config empty: 5 buttons point to #download, 4 say Coming soon and 1 Get early access",
               all(row[0] == "#download" for row in v[0]["dl"]) and labels == ["Coming soon"] * 4 + ["Get early access"] and not any(v[0]["soon"]), v[0]["dl"])
    pre = "Object.defineProperty(window,'VAULTREK_CONFIG',{get:function(){return {DOWNLOAD_URL:'%s'}},set:function(){}});" % STORE
    v = run_eval("config with link", "#reduced", 1440, 900, ["{dl:T.dl(),soon:T.soon()}"], pre)
    if v:
        expect("config with link: 5 buttons open it, 3 Coming soon notes hidden", v[0]["dl"] == [[STORE, "Download Vaultrek"]] * 5 and all(v[0]["soon"]) and len(v[0]["soon"]) == 3, v[0])

    # --- menu anchors: native jump without Lenis (reduced), Lenis scrollTo with motion ---
    for target in ("story", "pricing", "faq"):
        click = "document.querySelector('header nav a[href=\"#%s\"]').click()" % target
        v = run_eval("anchor reduced " + target, "#reduced", 1440, 900, [click, "T.top('%s')" % target])
        if v:
            expect("anchor #%s without Lenis: section under the header" % target, near(v[1], 72, 3), v[1])
        v = run_eval("anchor lenis " + target, "", 1440, 900, ["gsap.ticker.lagSmoothing(0),document.documentElement.classList.contains('lenis')", click] + ["T.tick()"] * 4 + ["ScrollTrigger.update(),T.top('%s')" % target])
        if v:
            expect("anchor #%s with Lenis: section reached" % target, v[0] is True and near(v[-1], 36, 40), [v[0], v[-1]])

    with open(os.path.join(OUT, "checks.json"), "w") as fh:
        json.dump(facts, fh, indent=2)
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
            text_checks()
            js_checks()
            live_checks()
    finally:
        server.terminate()
    print("FAILED:\n  " + "\n  ".join(failed) if failed else "all good")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
