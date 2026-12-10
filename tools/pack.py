#!/usr/bin/env python3
"""Builds dist/: the folder to upload to Cloudflare Pages (T1451). It publishes nothing.

What it does:
- copies only what the site needs (no tools/, prove/, notes, scripts);
- puts css, js, fonts and photos under /v/<hash>/ (hash of their content), so `_headers` can cache them for a year;
- packs the three home pages (/, /it/, /es/: run tools/build-lang.py first);
- joins the css files in one and the scripts in three js files (T1585): core.js (the <script src> tags: GSAP, Lenis,
  config, site, hero), near.js and far.js (the <script data-chunk="near|far" data-src> lists, loaded by js/site.js);
  libraries and our code are minified with terser, the license comments of the libraries stay;
- packs css/legal.css, the one stylesheet of the 5 text pages (T1462, licenses.html T1574), next to it;
- copies 404.html (T1472), which loads the same legal.css from the same /v/<hash>/ folder: Cloudflare Pages serves it
  by itself for any missing address, so its links start with "/";
- copies invite.html (T1487) with js/config.js written inside it (for the App Store address);
- copies the 15 landing pages of the waiting list (T1479: run tools/build-waitlist.py first), same stylesheet;
- SEO (T1626): replaces the https://[DOMAIN] placeholder everywhere with SITE_URL, writes sitemap.xml and robots.txt
  from the page list, adds hreflang to the English-only pages and the JSON-LD block to the three home pages.
  SITE_URL and SITE_INDEXABLE live in ONE place, seo.config.json (the environment variables of the same name or
  --site-url / --indexable win over the file). SITE_INDEXABLE false (default: preview, tunnel) = every page says
  noindex,nofollow and robots.txt disallows everything; true = only for the real publication.
  scripts/check-seo.mjs checks the result;
- visit statistics (T1631), OFF by default: only when SITE_ANALYTICS_TOKEN is set AND the build is indexable (never in
  the preview / tunnel build, never in the source folder used in development) it writes one small inline script at the
  end of <body> of the public pages (the 3 home pages and the 5 text pages; not the 404 page, not the waiting list
  pages). After the load event it adds the Cloudflare Web Analytics beacon tag, unless the browser sends Global Privacy
  Control or Do Not Track. No cookie, no storage. Read ANALYTICS.md before setting the variable.
  scripts/check-analytics.py checks all of this;
- --domain example.com is the old way to say --site-url https://example.com;
- with --clean-urls writes the legal pages' addresses without ".html" in canonical, og:url and sitemap
  (use it if Cloudflare Pages redirects /privacy.html to /privacy: check on the first deploy);
- checks that every local link of the packed pages exists.
Usage: python3 -I sito-web/tools/pack.py [--site-url https://example.com] [--indexable] [--clean-urls] [--no-minify]
"""
import hashlib
import html as htmllib
import json
import os
import re
import shutil
import subprocess
import sys

SITE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DIST = os.path.join(SITE, "dist")
LEGAL = ["privacy.html", "terms.html", "support.html", "delete-data.html", "licenses.html"]
NOT_FOUND = "404.html"
# brand invite (T1487): served at /invite/<token> by _redirects, never listed, never measured (the address is secret)
INVITE = "invite.html"
# waiting list landing pages (T1479, written by tools/build-waitlist.py): they load legal.css from the site root, like 404.html
WAITLIST = [folder + name + ".html" for name in ("confirmed", "already-confirmed", "link-expired", "unsubscribed", "unsubscribe-failed")
            for folder in ("", "it/", "es/")]
