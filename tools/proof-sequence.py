#!/usr/bin/env python3
"""Proof of js/scroll-sequence.js (T1493, T1500) on prove/7-sequence/demo.html, with the 14 phone photos as frames.

Runs the unit tests, writes the demo manifest, starts serve.sh on its own port and reads the page with
tools/eval-url.swift in four cases: desktop, reduced motion, slow line, phone. Checks:
- the percentage only grows, passes through values between 0 and 100, and its bytes are the bytes of the manifest;
- the section is pinned and the scroll picks the expected frame; the canvas is drawn only when the frame changes;
- the pixel ratio of the canvas is never above 2;
- reduced motion: one frame downloaded and drawn, no pin, no ScrollTrigger;
- slow line: the 720 files and one frame out of two; phone: the 720 files;
- no JS error.
Then the slow network case (T1500): 120 frames served by a throttled server (SLOW_RATE bytes/s per download), checks:
- the manifest declares the bytes of the first group, at most 1.5 MB, and they are the bytes the preloader counts;
- the percentage is bytes received / bytes expected (more steps than frames), never goes back, reaches 100;
- the page opens (onReady) with only the first group loaded, while the rest is still downloading, and the rest
  keeps arriving afterwards, in batches of at most 16, the ones closest to the scroll position first;
- a frame not loaded yet is replaced by the nearest loaded one.
Usage: python3 -I sito-web/tools/proof-sequence.py      (ends with "all good" or exit 1)
"""
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PORT = 8816
SLOW_PORT = 8818  # not 8817: the T1496 bench uses it
PAGE = "http://localhost:%d/prove/7-sequence/demo.html" % PORT
W, H = 1440, 900
FIRST = 6
SLOW_COUNT = 120
SLOW_RATE = 48 * 1024  # bytes per second, per download
SLOW_CHUNK = 4096
SLOW_WAIT = 0.06  # seconds before the first byte of every frame
MAX_FIRST = 1500000
failed = []


def check(ok, text):
    print(("ok   " if ok else "FAIL ") + text)
    if not ok:
        failed.append(text)


def evaluate(flags, exprs, page=PAGE):
    res = subprocess.run(["swift", os.path.join(SITE, "tools", "eval-url.swift"), page + flags, str(W), str(H)] + exprs,
                         capture_output=True, text=True, timeout=300)
    line = [l for l in res.stdout.splitlines() if l.startswith("eval: ")]
    errors = [l for l in res.stdout.splitlines() if l.startswith("errors:")]
    if not line:
        sys.exit("eval-url gave no answer for %s: %s %s" % (flags, res.stdout[-300:], res.stderr[-300:]))
    values = [json.loads(v) if isinstance(v, str) else v for v in json.loads(line[0][len("eval: "):])]
    return values, (errors[0][len("errors:"):].strip() if errors else "?")


