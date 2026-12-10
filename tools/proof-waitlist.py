#!/usr/bin/env python3
"""Proof of the waiting list landing pages (T1479): the real links of the email end on the right page of the site.

Starts the site (serve.sh, its own port) and the real dev server (backend/dev-server, throwaway database, emails
written to a folder, SITE_URL = the local site), then:
- joins the list with three addresses (en, it, es), reads the confirm and unsubscribe links from the emails and opens
  them: confirmed, the same link again (already confirmed), unsubscribed, an expired / wrong link, a wrong unsubscribe
  link. Each must end, through the redirect of the server, on the page of that outcome in the language of the address;
- takes the photos into prove/waitlist-conferma/ with tools/snap-url.swift (no JS error, no other host, our fonts);
- reads every one of the 15 pages at 390x844 with tools/eval-url.swift: nothing moves with reduced motion, no sideways
  scroll, both buttons on the first screen, <html lang> and h1 as in lang/waitlist.json.
Nothing is published and no real email is sent.
Usage: python3 -I sito-web/tools/proof-waitlist.py <path of backend/dev-server>      (ends with "all good" or exit 1)
"""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SITE_PORT = 8813
API_PORT = 8814
SITE_URL = "http://localhost:%d" % SITE_PORT
API_URL = "http://127.0.0.1:%d" % API_PORT
OUT = os.path.join(SITE, "prove", "waitlist-conferma")
FONTS = {"Archivo Black", "Inter"}
PAGES = ["confirmed", "already-confirmed", "link-expired", "unsubscribed", "unsubscribe-failed"]
FOLDERS = {"en": "", "it": "it/", "es": "es/"}

STATE = (
    "JSON.stringify({"
    "anim:[].map.call(document.querySelectorAll('.nfblade,.nfh'),function(e){return getComputedStyle(e).animationName}),"
    "running:document.getAnimations().length,"
    "buttons:[].map.call(document.querySelectorAll('.nfgo a'),function(a){var r=a.getBoundingClientRect();"
    "return {text:a.textContent,href:a.getAttribute('href'),w:Math.round(r.width),h:Math.round(r.height),bottom:Math.round(r.bottom)}}),"
    "h1:document.querySelector('h1').textContent,"
    "word:Math.round(document.querySelector('.nfh').scrollWidth),"
    "scrollX:document.documentElement.scrollWidth-innerWidth,"
    "robots:document.querySelector('meta[name=robots]').content,"
    "lang:document.documentElement.lang"
    "})"
)


def get(url):
    """Follows the redirects like a browser. Gives the final address, its status and its body."""
    try:
        with urllib.request.urlopen(url, timeout=5) as res:
            return res.geturl(), res.status, res.read()
    except urllib.error.HTTPError as err:
        return err.geturl(), err.code, err.read()


def wait_for(url, what):
    for _ in range(60):
        try:
            urllib.request.urlopen(url, timeout=1).read()
            return
        except urllib.error.HTTPError:
            return
        except OSError:
            time.sleep(0.25)
    sys.exit("%s did not start (%s)" % (what, url))


def evaluate(url, width, height):
    res = subprocess.run(["swift", os.path.join(SITE, "tools", "eval-url.swift"), url, str(width), str(height), STATE],
                         capture_output=True, text=True, timeout=300)
    line = [l for l in res.stdout.splitlines() if l.startswith("eval: ")]
    if not line:
        sys.exit("eval-url gave no answer for %s: %s %s" % (url, res.stdout[-300:], res.stderr[-300:]))
    first = json.loads(line[0][len("eval: "):])[0]
    return json.loads(first) if isinstance(first, str) else first


