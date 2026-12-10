#!/usr/bin/env python3
"""Writes the manifest that js/scroll-sequence.js reads (T1493, T1500): how many frames, the byte size of each one and
the first group, the only one the preloader waits for, with its bytes.

The byte sizes are what makes the preloader percentage real (bytes received / bytes expected).
First group (same rule as firstGroup() in js/scroll-sequence.js): the first HEAD frames, one out of EVERY and the last
one, counted on the frames kept (every frame, or one out of two on a slow line). Its bytes are declared per variant
and per step in variants[size].firstBytes; the script stops with an error when one of them is above MAX bytes.
Usage: python3 -I sito-web/tools/make-sequence-manifest.py OUT.json PATTERN SIZE=DIR [SIZE=DIR ...]
       [--start N] [--digits N] [--head 12] [--every 8] [--max-first 1500000]
  PATTERN  address of a frame as the page asks for it, with {size} and {n}, e.g. img/seq/{size}/f{n}.webp
  SIZE=DIR one folder of frames per variant, e.g. 1080=sito-web/img/seq/1080 720=sito-web/img/seq/720
Every folder must hold the same frames: the file name is the last part of PATTERN with {n} replaced.
"""
import json
import os
import sys

DEFAULTS = {"--start": 0, "--digits": 3, "--head": 12, "--every": 8, "--max-first": 1500000}


def kept_frames(count, step):
    """Same as keptFrames() in js/scroll-sequence.js."""
    out = list(range(0, count, step))
    if count and out[-1] != count - 1:
        out.append(count - 1)
    return out


def first_group(count, head, every):
    """Same as firstGroup() in js/scroll-sequence.js: positions, ascending."""
    return [i for i in range(count) if i < head or (every and i % every == 0) or i == count - 1]


def first_bytes(sizes, step, head, every):
    frames = kept_frames(len(sizes), step)
    return sum(sizes[frames[p]] for p in first_group(len(frames), head, every))


def main():
    args = sys.argv[1:]
    opts = dict(DEFAULTS)
    for flag in DEFAULTS:
        if flag in args:
            k = args.index(flag)
            opts[flag] = int(args[k + 1])
            del args[k:k + 2]
    if len(args) < 3:
        sys.exit(__doc__)
    start, digits, head, every, max_first = (opts[f] for f in ("--start", "--digits", "--head", "--every", "--max-first"))
    out, pattern, folders = args[0], args[1], args[2:]
    name = os.path.basename(pattern)
    variants, count, too_heavy = {}, None, []
    for item in folders:
        size, folder = item.split("=", 1)
        sizes = []
        while True:
            path = os.path.join(folder, name.replace("{n}", str(start + len(sizes)).zfill(digits)))
            if not os.path.isfile(path):
                break
            sizes.append(os.path.getsize(path))
        if not sizes:
            sys.exit("no frame found in %s (first expected: %s)" % (folder, name.replace("{n}", str(start).zfill(digits))))
        if count is not None and len(sizes) != count:
            sys.exit("%s has %d frames, the others have %d" % (folder, len(sizes), count))
        count = len(sizes)
        first = {str(step): first_bytes(sizes, step, head, every) for step in (1, 2)}
        variants[size] = {"path": pattern.replace("{size}", size), "digits": digits, "start": start, "bytes": sizes,
                          "firstBytes": first}
        print("%s: %d frames, %.1f KB; first group %.1f KB (one frame out of two: %.1f KB)"
              % (size, count, sum(sizes) / 1024, first["1"] / 1024, first["2"] / 1024))
        too_heavy += ["%s step %s: %d bytes" % (size, step, b) for step, b in first.items() if b > max_first]
    if too_heavy:
        sys.exit("first group above %d bytes (%s): lower the quality or the frames, nothing written" % (max_first, ", ".join(too_heavy)))
    with open(out, "w") as f:
        json.dump({"count": count, "first": {"head": head, "every": every, "maxBytes": max_first}, "variants": variants},
                  f, separators=(",", ":"))
        f.write("\n")
    print("written", out)


if __name__ == "__main__":
    main()