ROOT_FILES = LEGAL + [NOT_FOUND, INVITE] + WAITLIST + ["favicon.svg", "favicon.ico", "site.webmanifest", "favicon-48.png", "apple-touch-icon.png", "_headers", "_redirects", ".well-known/apple-app-site-association"]
CSS_ORDER = ["site.css", "hero.css", "ai.css", "giorno.css", "story.css", "end.css", "girato.css", "cine.css"]  # social.css is parked (T1729, parked/social/)
SCRIPTS = 13  # 3 libraries + config, site, hero, ai, giorno, story, end, girato, scroll-sequence, cine
CHUNKS = ["near", "far"]  # loaded by js/site.js after the page (T1585); the <script src> tags are core.js
CHUNK_TAG = r'<script data-chunk="(%s)" data-src="%s(js/[^"]+)"></script>'
# home pages: the English one and the ones written by tools/build-lang.py (T1455), with the way back to the site root
HOMES = [("index.html", ""), ("it/index.html", "../"), ("es/index.html", "../")]
# SEO (T1626): the pages search engines may list. Everything else (404, waiting list) is noindex for ever.
PLACEHOLDER = "https://[DOMAIN]"
SEO_CONFIG = "seo.config.json"
NO_DOMAIN_YET = "example.invalid"  # the host of SITE_URL until the real domain is chosen
HOME_LANGS = [("en", "index.html"), ("it", "it/index.html"), ("es", "es/index.html")]
NOINDEX = '<meta name="robots" content="noindex,nofollow">'
ROBOTS_META = re.compile(r'<meta name="robots" content="[^"]*">')
# Visit statistics (T1631): Cloudflare Web Analytics, cookieless. The beacon is added after the load event, so it is
# outside the JS budget and the Lighthouse run; it is the tag Cloudflare documents (defer, src, data-cf-beacon).
ANALYTICS_ENV = "SITE_ANALYTICS_TOKEN"
ANALYTICS_HOST = "static.cloudflareinsights.com"
ANALYTICS_SNIPPET = ('<script>addEventListener("load",function(){var n=navigator;'
                     'if(n.globalPrivacyControl||n.doNotTrack=="1"||window.doNotTrack=="1")return;'
                     'var s=document.createElement("script");s.defer=true;'
                     's.src="https://' + ANALYTICS_HOST + '/beacon.min.js";'
                     's.setAttribute("data-cf-beacon",\'{"token":"TOKEN"}\');'
                     'document.body.appendChild(s)})</script>\n')


def read(*parts):
    with open(os.path.join(SITE, *parts), encoding="utf-8") as fh:
        return fh.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def tree(folder, keep):
    out = []
    for base, _, files in os.walk(os.path.join(SITE, folder)):
        out += [os.path.join(base, f) for f in sorted(files) if keep(f)]
    return sorted(out)


def minify_css(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return "\n".join(line.strip() for line in text.splitlines() if line.strip()) + "\n"


def minify_js(text, comments="false"):
    env = dict(os.environ, PATH="/opt/homebrew/bin:" + os.environ.get("PATH", ""))
    try:
        res = subprocess.run(["npx", "--yes", "terser@5", "--compress", "--mangle", "--comments", comments],
                             input=text, capture_output=True, text=True, timeout=300, env=env)
    except (OSError, subprocess.TimeoutExpired) as err:
        print("terser not available (%s): our js is packed as it is" % err)
        return text
    if res.returncode != 0 or not res.stdout.strip():
        print("terser failed: our js is packed as it is\n" + res.stderr[-500:])
        return text
    return res.stdout


def seo_settings(args):
    """SITE_URL and SITE_INDEXABLE: seo.config.json, then the environment, then the command line."""
    config = json.loads(read(SEO_CONFIG))
    site_url = os.environ.get("SITE_URL") or config["SITE_URL"]
    indexable = os.environ.get("SITE_INDEXABLE", str(config["SITE_INDEXABLE"])).strip().lower()
    if "--domain" in args:
        domain = args[args.index("--domain") + 1]
        if not re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", domain):
            sys.exit("--domain wants a bare host name, like example.com")
        site_url = "https://" + domain
    if "--site-url" in args:
        site_url = args[args.index("--site-url") + 1]
    if "--indexable" in args:
        indexable = "true"
    site_url = site_url.rstrip("/")
    if not re.fullmatch(r"https://[a-z0-9.-]+\.[a-z]{2,}", site_url):
        sys.exit("SITE_URL wants an address like https://example.com, got " + site_url)
    if indexable not in ("true", "false"):
        sys.exit("SITE_INDEXABLE wants true or false, got " + indexable)
    return site_url, indexable == "true"


def analytics_token():
    """The Cloudflare Web Analytics token, or "" (default): then nothing is written in the pages."""
    token = os.environ.get(ANALYTICS_ENV, "").strip()
    if token and not re.fullmatch(r"[A-Za-z0-9_-]{6,64}", token):
        sys.exit(ANALYTICS_ENV + " wants the site token of Cloudflare Web Analytics (letters, digits, - and _ only)")
    return token


def analytics_tag(name, text, token):
    """One inline script right before </body>: the only thing the statistics add to a page."""
    head, sep, tail = text.rpartition("</body>")
    if not sep or ANALYTICS_HOST in text:
        sys.exit(name + " has no </body> or already names " + ANALYTICS_HOST + ": update pack.py")
    return head + ANALYTICS_SNIPPET.replace("TOKEN", token) + sep + tail


def page_url(name):
    return PLACEHOLDER + "/" + name.replace("index.html", "")


def sitemap_xml():
    """Every indexable page; the three home pages name each other (hreflang), the text pages are English only."""
    rows = []
    for _, name in HOME_LANGS:
        links = "".join('<xhtml:link rel="alternate" hreflang="%s" href="%s"/>' % (lang, page_url(other))
                        for lang, other in HOME_LANGS + [("x-default", "index.html")])
        rows.append("  <url><loc>%s</loc>%s</url>" % (page_url(name), links))
    rows += ["  <url><loc>%s</loc></url>" % page_url(name) for name in LEGAL]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
            + "\n".join(rows) + "\n</urlset>\n")


