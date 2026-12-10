#!/usr/bin/env python3
"""Gate of the visit statistics (T1631), a step of tools/premerge.sh. It builds dist/ four times with tools/pack.py:

  A  token "test-token", indexable   -> one beacon snippet in each public page, none in the 404 / waiting list pages,
                                        none outside the html; the weight budgets (tools/peso.sh --check) stay green
  B  no token, indexable             -> every page is byte for byte page A without the snippet (nothing else changes,
                                        so no new cookie and no new storage)
  C  token "test-token", preview     -> zero occurrences: a noindex build never measures, even with the token
  D  no token, default settings      -> zero occurrences; core.js / near.js / far.js are the same bytes as in A

D is the last one on purpose: the dist/ left behind is the package without statistics.
Usage: python3 -I sito-web/scripts/check-analytics.py     (exit 1 and `check-analytics FAIL` on the first problem)
"""
import hashlib
import os
import re
import subprocess
import sys

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DIST = os.path.join(SITE, "dist")
WORD = "cloudflareinsights"
TOKEN = "test-token"
BEACON = "https://static.cloudflareinsights.com/beacon.min.js"
CONFIG = "{\"token\":\"%s\"}" % TOKEN
PUBLIC = ["index.html", "it/index.html", "es/index.html",
          "privacy.html", "terms.html", "support.html", "delete-data.html", "licenses.html"]
STORAGE = re.compile(r"cookie|localStorage|sessionStorage|indexedDB", re.I)
SNIPPET = re.compile(r"<script>addEventListener\(\"load\",.*?</script>\n", re.S)


def fail(message):
    print("check-analytics FAIL: " + message)
    sys.exit(1)


def build(label, token, indexable, minify):
    env = dict(os.environ)
    env.pop("SITE_ANALYTICS_TOKEN", None)
    env.pop("SITE_INDEXABLE", None)
    if token:
        env["SITE_ANALYTICS_TOKEN"] = token
    if indexable is not None:
        env["SITE_INDEXABLE"] = "true" if indexable else "false"
    cmd = [sys.executable, "-I", os.path.join(SITE, "tools", "pack.py")] + ([] if minify else ["--no-minify"])
    res = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if res.returncode != 0:
        fail("build %s did not finish:\n%s" % (label, (res.stdout + res.stderr)[-800:]))
    line = [row for row in res.stdout.splitlines() if row.startswith("analytics:")]
    print("  build %s: %s" % (label, line[0] if line else "no analytics line"))


def snapshot():
    """Every file of dist/: relative path -> bytes."""
    files = {}
    for base, _, names in os.walk(DIST):
        for name in names:
            path = os.path.join(base, name)
            with open(path, "rb") as fh:
                files[os.path.relpath(path, DIST)] = fh.read()
    return files


def hits(files):
    return {name: data.count(WORD.encode()) for name, data in files.items() if WORD.encode() in data}


def stored(files):
    """How many times the html and js of a package name a cookie or a browser storage."""
    return sum(len(STORAGE.findall(data.decode("utf-8", "ignore"))) for name, data in files.items() if name.endswith((".html", ".js")))


def js_digest(files):
    names = sorted(name for name in files if re.fullmatch(r"v/[0-9a-f]+/js/(core|near|far)\.js", name))
    if len(names) != 3:
        fail("dist/ does not have core.js, near.js and far.js: %s" % names)
    return {os.path.basename(name): hashlib.sha256(files[name]).hexdigest() for name in names}


def main():
    # A: token and real publication
    build("A (token, indexable)", TOKEN, True, True)
    with_token = snapshot()
    pages = sorted(name for name in with_token if name.endswith(".html"))
    found = hits(with_token)
    for name in PUBLIC:
        if found.get(name, 0) != 1:
            fail("%s names %s %d times with the token, expected 1" % (name, WORD, found.get(name, 0)))
        text = with_token[name].decode("utf-8")
        snippets = SNIPPET.findall(text)
        if len(snippets) != 1 or BEACON not in snippets[0] or CONFIG not in snippets[0]:
            fail(name + " does not have exactly one beacon snippet with the token")
        if not re.search(re.escape(snippets[0]) + r"\s*</body>", text):
            fail(name + ": the snippet is not the last thing of <body>")
        if STORAGE.search(snippets[0]):
            fail(name + ": the snippet touches a cookie or a storage")
        if "globalPrivacyControl" not in snippets[0] or "doNotTrack" not in snippets[0] or '"load"' not in snippets[0]:
            fail(name + ": the snippet must wait for load and respect Global Privacy Control / Do Not Track")
    extra = sorted(set(found) - set(PUBLIC))
    if extra:
        fail("%s also in %s (404, waiting list and non-html files must not have it)" % (WORD, ", ".join(extra)))
    weight = subprocess.run(["bash", os.path.join(SITE, "tools", "peso.sh"), "--check"], capture_output=True, text=True)
    if weight.returncode != 0:
        fail("weight budgets broken with the token:\n" + weight.stdout[-1200:])
    js_with = js_digest(with_token)

    # B: same build without the token -> the snippet is the only difference
    build("B (no token, indexable)", "", True, False)
    plain = snapshot()
    if hits(plain):
        fail("%s found without the token (indexable build): %s" % (WORD, sorted(hits(plain))))
    for name in pages:
        text = with_token[name].decode("utf-8")
        stripped = SNIPPET.sub("", text) if name in PUBLIC else text
        if stripped != plain[name].decode("utf-8"):
            fail(name + " changes more than the snippet when the token is set")
    if sorted(n for n in plain if n.endswith(".html")) != pages:
        fail("the list of pages changes with the token")
    stored_token = stored(with_token)

    # C: token in a preview (noindex) build
    build("C (token, preview)", TOKEN, False, False)
    if hits(snapshot()):
        fail("%s found in a preview build: %s" % (WORD, sorted(hits(snapshot()))))

    # D: the default package, left in dist/
    build("D (no token, default)", "", None, True)
    default = snapshot()
    if hits(default):
        fail("%s found without the token: %s" % (WORD, sorted(hits(default))))
    if js_digest(default) != js_with:
        fail("core.js / near.js / far.js change when the token is set")
    stored_default = stored(default)
    if stored_default != stored_token:
        fail("cookie / storage words in dist/: %d without token, %d with token" % (stored_default, stored_token))

    print("check-analytics OK: with the token 1 snippet in each of the %d public pages and 0 in the other %d pages; "
          "0 without the token; 0 in the preview build; js bundles identical; cookie / storage words unchanged (%d)"
          % (len(PUBLIC), len(pages) - len(PUBLIC), stored_default))


if __name__ == "__main__":
    main()
