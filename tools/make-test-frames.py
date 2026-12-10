#!/usr/bin/env python3
"""Makes the synthetic test sequence of prove/7-sequence/frames-720/ (T1524): 96 frames 720x1280 webp, f001-f096,
then its manifest prove/7-sequence/manifest-96.json, for the memory test on a real iPhone (demo-96.html).

The frames are ffmpeg testsrc2 (moving colour pattern, no faces) with a hue that turns and light grain, so every
frame is different and the browser really decodes it; the frame number is stamped by tools/stamp-frames.swift.
QUALITY is tuned so the whole sequence stays near the mobile budget of ricerca/sito-scroll-video.md (about 6 MB,
first group under 1.5 MB): if a run goes over 12 MB, lower QUALITY.
Usage: python3 -I sito-web/tools/make-test-frames.py [WIDTH HEIGHT COUNT]
  default 720 1280 96 -> frames-720/ and manifest-96.json; e.g. 540 960 72 (plan B) -> frames-540/ and manifest-72.json,
  opened with demo-96.html#manifest=manifest-72.json. The manifest also gets "frameSize" for the memory estimate.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DEMO = os.path.join(SITE, "prove", "7-sequence")
QUALITY = 70
MAX_TOTAL = 12 * 1024 * 1024


def run(cmd):
    subprocess.run(cmd, check=True)


def main():
    args = sys.argv[1:]
    if len(args) not in (0, 3):
        sys.exit(__doc__)
    WIDTH, HEIGHT, COUNT = (int(a) for a in args) if args else (720, 1280, 96)
    OUT = os.path.join(DEMO, "frames-%d" % WIDTH)
    manifest = os.path.join(DEMO, "manifest-%d.json" % COUNT)
    tmp = tempfile.mkdtemp(prefix="t1524-frames-")
    try:
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
             "-i", "testsrc2=size=%dx%d:rate=24" % (WIDTH, HEIGHT),
             "-vf", "hue=h=t*90,noise=alls=10:allf=t+u", "-frames:v", str(COUNT), "-start_number", "1",
             os.path.join(tmp, "f%03d.png")])
        run(["swift", os.path.join(SITE, "tools", "stamp-frames.swift"), tmp, str(COUNT)])
        if os.path.isdir(OUT):
            shutil.rmtree(OUT)
        os.makedirs(OUT)
        for n in range(1, COUNT + 1):
            name = "f%03d" % n
            run(["cwebp", "-quiet", "-q", str(QUALITY), "-m", "6", "-metadata", "none",
                 os.path.join(tmp, name + ".png"), "-o", os.path.join(OUT, name + ".webp")])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    total = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT))
    print("%d frames, %d bytes = %.2f MB" % (COUNT, total, total / 1024 / 1024))
    if total > MAX_TOTAL:
        sys.exit("over 12 MB: lower QUALITY")
    # both variants read the same files: a phone picks 720, a desktop 1080 (decode window 48 instead of 24)
    run([sys.executable, "-I", os.path.join(SITE, "tools", "make-sequence-manifest.py"),
         manifest, "frames-%d/f{n}.webp" % WIDTH, "720=" + OUT, "1080=" + OUT, "--start", "1", "--digits", "3"])
    with open(manifest) as f:
        data = json.load(f)
    data["frameSize"] = [WIDTH, HEIGHT]  # read by demo-96.html only, ignored by js/scroll-sequence.js
    with open(manifest, "w") as f:
        json.dump(data, f, separators=(",", ":"))
        f.write("\n")


if __name__ == "__main__":
    main()
