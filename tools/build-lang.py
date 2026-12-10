#!/usr/bin/env python3
"""Writes the Italian and Spanish home pages from the English one (T1455).

index.html is the English page, written by hand: every text that changes with the language has a
data-i18n="key" (inner HTML) or a data-i18n-attr="attribute:key;..." and lang/texts.json has the three versions.
This script:
  1. checks that the English texts in index.html are the "en" values of lang/texts.json (stops if one differs);
  2. writes the texts used by the scripts into <script type="application/json" id="i18n"> (index.html too);
  3. writes it/index.html and es/index.html: same markup, same css and js files (paths get ../), translated head,
     <html lang>, canonical, og tags, language switch;
  4. adds to the 4 English-only pages one hidden line per language ("this page is in English only");
     a small inline script shows the line of the language kept in localStorage. Nothing is ever redirected.
Usage: python3 -I sito-web/tools/build-lang.py          (run it after any change to index.html or lang/texts.json)
"""
import html
import json
import os
import re
import sys

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ORIGIN = "https://[DOMAIN]/"
LEGAL = ["privacy.html", "terms.html", "support.html", "delete-data.html", "licenses.html"]
STORAGE_KEY = "vaultrek-lang"
TITLE_MAX, DESC_MAX = 60, 155
HIGHLIGHT = ('<span class="hl"><i class="band"></i><i class="hl-k" aria-hidden="true">%s</i>'
             '<span class="hl-t">%s</span><i class="blade"></i></span>')
# head tag -> key of lang/texts.json
HEAD_META = [
    ('name="description"', "meta.desc"),
    ('property="og:title"', "og.title"),
    ('property="og:description"', "og.desc"),
    ('property="og:image:alt"', "og.alt"),
    ('name="twitter:title"', "og.title"),
    ('name="twitter:description"', "og.desc"),
    ('name="twitter:image:alt"', "og.alt"),
]
OPEN_TAG = re.compile(r'<([a-z0-9]+)\b([^<>]*?)\sdata-i18n="([^"]+)"([^<>]*)>')
ATTR_TAG = re.compile(r'<[a-z0-9]+\b[^<>]*\sdata-i18n-attr="([^"]+)"[^<>]*>')
LANG_NAV = re.compile(r'<nav class="lang"[^>]*>.*?</nav>', re.S)
JSON_BLOCK = re.compile(r'(<script type="application/json" id="i18n">)(.*?)(</script>)', re.S)
NOTE_BLOCK = re.compile(r"[ \t]*<!-- lang-note:start.*?<!-- lang-note:end -->\n", re.S)


def stop(message):
    sys.exit("build-lang: " + message)


def read(name):
    with open(os.path.join(SITE, name), encoding="utf-8") as f:
        return f.read()


