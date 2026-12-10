#!/usr/bin/env python3
"""T1729: one-off edit of the build and check scripts that expect the #social section (see RESTORE.md)."""
import os

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def edit(path, old, new):
    full = os.path.join(SITE, path)
    with open(full, encoding="utf-8") as fh:
        text = fh.read()
    assert text.count(old) == 1, (path, old, text.count(old))
    with open(full, "w", encoding="utf-8") as fh:
        fh.write(text.replace(old, new))


edit("tools/pack.py", '"cine.css", "social.css"]', '"cine.css"]  # social.css is parked (T1729, parked/social/)')
edit("tools/pack.py", "SCRIPTS = 14  # 3 libraries + config, site, hero, ai, giorno, story, end, girato, scroll-sequence, cine, social (T1573)",
     "SCRIPTS = 13  # 3 libraries + config, site, hero, ai, giorno, story, end, girato, scroll-sequence, cine")
edit("tools/pack.py", 'images = tree("img", lambda f: f.endswith(".webp") or f == "manifest.json")  # manifest.json: img/seq (T1567)',
     'images = tree("img", lambda f: f.endswith(".webp") or f == "manifest.json")  # manifest.json: img/seq (T1567)\n'
     '    # img/social/ belongs to the parked #social section (T1729): it stays in the sources, out of the package\n'
     '    images = [p for p in images if os.sep + os.path.join("img", "social") + os.sep not in p]')
edit("tools/check-links.cjs", "'cine', 'social', 'pricing'", "'cine', 'pricing'")
edit("tools/proof-ibrido.py", 'ai day cine social pricing faq download"  # social: T1573', 'ai day cine pricing faq download"')
edit("scripts/check-sito.mjs", "'lang', '.git', 'og']);", "'lang', '.git', 'og', 'parked']);")

# tools/peso.py: take out every #social measure
peso = os.path.join(SITE, "tools", "peso.py")
with open(peso, encoding="utf-8") as fh:
    lines = fh.read().split("\n")


def drop(first, last_before):
    """Removes the lines from the one starting with `first` up to the one starting with `last_before` (kept)."""
    global lines
    a = next(i for i, line in enumerate(lines) if line.startswith(first))
    b = next(i for i, line in enumerate(lines) if i > a and line.startswith(last_before))
    lines = lines[:a] + lines[b:]


drop('    # "Post it. Plan it." (#social, T1573): css, js', "    js_final, js_start =")
a = next(i for i, line in enumerate(lines) if line.startswith('        ("`#social` <='))
lines = lines[:a] + lines[a + 2:]
drop("    # #social (T1573): 4 screens per theme", "    s_html = measure(")
text = "\n".join(line for line in lines
                 if not line.startswith(("SOCIAL_BUDGET_KB", "    s_soc = measure(", '        "| `img/social/`')))
for old, new in (("s_img = add(s_g, s_m, s_q, s_u, s_soc)", "s_img = add(s_g, s_m, s_q, s_u)"),
                 ("len(clip) + len(ultra) + len(social)", "len(clip) + len(ultra)"),
                 ("scroll-sequence, cine, social)", "scroll-sequence, cine)")):
    assert text.count(old) == 1, old
    text = text.replace(old, new)
assert "social" not in text and "s_soc" not in text
with open(peso, "w", encoding="utf-8") as fh:
    fh.write(text)
print("done")
