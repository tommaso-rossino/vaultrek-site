#!/usr/bin/env python3
"""Checks the temporary preview from outside, through its public https address (T1576).

Reads the address from prove/preview/URL.txt (or takes it as the first argument) and asks every page listed in the
ticket, a redirect, a missing page (must be 404 with the 404 page), a byte range on a frame of the sequence and on a
font, robots.txt (must disallow everything) and the X-Robots-Tag header. Writes prove/preview/check.log.
Usage: python3 -I sito-web/scripts/check-preview.py [https://...trycloudflare.com]
       python3 -I sito-web/scripts/check-preview.py --closed https://...   (after stop: the address must be dead)
Exit code 0 only if everything passes.
"""
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(SITE, "prove", "preview")
PAGES = ["/", "/it/", "/es/", "/licenses", "/licenses.html", "/support", "/privacy", "/terms", "/delete-data",
         "/confirmed", "/it/confirmed", "/es/unsubscribed"]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def fetch(url, method="GET", headers=None):
    req = urllib.request.Request(url, method=method, headers=dict({"User-Agent": "preview-check/1"}, **(headers or {})))
    try:
        with OPENER.open(req, timeout=30) as res:
            return res.status, res.headers, res.read()
    except urllib.error.HTTPError as err:
        return err.code, err.headers, err.read()


def expect_closed(base):
    """After stop: the address must not answer the site any more (DNS error or a Cloudflare 5xx/404)."""
    try:
        status, _, body = fetch(base.rstrip("/") + "/")
        verdict = status != 200
        text = "%s %s/ after stop (%s)" % (status, base, "closed" if verdict else "STILL OPEN")
    except (urllib.error.URLError, OSError) as err:
        verdict, text = True, "%s/ after stop: not reachable (%s), closed" % (base, err)
    line = ("ok   " if verdict else "FAIL ") + text
    print(line)
    with open(os.path.join(OUT, "check.log"), "a", encoding="utf-8") as fh:
        fh.write("%s %s\n\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), line))
    sys.exit(0 if verdict else 1)


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--closed":
        expect_closed(sys.argv[2])
    if len(sys.argv) > 1:
        base = sys.argv[1]
    else:
        base = open(os.path.join(OUT, "URL.txt"), encoding="utf-8").readline().strip()
    base = base.rstrip("/")
    if not base.startswith("https://"):
        sys.exit("no https address in URL.txt: " + base)
    lines, failed = ["check of %s at %s" % (base, time.strftime("%Y-%m-%d %H:%M:%S"))], 0

    def check(ok, text):
        nonlocal failed
        failed += 0 if ok else 1
        lines.append(("ok   " if ok else "FAIL ") + text)

    # a brand new trycloudflare name can take a few seconds to resolve
    for attempt in range(30):
        try:
            fetch(base + "/", method="HEAD")
            break
        except (urllib.error.URLError, OSError) as err:
            if attempt == 29:
                sys.exit("address not reachable: %s" % err)
            time.sleep(2)

    home = b""
    for page in PAGES:
        status, headers, body = fetch(base + page)
        if page == "/":
            home = body
        robots_tag = headers.get("X-Robots-Tag", "")
        check(status == 200 and "noindex" in robots_tag and b"<html" in body[:400].lower(),
              "%s %s %d bytes, X-Robots-Tag: %s" % (status, page, len(body), robots_tag))
    status, headers, _ = fetch(base + "/", method="HEAD")
    check(status == 200, "HEAD / -> %s" % status)
    status, headers, body = fetch(base + "/this-page-does-not-exist")
    check(status == 404 and b"404" in body and "noindex" in headers.get("X-Robots-Tag", ""),
          "%s /this-page-does-not-exist (the 404 page, %d bytes)" % (status, len(body)))
    status, headers, _ = fetch(base + "/credits")
    check(status == 301 and headers.get("Location") == "/licenses.html", "%s /credits -> %s" % (status, headers.get("Location")))
    status, _, robots = fetch(base + "/robots.txt")
    # Cloudflare may put its own comment block in front of ours: what matters is our "Disallow: /" for every agent
    check(status == 200 and re.search(rb"User-agent: \*\s*\nDisallow: /\s*(\n|$)", robots) is not None,
          "%s /robots.txt ends with our 'User-agent: * / Disallow: /' (on trycloudflare Cloudflare puts its managed"
          " block with 'Allow: /' in front: the noindex header is what keeps the address out of search engines)" % status)

    version = re.search(rb'/?(v/[0-9a-f]{10})/', home)
    if not version:
        check(False, "no /v/<hash>/ folder named by the home page")
    else:
        v = version.group(1).decode()
        status, _, body = fetch("%s/%s/img/seq/manifest.json" % (base, v))
        check(status == 200 and body.strip().startswith(b"{"), "%s /%s/img/seq/manifest.json (sequence manifest)" % (status, v))
        # first frame of the sequence: "path":"../clip/g{n}.webp" with "digits" and "start", relative to img/seq/
        target = None
        spec = re.search(rb'"path":"([^"]+)","digits":(\d+),"start":(\d+)', body)
        if spec:
            name = spec.group(1).decode().replace("{n}", str(int(spec.group(3))).zfill(int(spec.group(2))))
            target = "%s/%s" % (base, os.path.normpath(os.path.join(v, "img", "seq", name)))
        for label, url in [("sequence frame", target), ("font", "%s/%s/fonts/inter-latin-var.woff2" % (base, v))]:
            if not url:
                check(False, "no %s found to ask a byte range of" % label)
                continue
            full_status, _, full = fetch(url)
            status, headers, part = fetch(url, headers={"Range": "bytes=0-99"})
            check(full_status == 200 and status == 206 and len(part) == 100 and part == full[:100]
                  and headers.get("Content-Range", "").startswith("bytes 0-99/"),
                  "%s range 0-99 of %s (%s, %d of %d bytes, %s)" % (status, url[len(base):], label, len(part), len(full),
                                                                 headers.get("Content-Range")))
            status, headers, part = fetch(url, headers={"Range": "bytes=-10"})
            check(status == 206 and part == full[-10:], "%s range -10 (last 10 bytes) of the %s" % (status, label))

    # the same question with curl -I, as a person would ask it from outside
    try:
        res = subprocess.run(["curl", "-sI", base + "/"], capture_output=True, text=True, timeout=60)
        head = res.stdout.strip().splitlines()
        check(bool(head) and " 200" in head[0] and any(h.lower().startswith("x-robots-tag: noindex") for h in head),
              "curl -I %s/ ->\n       %s" % (base, "\n       ".join(head)))
    except (OSError, subprocess.TimeoutExpired) as err:
        check(False, "curl -I failed: %s" % err)
    tail = [line for line in robots.decode(errors="replace").strip().splitlines() if line.strip()][-3:]
    lines.append("robots.txt through the tunnel, last lines (%d bytes in all, Cloudflare's block in front):\n       %s"
                 % (len(robots), "\n       ".join(tail)))

    lines.append("result: %s" % ("ALL OK" if not failed else "%d FAILED" % failed))
    text = "\n".join(lines) + "\n"
    print(text, end="")
    with open(os.path.join(OUT, "check.log"), "a", encoding="utf-8") as fh:
        fh.write(text + "\n")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
