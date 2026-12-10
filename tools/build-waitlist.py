#!/usr/bin/env python3
"""Writes the landing pages of the waiting list (T1479): where the confirm and unsubscribe links of the email end.

The dev server (backend/dev-server/src/waitlist.mjs, SITE_URL) answers the two links with a redirect to one of these:
  confirmed.html  already-confirmed.html  link-expired.html  unsubscribed.html  unsubscribe-failed.html
each in three languages (/, /it/, /es/): 15 files, all written here from one template. Do not edit them by hand.
Texts: lang/waitlist.json (the pages) and lang/texts.json (header and footer, the same words as the home page).
The pages are static: no script, no token in the address, nothing is asked to the server from the browser.
Every link starts with "/" so the same template works at the root and inside /it/ and /es/.
Usage: python3 -I sito-web/tools/build-waitlist.py      (then tools/check-links.sh)
"""
import html
import json
import os
import sys

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PAGES = ["confirmed", "already-confirmed", "link-expired", "unsubscribed", "unsubscribe-failed"]
LANGS = [("en", ""), ("it", "it/"), ("es", "es/")]

TEMPLATE = """<!DOCTYPE html>
<html lang="{lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} – Vaultrek</title>
  <!-- a page for one person, reached from an email: never in search engines, never in sitemap.xml -->
  <meta name="robots" content="noindex">
  <meta name="description" content="{desc}">
  <meta name="theme-color" content="#0b0b0f" media="(prefers-color-scheme: dark)">
  <meta name="theme-color" content="#f4f5f8" media="(prefers-color-scheme: light)">
  <!-- written by tools/build-waitlist.py from lang/waitlist.json: do not edit by hand -->
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="icon" href="/favicon-48.png" sizes="48x48" type="image/png">
  <link rel="apple-touch-icon" href="/apple-touch-icon.png">
  <link rel="stylesheet" href="/css/legal.css">
  <!-- #reduced or #snap in the address = no motion (proof photos); the system setting is handled in the css -->
  <script>if(/(?:#|,)(?:reduced|snap)\\b/.test(location.hash))document.documentElement.classList.add("rm")</script>
</head>
<body>
  <a class="skip" href="#content">{skip}</a>

  <header id="top">
    <a class="brand" href="{home}" aria-label="{brand}">
      <svg viewBox="0 0 100 100" aria-hidden="true"><path d="M4.75 37.75V16.75A12 12 0 0 1 16.75 4.75H37.75M62.25 4.75H83.25A12 12 0 0 1 95.25 16.75V37.75M95.25 62.25V83.25A12 12 0 0 1 83.25 95.25H62.25M37.75 95.25H16.75A12 12 0 0 1 4.75 83.25V62.25" fill="none" stroke="currentColor" stroke-width="9.5" stroke-linecap="round" stroke-linejoin="round"/><path class="mark" d="M27.5 31L50 69L72.5 31" fill="none" stroke-width="12.5" stroke-linecap="round" stroke-linejoin="round"/></svg>
      Vaultrek
    </a>
    <nav aria-label="{nav_label}"><a href="{home}#story">{nav_how}</a><a href="{home}#pricing">{nav_pricing}</a><a href="{home}#faq">{nav_faq}</a></nav>
    {switch}
    <a class="pill sm" href="{home}#download">{download}</a>
  </header>

  <main>
    <section id="content" tabindex="-1" class="nf wl" aria-labelledby="wl-title">
      <!-- decoration: the word is drawn from data-w twice (one half each side of the cut), the blade lies on the cut -->
      <div class="nfcut" aria-hidden="true">
        <span class="nfh top" data-w="{word}"></span>
        <span class="nfh bot" data-w="{word}"></span>
        <i class="nfblade"></i>
      </div>
      <p class="nfk">{kicker}</p>
      <h1 id="wl-title">{h1}</h1>
      <p class="nfp">{p}</p>
      <p class="nfgo"><a class="pill lg" href="{go_href}">{go}</a><a class="pill lg line" href="{alt_href}">{alt}</a></p>
    </section>
  </main>

  <footer id="foot">
    <div class="ft">
      <p class="say">{say}</p>
      <a class="pill lg" href="{home}#download">{download}</a>
    </div>
    <nav class="flinks" aria-label="{legal}"><a href="/privacy.html">Privacy</a><a href="/terms.html">Terms</a><a href="/support.html">{support}</a><a href="/delete-data.html">{delete}</a><a href="/licenses.html">{licenses}</a></nav>
    <div class="fbig" aria-hidden="true" data-w="VAULTREK"><i class="fblade"></i></div>
    <div class="fl"><span>© 2026 Vaultrek</span>{switch}<span>{iphone}</span></div>
  </footer>
</body>
</html>
"""

