#!/usr/bin/env python3
"""Downloads the three OFL font families (latin subset, woff2) and their licence texts into fonts/.

Sources: Google Fonts (fonts.googleapis.com / fonts.gstatic.com) for the woff2 files,
the google/fonts repository for the OFL.txt of each family.
Run once; the site itself never calls these hosts (fonts are self-hosted).
Usage: python3 -I sito-web/tools/fetch-fonts.py
"""
import os
import re
import sys
import urllib.request

FONTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts")
# A browser user agent is needed: without it the API answers with ttf instead of woff2.
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
FAMILIES = [
    # (css query, output woff2, google/fonts folder, licence file name)
    ("Archivo+Black", "archivo-black-latin.woff2", "archivoblack", "OFL-ArchivoBlack.txt"),
    ("Inter:wght@100..900", "inter-latin-var.woff2", "inter", "OFL-Inter.txt"),
    ("JetBrains+Mono:wght@100..800", "jetbrains-mono-latin-var.woff2", "jetbrainsmono", "OFL-JetBrainsMono.txt"),
]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as res:
        return res.read()


def main():
    os.makedirs(FONTS_DIR, exist_ok=True)
    for query, out, repo_dir, licence in FAMILIES:
        css = get("https://fonts.googleapis.com/css2?family=%s&display=swap" % query).decode("utf-8")
        # The "latin" block is the one we ship: the site is English only.
        match = re.search(r"/\* latin \*/\s*@font-face\s*{[^}]*?url\((https://[^)]+\.woff2)\)[^}]*?unicode-range:\s*([^;]+);", css)
        if not match:
            sys.exit("no latin woff2 block for " + query)
        data = get(match.group(1))
        if data[:4] != b"wOF2":
            sys.exit("not a woff2 file: " + match.group(1))
        with open(os.path.join(FONTS_DIR, out), "wb") as f:
            f.write(data)
        text = get("https://raw.githubusercontent.com/google/fonts/main/ofl/%s/OFL.txt" % repo_dir)
        if b"SIL OPEN FONT LICENSE" not in text.upper():
            sys.exit("unexpected licence text for " + repo_dir)
        with open(os.path.join(FONTS_DIR, licence), "wb") as f:
            f.write(text)
        print("%s  %d bytes  unicode-range: %s" % (out, len(data), match.group(2).strip()))
        print("  %s: %s" % (licence, text.decode("utf-8").splitlines()[0]))


if __name__ == "__main__":
    main()
