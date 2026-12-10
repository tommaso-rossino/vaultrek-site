#!/usr/bin/env python3
"""Before/after Lighthouse numbers of the home for the hybrid scene (T1558), in prove/9-lighthouse-ibrido/.

One run swings a lot when the Mac is busy (64 to 95 on the same page), so each side is the median of RUNS runs.
Usage: python3 -I sito-web/tools/lighthouse-ibrido.py before|after [url, default http://localhost:8800/]
       python3 -I sito-web/tools/lighthouse-ibrido.py compare
"before" is measured on the home without the scene, "after" with the scene hooked in.
Every step rewrites lighthouse.summary.json; "compare" (also run after each side) adds the verdicts:
mobile performance >= before - 5 and CLS < 0.1 on mobile and desktop.
"""
import json
import os
import statistics
import subprocess
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.normpath(os.path.join(TOOLS, ".."))
FOLDER = os.path.join("prove", "9-lighthouse-ibrido")
OUT = os.path.join(SITE, FOLDER)
SUMMARY = os.path.join(OUT, "lighthouse.summary.json")
REFERENCE = os.path.join(SITE, "prove", "6-lighthouse", "prima.summary.json")
RUNS = 3
MAX_PERFORMANCE_DROP = 5
MAX_CLS = 0.1
NUMERIC = {
    "fcp_ms": "first-contentful-paint",
    "lcp_ms": "largest-contentful-paint",
    "tbt_ms": "total-blocking-time",
    "cls": "cumulative-layout-shift",
    "speed_index_ms": "speed-index",
}


def one_run(name, url, desktop):
    cmd = [sys.executable, "-I", os.path.join(TOOLS, "lighthouse.py"), name, url, "--out=" + FOLDER]
    if desktop:
        cmd.append("--desktop")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        sys.exit("lighthouse failed for %s:\n%s" % (name, res.stderr[-2000:]))
    report = json.load(open(os.path.join(OUT, name + ".report.json"), encoding="utf-8"))
    row = {"performance": round(report["categories"]["performance"]["score"] * 100)}
    for key, audit in NUMERIC.items():
        row[key] = round(report["audits"][audit]["numericValue"], 3)
    row["bytes"] = round(report["audits"]["total-byte-weight"]["numericValue"])
    return row


def measure(side, url):
    result = {"url": url}
    for form, desktop in (("mobile", False), ("desktop", True)):
        runs = [one_run("%s-%s-%d" % (side, form, i + 1), url, desktop) for i in range(RUNS)]
        median = {key: statistics.median(run[key] for run in runs) for key in runs[0]}
        result[form] = {"median": median, "runs": runs}
        print(side, form, json.dumps(median))
    return result


def load():
    if os.path.exists(SUMMARY):
        return json.load(open(SUMMARY, encoding="utf-8"))
    return {}


def compare(data):
    before, after = data.get("before"), data.get("after")
    if not before or not after:
        data["verdict"] = {"complete": False, "missing": [s for s in ("before", "after") if not data.get(s)]}
        return data
    b, a = before["mobile"]["median"], after["mobile"]["median"]
    checks = {
        "mobile_performance_not_worse_than_5": a["performance"] >= b["performance"] - MAX_PERFORMANCE_DROP,
        "mobile_cls_under_0_1": a["cls"] < MAX_CLS,
        "desktop_cls_under_0_1": after["desktop"]["median"]["cls"] < MAX_CLS,
        "mobile_lcp_not_worse": a["lcp_ms"] <= b["lcp_ms"] * 1.1,
    }
    data["verdict"] = {
        "complete": True,
        "ok": all(checks.values()),
        "checks": checks,
        "mobile_performance": {"before": b["performance"], "after": a["performance"]},
        "mobile_lcp_ms": {"before": b["lcp_ms"], "after": a["lcp_ms"]},
        "mobile_bytes": {"before": b["bytes"], "after": a["bytes"]},
    }
    return data


def main():
    side = sys.argv[1] if len(sys.argv) > 1 else ""
    if side not in ("before", "after", "compare"):
        sys.exit(__doc__)
    os.makedirs(OUT, exist_ok=True)
    data = load()
    if side != "compare":
        url = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8800/"
        data[side] = measure(side, url)
    if os.path.exists(REFERENCE):
        ref = json.load(open(REFERENCE, encoding="utf-8"))
        data["reference_t1451"] = {"file": "prove/6-lighthouse/prima.summary.json", "scores": ref["scores"], "metrics": ref["metrics"]}
    data["runs_per_side"] = RUNS
    data = compare(data)
    with open(SUMMARY, "w") as fh:
        json.dump(data, fh, indent=2)
        fh.write("\n")
    print(json.dumps(data["verdict"], indent=2))


if __name__ == "__main__":
    main()
