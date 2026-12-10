#!/usr/bin/env python3
"""Checks the three languages of the home page (T1455) and takes the hero photos of prove/lingue/.

Files (no browser):
  - every key of lang/texts.json has the three texts; no key, no [[mark]], no data-i18n and no "undefined" is left
    in the text of a page; the Italian and Spanish pages hold every translated text and none of the English ones;
  - the three pages have the same tags, ids and classes, and load the same css and js files (no copy per language);
  - <html lang>, canonical, og:url, og:locale are the ones of the language; the 4 English-only pages have the two
    hidden lines ("this page is in English only").
Live (eval-url.swift on a local server started here): no JS error, texts of the scripts in the page language,
no broken image, no sideways scroll at 1440 and 390, the language is kept in localStorage, a saved language never
redirects, and the English-only page shows the line of the saved language only.
Photos (snap-url.swift): prove/lingue/hero-<lang>-1440.png and hero-<lang>-390.png, dark, #snap,t=4.2.
Usage: python3 -I sito-web/tools/check-lang.py [files|live|photos]   (default: all three)   Last line: "all good" or the list.
"""
import html
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(SITE, "prove", "lingue")
PORT = 8809  # not 8800-8807: the preview or another proof may be running
URL = "http://127.0.0.1:%d/" % PORT
LEGAL = ["privacy.html", "terms.html", "support.html", "delete-data.html", "licenses.html"]
HIGHLIGHT = ('<span class="hl"><i class="band"></i><i class="hl-k" aria-hidden="true">%s</i>'
             '<span class="hl-t">%s</span><i class="blade"></i></span>')
# English words that stay on the translated pages: the "FAQ" label above the questions, and the name of the
# English-only page inside the last answer (LINGUE.md, "Left in English on purpose")
# day.e.btn: the English-only FAQ answers name the button inside <strong>Get early access</strong>.
ENGLISH_ON_PURPOSE = {"nav.faq", "foot.delete", "day.e.btn"}
failed = []


def read(name):
    with open(os.path.join(SITE, name), encoding="utf-8") as f:
        return f.read()


def expand(text):
    return re.sub(r"\[\[(.+?)\]\]", lambda m: HIGHLIGHT % (m.group(1), m.group(1)), text)


def visible(page):
    """Text a visitor can read or hear: tags, comments, scripts and styles removed; attribute texts added."""
    body = re.sub(r"<!--.*?-->|<script\b.*?</script>|<style\b.*?</style>", " ", page, flags=re.S)
    attrs = " ".join(re.findall(r'\b(?:aria-label|alt|content|title)="([^"]*)"', body))
    return html.unescape(re.sub(r"<[^>]+>", " ", body) + " " + attrs)


def shape(page):
    """Tags with id and class, in order: the same for every language."""
    body = re.sub(r"<!--.*?-->", "", page, flags=re.S)
    body = re.sub(r'(<nav class="lang"[^>]*>).*?</nav>', r"\1", body, flags=re.S)  # the current language is <b>, the others <a>
    out = []
    for tag, attrs in re.findall(r"<([a-z0-9]+)\b([^<>]*)>", body):
        ident = re.search(r'\bid="([^"]*)"', attrs)
        cls = re.search(r'\bclass="([^"]*)"', attrs)
        out.append("%s#%s.%s" % (tag, ident.group(1) if ident else "", cls.group(1) if cls else ""))
    return out