def robots_txt(indexable):
    if not indexable:
        return "# Preview: nothing here may be listed (SITE_INDEXABLE=false).\nUser-agent: *\nDisallow: /\n"
    return "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % PLACEHOLDER


def head_value(text, pattern, what, name):
    found = re.search(pattern, text)
    if not found:
        sys.exit("%s has no %s: update pack.py" % (name, what))
    return htmllib.unescape(found.group(1))


def seo_head(name, text, indexable):
    """The head tags that depend on the build: hreflang of the English-only pages, JSON-LD of the home pages, noindex."""
    if name in LEGAL and 'hreflang="x-default"' not in text:
        canonical = re.search(r'([ \t]*)<link rel="canonical" href="([^"]+)">\n', text)
        if not canonical:
            sys.exit(name + " has no canonical: update pack.py")
        pad, url = canonical.groups()
        links = "".join('%s<link rel="alternate" hreflang="%s" href="%s">\n' % (pad, lang, url) for lang in ("en", "x-default"))
        text = text.replace(canonical.group(0), canonical.group(0) + links, 1)
    if name in [home for home, _ in HOMES]:
        # no price here: the pricing section of the page shows none (the price is shown in the app, by country)
        data = {
            "@context": "https://schema.org",
            "@type": "SoftwareApplication",
            "name": "Vaultrek",
            "applicationCategory": "MultimediaApplication",
            "applicationSubCategory": "Video editor",
            "operatingSystem": "iOS",
            "inLanguage": head_value(text, r'<html lang="([a-z]+)"', "html lang", name),
            "description": head_value(text, r'<meta name="description" content="([^"]*)">', "description", name),
            "url": head_value(text, r'<link rel="canonical" href="([^"]+)">', "canonical", name),
            "image": head_value(text, r'<meta property="og:image" content="([^"]+)">', "og:image", name),
        }
        block = '<script type="application/ld+json">%s</script>\n' % json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
        text = text.replace("</head>", block + "</head>", 1)
    if not indexable:
        if ROBOTS_META.search(text):
            text = ROBOTS_META.sub(NOINDEX, text, count=1)
        else:
            title = re.search(r"([ \t]*)<title>.*?</title>\n", text)
            if not title:
                sys.exit(name + " has no <title>: update pack.py")
            text = text.replace(title.group(0), title.group(0) + title.group(1) + NOINDEX + "\n", 1)
    return text


