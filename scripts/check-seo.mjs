#!/usr/bin/env node
// SEO gate of the packed site (T1626): reads dist/ as written by tools/pack.py and fails (exit 1) when
// - an indexable page has no title, description, canonical, hreflang or Open Graph tags;
// - a canonical or an hreflang points to a page that is not in the package, or the hreflang links are not mutual;
// - sitemap.xml and the indexable pages are not the same list;
// - noindex is there with SITE_INDEXABLE=true, or missing with SITE_INDEXABLE=false (pages and robots.txt);
// - the JSON-LD block is missing on a home page or present anywhere else.
// SITE_URL and SITE_INDEXABLE come from seo.config.json, then from the environment, then from the command line:
//   node sito-web/scripts/check-seo.mjs [--indexable=true|false] [--site-url=https://example.com] [--dir=dist]
// The package must have been built with the same values (python3 -I sito-web/tools/pack.py [--indexable]).
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const flag = (name) => {
  const hit = process.argv.slice(2).find((arg) => arg.startsWith(`--${name}=`));
  return hit ? hit.slice(name.length + 3) : undefined;
};
const config = JSON.parse(readFileSync(join(SITE, 'seo.config.json'), 'utf8'));
const SITE_URL = (flag('site-url') || process.env.SITE_URL || config.SITE_URL).replace(/\/+$/, '');
const indexableText = String(flag('indexable') ?? process.env.SITE_INDEXABLE ?? config.SITE_INDEXABLE).trim().toLowerCase();
const DIST = resolve(SITE, flag('dir') || 'dist');

// pages that are never listed by search engines, in any mode: the 404 page and the waiting list landings
const UTILITY = /^(?:(?:it|es)\/)?(?:404|invite|confirmed|already-confirmed|link-expired|unsubscribed|unsubscribe-failed)\.html$/;
const HOME = /^(?:(?:it|es)\/)?index\.html$/;
const LOCALES = { en: 'en_US', it: 'it_IT', es: 'es_ES' };
const OG_SIZE = [1200, 630];
// host of SITE_URL until the real domain is chosen: the support email address keeps its [DOMAIN] placeholder with it
const NO_DOMAIN_YET = 'example.invalid';
const PLACEHOLDER = SITE_URL.endsWith('//' + NO_DOMAIN_YET) ? 'https://[DOMAIN]' : '[DOMAIN]';

const failures = [];
const fail = (where, what) => failures.push(`${where}: ${what}`);

if (!['true', 'false'].includes(indexableText)) {
  console.log(`check-seo FAIL: SITE_INDEXABLE wants true or false, got "${indexableText}"`);
  process.exit(1);
}
const INDEXABLE = indexableText === 'true';
if (!existsSync(join(DIST, 'index.html'))) {
  console.log(`check-seo FAIL: no package in ${DIST}: run python3 -I sito-web/tools/pack.py first`);
  process.exit(1);
}

const unescape = (text) => text.replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
const attr = (tag, name) => {
  const hit = tag.match(new RegExp(`\\s${name}="([^"]*)"`));
  return hit ? unescape(hit[1]) : undefined;
};

function listPages(folder = '') {
  const out = [];
  for (const entry of readdirSync(join(DIST, folder), { withFileTypes: true })) {
    const name = folder ? `${folder}/${entry.name}` : entry.name;
    if (entry.isDirectory()) {
      if (name !== 'v' && name !== 'og') out.push(...listPages(name)); // v/: hashed assets, og/: pictures
    } else if (name.endsWith('.html')) out.push(name);
  }
  return out.sort();
}

function readPage(name) {
  const html = readFileSync(join(DIST, name), 'utf8');
  const head = (html.match(/<head>([\s\S]*?)<\/head>/) || [, ''])[1];
  const metas = {};
  for (const tag of head.match(/<meta\s[^>]*>/g) || []) {
    const key = attr(tag, 'name') || attr(tag, 'property');
    if (key && !(key in metas)) metas[key] = attr(tag, 'content') ?? '';
  }
  const links = (head.match(/<link\s[^>]*>/g) || []).map((tag) => ({ rel: attr(tag, 'rel'), hreflang: attr(tag, 'hreflang'), href: attr(tag, 'href') }));
  const title = (head.match(/<title>([\s\S]*?)<\/title>/) || [, ''])[1].trim();
  return {
    name,
    html,
    lang: (html.match(/<html lang="([a-z-]+)"/) || [])[1],
    title: unescape(title),
    metas,
    canonicals: links.filter((link) => link.rel === 'canonical').map((link) => link.href),
    alternates: links.filter((link) => link.rel === 'alternate' && link.hreflang),
    jsonLd: [...head.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)].map((hit) => hit[1]),
    jsonLdAnywhere: (html.match(/application\/ld\+json/g) || []).length,
  };
}

