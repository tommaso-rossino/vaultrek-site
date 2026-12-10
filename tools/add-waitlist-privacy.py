#!/usr/bin/env python3
"""Adds the waiting list section to privacy.html (T1479), word for word from the legal draft.

The text is NOT written here: it is read from legale/waitlist.md, section 7.1 ("Website: Get early access list"),
and pasted as section 21, after the last numbered section, with one new line in the "On this page" list.
The draft marks of the legal team ([DRAFT ...], [OPTIONAL ...], [privacy email address]) stay as they are: the
whole page is still a draft for the attorney and must not go live before the review.
Run it again after every rebuild of privacy.html (tools/copy-legal.py writes the page without this section).
Since T1486 the draft legale/privacy-policy.md has its own section 21 and tools/build-legal.py writes it: then this
script finds it and changes nothing.
Running it twice changes nothing.
Usage: python3 -I sito-web/tools/add-waitlist-privacy.py
"""
import html
import os
import re
import sys

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SOURCE = os.path.normpath(os.path.join(SITE, "..", "legale", "waitlist.md"))
PAGE = os.path.join(SITE, "privacy.html")
ANCHOR = "21-website-get-early-access-list"
TITLE = "21. Website: Get early access list"
START, END = "### 7.1 ", "### 7.2 "
TOC_BEFORE = '<li><a href="#sources-in-the-code">'
BODY_BEFORE = '<h2 id="sources-in-the-code">'


def inline(text):
    """Markdown of the legal file -> the same marks the page already uses."""
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)
    return text


def paragraphs():
    with open(SOURCE, encoding="utf-8") as fh:
        text = fh.read()
    if text.count(START) != 1 or text.count(END) != 1:
        sys.exit("legale/waitlist.md: section 7.1 not found, nothing changed")
    block = text.split(START)[1].split(END)[0]
    out = [line[2:].strip() for line in block.splitlines() if line.startswith("> ")]
    if len(out) < 5:
        sys.exit("legale/waitlist.md: section 7.1 has %d paragraphs, expected more; nothing changed" % len(out))
    return out


def main():
    with open(PAGE, encoding="utf-8") as fh:
        page = fh.read()
    # since T1486 section 21 comes from legale/privacy-policy.md through tools/build-legal.py
    if ANCHOR in page or '<h2 id="21-' in page:
        print("privacy.html already has section 21, nothing changed")
        return
    if page.count(TOC_BEFORE) != 1 or page.count(BODY_BEFORE) != 1:
        sys.exit("privacy.html: the place for section 21 was not found, nothing changed")
    texts = paragraphs()
    section = '<h2 id="%s">%s</h2>\n' % (ANCHOR, TITLE)
    section += "".join("<p>%s</p>\n" % inline(p) for p in texts)
    page = page.replace(TOC_BEFORE, '<li><a href="#%s">%s</a></li>\n%s' % (ANCHOR, TITLE, TOC_BEFORE))
    page = page.replace(BODY_BEFORE, section + BODY_BEFORE)
    with open(PAGE, "w", encoding="utf-8") as fh:
        fh.write(page)
    print("privacy.html: section 21 added (%d paragraphs from legale/waitlist.md 7.1)" % len(texts))


if __name__ == "__main__":
    main()