def write(name, text):
    path = os.path.join(SITE, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    old = None
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            old = f.read()
    if old != text:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    return old != text


def load():
    data = json.loads(read("lang/texts.json"))
    langs, texts = data["languages"], data["texts"]
    for key, value in texts.items():
        for code in langs:
            if code not in value:
                stop("%s has no %r text" % (key, code))
            if not value[code] and not key.startswith("legal."):
                stop("%s: the %r text is empty" % (key, code))
    return langs, texts


def expand(text):
    """[[words]] is the highlighted part of the title (the red band needs the words twice)."""
    return re.sub(r"\[\[(.+?)\]\]", lambda m: HIGHLIGHT % (m.group(1), m.group(1)), text)


def inner_end(page, start, tag):
    """Index where the element opened just before `start` closes (same-name tags inside are counted)."""
    depth = 1
    for m in re.compile(r"<(/?)%s\b[^<>]*>" % tag).finditer(page, start):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return m.start()
    stop("<%s> opened at %d never closes" % (tag, start))


def translate_body(page, texts, code, used):
    """Replaces the inner HTML of every data-i18n element. With code 'en' it only checks."""
    out, pos = [], 0
    while True:
        m = OPEN_TAG.search(page, pos)
        if not m:
            break
        key = m.group(3)
        if key not in texts:
            stop("index.html uses the key %r, missing in lang/texts.json" % key)
        used.add(key)
        end = inner_end(page, m.end(), m.group(1))
        english = expand(texts[key]["en"])
        if page[m.end():end] != english:
            stop("%s: index.html says %r, lang/texts.json (en) says %r" % (key, page[m.end():end], english))
        out.append(page[pos:m.end()])
        out.append(expand(texts[key][code]))
        pos = end
    out.append(page[pos:])
    return "".join(out)


def translate_attrs(page, texts, code, used):
    def tag(m):
        text = m.group(0)
        for pair in m.group(1).split(";"):
            attr, key = pair.split(":")
            if key not in texts:
                stop("index.html uses the key %r, missing in lang/texts.json" % key)
            used.add(key)
            english = '%s="%s"' % (attr, html.escape(texts[key]["en"], quote=True))
            if text.count(english) != 1:
                stop("%s: attribute %s is not the English text of lang/texts.json in %s" % (key, attr, text[:80]))
            text = text.replace(english, '%s="%s"' % (attr, html.escape(texts[key][code], quote=True)))
        return text
    return ATTR_TAG.sub(tag, page)


def sub_once(pattern, repl, page, what, times=1):
    page, count = re.subn(pattern, repl, page)
    if count != times:
        stop("%s: found %d times in the head, expected %d" % (what, count, times))
    return page


def translate_head(page, langs, texts, code, used):
    head_end = page.index("</head>")
    head = page[:head_end]
    quoted = lambda key: html.escape(texts[key][code], quote=True)
    english = lambda key: html.escape(texts[key]["en"], quote=True)
    used.update(["meta.title", "meta.desc", "og.title", "og.desc", "og.alt"])
    if "<title>%s</title>" % html.escape(texts["meta.title"]["en"], quote=False) not in head:
        stop("meta.title: the <title> of index.html is not the English text of lang/texts.json")
    head = sub_once(r"<title>[^<]*</title>", lambda m: "<title>%s</title>" % html.escape(texts["meta.title"][code], quote=False), head, "title")
    for mark, key in HEAD_META:
        before = '<meta %s content="%s">' % (mark, english(key))
        if head.count(before) != 1:
            stop("%s: <meta %s> of index.html is not the English text of lang/texts.json" % (key, mark))
        head = head.replace(before, '<meta %s content="%s">' % (mark, quoted(key)))
    if code != "en":
        info = langs[code]
        url = ORIGIN + info["path"]
        image = info["og"] if os.path.exists(os.path.join(SITE, info["og"])) else langs["en"]["og"]
        head = sub_once(r'<html lang="en">', '<html lang="%s" data-root="../">' % code, head, "html lang")
        head = sub_once(r'(<link rel="canonical" href=")[^"]*', lambda m: m.group(1) + url, head, "canonical")
        head = sub_once(r'(<meta property="og:url" content=")[^"]*', lambda m: m.group(1) + url, head, "og:url")
        head = sub_once(r'(<meta property="og:locale" content=")[^"]*', lambda m: m.group(1) + info["locale"], head, "og:locale")
        head = sub_once(r'(<meta (?:property="og:image"|name="twitter:image") content=")[^"]*',
                        lambda m: m.group(1) + ORIGIN + image, head, "og image", 2)
        head = head.replace("<!doctype html>\n", "<!doctype html>\n<!-- Written by tools/build-lang.py from index.html and "
                            "lang/texts.json: do not edit this file, change those two and run the script again. -->\n", 1)
    for other, info in langs.items():
        link = '<link rel="alternate" hreflang="%s" href="%s%s">' % (other, ORIGIN, info["path"])
        if link not in head:
            stop("missing in the head of index.html: " + link)
    if '<link rel="alternate" hreflang="x-default" href="%s">' % ORIGIN not in head:
        stop("missing in the head of index.html: hreflang x-default")
    return head + page[head_end:]


def add_root(page):
    """Relative addresses of a page one folder down: css, js, images, favicon, legal pages."""
    def fix(m):
        url = m.group(2)
        if re.match(r"(?:[a-z]+:|/|#)", url):
            return m.group(0)
        return '%s="../%s"' % (m.group(1), url)
    page = re.sub(r'\b(href|src|poster)="([^"]+)"', fix, page)
    # srcset of <picture> (T1573): one or more "url [descriptor]" separated by commas
    def fix_set(m):
        parts = []
        for part in m.group(1).split(","):
            url, _, rest = part.strip().partition(" ")
            if not re.match(r"(?:[a-z]+:|/|#)", url):
                url = "../" + url
            parts.append((url + " " + rest).strip())
        return 'srcset="%s"' % ", ".join(parts)
    return re.sub(r'\bsrcset="([^"]+)"', fix_set, page)


def lang_nav(langs, texts, code):
    root = "../" if langs[code]["path"] else ""
    parts = []
    for other, info in langs.items():
        if other == code:
            parts.append('<b aria-current="true">%s</b>' % other.upper())
        else:
            parts.append('<a href="%s" hreflang="%s" lang="%s" aria-label="%s">%s</a>'
                         % ((root + info["path"]) or "./", other, other, info["name"], other.upper()))
    label = html.escape(texts["lang.label"][code], quote=True)
    extra = ' data-i18n-attr="aria-label:lang.label"' if code == "en" else ""
    return '<nav class="lang" aria-label="%s"%s>%s</nav>' % (label, extra, "".join(parts))


def script_texts(texts, code):
    """Texts read by the scripts (window.VAULTREK_TEXT in js/site.js). '<' is escaped so no tag can close the block."""
    values = {key[3:]: value[code] for key, value in texts.items() if key.startswith("js.")}
    return json.dumps(values, ensure_ascii=False, sort_keys=True).replace("<", "\\u003c")


def check_lengths(texts, code):
    for key, limit in (("meta.title", TITLE_MAX), ("meta.desc", DESC_MAX)):
        if len(texts[key][code]) > limit:
            stop("%s (%s) is %d characters, the limit is %d" % (key, code, len(texts[key][code]), limit))


def build_page(source, langs, texts, code):
    used = set()
    page = translate_head(source, langs, texts, code, used)
    page = translate_body(page, texts, code, used)
    page = translate_attrs(page, texts, code, used)
    wanted = lang_nav(langs, texts, "en")
    navs = LANG_NAV.findall(page)
    if len(navs) != 2:
        stop("index.html must have the language switch twice (header and footer), found %d" % len(navs))
    if code == "en":
        if any(nav != wanted for nav in navs):
            stop("the language switch of index.html must be exactly: " + wanted)
    else:
        page = re.sub(r'\sdata-i18n(?:-attr)?="[^"]*"', "", page)
        page = add_root(page)
        page = LANG_NAV.sub(lambda m: lang_nav(langs, texts, code), page)
    page, count = JSON_BLOCK.subn(lambda m: m.group(1) + script_texts(texts, code) + m.group(3), page)
    if count != 1:
        stop('index.html needs one <script type="application/json" id="i18n">')
    check_lengths(texts, code)
    return page, used


def legal_note(langs, texts):
    lines = ["  <!-- lang-note:start (written by tools/build-lang.py, T1455): one hidden line per language; the script shows the one"
             " of the language chosen on the home page and points the Home links to that home page. No redirect. -->"]
    style = ("margin:0 auto 8px;padding:12px 16px;border-radius:var(--radius-sm);"
             "background:var(--surface-raised);color:var(--text)")
    for code, info in langs.items():
        if code == "en":
            continue
        lines.append('  <div class="wrap"><p class="langnote" lang="%s" hidden style="%s">%s <a href="%s">%s</a></p></div>'
                     % (code, style, html.escape(texts["legal.note"][code]), info["path"], html.escape(texts["legal.back"][code])))
    codes = "|".join(code for code in langs if code != "en")
    lines.append('  <script>(function(){try{var l=localStorage.getItem("%s");if(!/^(?:%s)$/.test(l))return;'
                 'var n=document.querySelector(\'.langnote[lang="\'+l+\'"]\');if(!n)return;n.hidden=false;'
                 '[].forEach.call(document.querySelectorAll(\'a[href="index.html"]\'),function(a){a.href=l+"/"})}catch(e){}})()</script>'
                 % (STORAGE_KEY, codes))
    lines.append("  <!-- lang-note:end -->")
    return "\n".join(lines) + "\n"


def build_legal(langs, texts):
    block = legal_note(langs, texts)
    for name in LEGAL:
        page = NOTE_BLOCK.sub("", read(name))
        # licenses.html opens with <main class="credits"> (T1574): accept attributes on the tag
        opening = re.findall(r"^  <main(?: [^>]*)?>\n", page, flags=re.M)
        if len(opening) != 1:
            stop(name + ": <main> not found once")
        page = page.replace(opening[0], opening[0] + block, 1)
        print("%s: language line %s" % (name, "written" if write(name, page) else "already there"))


def main():
    langs, texts = load()
    source = read("index.html")
    english, used = build_page(source, langs, texts, "en")
    unused = [key for key in texts if key not in used and not key.startswith(("js.", "legal."))]
    if unused:
        stop("keys of lang/texts.json not used by index.html: " + ", ".join(unused))
    print("index.html: %d keys checked against lang/texts.json, script texts %s"
          % (len(used), "written" if write("index.html", english) else "already there"))
    for code, info in langs.items():
        if code == "en":
            continue
        page, _ = build_page(english, langs, texts, code)
        if "data-i18n" in page or "[[" in page:
            stop(code + ": a translation mark is left in the page")
        name = info["path"] + "index.html"
        print("%s: %s (%d bytes)" % (name, "written" if write(name, page) else "already there", len(page.encode("utf-8"))))
    build_legal(langs, texts)


if __name__ == "__main__":
    main()
