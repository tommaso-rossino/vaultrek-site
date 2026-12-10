#!/usr/bin/env python3
"""T1540-1: does the caption of the 'picked' scene touch the phone? Measures the prototype and the site at phone widths.
Usage: python3 -I sito-web/tools/measure-cap.py <label> [site-dir]   (site-dir default sito-web, "dist" for the built copy).
Prints one line per case and writes sito-web/prove/T1540-1/<label>-<lang>-<w>x<h>.png."""
import json
import os
import subprocess
import sys
import time

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.dirname(SITE)
OUT = os.path.join(SITE, "prove", "T1540-1")
LABEL = sys.argv[1] if len(sys.argv) > 1 else "now"
SERVED = os.path.join(SITE, sys.argv[2]) if len(sys.argv) > 2 else SITE
P_ROOT, P_SITE = 8841, 8842
PROTO = "http://localhost:%d/design/sito-animato/giorno-di-montaggio/prototipo.html" % P_ROOT
SIZES = ((393, 852), (393, 740), (402, 874), (375, 667))

BOX = """var cr=c.getBoundingClientRect(),pr=p.getBoundingClientRect();
return {op:+getComputedStyle(c).opacity,capTop:Math.round(cr.top),capBottom:Math.round(cr.bottom),phoneTop:Math.round(pr.top),gap:Math.round(pr.top-cr.bottom)};"""
# prototype: the caption #cap2b and the phone, after __go(0.4)
PROTO_JS = "(function(){window.__go(0.40);var c=document.getElementById('cap2b'),p=document.getElementById('phone');" + BOX + "})()"
# site: scroll to position 40 (7 hundredths of a screen per position), measure #dayCapB and #dayPhone
SITE_JS = ("(function(h){var day=document.getElementById('day');scrollTo(0,day.getBoundingClientRect().top+scrollY+Math.round(40*7/100*h));"
           "dispatchEvent(new Event('scroll'));if(window.gsap)gsap.ticker.tick();var c=document.getElementById('dayCapB'),p=document.getElementById('dayPhone');"
           + BOX + "})(%d)")


def serve(port, directory):
    return subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--directory", directory, "--bind", "127.0.0.1"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def swift(tool, *args):
    return subprocess.run(["swift", os.path.join(SITE, "tools", tool)] + list(args), capture_output=True, text=True, timeout=300).stdout


def measure(url, w, h, js):
    out = swift("eval-url.swift", url, str(w), str(h), js)
    for l in out.splitlines():
        if l.startswith("eval: "):
            return json.loads(l[6:])[0]
    return out[-300:]


def main():
    os.makedirs(OUT, exist_ok=True)
    servers = [serve(P_ROOT, ROOT), serve(P_SITE, SERVED)]
    time.sleep(1.5)
    try:
        for w, h in SIZES:
            print("prototype %dx%d" % (w, h), measure(PROTO + "#snap", w, h, PROTO_JS))
        for path in ("", "it/", "es/"):
            for w, h in SIZES:
                url = "http://localhost:%d/%s#snap,t=4.2" % (P_SITE, path)
                print("site /%s %dx%d" % (path, w, h), measure(url, w, h, SITE_JS % h))
                if (w, h) in ((393, 852), (393, 740)):
                    y = "@day+%d" % round(40 * 7 / 100 * h)
                    prefix = os.path.join(OUT, "tmp")
                    swift("snap-url.swift", url, str(w), str(h), "dark", prefix, y)
                    os.replace("%s-%s.png" % (prefix, y), os.path.join(OUT, "%s-%s-%dx%d.png" % (LABEL, path.strip("/") or "en", w, h)))
    finally:
        for s in servers:
            s.terminate()


main()
