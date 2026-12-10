#!/usr/bin/env python3
"""T1729: one-off move of the #social section and its texts out of the site (see RESTORE.md)."""
import json
import os

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HERE = os.path.join(SITE, "parked", "social")


def read(path):
    with open(os.path.join(SITE, path), encoding="utf-8") as fh:
        return fh.read()


def write(path, text):
    with open(os.path.join(SITE, path), "w", encoding="utf-8") as fh:
        fh.write(text)


page = read("index.html")
start = page.index("<!-- Publish, plan, see how it did")
end = page.index("</section>", page.index('<section id="social"')) + len("</section>\n")
write(os.path.join(HERE, "section.html"), page[start:end])
if page[end:end + 1] == "\n":
    end += 1
page = page[:start] + page[end:]
for line in ('<link rel="stylesheet" href="css/social.css">\n',
             '<script data-chunk="far" data-src="js/social.js"></script>\n'):
    assert page.count(line) == 1, line
    page = page.replace(line, "")

raw = read("lang/texts.json")
data = json.loads(raw)
texts = data["texts"]

# drop the lines of the parked keys, one entry per line or block: keep the layout of the file
parked = {key: texts[key] for key in texts if key.startswith("s.")}
write(os.path.join(HERE, "texts.json"), json.dumps(parked, ensure_ascii=False, indent=2) + "\n")

before = {key: texts[key] for key in ("day.s3", "day.skip")}
write(os.path.join(HERE, "day-texts-before.json"), json.dumps(before, ensure_ascii=False, indent=2) + "\n")

lines = raw.split("\n")
kept, skipping = [], False
for line in lines:
    stripped = line.strip()
    if not skipping and stripped.startswith('"s.'):
        skipping = not stripped.rstrip(",").endswith("}")
        continue
    if skipping:
        skipping = stripped.rstrip(",") != "}"
        continue
    kept.append(line)
write("lang/texts.json", "\n".join(kept))
write("index.html", page)
print("parked keys:", len(parked))
print(json.dumps(before, ensure_ascii=False, indent=2))
print("\n".join(line[:200] for line in lines if line.strip().startswith(('"s.1.h', '"day.s3'))))
