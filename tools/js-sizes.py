#!/usr/bin/env python3
"""Prints the gzip -9 and brotli -q 11 size of every js file of the home page and of dist/ (T1585).
Usage: python3 -I sito-web/tools/js-sizes.py"""
import glob
import gzip
import os
import subprocess

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def sizes(path):
    data = open(path, "rb").read()
    br = subprocess.run(["brotli", "-q", "11", "-c"], input=data, capture_output=True, check=True).stdout
    return len(data), len(gzip.compress(data, 9)), len(br)


def main():
    files = sorted(glob.glob(os.path.join(SITE, "js", "vendor", "*.js"))) + sorted(glob.glob(os.path.join(SITE, "js", "*.js")))
    files += sorted(glob.glob(os.path.join(SITE, "dist", "v", "*", "js", "*.js")))
    print("| File | Raw | gzip | brotli |\n|---|---|---|---|")
    for path in files:
        raw, gz, br = sizes(path)
        print("| `%s` | %.1f KB | %.1f KB | %.1f KB |" % (os.path.relpath(path, SITE), raw / 1024, gz / 1024, br / 1024))


if __name__ == "__main__":
    main()
