#!/usr/bin/env python3
"""Proof of the cinematic chapter on the home page (T1567): #cine, js/cine.js + js/scroll-sequence.js.

Starts tools/serve.py on its own port and checks, without a browser window:
- the three home pages serve the chapter, its css, its scripts, the manifest and every frame the manifest lists
  (sizes equal the bytes the preloader counts);
- the chapter stylesheet only uses the tokens of css/site.css (light and dark follow prefers-color-scheme);
- desktop (tools/eval-url.swift, a web view of 1440x900): no JS error; the preloader percentage comes from 0 to 100 and never
  goes back; then it is hidden; the chapter is pinned at 100svh; the scroll picks the frame; the blocks below do not move
  when the pin appears (scroll space reserved);
- reduced motion (#reduced): one frame downloaded and drawn, no pin spacer in the chapter, no reserved height;
- slow line (#slow) and phone (#phone): the 720 variant, one frame out of two on a slow line, still pinned.
Usage: python3 -I sito-web/tools/proof-cine.py      (ends with "all good" or exit 1)
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PORT = 8832
BASE = "http://localhost:%d" % PORT
W, H = 1440, 900
failed = []


def check(ok, text):
    print(("ok   " if ok else "FAIL ") + text)
    if not ok:
        failed.append(text)


def get(path):
    with urllib.request.urlopen(BASE + path, timeout=10) as res:
        return res.status, res.read()


def evaluate(flags, exprs, width=W, height=H):
    res = subprocess.run(["swift", os.path.join(SITE, "tools", "eval-url.swift"), BASE + "/" + flags, str(width), str(height)] + exprs,
                         capture_output=True, text=True, timeout=300)
    line = [l for l in res.stdout.splitlines() if l.startswith("eval: ")]
    errors = [l for l in res.stdout.splitlines() if l.startswith("errors:")]
    if not line:
        sys.exit("eval-url gave no answer for %s: %s %s" % (flags, res.stdout[-300:], res.stderr[-300:]))
    values = [json.loads(v) if isinstance(v, str) else v for v in json.loads(line[0][len("eval: "):])]
    return values, (errors[0][len("errors:"):].strip() if errors else "?")


# runs in the page: where the chapter and the next section are, and what the engine says
STATE = """JSON.stringify((function(){var s=document.getElementById('cine'),c=window.VaultrekCine,p=s.querySelector('.cine-pin'),l=s.querySelector('.cine-load'),
 q=document.getElementById('pricing'),seq=c&&c.seq,cs=getComputedStyle(l);
 return {has:!!c,mounted:c&&c.mounted,ready:c&&c.ready,percent:c&&c.percent,steps:c&&c.steps,error:c&&c.error,cls:s.className,
 spacers:s.querySelectorAll('.pin-spacer').length,pinH:Math.round(p.getBoundingClientRect().height),innerH:innerHeight,svh:(function(){var d=document.createElement('div');d.style.cssText='position:absolute;height:100svh;width:1px';document.body.appendChild(d);var h=d.getBoundingClientRect().height;d.remove();return h})(),
 secH:Math.round(s.getBoundingClientRect().height),priceTop:Math.round(q.getBoundingClientRect().top+scrollY),
 loadOpacity:cs.opacity,loadVis:cs.visibility,valuenow:l.getAttribute('aria-valuenow'),text:l.querySelector('b').textContent,
 variant:seq&&seq.variant,frames:seq&&seq.frames.length,loaded:seq&&seq.loadedCount(),current:seq&&seq.current(),wanted:seq&&seq.wanted(),
 canvas:[s.querySelector('canvas').width,s.querySelector('canvas').height],secTop:Math.round(s.getBoundingClientRect().top+scrollY)}})())"""
# a real scroll fires a scroll event: js/site.js loads the "far" chunk (cine.js among it) on it (T1585)
TO_CHAPTER = "(function(){var s=document.getElementById('cine');scrollTo(0,s.getBoundingClientRect().top+scrollY-%d);dispatchEvent(new Event('scroll'));return 1})()"
# what the page does when #ai comes two screens near (T1585): the scenes below #ai, cine.js among them, are fetched
LOAD_FAR = "(function(){window.VaultrekChunk('far');return 1})()"
GO = "(function(){var s=document.getElementById('cine');scrollTo(0,%s);dispatchEvent(new Event('scroll'));ScrollTrigger.update();gsap.ticker.tick();return 1})()"


def static_checks():
    manifest = json.loads(get("/img/seq/manifest.json")[1])
    for name, up in (("", "/"), ("it/", "/it/"), ("es/", "/es/")):
        status, body = get(up)
        page = body.decode()
        check(status == 200 and page.count('id="cine"') == 1, "%s: the home serves the chapter once" % up)
        for part in ('class="cine-pin"', 'class="cine-load"', 'role="progressbar"', "<canvas", 'class="cine-still"', "css/cine.css", "js/scroll-sequence.js", "js/cine.js"):
            check(part in page, "%s: %s" % (up, part))
        check(re.search(r'<section id="cine"[^>]*aria-label="[^"]+"', page) is not None, "%s: the chapter has a label" % up)
    for path in ("/css/cine.css", "/js/cine.js", "/js/scroll-sequence.js", "/img/seq/manifest.json"):
        check(get(path)[0] == 200, "%s answers 200" % path)
    for size, v in manifest["variants"].items():
        bad = []
        for i in range(manifest["count"]):
            n = str(i + v.get("start", 0)).zfill(v.get("digits", 3))
            status, body = get("/img/seq/" + v["path"].replace("{n}", n))  # frame paths are relative to the manifest
            if status != 200 or len(body) != v["bytes"][i]:
                bad.append(n)
        check(not bad, "manifest %s: %d frames answer 200 with the declared bytes %s" % (size, manifest["count"], bad or ""))
        check(v["firstBytes"]["1"] <= manifest["first"]["maxBytes"], "manifest %s: first group %d bytes (limit %d)" % (size, v["firstBytes"]["1"], manifest["first"]["maxBytes"]))
    css = open(os.path.join(SITE, "css", "cine.css")).read()
    check(not re.search(r"#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(", css), "cine.css: no colour of its own, only the tokens of site.css (light and dark)")
    check("var(--bg)" in css and "var(--ink)" in css, "cine.css: background and text use --bg and --ink")
    check("100svh" in css, "cine.css: the stage is 100svh")
    return manifest


def main():
    server = subprocess.Popen([sys.executable, "-I", os.path.join(SITE, "tools", "serve.py"), str(PORT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(40):
            try:
                get("/")
                break
            except OSError:
                time.sleep(0.25)
        else:
            sys.exit("serve.py did not start on port %d" % PORT)
        manifest = static_checks()
        count = manifest["count"]

        # desktop: the page opens at the top (cine.js not there yet, T1585), the "far" chunk comes in as it does when #ai is
        # near, then the page scrolls to one screen above the chapter (the engine starts), then through it
        values, errors = evaluate("", ["!!window.VaultrekCine", LOAD_FAR, "1", STATE, TO_CHAPTER % 400, "1", STATE, GO % "document.getElementById('cine').getBoundingClientRect().top+scrollY", STATE,
                                       GO % "document.getElementById('cine').getBoundingClientRect().top+scrollY+innerHeight*1.5", STATE,
                                       GO % "document.getElementById('cine').getBoundingClientRect().top+scrollY+innerHeight*3", STATE])
        at_top, _, _, top, _, _, ready, _, atstart, _, middle, _, end = values
        check(errors == "[]", "desktop: no JS error (%s)" % errors)
        check(at_top is False, "desktop: at the top of the page cine.js is not loaded yet (far chunk, T1585)")
        check(top["has"] and not top["mounted"] and "c-live" in top["cls"], "desktop: before the chapter is near nothing is loaded, scroll space reserved")
        check(ready["mounted"] and ready["ready"] and ready["error"] == "", "desktop: the engine mounted and is ready (%s)" % ready["error"])
        steps = ready["steps"]
        print("desktop: preloader steps", steps)
        check(steps[0] == 0 and steps[-1] == 100 and steps == sorted(steps), "desktop: preloader goes 0 -> 100 and never back")
        check(ready["percent"] == 100 and ready["valuenow"] == "100" and ready["text"] == "100%", "desktop: the number shows 100%% (%s)" % ready["text"])
        check(ready["loadVis"] == "hidden" and ready["loadOpacity"] == "0" and "c-ready" in ready["cls"], "desktop: the preloader is gone once ready")
        check(ready["spacers"] == 1 and ready["pinH"] == ready["innerH"], "desktop: pinned, stage %d px = viewport %d px" % (ready["pinH"], ready["innerH"]))
        check(ready["priceTop"] == top["priceTop"] and ready["secH"] == top["secH"],
              "desktop: nothing below moves when the pin appears (pricing at %d, chapter %d px)" % (ready["priceTop"], ready["secH"]))
        check(ready["secH"] == 4 * ready["innerH"], "desktop: the chapter is 100svh of stage + 300%% of scroll (%d px)" % ready["secH"])
        check(ready["variant"] == {"size": "1080", "step": 1, "still": False} and ready["frames"] == count, "desktop: 1080 variant, %d frames" % count)
        check(atstart["current"] == 0 and middle["current"] == int(0.5 * (count - 1) + 0.5) and end["current"] == count - 1,
              "desktop: scroll picks the frame (start %s, middle %s, end %s)" % (atstart["current"], middle["current"], end["current"]))
        check(end["priceTop"] == top["priceTop"], "desktop: the sections after the chapter stay where they were")

        # reduced motion
        values, errors = evaluate("#reduced", [STATE, TO_CHAPTER % 400, STATE])
        before, _, after = values
        check(errors == "[]", "reduced: no JS error (%s)" % errors)
        check("c-live" not in before["cls"] and before["spacers"] == 0, "reduced: no reserved scroll space, no pin")
        check(after["ready"] and after["variant"]["still"] and after["frames"] == 1 and after["loaded"] == 1,
              "reduced: ONE frame downloaded and drawn (frames %s, loaded %s)" % (after["frames"], after["loaded"]))
        check(after["spacers"] == 0 and after["secH"] == after["innerH"], "reduced: no pin, the chapter is one screen (%d px)" % after["secH"])
        check(after["loadVis"] == "hidden", "reduced: the preloader is gone")

        # slow line and phone
        # two more waits of 0.7 s: cine.js only comes with the "far" chunk, fetched by that scroll (T1585)
        values, errors = evaluate("#slow", [TO_CHAPTER % 400, "1", "1", STATE])
        slow = values[-1]
        check(errors == "[]" and slow["ready"], "slow line: ready, no JS error (%s)" % errors)
        check(slow["variant"]["size"] == "720" and slow["variant"]["step"] == 2 and slow["frames"] == len(range(0, count, 2)) + (0 if count % 2 else 1), "slow line: 720 files, one frame out of two (%s frames)" % slow["frames"])
        values, errors = evaluate("#phone", [TO_CHAPTER % 400, "1", "1", STATE], width=390, height=844)
        phone = values[-1]
        check(errors == "[]" and phone["ready"] and phone["variant"]["size"] == "720" and phone["spacers"] == 1,
              "phone 390 px: ready, 720 files, pinned, no JS error (%s)" % errors)
    finally:
        server.terminate()
    if failed:
        print("\n%d check(s) failed" % len(failed))
        sys.exit(1)
    print("\nall good")


if __name__ == "__main__":
    main()
