#!/usr/bin/env python3
"""Rebuilds the text of privacy.html and terms.html from the legal drafts, keeping the redesigned pages (T1486).

1. legale/privacy-policy.md and legale/terms-of-use.md go through marketing/tools/md2html.js, the converter used
   for the first pages (same text rules: [DA CONFERMARE -> [TO BE CONFIRMED, no "Nota per Tommaso" lines).
2. The internal notes for Tommaso that md2html.js does not drop are removed here: the "BOZZA DA FAR RIVEDERE"
   box, the "Cosa decide Tommaso" lists and the final "Nota T..." section (Italian, not page text);
   inside English notes "con Tommaso" becomes "with Tommaso" and "BOZZA" becomes "DRAFT" (see SUBS).
3. Only the text inside <section class="prose wrap"> is replaced:
   - marketing/site/<page>: head, old header and footer stay as they are (format of the store pages);
   - sito-web/<page>: head, header, footer, css/legal.css and the lang-note block stay; the h2 titles get ids and
     the "On this page" list is rebuilt (same rules as the T1462 redesign).
Unlike tools/copy-legal.py, it never puts back the old look. Run tools/build-lang.py and the checks after it.
The pages stay a draft for the attorney: nothing here publishes them.

--publish (T1520) does not touch the draft pages. It writes clean copies in sito-web/publish-preview/ (working notes
<em>[...]</em>, internal appendices and code references removed; the legal sentences stay as they are) and
publish-preview/OPEN-POINTS.md with every open point and who decides it. Open placeholders stay visible in the text.
Exit code: 0 = no open point, 1 = open points left (do not publish), 2 = unknown internal text found, nothing written.
Usage: python3 -I sito-web/tools/build-legal.py [--publish [--drafts <folder with the .md files>] [--out <folder>]]
"""
import html
import os
import re
import subprocess
import sys
import tempfile

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.normpath(os.path.join(SITE, ".."))
MD2HTML = os.path.join(ROOT, "marketing", "tools", "md2html.js")
STORE = os.path.join(ROOT, "marketing", "site")
PAGES = {
    "privacy.html": ("privacy-policy.md", "Privacy Policy", "privacy"),
    "terms.html": ("terms-of-use.md", "Terms of Use", "terms"),
}
OLD_SECTION = re.compile(r'(<section class="prose wrap">\n)(.*?)(\n    </section>)', re.S)
NEW_SECTION = re.compile(r'(<section id="content" tabindex="-1" class="prose wrap">\n)(.*?)(\n    </section>)', re.S)
# Internal notes in Italian that are not page text (the drafts are written for Tommaso and the attorney).
NOTES = [
    ("draft box", re.compile(r"<blockquote><p><strong>BOZZA DA FAR RIVEDERE[^\n]*?</blockquote>\n")),
    ("decisions list", re.compile(r"<h2>Cosa decide Tommaso[^<]*</h2>\n<p>.*?</p>(?:\n|\Z)", re.S)),
    ("change note", re.compile(r"<hr>\n<h2>Nota T\d+.*\Z", re.S)),
    ("T182 note box", re.compile(r"<blockquote><p><strong>Nota per Tommaso[^\n]*?</blockquote>\n")),
    ("T182 change list", re.compile(r"<h2>Cosa (?:e'|e&#39;|è) cambiato.*\Z", re.S)),
]
# Pointers inside English notes to the "Cosa decide Tommaso" list, which is dropped above (B317): a broken link.
POINTERS = re.compile(r"\s*(?:—|&mdash;|-{1,2})?\s*see (?:\"|&quot;|“)Cosa decide Tommaso(?:\"|&quot;|”)", re.I)
# Same kind of label translation as md2html.js ("da decidere con Tommaso"): Italian words inside English notes.
SUBS = [("TO BE CONFIRMED con Tommaso", "TO BE CONFIRMED with Tommaso"), ("BOZZA, DRAFT", "DRAFT"), ("BOZZA:", "DRAFT:"),
        ("DA CONFERMARE", "TO BE CONFIRMED"), ("DA VERIFICARE", "TO BE VERIFIED"),
        # B333: attorney-review labels inside English notes (longer label first)
        ("DA FAR RIVEDERE A UN AVVOCATO", "TO BE REVIEWED BY AN ATTORNEY"), ("DA FAR RIVEDERE", "TO BE REVIEWED"),
        ("DECISIONE TOMMASO", "TO BE DECIDED")]
