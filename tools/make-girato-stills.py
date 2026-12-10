#!/usr/bin/env python3
"""Writes the webp frames of the scene A fallback (T1556) to img/girato/: cloud, grid and kept, desktop (4:3) and phone (3:4).

The frames are the live canvas itself: the proof page is opened with #live,snap and VaultrekGirato.frame(p, w, h, desk)
returns a transparent PNG of the scene at p, so the same file works in the light and the dark theme.
cwebp turns each PNG into a lossy webp with alpha.
Usage: python3 -I sito-web/tools/make-girato-stills.py
"""
import base64
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(SITE, "img", "girato")
PORT = 8829
URL = "http://localhost:%d/prove/7-girato/#live,snap" % PORT
STILLS = (("cloud", 0), ("grid", 0.315), ("kept", 0.635))  # same as STILLS in js/girato.js
SIZES = (("d", 1400, 1050, "true"), ("m", 720, 960, "false"))  # 2x the art box on a 1440 screen and on a phone
QUALITY = "72"


def main():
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
        exprs = ["document.getElementById('girato').girato.loadAll(),1", "document.getElementById('girato').getAttribute('data-ready')"]
        names = []
        for prefix, w, h, desk in SIZES:
            for name, p in STILLS:
                exprs.append("document.getElementById('girato').girato.frame(%s,%d,%d,%s)" % (p, w, h, desk))
                names.append("%s-%s" % (prefix, name))
        res = subprocess.run(["swift", os.path.join(SITE, "tools", "eval-url.swift"), URL, "1440", "900"] + exprs,
                             capture_output=True, text=True, timeout=300)
        line = [l for l in res.stdout.splitlines() if l.startswith("eval: ")]
        if not line:
            sys.exit("no result: " + res.stdout[-300:] + res.stderr[-300:])
        values = json.loads(line[0][6:])
        if values[1] != "1":
            sys.exit("the clip photos did not load")
        with tempfile.TemporaryDirectory() as tmp:
            for name, url in zip(names, values[2:]):
                if not url.startswith("data:image/png;base64,"):
                    sys.exit("%s: no picture" % name)
                png = os.path.join(tmp, name + ".png")
                with open(png, "wb") as fh:
                    fh.write(base64.b64decode(url.split(",", 1)[1]))
                dst = os.path.join(OUT, name + ".webp")
                subprocess.run(["cwebp", "-quiet", "-q", QUALITY, "-alpha_q", "80", "-m", "6", "-metadata", "none", png, "-o", dst], check=True)
                print("%-12s %6.1f KB" % (name, os.path.getsize(dst) / 1024))
        print("errors:", [l for l in res.stdout.splitlines() if l.startswith("errors:")])
    finally:
        server.terminate()


if __name__ == "__main__":
    main()
