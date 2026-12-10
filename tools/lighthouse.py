#!/usr/bin/env python3
"""Lighthouse mobile report of the local preview (T1451), saved in prove/6-lighthouse/.

Runs `npx lighthouse` (headless Chrome, default mobile emulation: Moto G Power, simulated slow 4G, CPU x4).
Lighthouse has no `--preset=mobile`: mobile is what it does without a preset.
Usage: python3 -I sito-web/tools/lighthouse.py [name, default "home"] [url, default http://localhost:8800/] [--desktop] [--out=prove/<folder>]
--desktop uses Lighthouse's desktop preset; --out saves in another folder of the site (default prove/6-lighthouse).
Writes <name>.report.json, <name>.report.html and <name>.summary.json; prints scores, metrics and failed audits.
"""
import json
import os
import subprocess
import sys

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(SITE, "prove", "6-lighthouse")
METRICS = ["first-contentful-paint", "largest-contentful-paint", "total-blocking-time", "cumulative-layout-shift", "speed-index"]


def main():
    flags = [a for a in sys.argv[1:] if a.startswith("--")]
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    name = args[0] if len(args) > 0 else "home"
    url = args[1] if len(args) > 1 else "http://localhost:8800/"
    desktop = "--desktop" in flags
    out = OUT
    for flag in flags:
        if flag.startswith("--out="):
            out = os.path.join(SITE, flag[len("--out="):])
    os.makedirs(out, exist_ok=True)
    base = os.path.join(out, name)
    env = dict(os.environ, PATH="/opt/homebrew/bin:" + os.environ.get("PATH", ""))
    cmd = [
        "npx", "--yes", "lighthouse", url,
        "--preset=desktop" if desktop else "--form-factor=mobile",
        "--only-categories=performance,accessibility,best-practices,seo",
        "--output=json", "--output=html", "--output-path=" + base,
        "--chrome-flags=--headless=new", "--quiet",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=900, env=env, cwd=out)
    report_path = base + ".report.json"
    if res.returncode != 0 or not os.path.exists(report_path):
        print(res.stdout[-2000:])
        print(res.stderr[-4000:])
        sys.exit("lighthouse did not run (exit %d)" % res.returncode)
    report = json.load(open(report_path, encoding="utf-8"))
    summary = {
        "url": report["finalDisplayedUrl"],
        "lighthouseVersion": report["lighthouseVersion"],
        "fetchTime": report["fetchTime"],
        "formFactor": report["configSettings"]["formFactor"],
        "throttling": report["configSettings"]["throttlingMethod"],
        "scores": {k: round(v["score"] * 100) if v["score"] is not None else None for k, v in report["categories"].items()},
        "metrics": {m: report["audits"][m]["displayValue"] for m in METRICS if m in report["audits"]},
        "failed": {},
    }
    for cat_id, cat in report["categories"].items():
        bad = []
        for ref in cat["auditRefs"]:
            audit = report["audits"][ref["id"]]
            if audit["score"] is not None and audit["score"] < 0.9 and audit["scoreDisplayMode"] not in ("informative", "notApplicable", "manual"):
                bad.append("%s (%s)%s" % (ref["id"], audit["score"], " " + audit["displayValue"] if audit.get("displayValue") else ""))
        summary["failed"][cat_id] = bad
    with open(base + ".summary.json", "w") as fh:
        json.dump(summary, fh, indent=2)
        fh.write("\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