def files():
    data = json.loads(read("lang/texts.json"))
    langs, texts = data["languages"], data["texts"]
    pages = {code: read(info["path"] + "index.html") for code, info in langs.items()}
    english_shape = shape(pages["en"])
    assets = lambda page: [re.sub(r"^\.\./", "", a) for a in re.findall(r'<(?:script src|script data-chunk="[a-z]+" data-src|link rel="stylesheet" href)="([^"]+)"', page)]
    for code, info in langs.items():
        name = info["path"] + "index.html"
        # comments are not page text; ../ is only the way back to the site root
        page = re.sub(r"<!--.*?-->", "", pages[code], flags=re.S).replace('="../', '="')
        text = visible(page)
        for key in texts:
            if "." in key and re.search(r"(?<![\w.])%s(?![\w.])" % re.escape(key), text):
                failed.append("%s: the key %s is visible" % (name, key))
        for mark in ("[[", "]]", "data-i18n", "undefined", "{{", "}}"):
            if mark in text:
                failed.append("%s: %r is visible" % (name, mark))
        if code != "en" and "data-i18n" in page:
            failed.append("%s: data-i18n attributes left in a written page" % name)
        missing = [k for k, v in texts.items() if not k.startswith(("js.", "legal.")) and
                   expand(v[code]) not in page and html.escape(v[code], quote=True) not in page]
        if missing:
            failed.append("%s: texts not in the page: %s" % (name, ", ".join(missing)))
        if code != "en":
            english = [k for k, v in texts.items() if v["en"] and v["en"] != v[code] and not k.startswith("js.") and k not in ENGLISH_ON_PURPOSE and
                       (">%s<" % expand(v["en"]) in page or '"%s"' % html.escape(v["en"], quote=True) in page)]
            if english:
                failed.append("%s: English texts left: %s" % (name, ", ".join(english)))
        if shape(page) != english_shape:
            failed.append("%s: tags, ids or classes differ from index.html" % name)
        if assets(page) != assets(pages["en"]):
            failed.append("%s: css / js files differ from index.html" % name)
        url = "https://[DOMAIN]/" + info["path"]
        for wanted in ('<html lang="%s"' % code, '<link rel="canonical" href="%s">' % url,
                       '<meta property="og:url" content="%s">' % url, '<meta property="og:locale" content="%s">' % info["locale"]):
            if wanted not in page:
                failed.append("%s: missing %s" % (name, wanted))
        block = re.search(r'<script type="application/json" id="i18n">(.*?)</script>', page, re.S)
        values = json.loads(block.group(1)) if block else {}
        wanted = {k[3:]: v[code] for k, v in texts.items() if k.startswith("js.")}
        if values != wanted:
            failed.append("%s: the texts for the scripts are not the ones of lang/texts.json" % name)
        print("files %-14s %d tags, %d texts, %d script texts" % (name, len(shape(page)), len(texts), len(values)))
    for name in LEGAL:
        page = read(name)
        notes = re.findall(r'<p class="langnote" lang="([a-z]+)" hidden', page)
        if sorted(notes) != sorted(c for c in langs if c != "en") or '<html lang="en"' not in page:
            failed.append("%s: language lines %s, expected one hidden line for it and one for es, page in English" % (name, notes))
    print("files legal          %d pages with the hidden language lines" % len(LEGAL))
    return langs, texts


def swift(tool, *args):
    res = subprocess.run(["swift", os.path.join(SITE, "tools", tool)] + list(args), capture_output=True, text=True, timeout=300)
    return res.stdout, res.stderr


def evaluate(what, url, width, pre, *exprs):
    args = [url, str(width), "900"] + (["--pre", pre] if pre else []) + list(exprs)
    out, err = swift("eval-url.swift", *args)
    found = [l for l in out.splitlines() if l.startswith("eval: ")]
    errors = [l for l in out.splitlines() if l.startswith("errors:")]
    if not found:
        failed.append("%s: no answer (%s)" % (what, (out + err).strip()[-300:]))
        return None
    if errors and errors[0].strip() not in ("errors:", "errors: []"):
        failed.append("%s: JS %s" % (what, errors[0]))
    return json.loads(found[0][6:])


