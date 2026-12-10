#!/usr/bin/env python3
"""Converts the 51 prototype photos (g01-g14, m01-m14, q01-q23) to webp, then runs tools/peso.py, which writes PESO.md.

Source: design/sito-animato/f-lama/assets/clip (only the 16 face-free photos, see
design/sito-animato/ORIGINE-IMMAGINI.md). Sizes are never changed: if the total goes
over the budget, lower QUALITY and run again.
Usage: python3 -I sito-web/tools/make-webp.py
"""
import datetime
import os
import subprocess
import sys

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SRC = os.path.normpath(os.path.join(SITE, "..", "design", "sito-animato", "f-lama", "assets", "clip"))
OUT = os.path.join(SITE, "img", "clip")
BUDGET_KB = 650
QUALITY = {"g": 78, "m": 78, "q": 78}
EXPECTED = ["g%02d" % i for i in range(1, 15)] + ["m%02d" % i for i in range(1, 15)] + ["q%02d" % i for i in range(1, 24)]


def main():
    os.makedirs(OUT, exist_ok=True)
    missing = [n for n in EXPECTED if not os.path.isfile(os.path.join(SRC, n + ".jpg"))]
    if missing:
        sys.exit("missing source photos: " + ", ".join(missing))
    extra = sorted(f for f in os.listdir(OUT) if f[:-5] not in EXPECTED or not f.endswith(".webp"))
    if extra:
        sys.exit("unexpected files in img/clip (only the 51 approved photos are allowed): " + ", ".join(extra))
    groups = {"g": 0, "m": 0, "q": 0}
    for name in EXPECTED:
        dst = os.path.join(OUT, name + ".webp")
        subprocess.run(
            ["cwebp", "-quiet", "-q", str(QUALITY[name[0]]), "-m", "6", "-metadata", "none", os.path.join(SRC, name + ".jpg"), "-o", dst],
            check=True,
        )
        groups[name[0]] += os.path.getsize(dst)
    total = sum(groups.values())
    src_total = sum(os.path.getsize(os.path.join(SRC, n + ".jpg")) for n in EXPECTED)
    kb = lambda b: "%.0f KB" % (b / 1024)
    lines = [
        "# Image weight of sito-web/",
        "",
        "Measured on %s by `tools/make-webp.py` (cwebp, method 6, no metadata). Do not edit by hand: run the script again." % datetime.date.today().strftime("%d/%m/%Y"),
        "",
        "| Group | Files | Size (px) | webp quality | Weight |",
        "|---|---|---|---|---|",
        "| `g` (phone frame) | 14 | 480x854 | %d | %d bytes = %s |" % (QUALITY["g"], groups["g"], kb(groups["g"])),
        "| `m` (timeline) | 14 | 84x150 | %d | %d bytes = %s |" % (QUALITY["m"], groups["m"], kb(groups["m"])),
        "| `q` (tiles) | 23 | 200x200 | %d | %d bytes = %s |" % (QUALITY["q"], groups["q"], kb(groups["q"])),
        "| **Total `img/clip/`** | **51** | | | **%d bytes = %s** |" % (total, kb(total)),
        "",
        "- Budget: **%d KB**. Result: **%s** (%s)." % (BUDGET_KB, kb(total), "under the budget" if total <= BUDGET_KB * 1024 else "OVER THE BUDGET"),
        "- Source jpg (`design/sito-animato/f-lama/assets/clip`): %d bytes = %s." % (src_total, kb(src_total)),
        "- If the total goes over the budget: lower `QUALITY` in `tools/make-webp.py`, never the pixel sizes.",
        "- Only the 16 face-free photos of `design/sito-animato/ORIGINE-IMMAGINI.md` are allowed (51 files: same photos in 3 sizes).",
        "",
    ]
    print("\n".join(lines))
    # PESO.md is written by tools/peso.py (photos, JS, CSS, fonts, first screen): refresh it with the new photos
    subprocess.run([sys.executable, "-I", os.path.join(SITE, "tools", "peso.py")], check=False)
    if total > BUDGET_KB * 1024:
        sys.exit(1)


if __name__ == "__main__":
    main()
