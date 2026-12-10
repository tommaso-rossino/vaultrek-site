#!/usr/bin/env python3
"""Proof photos of the served site: 1440x900 and 390x844, dark and light, top and bottom of the page.

Starts its own preview server (same command as serve.sh), fails on any JS error, external request
or missing font, and writes the photos to prove/<name>/.
Usage: python3 -I sito-web/tools/proof.py [folder name, default 1-scheletro]
With the name "legal" the photos are of the 5 text pages (support, privacy, terms, delete-data, licenses) instead of the home page;
with the name "licenses" only of licenses.html (T1574).
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PORT = 8800
URL = "http://localhost:%d/" % PORT
FONTS = {"Archivo Black", "Inter"}  # JetBrains Mono joins when the first kicker is on the page
LEGAL = ["support.html", "privacy.html", "terms.html", "delete-data.html", "licenses.html"]  # photographed by `proof.py legal` (T1462)
PAGES = {"licenses": "licenses.html"}  # one page only: `proof.py licenses` (T1574)


def main():
    out = os.path.join(SITE, "prove", sys.argv[1] if len(sys.argv) > 1 else "1-scheletro")
    os.makedirs(out, exist_ok=True)
    server = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(PORT), "--directory", SITE, "--bind", "0.0.0.0"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    failed = []
    try:
        for _ in range(40):
            try:
                urllib.request.urlopen(URL, timeout=1).read()
                break
            except OSError:
                time.sleep(0.25)
        else:
            sys.exit("the preview server did not start on port %d" % PORT)
        name = os.path.basename(out)
        pages = LEGAL if name == "legal" else [PAGES[name]] if name in PAGES else [""]
        for page in pages:
            for theme in ("dark", "light"):
                for width, height in ((1440, 900), (390, 844)):
                    prefix = os.path.join(out, "%s%d-%s" % (page.replace(".html", "-"), width, theme))
                    res = subprocess.run(
                        ["swift", os.path.join(SITE, "tools", "snap-url.swift"), URL + page + "#snap", str(width), str(height), theme, prefix, "0", "p1"],
                        capture_output=True, text=True, timeout=300,
                    )
                    print(res.stdout.strip())
                    line = [l for l in res.stdout.splitlines() if l.startswith("report: ")]
                    if not line:
                        failed.append(page + " %d %s: no report (%s)" % (width, theme, res.stderr.strip()[-300:]))
                        continue
                    report = json.loads(line[0][len("report: "):])
                    if report["errors"]:
                        failed.append(page + " %d %s: JS errors %s" % (width, theme, report["errors"]))
                    if report["external"]:
                        failed.append(page + " %d %s: external requests %s" % (width, theme, report["external"]))
                    missing = FONTS - {f.strip('"') for f in report["fontsLoaded"]}
                    if missing:
                        failed.append(page + " %d %s: fonts not loaded %s" % (width, theme, sorted(missing)))
                    os.replace(prefix + "-0.png", prefix + ".png")
                    os.replace(prefix + "-p1.png", prefix + "-footer.png")
    finally:
        server.terminate()
    print("FAILED:\n  " + "\n  ".join(failed) if failed else "all good: no JS errors, no external requests, fonts loaded from our site")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