def main():
    args = sys.argv[1:]
    site_url, indexable = seo_settings(args)
    clean = "--clean-urls" in args
    token = analytics_token()
    # statistics only on the real publication: a preview build (noindex) never gets the tag, even with the token
    measured = [home for home, _ in HOMES] + LEGAL if token and indexable else []

    html = read("index.html")
    css_files = re.findall(r'<link rel="stylesheet" href="css/([^"]+)">', html)
    groups = {"core": re.findall(r'<script src="(js/[^"]+)" defer></script>', html)}
    for name, src in re.findall(CHUNK_TAG % ("|".join(CHUNKS), ""), html):
        groups.setdefault(name, []).append(src)
    scripts = [s for name in ["core"] + CHUNKS for s in groups.get(name, [])]
    if css_files != CSS_ORDER or len(scripts) != SCRIPTS or sorted(groups) != sorted(["core"] + CHUNKS):
        sys.exit("index.html does not list the css / js files this script knows: update pack.py")
    fonts = tree("fonts", lambda f: True)
    images = tree("img", lambda f: f.endswith(".webp") or f == "manifest.json")  # manifest.json: img/seq (T1567)
    # img/social/ belongs to the parked #social section (T1729): it stays in the sources, out of the package
    images = [p for p in images if os.sep + os.path.join("img", "social") + os.sep not in p]

    digest = hashlib.sha256()
    for path in [os.path.join(SITE, "css", c) for c in css_files + ["legal.css"]] + [os.path.join(SITE, s) for s in scripts] + fonts + images:
        digest.update(open(path, "rb").read())
    version = "v/" + digest.hexdigest()[:10]

    if os.path.isdir(DIST):
        shutil.rmtree(DIST)
    vdir = os.path.join(DIST, *version.split("/"))

    # assets under /v/<hash>/ with the same folders, so the relative urls inside the css still work
    for path in fonts + images:
        dst = os.path.join(vdir, os.path.relpath(path, SITE))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(path, dst)
    write(os.path.join(vdir, "css", "site.css"), minify_css("\n".join(read("css", c) for c in css_files)))
    write(os.path.join(vdir, "css", "legal.css"), minify_css(read("css", "legal.css")))
    os.makedirs(os.path.join(vdir, "js"), exist_ok=True)
    for name in sorted(os.listdir(os.path.join(SITE, "js", "vendor"))):
        if name.startswith("LICENSE") or name == "VERSIONS.json":
            shutil.copyfile(os.path.join(SITE, "js", "vendor", name), os.path.join(vdir, "js", name))
    swapped = 0
    for name in ["core"] + CHUNKS:
        libs = "\n;".join(read(s) for s in groups[name] if s.startswith("js/vendor/"))
        ours = "\n;".join(read(s) for s in groups[name] if not s.startswith("js/vendor/"))
        # the scripts name the photos relative to the page: point them to the versioned folder
        ours, n = re.subn(r"(['(\"])img/", r"\1%s/img/" % version, ours)
        swapped += n
        if "--no-minify" not in args:
            # a second terser pass saves about 1.3 KB gzip on the libraries (T1585); "some" keeps their @license comments
            libs, ours = (minify_js(libs, "some") if libs else ""), minify_js(ours)
        write(os.path.join(vdir, "js", name + ".js"), "\n;".join(part for part in (libs, ours) if part) + "\n")
    if not swapped:
        sys.exit("no photo path found in our js: update pack.py")

    # home pages (one per language): one css, core.js plus the two chunk tags, versioned fonts and photos; the pages in a folder reach them with ../
    for name, up in HOMES:
        out = read(name)
        base = re.escape(up)
        out = re.sub(r'(<link rel="stylesheet" href="%scss/[^"]+">\n)+' % base,
                     '<link rel="stylesheet" href="%s%s/css/site.css">\n' % (up, version), out, count=1)
        out = re.sub(r'(<script src="%sjs/[^"]+" defer></script>\n)+' % base,
                     '<script src="%s%s/js/core.js" defer></script>\n' % (up, version), out, count=1)
        out = re.sub(r'((?:%s)\n)+' % (CHUNK_TAG % ("|".join(CHUNKS), base)),
                     "".join('<script data-chunk="%s" data-src="%s%s/js/%s.js"></script>\n' % (c, up, version, c) for c in CHUNKS),
                     out, count=1)
        out = re.sub(r'(href|src|srcset)="%s(fonts|img)/' % base, r'\1="%s%s/\2/' % (up, version), out)  # srcset: <picture> of #social (T1573)
        # the translation keys are only for tools/build-lang.py
        out = re.sub(r'\sdata-i18n(?:-attr)?="[^"]*"', "", out)
        if 'css/site.css"' not in out or re.search(r'(?:href|src)="(?:\.\./)?(?:css|js)/', out) or out.count("data-chunk=") != len(CHUNKS):
            sys.exit(name + " still points to css/ or js/: update pack.py")
        write(os.path.join(DIST, name), out)

    for name in ROOT_FILES:
        os.makedirs(os.path.dirname(os.path.join(DIST, name)), exist_ok=True)
        shutil.copyfile(os.path.join(SITE, name), os.path.join(DIST, name))
    # sitemap.xml and robots.txt are written here, never by hand (T1626). The copy next to the sources keeps the
    # placeholder (the proofs read it) and its robots.txt is the preview one: that folder is never the published site.
    for folder, robots in ((SITE, robots_txt(False)), (DIST, robots_txt(indexable))):
        write(os.path.join(folder, "sitemap.xml"), sitemap_xml())
        write(os.path.join(folder, "robots.txt"), robots)
    os.makedirs(os.path.join(DIST, "og"))
    for name in sorted(os.listdir(os.path.join(SITE, "og"))):
        if name.endswith(".png"):
            shutil.copyfile(os.path.join(SITE, "og", name), os.path.join(DIST, "og", name))

    # placeholders and addresses
    pages = [home for home, _ in HOMES] + LEGAL + [NOT_FOUND, INVITE] + WAITLIST
    left = 0
    for name in [home for home, _ in HOMES] + ["robots.txt", "sitemap.xml"] + LEGAL + [NOT_FOUND, INVITE] + WAITLIST:
        path = os.path.join(DIST, name)
        text = open(path, encoding="utf-8").read()
        if name in LEGAL or name in (NOT_FOUND, INVITE) or name in WAITLIST:
            # the text pages load one stylesheet (T1462): same versioned folder as the home css, so ../fonts/ still works
            # (404.html names it from the site root, with a leading "/")
            text, swapped = re.subn(r'href="(/?)css/legal\.css"', r'href="\g<1>%s/css/legal.css"' % version, text)
            if swapped != 1:
                sys.exit(name + " does not load css/legal.css once: update pack.py")
            # licenses.html (T1574) links the license texts: they sit in the versioned folder (js/vendor/ becomes js/)
            text = re.sub(r'href="js/vendor/(LICENSE[^"]*\.txt)"', r'href="%s/js/\1"' % version, text)
            text = re.sub(r'href="fonts/(OFL-[^"]*\.txt)"', r'href="%s/fonts/\1"' % version, text)
        if name == INVITE:
            # config.js goes inside the page: dist/v/<hash>/js/ holds only core, near and far (tools/peso.py)
            tag = '<script src="/js/config.js"></script>'
            if text.count(tag) != 1:
                sys.exit(name + " does not load js/config.js once: update pack.py")
            text = text.replace(tag, "<script>\n%s</script>" % read("js", "config.js"))
        if clean:
            text = re.sub(r"(https://\[DOMAIN\]/[a-z-]+)\.html", r"\1", text)
        if name in pages:
            text = seo_head(name, text, indexable)
        if name in measured:
            text = analytics_tag(name, text, token)
        text = text.replace(PLACEHOLDER, site_url)
        # what is left is the support email address (support@[DOMAIN]): it is a text people read, so it keeps the
        # placeholder until SITE_URL is the real domain
        host = site_url.split("//")[1]
        if host != NO_DOMAIN_YET:
            text = text.replace("[DOMAIN]", host)
        left += text.count("[DOMAIN]")
        write(path, text)

    # every local link of the packed pages must exist
    broken = []
    for name in pages:
        text = open(os.path.join(DIST, name), encoding="utf-8").read()
        for ref in re.findall(r'(?:href|src|srcset)="([^"#]+)(?:#[^"]*)?"', text):
            if re.match(r"[a-z]+:", ref):
                continue
            # an address that starts with "/" is read from the site root
            target = os.path.normpath(os.path.join(DIST, ref.lstrip("/")) if ref.startswith("/") else os.path.join(DIST, os.path.dirname(name), ref))
            if os.path.isdir(target):  # a folder address (it/, ../) means its index.html
                target = os.path.join(target, "index.html")
            if not target.startswith(DIST) or not os.path.exists(target):
                broken.append("%s -> %s" % (name, ref))
    for name in ["core"] + CHUNKS:
        js_refs = set(re.findall(r"%s/img/[a-z]+/" % re.escape(version), open(os.path.join(vdir, "js", name + ".js"), encoding="utf-8").read()))
        for ref in js_refs:
            if not os.path.isdir(os.path.join(DIST, ref)):
                broken.append("%s.js -> %s" % (name, ref))

    count = sum(len(files) for _, _, files in os.walk(DIST))
    size = sum(os.path.getsize(os.path.join(base, f)) for base, _, files in os.walk(DIST) for f in files)
    print("dist/ ready: %d files, %.0f KB, assets in /%s/" % (count, size / 1024, version))
    print("seo: SITE_URL=%s SITE_INDEXABLE=%s (%s)" % (site_url, str(indexable).lower(),
          "pages can be listed by search engines" if indexable else "noindex,nofollow on every page, robots.txt disallows everything"))
    print("analytics: " + ("Cloudflare Web Analytics on %d pages" % len(measured) if measured else
          "off (%s)" % ("token set but preview build: no tag" if token else "no " + ANALYTICS_ENV)))
    if left:
        print("support email: %d [DOMAIN] placeholders left in the text pages (they go when SITE_URL is the real domain)" % left)
    if broken:
        sys.exit("BROKEN LINKS:\n  " + "\n  ".join(broken))
    print("links: 0 broken")


if __name__ == "__main__":
    main()
