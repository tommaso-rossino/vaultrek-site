#!/usr/bin/env python3
"""Makes og/og-home.png (and og-home-it.png, og-home-es.png: T1455), the 1200x630 pictures of the link previews (T1451), from the real hero.

It photographs the served page at 1200x630 (dark, intro over, playhead at 4.2 s), scales the 2x photo to 1200x630
and saves a PNG with a 256-colour palette so it stays under 200 KB. Run it again when the hero changes
(for example when the button stops saying "Coming soon").
Usage: python3 -I sito-web/tools/make-og.py   (the preview must answer on http://localhost:8800)
"""
import os
import subprocess
import sys

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
WORK = os.path.join(SITE, "prove", "6-finale")
URL = "http://localhost:8800/%s#snap,t=4.2"
# one picture per language (T1455): page folder, file in og/
SHOTS = [("", "og-home.png"), ("it/", "og-home-it.png"), ("es/", "og-home-es.png")]
LIMIT_KB = 200


def shoot(folder, name):
    out = os.path.join(SITE, "og", name)
    prefix = os.path.join(WORK, "og-raw")
    res = subprocess.run(["swift", os.path.join(SITE, "tools", "snap-url.swift"), URL % folder, "1200", "630", "dark", prefix, "0"],
                         capture_output=True, text=True, timeout=300)
    raw = prefix + "-0.png"
    if "ok " not in res.stdout or not os.path.isfile(raw):
        sys.exit("no photo of the hero: is the preview running?\n" + res.stdout[-400:] + res.stderr[-400:])
    env = dict(os.environ, PATH="/opt/homebrew/bin:" + os.environ.get("PATH", ""))
    flt = "scale=1200:630:flags=lanczos,split[a][b];[a]palettegen=max_colors=256:stats_mode=full[p];[b][p]paletteuse=dither=sierra2_4a"
    res = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-filter_complex", flt, "-frames:v", "1", "-update", "1", out],
                         capture_output=True, text=True, env=env)
    if res.returncode != 0:
        sys.exit("ffmpeg failed:\n" + res.stderr[-600:])
    kb = os.path.getsize(out) / 1024
    print("og/%s: 1200x630, %.0f KB (limit %d KB)" % (name, kb, LIMIT_KB))
    if kb > LIMIT_KB:
        sys.exit("over the limit")


def main():
    os.makedirs(WORK, exist_ok=True)
    for folder, name in SHOTS:
        shoot(folder, name)
    # the language pages name their own picture only when the file exists: write them again
    subprocess.run([sys.executable, "-I", os.path.join(SITE, "tools", "build-lang.py")], check=True)


if __name__ == "__main__":
    main()
