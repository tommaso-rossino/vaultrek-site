#!/usr/bin/env python3
"""Local preview of sito-web/ (used by serve.sh): `python3 -m http.server` plus the one thing Cloudflare Pages adds,
a missing address answers with 404.html and status 404 (T1472). It publishes nothing.
Usage: python3 -I sito-web/tools/serve.py [port, default 8800]   (stop with Ctrl-C)
"""
import http.server
import os
import sys

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
NOT_FOUND = os.path.join(SITE, "404.html")


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=SITE, **kwargs)

    def send_error(self, code, message=None, explain=None):
        if code != 404 or self.command not in ("GET", "HEAD") or not os.path.isfile(NOT_FOUND):
            super().send_error(code, message, explain)
            return
        with open(NOT_FOUND, "rb") as fh:
            body = fh.read()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command == "GET":
            self.wfile.write(body)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8800
    http.server.ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