def main():
    if len(sys.argv) != 2 or not os.path.isfile(os.path.join(sys.argv[1], "src", "server.mjs")):
        sys.exit(__doc__)
    server_dir = os.path.abspath(sys.argv[1])
    texts = json.load(open(os.path.join(SITE, "lang", "waitlist.json"), encoding="utf-8"))
    os.makedirs(OUT, exist_ok=True)
    failed = []
    work = tempfile.mkdtemp(prefix="t1479-")
    env = dict(os.environ, PORT=str(API_PORT), DB_PATH=os.path.join(work, "dev.sqlite"), SITE_ORIGIN=SITE_URL, SITE_URL=SITE_URL,
               RESEND_API_KEY="", UPLOAD_POST_API_KEY="", PATH="/opt/homebrew/bin:" + os.environ.get("PATH", ""))
    env.pop("PUBLIC_URL", None)
    log = open(os.path.join(work, "server.log"), "w")
    site = subprocess.Popen(["bash", os.path.join(SITE, "serve.sh"), str(SITE_PORT)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    api = subprocess.Popen(["node", "src/server.mjs"], cwd=server_dir, env=env, stdout=log, stderr=subprocess.STDOUT)
    try:
        wait_for(SITE_URL + "/index.html", "serve.sh")
        wait_for(API_URL + "/v1/health", "the dev server")

        # 1. the real links of the real emails
        def join(email, locale):
            body = json.dumps({"email": email, "source": "banner", "locale": locale, "consent": True}).encode()
            req = urllib.request.Request(API_URL + "/v1/waitlist", data=body, headers={"Content-Type": "application/json", "Origin": SITE_URL})
            with urllib.request.urlopen(req, timeout=5) as res:
                if res.status != 202:
                    sys.exit("join answered %d" % res.status)
            for _ in range(40):
                for path in glob.glob(os.path.join(work, "outbox", "*")):
                    mail = open(path, encoding="utf-8").read()
                    if email in mail:
                        confirm = re.search(r"http\S*/v1/waitlist/confirm\?token=[\w-]+", mail)
                        leave = re.search(r"http\S*/v1/waitlist/unsubscribe\?token=[\w.-]+", mail)
                        return confirm.group(0), leave.group(0)
                time.sleep(0.1)
            sys.exit("no email for the join of %s in %s/outbox" % (locale, work))

        def lands(what, link, folder, page):
            url, status, body = get(link)
            name = folder + page + ".html"
            source = open(os.path.join(SITE, name), "rb").read()
            shown = re.sub(r"(token=.{6})[^ ]*", r"\1…", link.replace(API_URL, ""))
            ok = url == "%s/%s" % (SITE_URL, name) and status == 200 and body == source
            print("link   %-46s %-44s -> %d %s%s" % (what, shown, status, url.replace(SITE_URL, ""), "" if ok else "   WRONG, expected /" + name))
            if not ok:
                failed.append("%s: ended on %s (%d), expected /%s" % (what, url, status, name))

        en_confirm, en_leave = join("en-fan@example.com", "en-US")
        it_confirm, it_leave = join("it-fan@example.com", "it-IT")
        es_confirm, es_leave = join("es-fan@example.com", "es")
        if not en_confirm.startswith(API_URL + "/v1/waitlist/confirm?token="):
            failed.append("the confirm link of the email is not on the server: " + en_confirm.split("?")[0])
        lands("en: confirm", en_confirm, "", "confirmed")
        lands("en: the same confirm link again", en_confirm, "", "already-confirmed")
        lands("en: unsubscribe", en_leave, "", "unsubscribed")
        lands("en: unsubscribe again", en_leave, "", "unsubscribed")
        lands("en: confirm link after the unsubscribe", en_confirm, "", "link-expired")
        lands("it: confirm", it_confirm, "it/", "confirmed")
        lands("it: the same confirm link again", it_confirm, "it/", "already-confirmed")
        lands("it: unsubscribe", it_leave, "it/", "unsubscribed")
        lands("es: unsubscribe before confirming", es_leave, "es/", "unsubscribed")
        lands("a confirm link with a wrong token", API_URL + "/v1/waitlist/confirm?token=wrong-token", "", "link-expired")
        lands("a confirm link with no token", API_URL + "/v1/waitlist/confirm", "", "link-expired")
        lands("an unsubscribe link cut short", en_leave[:-6], "", "unsubscribe-failed")
        logged = open(os.path.join(work, "server.log"), encoding="utf-8").read()
        # the file sender logs the masked address (e***@example.com): only a whole one or a token is a leak
        if "fan@example.com" in logged or "token=" in logged:
            failed.append("the server log shows an address or a token")

        # 2. every file a page links answers 200 (asked to the running site, pages in /it/ and /es/ too)
        refs = set()
        for folder in FOLDERS.values():
            for page in PAGES:
                refs.update(re.findall(r'(?:href|src)="(/[^"#]*)', open(os.path.join(SITE, folder + page + ".html"), encoding="utf-8").read()))
        for ref in sorted(refs):
            _, status, _ = get(SITE_URL + ref)
            if status != 200:
                failed.append("link %s answers %d" % (ref, status))
        print("links  %d addresses from the site root, all asked: %s" % (len(refs), " ".join(sorted(refs))))

        # 3. photos: the four outcomes on a phone, light and dark; then desktop, the other two languages, the fifth page
        shots = [(page, "", 390, 844, theme) for page in PAGES[:4] for theme in ("light", "dark")]
        shots += [(page, "", 1440, 900, "light") for page in PAGES[:4]]
        shots += [("confirmed", "it/", 390, 844, "dark"), ("link-expired", "es/", 390, 844, "light"),
                  ("unsubscribe-failed", "", 390, 844, "light"), ("unsubscribed", "", 1440, 900, "dark")]
        for page, folder, width, height, theme in shots:
            prefix = os.path.join(OUT, "%s%s-%d-%s" % (page, "-" + folder.strip("/") if folder else "", width, theme))
            url = "%s/%s%s.html#snap" % (SITE_URL, folder, page)
            res = subprocess.run(["swift", os.path.join(SITE, "tools", "snap-url.swift"), url, str(width), str(height), theme, prefix, "0"],
                                 capture_output=True, text=True, timeout=300)
            line = [l for l in res.stdout.splitlines() if l.startswith("report: ")]
            if not line or not os.path.exists(prefix + "-0.png"):
                failed.append("%s: no photo (%s)" % (os.path.basename(prefix), (res.stdout + res.stderr).strip()[-300:]))
                continue
            os.replace(prefix + "-0.png", prefix + ".png")
            report = json.loads(line[0][len("report: "):])
            if report["errors"]:
                failed.append("%s: JS errors %s" % (os.path.basename(prefix), report["errors"]))
            if report["external"]:
                failed.append("%s: external requests %s" % (os.path.basename(prefix), report["external"]))
            missing = FONTS - {f.strip('"') for f in report["fontsLoaded"]}
            if missing:
                failed.append("%s: fonts not loaded %s" % (os.path.basename(prefix), sorted(missing)))
            print("photo  %s.png" % prefix)

        # 4. every page on a phone: still with reduced motion, nothing off the first screen, right language and title
        for code, folder in FOLDERS.items():
            for page in PAGES:
                name = folder + page + ".html"
                still = evaluate("%s/%s#reduced" % (SITE_URL, name), 390, 844)
                print("state  %-30s %s" % (name, json.dumps(still, ensure_ascii=False)))
                if set(still["anim"]) != {"none"} or still["running"] != 0:
                    failed.append("%s: something is animated with reduced motion: %s" % (name, still["anim"]))
                if still["scrollX"] > 0 or still["word"] > 390:
                    failed.append("%s: wider than the phone (scroll %d px, word %d px)" % (name, still["scrollX"], still["word"]))
                if len(still["buttons"]) != 2 or any(b["h"] < 44 or b["bottom"] > 844 for b in still["buttons"]):
                    failed.append("%s: the two buttons are not on the first screen: %s" % (name, still["buttons"]))
                if still["lang"] != code or still["h1"] != texts["pages"][page]["h1"][code]:
                    failed.append("%s: lang / h1 are wrong: %s | %s" % (name, still["lang"], still["h1"]))
                if "noindex" not in still["robots"]:
                    failed.append("%s: no noindex" % name)
        moving = evaluate(SITE_URL + "/confirmed.html", 390, 844)
        print("state  confirmed.html with motion: anim=%s" % moving["anim"])
        if moving["anim"] != ["nf-part", "nf-part", "nf-blade"]:
            failed.append("the entrance is not there with motion allowed: %s" % moving["anim"])
    finally:
        site.terminate()
        api.terminate()
        log.close()

    # 5. out of the sitemap, and Cloudflare is told too
    sitemap = open(os.path.join(SITE, "sitemap.xml"), encoding="utf-8").read()
    headers = open(os.path.join(SITE, "_headers"), encoding="utf-8").read()
    for page in PAGES:
        if page in sitemap:
            failed.append("sitemap.xml lists " + page)
        for folder in FOLDERS.values():
            if "/%s%s*\n  X-Robots-Tag: noindex" % (folder, page) not in headers:
                failed.append("_headers has no noindex rule for /%s%s" % (folder, page))

    print("FAILED:\n  " + "\n  ".join(failed) if failed else
          "all good: the email links end on the right page in 3 languages, %d photos, still with reduced motion, noindex, not in the sitemap" % len(shots))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