def live(langs, texts):
    for code, info in langs.items():
        path = "/" + info["path"]
        wanted = {k[3:]: v[code] for k, v in texts.items() if k.startswith("js.")}
        for width in (1440, 390):
            what = "live %s %d" % (code, width)
            got = evaluate(
                what, URL + info["path"] + "#snap", width, None,
                "[document.documentElement.lang, location.pathname, localStorage.getItem('vaultrek-lang')]",
                "JSON.stringify(window.VAULTREK_TEXT)",
                "[].filter.call(document.images, function (i) { return i.getAttribute('src') && i.complete && !i.naturalWidth; }).map(function (i) { return i.getAttribute('src'); })",
                "[document.images.length, document.documentElement.scrollWidth, innerWidth]",
                "/undefined|\\[\\[|data-i18n/.test(document.body.innerText)",
                "[getComputedStyle(document.querySelector('header .lang')).display, document.querySelector('header .lang').getBoundingClientRect().right <= document.querySelector('header .pill').getBoundingClientRect().left, document.querySelector('header .pill').getBoundingClientRect().right <= innerWidth]",
                "(function () { var h = document.getElementById('hero-h').getBoundingClientRect(); return [Math.round(h.left), Math.round(h.right), innerWidth, Math.round(h.height / parseFloat(getComputedStyle(document.getElementById('hero-h')).lineHeight))]; })()",
            )
            if got is None:
                continue
            state, script_texts, broken, sizes, leftovers, header, title = got
            if state != [code, path, code]:
                failed.append("%s: lang, address, saved language are %s" % (what, state))
            if json.loads(script_texts) != wanted:
                failed.append("%s: script texts are %s" % (what, script_texts))
            if broken:
                failed.append("%s: broken images %s" % (what, broken))
            if sizes[0] < 40 or sizes[1] > sizes[2]:
                failed.append("%s: %d images, page %d px wide in a %d px window" % (what, sizes[0], sizes[1], sizes[2]))
            if leftovers:
                failed.append("%s: a key or 'undefined' is on the page" % what)
            if header != ["flex", True, True]:
                failed.append("%s: header language switch [display, left of the button, button inside] = %s" % (what, header))
            if title[0] < 0 or title[1] > title[2]:
                failed.append("%s: the title leaves the screen %s" % (what, title))
            if title[3] > 3:  # the English title takes 3 lines at 1440 and 2 at 390: a longer one pushes the label onto the red line
                failed.append("%s: the title takes %d lines, 3 at most" % (what, title[3]))
            print("%-14s lang=%s saved=%s images=%d broken=%d page=%d/%d title=%d-%d lines=%d" % (what, state[0], state[2], sizes[0], len(broken), sizes[1], sizes[2], title[0], title[1], title[3]))

    # a saved language never moves the visitor: Italian saved, English page opened -> still the English page
    got = evaluate("live no redirect", URL + "#snap", 1440, "localStorage.setItem('vaultrek-lang','it')",
                   "[location.pathname, document.documentElement.lang, document.title]")
    if got and got[0][:2] != ["/", "en"]:
        failed.append("live no redirect: with Italian saved the English page became %s" % got[0])
    print("live no redirect  %s" % (got[0] if got else None))

    # English-only pages: the line of the saved language only, Home goes back to that language
    show = "[].map.call(document.querySelectorAll('.langnote'), function (n) { return n.lang + ':' + (n.offsetHeight > 0); }).join(' ')"
    home = "document.querySelector('a.brand').getAttribute('href')"
    for saved, lines, link in (("it", "it:true es:false", "it/"), ("es", "it:false es:true", "es/"), ("en", "it:false es:false", "index.html"), (None, "it:false es:false", "index.html")):
        for name in LEGAL:
            pre = "localStorage.setItem('vaultrek-lang','%s')" % saved if saved else "localStorage.removeItem('vaultrek-lang')"
            got = evaluate("live %s saved=%s" % (name, saved), URL + name, 1440, pre, show, home, "document.documentElement.lang")
            if got and got != [lines, link, "en"]:
                failed.append("live %s saved=%s: lines %r, home %r, lang %r" % (name, saved, got[0], got[1], got[2]))
        print("live legal saved=%-4s lines: %s, home: %s" % (saved, lines, link))


def photos(langs):
    os.makedirs(OUT, exist_ok=True)
    for code, info in langs.items():
        for width, height in ((1440, 900), (390, 844)):
            prefix = os.path.join(OUT, "tmp-%s-%d" % (code, width))
            out, err = swift("snap-url.swift", URL + info["path"] + "#snap,t=4.2", str(width), str(height), "dark", prefix, "0")
            target = os.path.join(OUT, "hero-%s-%d.png" % (code, width))
            if not os.path.exists(prefix + "-0.png"):
                failed.append("photo %s %d: not taken (%s)" % (code, width, (out + err).strip()[-300:]))
                continue
            os.replace(prefix + "-0.png", target)
            print("photo %s" % os.path.relpath(target, SITE))


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    langs, texts = files()
    if mode != "files":
        server = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--directory", SITE, "--bind", "127.0.0.1"],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(40):
                try:
                    urllib.request.urlopen(URL, timeout=1)
                    break
                except OSError:
                    time.sleep(0.25)
            if mode in ("all", "live"):
                live(langs, texts)
            if mode in ("all", "photos"):
                photos(langs)
        finally:
            server.terminate()
    print("all good" if not failed else "FAILED:\n  " + "\n  ".join(failed))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