def slow_network():
    """T1500: a throttled server, 120 frames (the 14 photos over and over), the page read while it downloads."""
    photos = sorted(f for f in os.listdir(os.path.join(SITE, "img", "clip")) if re.match(r"g\d\d\.webp$", f))
    tmp = tempfile.mkdtemp(prefix="seq-slow-")
    try:
        for n in range(SLOW_COUNT):
            os.symlink(os.path.join(SITE, "img", "clip", photos[n % len(photos)]), os.path.join(tmp, "f%03d.webp" % n))
        out = os.path.join(tmp, "throttled.json")
        made = subprocess.run([sys.executable, "-I", os.path.join(SITE, "tools", "make-sequence-manifest.py"), out,
                               "/seq/{size}/f{n}.webp", "1080=" + tmp, "720=" + tmp, "--max-first", str(MAX_FIRST)],
                              capture_output=True, text=True)
        check(made.returncode == 0, "slow: manifest written (%s)" % made.stdout.strip().splitlines()[0] if made.stdout else made.stderr)
        manifest = json.load(open(out))
        body = open(out, "rb").read()
        sizes = manifest["variants"]["1080"]["bytes"]
        group = [i for i in range(SLOW_COUNT) if i < 12 or i % 8 == 0 or i == SLOW_COUNT - 1]
        declared = manifest["variants"]["1080"]["firstBytes"]["1"]
        check(manifest["first"] == {"head": 12, "every": 8, "maxBytes": MAX_FIRST}, "slow: manifest rule %s" % manifest["first"])
        check(declared == sum(sizes[i] for i in group) and declared <= MAX_FIRST,
              "slow: the manifest declares the first group: %d bytes (%.1f KB, at most 1.5 MB)" % (declared, declared / 1024))
        check(all(v["firstBytes"][s] <= MAX_FIRST for v in manifest["variants"].values() for s in ("1", "2")),
              "slow: every variant and step declares a first group of at most 1.5 MB")

        class Slow(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, directory=SITE, **kwargs)

            def log_message(self, *args):
                pass

            def send_blob(self, data, kind, slow):
                self.send_response(200)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                if slow:
                    time.sleep(SLOW_WAIT)
                for k in range(0, len(data), SLOW_CHUNK):
                    self.wfile.write(data[k:k + SLOW_CHUNK])
                    self.wfile.flush()
                    if slow:
                        time.sleep(SLOW_CHUNK / SLOW_RATE)

            def do_GET(self):
                path = self.path.split("#")[0].split("?")[0]
                frame = re.match(r"/seq/\d+/(f\d{3}\.webp)$", path)
                try:
                    if path.endswith("/throttled.json"):
                        self.send_blob(body, "application/json", False)
                    elif frame:
                        self.send_blob(open(os.path.join(tmp, frame.group(1)), "rb").read(), "image/webp", True)
                    else:
                        super().do_GET()
                except (BrokenPipeError, ConnectionResetError):
                    pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", SLOW_PORT), Slow)
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            page = "http://localhost:%d/prove/7-sequence/demo.html" % SLOW_PORT
            target = 0.75
            # sample the page while it downloads; the first sample after onReady scrolls to 3/4 of the chapter
            sample = ("JSON.stringify(window.__ready && !window.__went ? (window.__went = 1, __go(%d)) : __state())"
                      % round(target * 3 * H))
            values, errors = evaluate("#manifest=throttled.json", [sample] * 26, page)
        finally:
            server.shutdown()
            server.server_close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    check(errors == "[]", "slow: no JS error (%s)" % errors)
    last = values[-1]
    log = last["log"]
    percents = [row[0] for row in log]
    print("slow: %d percent steps for %d frames of the first group; loaded at the samples: %s"
          % (len(log), len(group), [v["loaded"] for v in values]))
    check(last["group"] == group, "slow: first group = first 12 + one out of 8 + the last (%d frames)" % len(group))
    check(bool(percents) and percents[0] == 0 and percents[-1] == 100, "slow: percentage goes from 0 to 100")
    check(percents == sorted(percents), "slow: percentage never goes back")
    check(all(row[2] == declared for row in log) and log[-1][1] == declared,
          "slow: the preloader expects the %d bytes declared by the manifest" % declared)
    check(all(row[0] == (100 if row[1] >= row[2] else row[1] * 100 // row[2]) for row in log),
          "slow: every percentage is bytes received / bytes expected")
    check(len(set(percents)) > len(group) + 1,
          "slow: %d different percentages for %d frames: it counts bytes, not frames" % (len(set(percents)), len(group)))
    check(last["ready"] and last["readyLoaded"] == len(group),
          "slow: the page opens with only the first group loaded (%d of %d)" % (last["readyLoaded"], SLOW_COUNT))
    opened = [v for v in values if v["ready"]]
    check(bool(opened) and opened[0]["loaded"] < SLOW_COUNT and last["loaded"] > last["readyLoaded"],
          "slow: the rest keeps arriving after the page opens (%s of %d at the first sample, %d at the end)"
          % (opened[0]["loaded"] if opened else "?", SLOW_COUNT, last["loaded"]))
    not_open = [v for v in values if not v["ready"]]
    check(all(row[0] < 100 for v in not_open for row in v["log"]), "slow: 100 only when the page opens")
    # T1497: no navigator.connection in WebKit, so the first group measured the line; under 1.5 Mbps the background
    # skips the frames that one out of two would drop
    line = last["line"]
    skipped = set()
    if line["mbps"] < 1.5:
        skipped = set(range(SLOW_COUNT)) - set(range(0, SLOW_COUNT, 2)) - {SLOW_COUNT - 1}
    check(line["measured"] and line["mbps"] > 0 and last["variant"]["step"] == (2 if skipped else 1),
          "slow: line measured on the first group: %.2f Mbps -> %s" % (line["mbps"], "one frame out of two" if skipped else "every frame"))
    batches = last["batches"]
    check(not any(f in skipped for b in batches for f in b["frames"]), "slow: no skipped frame is downloaded")
    # T1497: decode window of 48 (1080 files): never more bitmaps, always around the wanted frame
    peak = max(v["peak"] for v in values)
    outside = [v for v in values for f in v["decoded"] if not (min(max(0, v["wanted"] - 23), SLOW_COUNT - 48) <= f
                                                                 <= min(max(0, v["wanted"] - 23), SLOW_COUNT - 48) + 47)]
    check(peak <= 48 and last["loaded"] > 48, "slow: at most 48 decoded bitmaps (peak %d) with %d blobs loaded" % (peak, last["loaded"]))
    check(not outside, "slow: every decoded bitmap is inside the window around the wanted frame (%d outside)" % len(outside))
    check(bool(batches) and all(len(b["frames"]) <= 16 for b in batches), "slow: background batches of at most 16 frames (%d batches)" % len(batches))
    taken, wrong = set(group) | skipped, []
    for b in batches:
        missing = sorted((f for f in range(SLOW_COUNT) if f not in taken), key=lambda f: (abs(f - b["wanted"]), f))
        if sorted(b["frames"]) != sorted(missing[:16]):
            wrong.append(b)
        taken.update(b["frames"])
    check(not wrong, "slow: every batch is the 16 missing frames closest to the scroll position (%d wrong)" % len(wrong))
    want = int(target * (SLOW_COUNT - 1) + 0.5)
    after = [b for b in batches if b["wanted"] == want]
    check(bool(after) and abs(after[0]["frames"][0] - want) <= 1,
          "slow: after the scroll to frame %d the next batch starts there (%s)" % (want, after[0]["frames"][:6] if after else "none"))
    # the sample after the scroll (0.7 s later): the bitmaps of the new window have been decoded by then
    jumps = [i for i, v in enumerate(values) if v["wanted"] == want]
    jumped = values[jumps[0] + 1] if jumps and jumps[0] + 1 < len(values) else None
    if jumped is None:
        check(False, "slow: the scroll reached frame %d" % want)
    else:
        nearest = min(jumped["loadedFrames"], key=lambda f: (abs(f - want), f))
        check(jumped["current"] == nearest,
              "slow: frame %d not loaded yet: frame %d drawn, the nearest loaded one" % (want, jumped["current"]))


def main():
    tests = subprocess.run(["node", "--test", os.path.join(SITE, "tools", "test-scroll-sequence.js")], capture_output=True, text=True)
    check(tests.returncode == 0, "unit tests of the helpers (node --test)")
    out = os.path.join(SITE, "prove", "7-sequence", "manifest.json")
    made = subprocess.run([sys.executable, "-I", os.path.join(SITE, "tools", "make-sequence-manifest.py"), out,
                           "../../img/clip/g{n}.webp", "1080=" + os.path.join(SITE, "img", "clip"),
                           "720=" + os.path.join(SITE, "img", "clip"), "--start", "1", "--digits", "2", "--head", str(FIRST)],
                          capture_output=True, text=True)
    check(made.returncode == 0, "demo manifest written")
    manifest = json.load(open(out))
    sizes = manifest["variants"]["1080"]["bytes"]
    count = manifest["count"]
    group = [i for i in range(count) if i < FIRST or i % 8 == 0 or i == count - 1]

    server = subprocess.Popen(["bash", os.path.join(SITE, "serve.sh"), str(PORT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(40):
            try:
                urllib.request.urlopen(PAGE, timeout=1).read()
                break
            except OSError:
                time.sleep(0.25)
        else:
            sys.exit("serve.sh did not start on port %d" % PORT)

        # desktop: first group, then scroll to the middle, to the end, and twice to the same place
        span = 3 * H
        values, errors = evaluate("", ["JSON.stringify(__state())", "JSON.stringify(__go(%d))" % (span // 2),
                                       "JSON.stringify(__go(%d))" % (span // 2 + 20), "JSON.stringify(__go(%d))" % span,
                                       "JSON.stringify(__go(0))"])
        start, middle, again, end, back = values
        log = start["log"]
        percents = [row[0] for row in log]
        first_bytes = sum(sizes[i] for i in group)
        print("desktop: percent log", percents)
        check(errors == "[]", "desktop: no JS error (%s)" % errors)
        check(start["ready"] and percents[0] == 0 and percents[-1] == 100, "desktop: percentage goes from 0 to 100")
        check(percents == sorted(percents), "desktop: percentage never goes back")
        check(len(set(percents) - {0, 100}) >= 3, "desktop: percentage passes through values in between (%d of them)" % len(set(percents) - {0, 100}))
        check(start["group"] == group, "desktop: first group %s (first %d, one out of 8, the last)" % (start["group"], FIRST))
        check(manifest["variants"]["1080"]["firstBytes"]["1"] == first_bytes, "desktop: the manifest declares the bytes of the first group")
        check(all(row[2] == first_bytes for row in log) and log[-1][1] == first_bytes,
              "desktop: the bytes counted are the %d bytes of the first group" % first_bytes)
        check(all(row[0] == (100 if row[1] >= row[2] else row[1] * 100 // row[2]) for row in log), "desktop: every percentage is bytes received / bytes expected")
        check(start["variant"] == {"size": "1080", "step": 1, "still": False} and len(start["frames"]) == count, "desktop: every 1080 frame")
        check(start["loaded"] == count, "desktop: the rest arrives in the background (%d of %d loaded)" % (start["loaded"], count))
        check(start["pins"] == 1 and start["triggers"] == 1, "desktop: the section is pinned")
        check(start["current"] == 0, "desktop: frame 0 at the top")
        want = int(0.5 * (count - 1) + 0.5)  # Math.round, not the banker's rounding of Python
        check(middle["current"] == want, "desktop: half way shows frame %d (expected %d)" % (middle["current"], want))
        check(again["draws"] == middle["draws"] and again["current"] == middle["current"], "desktop: no redraw while the frame stays the same")
        check(end["current"] == count - 1, "desktop: the end shows the last frame (%d)" % end["current"])
        check(back["current"] == 0, "desktop: back to the top shows frame 0")
        check(start["canvas"] == [round(W * min(2, start["dpr"])), round(H * min(2, start["dpr"]))], "desktop: canvas %s at pixel ratio %s" % (start["canvas"], start["dpr"]))
        # T1497: WebKit has no navigator.connection, so the first group measures the line (a local server is fast)
        check(start["line"]["measured"] and start["line"]["mbps"] >= 1.5 and start["variant"]["step"] == 1,
              "desktop: no navigator.connection, line measured on the first group: %.1f Mbps, every frame kept" % start["line"]["mbps"])
        check(max(v["peak"] for v in values) <= count and sorted(back["decoded"]) == list(range(count)),
              "desktop: %d frames fit the window of 48, all decoded" % count)

        # T1497: decode window of 4 bitmaps on the 14 frames; each sample after a scroll is read 0.7 s later
        values, errors = evaluate("#window=4", ["JSON.stringify(__state())", "JSON.stringify(__go(%d))" % (span // 2),
                                                "JSON.stringify(__state())", "JSON.stringify(__go(%d))" % span,
                                                "JSON.stringify(__state())"])
        w_start, _, w_middle, _, w_end = values
        mid = int(0.5 * (count - 1) + 0.5)
        print("window 4: decoded at the top %s, half way %s, at the end %s" % (w_start["decoded"], w_middle["decoded"], w_end["decoded"]))
        check(errors == "[]", "window 4: no JS error (%s)" % errors)
        check(all(v["peak"] <= 4 for v in values), "window 4: never more than 4 decoded bitmaps (peak %d)" % max(v["peak"] for v in values))
        check(w_start["loaded"] == count and w_start["decoded"] == [0, 1, 2, 3], "window 4: all %d blobs loaded, only frames 0-3 decoded" % count)
        check(w_middle["current"] == mid and w_middle["decoded"] == list(range(mid - 1, mid + 3)),
              "window 4: half way frame %d drawn, window moved to %s" % (w_middle["current"], w_middle["decoded"]))
        check(w_end["current"] == count - 1 and w_end["decoded"] == list(range(count - 4, count)),
              "window 4: at the end frame %d drawn, window %s" % (w_end["current"], w_end["decoded"]))

        # a screen with pixel ratio 3 still gets a canvas at 2
        values, errors = evaluate("", ["--pre", "Object.defineProperty(window,'devicePixelRatio',{get:function(){return 3}})", "JSON.stringify(__state())"])
        check(values[0]["canvas"] == [W * 2, H * 2] and errors == "[]", "pixel ratio 3: canvas %s (capped at 2)" % values[0]["canvas"])

        # reduced motion: one still frame, no pin
        values, errors = evaluate("#reduced", ["JSON.stringify(__state())", "JSON.stringify(__go(%d))" % (span // 2)])
        still, scrolled = values
        want = int(0.5 * (count - 1) + 0.5)  # Math.round, not the banker's rounding of Python
        check(errors == "[]", "reduced: no JS error (%s)" % errors)
        check(still["frames"] == [want] and still["loaded"] == 1 and still["current"] == want, "reduced: only frame %d downloaded and drawn" % want)
        check(still["pins"] == 0 and still["triggers"] == 0, "reduced: no pin, no ScrollTrigger")
        check(scrolled["draws"] == still["draws"] and scrolled["current"] == want, "reduced: scrolling changes nothing")
        check(still["log"][-1] == [100, sizes[want], sizes[want]], "reduced: the percentage counts the bytes of that frame")
        check(scrolled["decoded"] == [want] and scrolled["peak"] == 1 and not still["line"]["measured"],
              "reduced: one bitmap decoded, no line measure")

        # slow line and phone
        values, errors = evaluate("#slow", ["JSON.stringify(__state())", "JSON.stringify(__go(%d))" % span])
        slow, slow_end = values
        check(errors == "[]", "slow: no JS error (%s)" % errors)
        check(slow["variant"] == {"size": "720", "step": 2, "still": False}, "slow: 720 files, one frame out of two")
        check(slow["frames"] == list(range(0, count, 2)) + ([count - 1] if (count - 1) % 2 else []), "slow: frames %s" % slow["frames"])
        check(slow_end["current"] == count - 1, "slow: the end still shows the last frame")
        values, errors = evaluate("#phone", ["JSON.stringify(__state())"])
        check(values[0]["variant"] == {"size": "720", "step": 1, "still": False} and errors == "[]", "phone: 720 files, every frame")
    finally:
        server.terminate()

    slow_network()

    if failed:
        print("\n%d checks failed" % len(failed))
        sys.exit(1)
    print("\nall good")


if __name__ == "__main__":
    main()