# Words that only appear in the Italian notes: if one is left, a new kind of note was added to the draft.
ITALIAN = re.compile(r"<h[12]>(?:Cosa|Nota)\b|\b(?:Cosa decide|BOZZA|Nota per|cosa e'|da sciogliere|della|sezione|non e'|con Tommaso"
                     r"|DA (?:FAR RIVEDERE|CONFERMARE|VERIFICARE|DECIDERE)|DECISIONE|AVVOCATO)\b")


def convert(md, title, active, drafts=os.path.join(ROOT, "legale")):
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "page.html")
        subprocess.run(["node", MD2HTML, os.path.join(drafts, md), out, title, active, title], check=True)
        page = open(out, encoding="utf-8").read()
    m = OLD_SECTION.search(page)
    if not m:
        sys.exit(md + ": md2html.js output has no prose section")
    body = m.group(2)
    for what, pattern in NOTES:
        body = pattern.sub("", body, count=1)
    body = POINTERS.sub("", body)
    for old, new in SUBS:
        body = body.replace(old, new)
    left = ITALIAN.search(body)
    if left:
        sys.exit("%s: Italian note left in the page text (%r): add it to NOTES, nothing written" % (md, left.group(0)))
    return body.rstrip("\n")


def slug(title, used):
    plain = html.unescape(re.sub(r"<[^>]+>", "", title))
    base = re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")[:48].strip("-")
    name, n = base, 2
    while name in used:
        name = "%s-%d" % (base, n)
        n += 1
    used.add(name)
    return name


def index(body, used):
    """Ids on every h2 and the "On this page" list in place of the first <hr> (as in the T1462 redesign)."""
    items = []

    def tag(m):
        # a drafting note in the title (<em>[...]</em>) stays in the heading but not in the id or the list
        label = re.sub(r"\s*<em>.*?</em>", "", m.group(1)).strip()
        ident = slug(label, used)
        items.append((ident, label))
        return '<h2 id="%s">%s</h2>' % (ident, m.group(1))

    body, count = re.subn(r"<h2>(.*?)</h2>", tag, body, flags=re.S)
    if not count or "<hr>\n" not in body:
        sys.exit("no h2 or no <hr> for the index")
    nav = ('<nav class="toc onpage" aria-labelledby="onpage-title">\n<p class="kick" id="onpage-title">On this page</p>\n<ol>\n%s\n</ol>\n</nav>\n'
           % "\n".join('<li><a href="#%s">%s</a></li>' % item for item in items))
    return body.replace("<hr>\n", nav, 1)


def replace_section(path, pattern, make):
    page = open(path, encoding="utf-8").read()
    m = pattern.search(page)
    if not m or len(pattern.findall(page)) != 1:
        sys.exit(path + ": prose section not found once, nothing written")
    outside = page[:m.start(2)] + page[m.end(2):]
    new = page[:m.start(2)] + make(outside) + page[m.end(2):]
    return new


# --- --publish (T1520) ---------------------------------------------------------------------------------------------
# A working note: it never crosses the end of a paragraph, list item, cell or title.
NOTE = re.compile(r"[ \t]*<em>\[(?:(?!</(?:p|li|td|th|h[1-6])>).)*?\]</em>", re.S)
# What makes a note or a placeholder an open point (the other notes are only history and sources).
MARK = r"TO BE (?:CONFIRMED|VERIFIED|REVIEWED|DECIDED)|TO VERIFY"
OPEN = re.compile(MARK + r"|(?i:\battorney\b|\blawyer\b|check pending)")
# Nothing like this may reach a published page.
INTERNAL = re.compile(r"\bT\d{3,4}\b|\bB\d{3}\b|\.mjs|\.tsx|\.ts\b|data-inventory|Tommaso|legale/|<em>\[|\bSPEC\b"
                      r"|(?i:open questions? for the (?:attorney|lawyer))")
# Whole sections written for the team and the attorney, up to the next title or rule.
APPENDIX = re.compile(r"<h2>((?:Sources in the code|Open points before publication|(?:\d+\. )?Questions for the attorney)"
                      r"[^\n]*?)</h2>\n.*?(?=<h[12]>|<hr>|\Z)", re.S)
