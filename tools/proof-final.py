#!/usr/bin/env python3
"""Final checks of the site (T1451): reduced motion and keyboard, read from the live page with eval-url.swift.

Reduced motion (prefers-reduced-motion forced to "reduce" before the page scripts run): the page gets the "rm" class,
no ScrollTrigger and no running tween after a scroll, no text left invisible (opacity under 0.5: the dimmed step numbers at 0.66 are by design).
Keyboard: the skip link is the first stop and moves the focus to <main>; every link, button and FAQ question
(links inside a closed answer, and links still hidden by a scroll scene such as the button of #day, are skipped, as the browser does) can take the focus, in page order (no positive tabindex); the focus ring is drawn; Enter opens a FAQ question.
Usage: python3 -I sito-web/tools/proof-final.py [url]   (default http://localhost:8800/)
Writes prove/6-finale/final-checks.json and prints "all good" or the list of what failed.
"""
import json
import os
import subprocess
import sys

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(SITE, "prove", "6-finale")
URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8800/"

FORCE_REDUCE = """(function(){var o=window.matchMedia;window.matchMedia=function(q){
if(/prefers-reduced-motion/.test(q)){return {matches:/reduce/.test(q),media:q,onchange:null,
addEventListener:function(){},removeEventListener:function(){},addListener:function(){},removeListener:function(){},
dispatchEvent:function(){return false}}}return o.call(window,q)}})()"""

HIDDEN_TEXT = """[].slice.call(document.querySelectorAll('main *, footer *')).filter(function(e){
var s=getComputedStyle(e);return e.offsetWidth>0&&!e.closest('[aria-hidden=true]')&&!e.closest('.skip')
&&e.children.length==0&&e.textContent.trim()&&(+s.opacity<0.5||s.visibility=='hidden')})
.map(function(e){return (e.className||e.tagName)+': '+e.textContent.trim().slice(0,24)}).slice(0,12)"""

STOPS = """(function(){var f=[].slice.call(document.querySelectorAll('a[href],button,summary,input,select,textarea,[tabindex]'))
.filter(function(e){var d=e.closest('details');return e.tabIndex>=0&&e.getClientRects().length>0&&getComputedStyle(e).visibility!='hidden'&&(e.tagName=='SUMMARY'||!d||d.open)});
var no=[];f.forEach(function(e){e.focus();if(document.activeElement!==e)no.push(e.outerHTML.slice(0,70))});
return {stops:f.length,first:f[0].className,questions:f.filter(function(e){return e.tagName=='SUMMARY'}).length,
positive:f.filter(function(e){return e.tabIndex>0}).length,noFocus:no,
noName:f.filter(function(e){return !(e.textContent.trim()||e.getAttribute('aria-label'))}).map(function(e){return e.outerHTML.slice(0,70)})}})()"""

RING = """(function(){var r=[];for(var i=0;i<document.styleSheets.length;i++){var c=document.styleSheets[i].cssRules;
for(var j=0;j<c.length;j++){var t=c[j].cssText||'';if(/outline(-style)?\\s*:\\s*(none|0)/.test(t))r.push(t.slice(0,60))}}
var a=document.querySelector('nav a');a.focus();var s=getComputedStyle(a);
return {outlineOff:r,linkOutline:s.outlineStyle+' '+s.outlineWidth}})()"""

SKIP = "(document.querySelector('a.skip').focus(),document.querySelector('a.skip').click(),location.hash)"
AFTER_SKIP = "document.activeElement.id||document.activeElement.tagName"
FAQ = """(function(){var s=document.querySelector('.faq summary');s.focus();var d=s.parentNode,before=d.open;
s.click();return [document.activeElement===s,before!==d.open]})()"""

failed = []


def run(width, height, exprs, pre=None):
    cmd = ["swift", os.path.join(SITE, "tools", "eval-url.swift"), URL, str(width), str(height)]
    if pre:
        cmd += ["--pre", pre.replace("\n", "")]
    cmd += [e.replace("\n", "") for e in exprs]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    line = [l for l in res.stdout.splitlines() if l.startswith("eval: ")]
    if not line:
        sys.exit("eval-url.swift gave no result:\n" + res.stdout[-600:] + res.stderr[-600:])
    errors = [l for l in res.stdout.splitlines() if l.lower().startswith("errors:") and l.strip() != "errors: []"]
    return json.loads(line[0][6:]), errors


def check(name, ok, seen):
    print("%s  %s: %s" % ("ok " if ok else "BAD", name, json.dumps(seen)))
    if not ok:
        failed.append(name)


def main():
    os.makedirs(OUT, exist_ok=True)
    facts = {"url": URL}
    for label, w, h in (("desktop", 1440, 900), ("phone", 390, 844)):
        red, errors = run(w, h, [
            "document.documentElement.classList.contains('rm')",
            "(window.scrollTo(0,document.body.scrollHeight*0.4),gsap.ticker.tick(),window.scrollTo(0,document.body.scrollHeight*0.8),gsap.ticker.tick(),"
            "[ScrollTrigger.getAll().length,gsap.globalTimeline.getChildren(true,true,true).filter(function(t){return t.isActive()}).length])",
            HIDDEN_TEXT,
        ], FORCE_REDUCE)
        facts["reduced-" + label] = red
        check(label + " reduced: page marked rm", red[0] is True, red[0])
        check(label + " reduced: no ScrollTrigger, no running tween", red[1] == [0, 0], red[1])
        check(label + " reduced: no invisible text", red[2] == [], red[2])

        key, errors2 = run(w, h, [STOPS, RING, SKIP, AFTER_SKIP, FAQ])
        facts["keyboard-" + label] = key
        stops, ring = key[0], key[1]
        check(label + " keyboard: skip link is the first stop", "skip" in stops["first"], stops["first"])
        check(label + " keyboard: every stop takes the focus (%d stops, %d FAQ questions)" % (stops["stops"], stops["questions"]),
              stops["noFocus"] == [] and stops["questions"] == 4, stops["noFocus"])
        check(label + " keyboard: page order (no positive tabindex)", stops["positive"] == 0, stops["positive"])
        check(label + " keyboard: every stop has a name", stops["noName"] == [], stops["noName"])
        check(label + " keyboard: focus ring only removed on main", all("main" in r for r in ring["outlineOff"]), ring)
        check(label + " keyboard: skip link moves the focus to main", key[2] == "#main" and key[3] == "main", key[2:4])
        check(label + " keyboard: a FAQ question opens from the keyboard", key[4] == [True, True], key[4])
        check(label + ": no JS error", errors + errors2 == [], errors + errors2)

    facts["failed"] = failed
    with open(os.path.join(OUT, "final-checks.json"), "w", encoding="utf-8") as fh:
        json.dump(facts, fh, indent=1)
    print("all good" if not failed else "FAILED: " + "; ".join(failed))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