// address of the site -> file of the package (undefined when it is not ours or does not exist)
function fileOf(url) {
  if (typeof url !== 'string' || !(url === SITE_URL || url.startsWith(SITE_URL + '/'))) return undefined;
  const path = url.slice(SITE_URL.length + 1).replace(/[?#].*$/, '');
  const tries = path === '' || path.endsWith('/') ? [path + 'index.html'] : [path, path + '.html'];
  return tries.find((file) => existsSync(join(DIST, file)));
}

function pngSize(file) {
  const bytes = readFileSync(file);
  return bytes.length > 24 && bytes.toString('latin1', 1, 4) === 'PNG' ? [bytes.readUInt32BE(16), bytes.readUInt32BE(20)] : undefined;
}

const pages = listPages().map(readPage);
const byName = new Map(pages.map((page) => [page.name, page]));
const listed = pages.filter((page) => !UTILITY.test(page.name));
const utility = pages.filter((page) => UTILITY.test(page.name));

for (const page of pages) {
  const robots = (page.metas.robots || '').toLowerCase();
  if (!page.title) fail(page.name, 'no <title>');
  if (!page.metas.description) fail(page.name, 'no meta description');
  if (!page.lang) fail(page.name, 'no <html lang>');
  if (page.html.includes(PLACEHOLDER)) fail(page.name, 'a [DOMAIN] placeholder is left');
  if (!INDEXABLE && !(robots.includes('noindex') && robots.includes('nofollow'))) {
    fail(page.name, `SITE_INDEXABLE=false but meta robots is "${page.metas.robots ?? 'missing'}" (wants noindex,nofollow)`);
  }
  if (INDEXABLE && !UTILITY.test(page.name) && robots.includes('noindex')) fail(page.name, 'SITE_INDEXABLE=true but the page says noindex');
  if (UTILITY.test(page.name) && !robots.includes('noindex')) fail(page.name, 'a 404 or waiting list page must always say noindex');
}

for (const page of utility) {
  if (page.jsonLdAnywhere) fail(page.name, 'JSON-LD belongs to the home pages only');
}

for (const page of listed) {
  const { name, metas } = page;
  // canonical: one, ours, and it is this very page
  if (page.canonicals.length !== 1) fail(name, `wants one canonical, has ${page.canonicals.length}`);
  else if (fileOf(page.canonicals[0]) !== name) fail(name, `canonical ${page.canonicals[0]} is not this page under ${SITE_URL}`);
  const own = page.canonicals[0];

  // hreflang: its own language and x-default, every target exists, every target links back
  const langs = page.alternates.map((link) => link.hreflang);
  for (const wanted of [page.lang, 'x-default']) {
    if (wanted && !langs.includes(wanted)) fail(name, `no hreflang ${wanted}`);
  }
  if (new Set(langs).size !== langs.length) fail(name, 'the same hreflang twice');
  if (HOME.test(name)) {
    for (const wanted of Object.keys(LOCALES)) if (!langs.includes(wanted)) fail(name, `no hreflang ${wanted}`);
  }
  for (const link of page.alternates) {
    const target = fileOf(link.href);
    if (!target) {
      fail(name, `hreflang ${link.hreflang} points to ${link.href}, which is not a page of the package`);
      continue;
    }
    const other = byName.get(target);
    if (link.hreflang === page.lang && target !== name) fail(name, `hreflang ${link.hreflang} must point to this page, not to ${target}`);
    if (link.hreflang !== 'x-default' && other.lang !== link.hreflang) fail(name, `hreflang ${link.hreflang} points to ${target}, written in ${other.lang}`);
    if (!other.alternates.some((back) => back.hreflang === page.lang && back.href === own)) {
      fail(name, `hreflang ${link.hreflang} -> ${target} is not mutual (${target} has no hreflang ${page.lang} back to this page)`);
    }
  }

  // Open Graph and the card of X
  for (const key of ['og:title', 'og:description', 'og:image', 'og:locale', 'og:url', 'twitter:card']) {
    if (!metas[key]) fail(name, `no ${key}`);
  }
  if (metas['og:locale'] && page.lang && metas['og:locale'] !== LOCALES[page.lang]) fail(name, `og:locale ${metas['og:locale']} on a page in ${page.lang}`);
  if (metas['og:url'] && metas['og:url'] !== own) fail(name, `og:url ${metas['og:url']} is not the canonical`);
  if (metas['twitter:card'] && metas['twitter:card'] !== 'summary_large_image') fail(name, `twitter:card is ${metas['twitter:card']}`);
  if (metas['og:image']) {
    const local = metas['og:image'].startsWith(SITE_URL + '/') ? join(DIST, metas['og:image'].slice(SITE_URL.length + 1)) : undefined;
    const size = local && existsSync(local) ? pngSize(local) : undefined;
    if (!size) fail(name, `og:image ${metas['og:image']} is not a png of the package`);
    else if (size[0] !== OG_SIZE[0] || size[1] !== OG_SIZE[1]) fail(name, `og:image is ${size.join('x')}, wants ${OG_SIZE.join('x')}`);
  }

  // JSON-LD: the home pages, and only them
  if (!HOME.test(name)) {
    if (page.jsonLdAnywhere) fail(name, 'JSON-LD belongs to the home pages only');
  } else if (page.jsonLd.length !== 1 || page.jsonLdAnywhere !== 1) {
    fail(name, `wants one JSON-LD block, has ${page.jsonLdAnywhere}`);
  } else {
    let data;
    try {
      data = JSON.parse(page.jsonLd[0]);
    } catch (error) {
      fail(name, `JSON-LD is not valid JSON (${error.message})`);
    }
    if (data) {
      if (data['@type'] !== 'SoftwareApplication' || data.name !== 'Vaultrek') fail(name, 'JSON-LD is not SoftwareApplication "Vaultrek"');
      if (data.operatingSystem !== 'iOS' || !data.applicationCategory) fail(name, 'JSON-LD wants operatingSystem iOS and a category');
      if (data.url !== own) fail(name, `JSON-LD url ${data.url} is not the canonical`);
      if (data.description !== metas.description) fail(name, 'JSON-LD description is not the meta description');
      // the pricing section shows no figure: a price here would be invented
      if ('offers' in data || /"price/.test(page.jsonLd[0])) fail(name, 'JSON-LD names a price, the page shows none');
    }
  }
}

// sitemap.xml: exactly the indexable pages
const sitemapPath = join(DIST, 'sitemap.xml');
const sitemap = existsSync(sitemapPath) ? readFileSync(sitemapPath, 'utf8') : '';
if (!sitemap) fail('sitemap.xml', 'missing');
const locs = [...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map((hit) => unescape(hit[1]));
const canonicalSet = new Set(listed.map((page) => page.canonicals[0]).filter(Boolean));
for (const loc of locs) {
  if (!fileOf(loc)) fail('sitemap.xml', `${loc} is not a page of the package`);
  else if (!canonicalSet.has(loc)) fail('sitemap.xml', `${loc} is not the canonical of an indexable page`);
}
for (const page of listed) {
  if (page.canonicals[0] && !locs.includes(page.canonicals[0])) fail('sitemap.xml', `does not list ${page.name} (${page.canonicals[0]})`);
}
if (new Set(locs).size !== locs.length) fail('sitemap.xml', 'the same address twice');
for (const hit of sitemap.matchAll(/<xhtml:link[^>]*href="([^"]+)"/g)) {
  if (!fileOf(unescape(hit[1]))) fail('sitemap.xml', `alternate ${hit[1]} is not a page of the package`);
}
if (sitemap.includes('[DOMAIN]')) fail('sitemap.xml', 'a [DOMAIN] placeholder is left');

// robots.txt: closed for the preview, open with the sitemap for the real site
const robotsPath = join(DIST, 'robots.txt');
const robotsTxt = existsSync(robotsPath) ? readFileSync(robotsPath, 'utf8') : '';
const closed = /^Disallow:\s*\/\s*$/m.test(robotsTxt);
if (!robotsTxt) fail('robots.txt', 'missing');
else if (!INDEXABLE && !closed) fail('robots.txt', 'SITE_INDEXABLE=false but there is no "Disallow: /"');
else if (INDEXABLE && closed) fail('robots.txt', 'SITE_INDEXABLE=true but it says "Disallow: /"');
else if (INDEXABLE && !robotsTxt.includes(`Sitemap: ${SITE_URL}/sitemap.xml`)) fail('robots.txt', `no "Sitemap: ${SITE_URL}/sitemap.xml"`);

const noindexCount = pages.filter((page) => (page.metas.robots || '').toLowerCase().includes('noindex')).length;
const summary = `${listed.length} indexable pages + ${utility.length} utility pages, sitemap ${locs.length} addresses, `
  + `SITE_URL=${SITE_URL} SITE_INDEXABLE=${INDEXABLE}, noindex on ${noindexCount}/${pages.length} pages, robots.txt ${closed ? 'Disallow: /' : 'Allow: /'}`;
if (failures.length) {
  for (const line of failures) console.log(`  FAIL ${line}`);
  console.log(`check-seo FAIL (${failures.length}): ${summary}`);
  process.exit(1);
}
console.log(`check-seo OK: ${summary}`);