ASIDE = re.compile(r"<p><strong>(Open questions for the attorney[^<]*)</strong></p>\n<ul>[^\n]*</ul>\n?")
CODE_REF = (r"<code>(?:[^<]*(?:(?:src|app|backend|docs|legale|modules|ios)/|\.(?:tsx?|mjs|md|py|swift|json)\b)[^<]*"
            r"|(?:GET|POST|PUT|DELETE) /[^<]*)</code>")
# References to files and server routes inside a legal sentence: only the reference goes.
REFERENCES = [
    ("pointer to an internal document", re.compile(
        r"[ \t]*(?:What the copy contains and how we make it|How we handle these requests): <code>legale/[^<]*</code>"
        r"(?:, section \d+)?\."), ""),
    ("internal document after 'and'", re.compile(r" and <code>legale/[^<]*</code>"), ""),
    ("planning file", re.compile(r" \(the SPEC mentions [^()]*<code>SPEC\.md[^<]*</code>\)"), ""),
    ("code reference in brackets", re.compile(r"[ \t]*\((?:%s[;,]?\s*)+\)" % CODE_REF), ""),
    ("decision maker in an option label", re.compile(r", only if Tommaso chooses it"), ""),
]
# Internal sentences written in the legal text without the <em>[...]</em> note marks (B347): each one is an open
# point (who decides) and goes away from the page. A sentence runs to its full stop, never out of its element.
SENTENCE_REST = r"(?:[^.()<]|\([^()]*\)|<(?!/(?:p|li|td|th|h[1-6])>)[^>]*>)*\.?"
INLINE_NOTES = [
    ("question for the attorney", re.compile(r"[ \t]*Open questions? for the (?:attorney|lawyer):" + SENTENCE_REST),
     "attorney"),
    ("planning note", re.compile(r"[ \t]*\((?:the )?SPEC (?!mentions [^()]*<code>SPEC\.md)[^()]*\)"), "Tommaso"),
]
# A placeholder that names a person, a ticket or a file keeps only its label (the full text goes to OPEN-POINTS.md).
PLACEHOLDER = re.compile(r"\[[^\[\]]*\]")
SOURCE_HEAD = re.compile(r"<th[^>]*>Source[^<]*</th></tr></thead>")


def plain(fragment):
    text = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"</(?:li|p|tr|td)>|<br>", "\n", fragment)))
    return re.sub(r"[ \t]+", " ", text).strip()


def brackets(text):
    """Outermost [...] groups; an unclosed one runs to the end of its line."""
    for line in text.split("\n"):
        depth, start = 0, 0
        for i, char in enumerate(line):
            if char == "[":
                if not depth:
                    start = i
                depth += 1
            elif char == "]" and depth:
                depth -= 1
                if not depth:
                    yield line[start:i + 1]
        if depth:
            yield line[start:]


def who(text):
    names = []
    if re.search(r"Tommaso|(?i:\bproduct\b|legal (?:entity|name)|postal|email address|privacy email|support email"
                 r"|price|US\$|PROVIDER|OPTION|\bplan)", text):
        names.append("Tommaso")
    if re.search(r"(?i:attorney|lawyer|TO BE REVIEWED)", text):
        names.append("attorney")
    if re.search(r"(?i:\bdev\b|\bcode\b|open point #|check pending)|\.(?:tsx?|mjs|swift|py)\b", text):
        names.append("dev")
    return ", ".join(names) or "Tommaso"


def open_points(body):
    """(section, where, text, who) for everything still undecided, read before anything is removed."""
    points = []
    for chunk in re.split(r"(?=<h[12]>)", body):
        title = re.match(r"<h[12]>(.*?)</h[12]>", chunk, re.S)
        section = plain(NOTE.sub("", title.group(1))) if title else "Top of the page"
        if section.startswith("Sources in the code"):
            continue
        if re.match(r"Open points before publication|(?:\d+\. )?Questions for the attorney", section):
            rest = plain(chunk[title.end():].split("<hr>")[0])
            points += [(section, "removed section", line.strip(), "attorney" if "attorney" in section else who(line))
                       for line in rest.split("\n") if line.strip()]
            continue
        for aside in ASIDE.finditer(chunk):
            points += [(section, "removed questions", line.strip(), "attorney")
                       for line in plain(aside.group(0)).split("\n")[1:] if line.strip()]
        chunk = ASIDE.sub("", chunk)
        for what, pattern, names in INLINE_NOTES:
            points += [(section, "removed " + what, plain(m.group(0)), names) for m in pattern.finditer(chunk)]
            chunk = pattern.sub("", chunk)
        for note in NOTE.finditer(chunk):
            text = plain(note.group(0))
            if OPEN.search(text):
                points.append((section, "removed note", text, who(text)))
        visible = plain(NOTE.sub("", chunk))
        points += [(section, "left in the text", mark, who(mark)) for mark in brackets(visible)]
        points += [(section, "left in the text", line.strip(), who(line))
                   for line in PLACEHOLDER.sub("", visible).split("\n") if re.search(MARK, line)]
    return points


