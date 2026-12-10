#!/usr/bin/env python3
"""Prints the items of some audits of a saved Lighthouse report.
Usage: python3 -I sito-web/tools/lighthouse-details.py <name> <audit-id> [audit-id ...]
"""
import json
import os
import sys

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def walk(node, depth=0):
    if isinstance(node, dict):
        keep = {k: v for k, v in node.items() if k in ("selector", "snippet", "explanation", "url", "description", "sourceLocation", "wastedBytes", "wastedMs", "totalBytes", "nodeLabel")}
        if keep:
            print("  " * depth + json.dumps(keep)[:600])
        for v in node.values():
            walk(v, depth + 1)
    elif isinstance(node, list):
        for v in node:
            walk(v, depth)


def main():
    report = json.load(open(os.path.join(SITE, "prove", "6-lighthouse", sys.argv[1] + ".report.json"), encoding="utf-8"))
    for audit_id in sys.argv[2:]:
        audit = report["audits"][audit_id]
        print("== %s: score %s %s" % (audit_id, audit["score"], audit.get("displayValue", "")))
        if audit.get("explanation"):
            print("  " + audit["explanation"])
        walk(audit.get("details", {}))


if __name__ == "__main__":
    main()
