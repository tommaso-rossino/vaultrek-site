#!/usr/bin/env python3
"""Serves dist/ on this Mac only (127.0.0.1), as close as a local server gets to Cloudflare Pages (T1451).

Unlike `python3 -m http.server` it compresses text files (gzip; Cloudflare uses brotli, a little smaller) and sends
the headers of `_headers` for "/*" and "/v/*", so Lighthouse measures what a visitor would get. It publishes nothing.
Usage: python3 -I sito-web/tools/serve-dist.py [port, default 8807]   (stop with Ctrl-C)
"""
import gzip
import http.server
import os
import sys

DIST = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dist"))
TEXT = (".html", ".css", ".js", ".svg", ".xml", ".txt", ".json")


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIST, **kwargs)

    def do_GET(self):
        path = self.translate_path(self.path)
        if os.path.isdir(path):
            path = os.path.join(path, "index.html")
        name = self.path.split("?")[0]
        status = 200
        if name == "/invite" or name.startswith("/invite/"):  # as _redirects: /invite/* /invite 200 (T1487)
            path = os.path.join(DIST, "invite.html")
        if os.path.basename(path).startswith("_") or not os.path.isfile(path):
            # as Cloudflare Pages: a missing address answers with 404.html and status 404 (T1472)
            path, name, status = os.path.join(DIST, "404.html"), "/404.html", 404
            if not os.path.isfile(path):
                self.send_error(404)
                return
        body = open(path, "rb").read()
        packed = path.endswith(TEXT) and "gzip" in self.headers.get("Accept-Encoding", "")
        if packed:
            body = gzip.compress(body, 9)
        self.send_response(status)
        aasa = name == "/.well-known/apple-app-site-association"  # T1352: as _headers, JSON although it has no extension
        self.send_header("Content-Type", "application/json" if aasa else self.guess_type(path))
        self.send_header("Content-Length", str(len(body)))
        if packed:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        if aasa:
            self.send_header("Cache-Control", "public, max-age=300")
        elif name.startswith("/v/"):
            self.send_header("Cache-Control", "public, max-age=31536000, immutable")
        elif name.startswith("/og/") or name.startswith("/favicon") or name.startswith("/apple-touch"):
            self.send_header("Cache-Control", "public, max-age=86400")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8807
    if not os.path.isdir(DIST):
        sys.exit("dist/ is missing: run tools/pack.py first")
    print("dist/ on http://localhost:%d (this Mac only)" % port)
    http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