def drop_source_column(table):
    if not SOURCE_HEAD.search(table.group(0)):
        return table.group(0)
    return re.sub(r"<(t[hd])\b[^>]*>(?:(?!</?t[hd]\b).)*</\1>(?=</tr>)", "", table.group(0))


def clean(body):
    """The page text without the internal parts, and the list of what was removed outside the notes."""
    removed = []
    for pattern in (APPENDIX, ASIDE):
        removed += ["section or block: " + plain(NOTE.sub("", m.group(1))) for m in pattern.finditer(body)]
        body = pattern.sub("", body)
    for what, pattern, _names in INLINE_NOTES:
        removed += ["%s: %s" % (what, plain(m.group(0))) for m in pattern.finditer(body)]
        body = pattern.sub("", body)
    body = NOTE.sub("", body)
    if SOURCE_HEAD.search(body):
        removed.append("table column: source in code")
        body = re.sub(r"<table>.*?</table>", drop_source_column, body, flags=re.S)
    for what, pattern, new in REFERENCES:
        removed += ["%s: %s" % (what, plain(m.group(0))) for m in pattern.finditer(body)]
        body = pattern.sub(new, body)

    def neutral(m):
        if not INTERNAL.search(m.group(0)):
            return m.group(0)
        removed.append("placeholder shortened: " + plain(m.group(0)))
        return "[TO BE CONFIRMED]"

    body = PLACEHOLDER.sub(neutral, body)
    # punctuation left by a note removed inside brackets: "(... filled in; <note>)" -> "(... filled in)" (B347)
    body = re.sub(r"[ \t]*[;,](?=\))", "", body)
    body = re.sub(r"[ \t]*\(\s*\)", "", body)
    # empty shells left by a note that was alone in its element
    empty = re.compile(r"<(p|li|ul|em|strong)>\s*(?:<br>\s*)*</\1>\n?")
    while empty.search(body):
        body = empty.sub("", body)
    body = re.sub(r"(?:<hr>\n?){2,}", "<hr>\n", body)
    body = re.sub(r"(?:\n?<hr>)+\s*\Z", "", body)
    return body.rstrip("\n"), removed