IPHONE = {"en": "iPhone only", "it": "Solo iPhone", "es": "Solo para iPhone"}


def load(name):
    with open(os.path.join(SITE, "lang", name), encoding="utf-8") as fh:
        return json.load(fh)


def switch(languages, label, page, current):
    """EN IT ES: the current language is not a link, the other two open the same page in that language."""
    parts = []
    for code, folder in LANGS:
        if code == current:
            parts.append('<b aria-current="true">%s</b>' % code.upper())
        else:
            parts.append('<a href="/%s%s.html" hreflang="%s" lang="%s" aria-label="%s">%s</a>'
                         % (folder, page, code, code, html.escape(languages[code]["name"]), code.upper()))
    return '<nav class="lang" aria-label="%s">%s</nav>' % (html.escape(label), "".join(parts))


def main():
    site = load("texts.json")
    own = load("waitlist.json")
    shared = site["texts"]
    written = []
    for page in PAGES:
        entry = own["pages"][page]
        for code, folder in LANGS:
            home = "/" + folder
            esc = lambda value: html.escape(value[code], quote=True)
            targets = {"home": home, "form": home + "#download", "how": home + "#story", "support": "/support.html"}

            def button(kind):
                texts = own["buttons"].get("%s:%s" % (kind, page)) or own["buttons"][kind]
                return targets[kind], html.escape(texts[code])

            go_href, go = button(entry["go"])
            alt_href, alt = button(entry["alt"])
            out = TEMPLATE.format(
                lang=code,
                title=html.escape(entry["h1"][code].rstrip(".")),
                desc=esc(entry["p"]),
                skip=esc(shared["skip"]),
                home=home,
                brand=esc(shared["brand.label"]),
                nav_label=esc(shared["nav.label"]),
                nav_how=esc(shared["nav.how"]),
                nav_pricing=esc(shared["nav.pricing"]),
                nav_faq=esc(shared["nav.faq"]),
                switch=switch(site["languages"], shared["lang.label"][code], page, code),
                download=esc(shared["header.dl"]),
                word=html.escape(entry["word"], quote=True),
                kicker=esc(own["kicker"]),
                h1=html.escape(entry["h1"][code]),
                p=html.escape(entry["p"][code]),
                go_href=go_href, go=go, alt_href=alt_href, alt=alt,
                say=esc(shared["foot.say"]),
                legal=esc(shared["foot.legal"]),
                support=esc(shared["foot.support"]),
                delete=esc(shared["foot.delete"]),
                # already HTML in texts.json ("Credits &amp; licenses"): not escaped twice
                licenses=shared["foot.licenses"][code],
                iphone=IPHONE[code],
            )
            if "{" in out.split("</head>")[1] or "}" in out.split("</head>")[1]:
                sys.exit("%s%s.html: a template mark is left in the page" % (folder, page))
            name = "%s%s.html" % (folder, page)
            with open(os.path.join(SITE, name), "w", encoding="utf-8") as fh:
                fh.write(out)
            written.append(name)
    print("%d pages written: %s" % (len(written), " ".join(written)))


if __name__ == "__main__":
    main()
