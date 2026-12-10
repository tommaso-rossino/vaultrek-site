#!/usr/bin/env python3
"""Makes img/ultra/h05-wide.webp: the wide band of photo h05 (ridges, no faces) shown inside the giant letters of #ultra.

The 480 px phone frame g14.webp is the same photo, but stretched over 124 % of the screen it would be blown up 3.7 times.
Source: design/sito-animato/clip/h05-crinali-alba.jpg (one of the 16 face-free photos of ORIGINE-IMMAGINI.md).
Usage: python3 -I sito-web/tools/make-ultra.py [vertical centre 0-1, default 0.5]
"""
import os
import struct
import subprocess
import sys

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SRC = os.path.normpath(os.path.join(SITE, "..", "design", "sito-animato", "clip", "h05-crinali-alba.jpg"))
OUT = os.path.join(SITE, "img", "ultra", "h05-wide.webp")
WIDTH, HEIGHT, QUALITY = 1600, 500, 72  # 3.2:1, the shape of the band behind the letters (see sizeUltra in js/story.js)


def jpeg_size(path):
    """Width and height from the first start-of-frame marker."""
    with open(path, "rb") as fh:
        data = fh.read()
    pos = 2
    while pos < len(data):
        if data[pos] != 0xFF:
            pos += 1
            continue
        marker = data[pos + 1]
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        pos += 2 + struct.unpack(">H", data[pos + 2:pos + 4])[0]
    sys.exit("no size found in " + path)


def main():
    centre = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
    width, height = jpeg_size(SRC)
    band = round(width * HEIGHT / WIDTH)
    if band > height:
        sys.exit("source too narrow: %dx%d" % (width, height))
    top = min(height - band, max(0, round(height * centre - band / 2)))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    subprocess.run(
        ["cwebp", "-quiet", "-q", str(QUALITY), "-m", "6", "-metadata", "none",
         "-crop", "0", str(top), str(width), str(band), "-resize", str(WIDTH), str(HEIGHT), SRC, "-o", OUT],
        check=True,
    )
    print("source %dx%d, band y=%d h=%d -> %s %dx%d, %d bytes" % (width, height, top, band, os.path.relpath(OUT, SITE), WIDTH, HEIGHT, os.path.getsize(OUT)))


if __name__ == "__main__":
    main()
