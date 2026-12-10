#!/usr/bin/env python3
"""Copies the 4 ready pages from marketing/site/ and rewrites only the <head> meta tags.

The body is copied byte for byte: the legal texts belong to another ticket.
The head texts are the exact ones of marketing/site/PUBBLICAZIONE-SITO.md, table 1.1 (lengths are re-checked here).

WARNING (T1462): the 4 pages in sito-web/ now have the home page's header, footer and css/legal.css.
Running this script puts back the old look (and the old style.css), so it stops unless --overwrite-redesign is given.
After a new copy the redesign has to be applied again by hand.
For new legal text in privacy.html and terms.html use tools/build-legal.py instead (T1486): it keeps the new look.
Usage: python3 -I sito-web/tools/copy-legal.py --overwrite-redesign
"""
import html
import os
import re
import shutil
import subprocess
import sys

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SRC = os.path.normpath(os.path.join(SITE, "..", "marketing", "site"))
OG_ALT = 'Vaultrek on an iPhone: the title "Cut straight to the good part" next to the video editor with a timeline.'
# file: (title, description, og:title, og:description) with the character counts of table 1.1
PAGES = {
    "support.html": (
        ("Support – Vaultrek", 18),
        ("Help for the Vaultrek iPhone app: importing clips, Auto edit, exporting, credits and plans, your data, and how to contact us.", 125),
        ("Vaultrek support", 16),
        ("Answers about importing clips, Auto edit, exporting, credits and plans, and your data, plus how to email the Vaultrek team.", 123),
    ),
    "privacy.html": (
        ("Privacy Policy – Vaultrek", 25),
        ("How Vaultrek handles your data: what stays on your iPhone, what Auto edit sends to our server, and how to ask us to delete it.", 126),
        ("Vaultrek privacy policy", 23),
        ("What stays on your iPhone, what is sent if you use Auto edit, and how to ask for a copy of your data or its deletion.", 117),
    ),
    "terms.html": (
        ("Terms of Use – Vaultrek", 23),
        ("The terms that apply when you use the Vaultrek iPhone app, including Auto edit, subscriptions and your content.", 111),
        ("Vaultrek terms of use", 21),
        ("The terms that apply when you use the Vaultrek iPhone app, including Auto edit, subscriptions and your content.", 111),
    ),
    "delete-data.html": (
        ("Delete my data – Vaultrek", 25),
        ("How to delete your Vaultrek account and data: in the app, or by email if you do not have the app installed.", 107),
        ("Delete my Vaultrek data", 23),
        ("Delete your Vaultrek account and the data we keep for it: in the app, or by email if you do not have the app.", 109),
    ),
}


def head_tags(name, texts):
    for text, count in texts:
        if len(text) != count:
            sys.exit("%s: %r is %d characters, table 1.1 says %d" % (name, text, len(text), count))
    title, desc, og_title, og_desc = [html.escape(t[0], quote=True) for t in texts]
    url = "https://[DOMAIN]/" + name
    image = "https://[DOMAIN]/og/og-home.png"
    return "\n".join("  " + line for line in [
        "<title>%s</title>" % title,
        '<meta name="description" content="%s">' % desc,
        '<link rel="canonical" href="%s">' % url,
        '<meta name="theme-color" content="#0b0b0f" media="(prefers-color-scheme: dark)">',
        '<meta name="theme-color" content="#f4f5f8" media="(prefers-color-scheme: light)">',
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="Vaultrek">',
        '<meta property="og:locale" content="en_US">',
        '<meta property="og:url" content="%s">' % url,
        '<meta property="og:title" content="%s">' % og_title,
        '<meta property="og:description" content="%s">' % og_desc,
        '<meta property="og:image" content="%s">' % image,
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta property="og:image:alt" content="%s">' % html.escape(OG_ALT, quote=True),
        '<meta name="twitter:card" content="summary_large_image">',
        '<meta name="twitter:title" content="%s">' % og_title,
        '<meta name="twitter:description" content="%s">' % og_desc,
        '<meta name="twitter:image" content="%s">' % image,
        '<link rel="icon" href="favicon.svg" type="image/svg+xml">',
        '<link rel="icon" href="favicon-48.png" sizes="48x48" type="image/png">',
        '<link rel="apple-touch-icon" href="apple-touch-icon.png">',
    ])


def main():
    if "--overwrite-redesign" not in sys.argv[1:]:
        sys.exit("stopped: this would replace the redesigned legal pages (T1462) with the old ones. "
                 "Add --overwrite-redesign only if that is what you want.")
    shutil.copyfile(os.path.join(SRC, "style.css"), os.path.join(SITE, "style.css"))
    old = re.compile(r"[ \t]*<title>[^<]*</title>\n(?:[ \t]*<meta name=\"(?:description|theme-color)\"[^>]*>\n)+")
    for name, texts in PAGES.items():
        with open(os.path.join(SRC, name), encoding="utf-8") as f:
            page = f.read()
        head_end = page.index("</head>")
        head, count = old.subn(lambda m: head_tags(name, texts) + "\n", page[:head_end], count=1)
        if count != 1:
            sys.exit(name + ": title/description block not found in <head>")
        with open(os.path.join(SITE, name), "w", encoding="utf-8") as f:
            f.write(head + page[head_end:])
        print("%s: head rewritten, body unchanged (%d bytes)" % (name, len(page) - head_end))
    # the copy has just removed the "this page is in English only" lines (T1455): put them back
    subprocess.run([sys.executable, "-I", os.path.join(SITE, "tools", "build-lang.py")], check=True)


if __name__ == "__main__":
    main()
