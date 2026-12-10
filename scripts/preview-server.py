#!/usr/bin/env python3
"""Serves dist/ for the temporary tunnel preview (T1576). It publishes nothing by itself.

Differences from tools/serve-dist.py:
- every answer says "X-Robots-Tag: noindex, nofollow" and /robots.txt disallows everything, so the
  temporary address never ends up in a search engine;
- byte ranges (Range: bytes=a-b -> 206), as Cloudflare Pages, so videos and frame sequences can seek;
- clean addresses as Cloudflare Pages: /licenses answers licenses.html, /it/ answers it/index.html;
- the redirects of dist/_redirects;
- no analytics: the site has none, and this server refuses to start if a known analytics host shows up in dist/.
Usage: python3 -I sito-web/scripts/preview-server.py PORT [--lan]   (--lan listens on every interface, else 127.0.0.1)
"""
import gzip
import http.server
import os
import re
import sys

DIST = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dist"))
TEXT = (".html", ".css", ".js", ".svg", ".xml", ".txt", ".json")
ROBOTS = b"User-agent: *\nDisallow: /\n"
ANALYTICS = re.compile(rb"google-analytics|googletagmanager|gtag\(|plausible\.io|umami|segment\.com|mixpanel|hotjar|clarity\.ms|posthog|cloudflareinsights")


def read_redirects():
    rules = {}
    path = os.path.join(DIST, "_redirects")
    if os.path.isfile(path):
        for line in open(path, encoding="utf-8"):
            parts = line.split()
            if len(parts) >= 2 and not parts[0].startswith("#"):
                rules[parts[0]] = (parts[1], int(parts[2]) if len(parts) > 2 else 302)
    return rules


REDIRECTS = read_redirects()


def find_analytics():
    hits = []
    for base, _, files in os.walk(DIST):
        for name in files:
            if name.endswith((".html", ".js")):
                path = os.path.join(base, name)
                if ANALYTICS.search(open(path, "rb").read()):
                    hits.append(os.path.relpath(path, DIST))
    return hits


class Handler(http.server.SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIST, **kwargs)

    def resolve(self, name):
        """Returns (file path, status) for an address, as Cloudflare Pages would."""
        path = self.translate_path(name)
        if os.path.isdir(path):
            path = os.path.join(path, "index.html")
        elif not os.path.isfile(path) and os.path.isfile(path + ".html"):
            path += ".html"
        if os.path.basename(path).startswith("_") or not os.path.isfile(path):
            return os.path.join(DIST, "404.html"), 404
        return path, 200

    def common_headers(self, name):
        self.send_header("X-Robots-Tag", "noindex, nofollow")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("X-Frame-Options", "DENY")
        if name.startswith("/v/"):
            self.send_header("Cache-Control", "public, max-age=31536000, immutable")
        else:
            self.send_header("Cache-Control", "no-cache")

    def answer(self, head):
        name = self.path.split("?")[0].split("#")[0]
        if name in REDIRECTS:
            target, code = REDIRECTS[name]
            self.send_response(code)
            self.send_header("Location", target)
            self.send_header("Content-Length", "0")
            self.common_headers(name)
            self.end_headers()
            return
        if name == "/robots.txt":
            path, status, body, ctype = None, 200, ROBOTS, "text/plain; charset=utf-8"
        else:
            path, status = self.resolve(name)
            body = open(path, "rb").read()
            ctype = self.guess_type(path)
        total = len(body)
        start, end = 0, total - 1
        ranged = False
        match = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", "").strip())
        if match and status == 200 and (match.group(1) or match.group(2)):
            if match.group(1):
                start = int(match.group(1))
                end = min(int(match.group(2)), total - 1) if match.group(2) else total - 1
            else:
                start = max(total - int(match.group(2)), 0)
            if start > end or start >= total:
                self.send_response(416)
                self.send_header("Content-Range", "bytes */%d" % total)
                self.send_header("Content-Length", "0")
                self.common_headers(name)
                self.end_headers()
                return
            ranged = True
            body = body[start:end + 1]
        packed = not ranged and (path or "").endswith(TEXT) and "gzip" in self.headers.get("Accept-Encoding", "")
        if packed:
            body = gzip.compress(body, 6)
        self.send_response(206 if ranged else status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Accept-Ranges", "bytes")
        if ranged:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, total))
        if packed:
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
        self.common_headers(name)
        self.end_headers()
        if not head:
            self.wfile.write(body)

    def do_GET(self):
        self.answer(head=False)

    def do_HEAD(self):
        self.answer(head=True)

    def log_message(self, fmt, *args):
        sys.stdout.write("%s %s\n" % (self.log_date_time_string(), fmt % args))
        sys.stdout.flush()


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    port = int(sys.argv[1])
    host = "0.0.0.0" if "--lan" in sys.argv else "127.0.0.1"
    if not os.path.isfile(os.path.join(DIST, "index.html")):
        sys.exit("dist/ is missing: run tools/pack.py first")
    hits = find_analytics()
    if hits:
        sys.exit("analytics found in dist/, the preview must not have any: " + ", ".join(hits))
    print("preview of dist/ on http://%s:%d (noindex, ranges, no analytics)" % (host, port), flush=True)
    http.server.ThreadingHTTPServer((host, port), Handler).serve_forever()


if __name__ == "__main__":
    main()