def report(points, removed, out_dir):
    lines = [
        "# Open points before publishing Privacy and Terms",
        "",
        "Written by `tools/build-legal.py --publish`: do not edit by hand. **%d open points.** %s" % (
            len(points), "Do not publish." if points else "Nothing open."),
        "",
        "## Which folder goes online",
        "",
        "`sito-web/dist/`, built by `sito-web/tools/pack.py` from the pages in `sito-web/` (`PUBBLICAZIONE.md`, step 2;",
        "`DEPLOY-CLOUDFLARE.md`). `app/dist-sito/` is not in the publishing guide: do not upload it.",
        "`pack.py` does not read `publish-preview/`: until step 4, `dist/` holds the draft pages with their notes.",
        "",
        "## Steps",
        "",
        "1. Close the points below in `legale/privacy-policy.md` and `legale/terms-of-use.md`.",
        "2. `python3 -I sito-web/tools/build-legal.py --publish` until it ends with exit code 0.",
        "3. `python3 -I sito-web/tools/build-legal.py` (draft pages and `marketing/site/`), then `build-lang.py`.",
        "4. Copy `publish-preview/privacy.html` and `terms.html` over `sito-web/privacy.html` and `terms.html`",
        "   (running step 3 again puts the notes back).",
        "5. `bash sito-web/tools/check-links.sh`, then `pack.py` as in `PUBBLICAZIONE.md` and upload `sito-web/dist/`.",
        "",
        "\"Who decides\" is guessed from the words of each point: check it.",
    ]
    for name in PAGES:
        rows = [p[1:] for p in points if p[0] == name]
        lines += ["", "## %s (%d)" % (name, len(rows)), "", "| # | Section | Where | Who decides | Text |",
                  "|---|---|---|---|---|"]
        lines += ["| %d | %s |" % (i, " | ".join(cell.replace("|", "\\|") for cell in (section, where, names, text)))
                  for i, (section, where, text, names) in enumerate(rows, 1)]
    lines += ["", "## Removed outside the working notes (check that no legal sentence is lost)", ""]
    lines += ["- %s: %s" % item for item in removed]
    with open(os.path.join(out_dir, "OPEN-POINTS.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def publish(drafts, out_dir):
    pages, points, removed = {}, [], []
    for name, (md, title, active) in PAGES.items():
        draft = convert(md, title, active, drafts)
        found = open_points(draft)
        body, gone = clean(draft)
        for number in re.findall(r"<h2>(\d+)\. Questions for the attorney", draft):
            if "<h2>%d. " % (int(number) + 1) in body:
                found.append(("Numbering", "left in the text", "Section %s was for the attorney and is gone: renumber "
                              "the next sections in the draft, or accept the gap." % number, "Tommaso, attorney"))
        pages[name] = replace_section(os.path.join(SITE, name), NEW_SECTION,
                                      lambda outside: index(body, set(re.findall(r'\bid="([^"]+)"', outside))))
        # ticket numbers in the HTML comments of the page frame (the comments stay: build-lang.py needs its markers)
        pages[name] = re.sub(r"<!--.*?-->", lambda m: re.sub(r",? \b[TB]\d{3,4}\b", "", m.group(0)), pages[name],
                             flags=re.S)
        points += [(name,) + point for point in found]
        removed += [(name, item) for item in gone]
    left = ["%s: %r" % (name, page[max(0, m.start() - 60):m.end() + 60])
            for name, page in pages.items() for m in INTERNAL.finditer(page)]
    os.makedirs(out_dir, exist_ok=True)
    if left:
        for name in list(PAGES) + ["OPEN-POINTS.md"]:  # an older preview must not pass for the current one
            if os.path.exists(os.path.join(out_dir, name)):
                os.remove(os.path.join(out_dir, name))
        print("internal text left, add a rule to build-legal.py; nothing written:\n" + "\n".join(left), file=sys.stderr)
        return 2
    for name, page in pages.items():
        with open(os.path.join(out_dir, name), "w", encoding="utf-8") as fh:
            fh.write(page)
    report(points, removed, out_dir)
    print("%s: clean pages and OPEN-POINTS.md written, %d open points%s" % (
        out_dir, len(points), ": do NOT publish" if points else ""))
    return 1 if points else 0


def main():
    args = sys.argv[1:]
    if "--publish" in args:
        def folder(flag, default):
            return os.path.abspath(args[args.index(flag) + 1]) if flag in args else default

        sys.exit(publish(folder("--drafts", os.path.join(ROOT, "legale")),
                         folder("--out", os.path.join(SITE, "publish-preview"))))
    if args:
        sys.exit("unknown argument %r (only --publish [--drafts <folder>] [--out <folder>])" % args[0])
    out = {}
    for name, (md, title, active) in PAGES.items():
        body = convert(md, title, active)
        out[os.path.join(STORE, name)] = replace_section(os.path.join(STORE, name), OLD_SECTION, lambda _o: body)
        out[os.path.join(SITE, name)] = replace_section(
            os.path.join(SITE, name), NEW_SECTION,
            lambda outside: index(body, set(re.findall(r'\bid="([^"]+)"', outside))))
    privacy = out[os.path.join(SITE, "privacy.html")]
    if "21. Waitlist" not in privacy or "We do not hold your data on our servers" in privacy:
        sys.exit("privacy.html: waitlist section missing or old 'no data on our servers' sentence still there")
    for path, page in out.items():  # written only after every page was built
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(page)
        print("%s: text rebuilt (%d bytes)" % (os.path.relpath(path, ROOT), len(page.encode("utf-8"))))


if __name__ == "__main__":
    main()
