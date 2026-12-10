#!/usr/bin/env python3
"""Download GSAP (core + ScrollTrigger only, never ScrollSmoother) and Lenis with npm into a temporary
folder and copy the minified files plus their license notes to js/vendor/. The site never loads a CDN.

Usage: python3 -I sito-web/tools/fetch-vendor.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
VENDOR = os.path.join(SITE, "js", "vendor")
PACKAGES = ["gsap@3", "lenis@1"]
# (path inside node_modules, name in js/vendor)
FILES = [
    ("gsap/dist/gsap.min.js", "gsap.min.js"),
    ("gsap/dist/ScrollTrigger.min.js", "ScrollTrigger.min.js"),
    ("lenis/dist/lenis.min.js", "lenis.min.js"),
    ("lenis/LICENSE", "LICENSE-lenis.txt"),
]


def write_gsap_notice(package_dir, info):
    """The gsap npm package ships no LICENSE file: keep every license statement it does ship."""
    with open(os.path.join(package_dir, "README.md")) as fh:
        readme = fh.read()
    start = readme.find("### License")
    section = readme[start:].split("\n### ", 2)
    section = ("### " + section[1]).strip() if start >= 0 and len(section) > 1 else "(no License section found in README.md)"
    with open(os.path.join(package_dir, "dist", "gsap.min.js")) as fh:
        header = fh.read(400).split("*/")[0] + "*/"
    with open(os.path.join(VENDOR, "LICENSE-gsap.txt"), "w") as fh:
        fh.write(
            "GSAP %s (core) and ScrollTrigger: license statements shipped in the npm package.\n"
            "ScrollSmoother is NOT used and NOT copied here.\n\n"
            "package.json \"license\" field:\n%s\n\n"
            "Header of dist/gsap.min.js:\n%s\n\n"
            "README.md:\n%s\n\n"
            "Full agreement: https://gsap.com/standard-license (to be saved next to this file before going live).\n"
            % (info["version"], info["license"], header, section)
        )


def main():
    os.makedirs(VENDOR, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["npm", "init", "-y"], cwd=tmp, check=True, stdout=subprocess.DEVNULL)
        subprocess.run(["npm", "install", "--ignore-scripts", "--no-audit", "--no-fund"] + PACKAGES, cwd=tmp, check=True)
        modules = os.path.join(tmp, "node_modules")
        for src, dst in FILES:
            shutil.copyfile(os.path.join(modules, src), os.path.join(VENDOR, dst))
        versions = {}
        for name in ("gsap", "lenis"):
            with open(os.path.join(modules, name, "package.json")) as fh:
                pkg = json.load(fh)
            versions[name] = {"version": pkg["version"], "license": pkg.get("license")}
            print(name, pkg["version"], "| license field:", pkg.get("license"))
        write_gsap_notice(os.path.join(modules, "gsap"), versions["gsap"])
        with open(os.path.join(VENDOR, "VERSIONS.json"), "w") as fh:
            json.dump(versions, fh, indent=2)
            fh.write("\n")
    for name in sorted(os.listdir(VENDOR)):
        print("%8d  %s" % (os.path.getsize(os.path.join(VENDOR, name)), name))


if __name__ == "__main__":
    sys.exit(main())
