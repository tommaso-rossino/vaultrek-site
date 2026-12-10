#!/usr/bin/env node
// Automatic site gate (T27). Node only, no dependency. Reads the site folder (the source, not dist/) and
// exits 1 with a clear message when one of these six rules is broken:
//   a. weight: a page or the whole site is over the budget of the mobile or the desktop profile
//      (HTML + CSS + JS in brotli, images and fonts raw, clips raw);
//   b. external requests: a stylesheet, script, font, image, fetch... that points to another domain;
//   c. meta tags: title, description, og:title, og:description, og:image, twitter:card, app icon;
//   d. links: an internal link or an asset (src, href, srcset, url()) that points to a missing file;
//   e. motion: animation without prefers-reduced-motion and without the low-power fallback;
//   f. accessibility: an <img> without alt, a button or link without an accessible name.
// Usage: node scripts/check-sito.mjs [--dir=<site folder>]
// A file `check-sito.config.json` in the site folder overrides the defaults below (budgets in KB, allowedExternal).
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { brotliCompressSync } from 'node:zlib';
import { dirname, extname, join, posix, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const arg = (name) => {
  const hit = process.argv.slice(2).find((a) => a.startsWith(`--${name}=`));
  return hit ? hit.slice(name.length + 3) : undefined;
};
const ROOT = resolve(arg('dir') || join(dirname(fileURLToPath(import.meta.url)), '..'));

// Budgets in KB. `code` = HTML + CSS + JS of one page (brotli, as Cloudflare serves it); images and fonts are
// raw bytes; clips = video and audio files. Images are an upper bound (every file a page can load: both themes,
// stills, every size of a photo): the home counts about 1130 KB where PESO.md measures 612 KB for one real visit;
// the exact gate stays in tools/peso.sh (photos <= 650 KB). Mobile is the strict profile: the home of PESO.md (T1585) is
// about 115 KB of code and 612 KB of photos, so the budgets leave a margin of about 30 %.
const DEFAULTS = {
  budgets: {
    mobile: { pageCode: 150, pageImages: 1300, pageClips: 0, pageFonts: 150, totalSite: 2200 },
    desktop: { pageCode: 250, pageImages: 2000, pageClips: 4000, pageFonts: 250, totalSite: 4000 },
  },
  allowedExternal: [], // hosts that may be requested by the page (none today: no CDN, no analytics, no web font)
  minIconSize: 180, // apple-touch-icon, in pixels
};
const config = (() => {
  const file = join(ROOT, 'check-sito.config.json');
  const own = existsSync(file) ? JSON.parse(readFileSync(file, 'utf8')) : {};
  const budgets = {};
  for (const p of ['mobile', 'desktop']) budgets[p] = { ...DEFAULTS.budgets[p], ...(own.budgets?.[p] || {}) };
  return { ...DEFAULTS, ...own, budgets };
})();

// publish-preview: generated drafts of the legal pages (build-legal.py --publish), without their assets and never deployed.
const SKIP_DIRS = new Set(['dist', 'publish-preview', 'prove', 'tools', 'scripts', 'node_modules', 'design', 'build', 'lang', '.git', 'og', 'parked']);
const IMAGE = new Set(['.png', '.jpg', '.jpeg', '.webp', '.gif', '.svg', '.avif', '.ico']);
const FONT = new Set(['.woff2', '.woff', '.ttf', '.otf']);
const CLIP = new Set(['.mp4', '.webm', '.mov', '.m4v', '.mp3', '.m4a', '.wav']);

const failures = [];
const fail = (rule, where, what) => failures.push({ rule, where, what });
const kb = (n) => `${(n / 1024).toFixed(1)} KB`;
const read = (file) => readFileSync(file, 'utf8');

function listPages(folder = '') {
  const out = [];
  for (const entry of readdirSync(join(ROOT, folder), { withFileTypes: true })) {
    const rel = folder ? `${folder}/${entry.name}` : entry.name;
    if (entry.isDirectory()) {
      if (!SKIP_DIRS.has(entry.name) && !entry.name.startsWith('.')) out.push(...listPages(rel));
    } else if (entry.name.endsWith('.html')) out.push(rel);
  }
  return out.sort();
}

const isExternal = (url) => /^(?:[a-z][a-z0-9+.-]*:)?\/\//i.test(url) && !/^data:/i.test(url);
const isSkippable = (url) => !url || /^(?:#|mailto:|tel:|sms:|javascript:|data:|blob:|about:)/i.test(url) || url.includes('[DOMAIN]');

// url as written in `fromFile` (a path relative to ROOT) -> path relative to ROOT, or null for pure anchors
function resolveLocal(url, fromFile) {
  const clean = decodeURI(url.split('#')[0].split('?')[0]);
  if (!clean) return null;
  if (clean.startsWith('/')) return posix.normalize(clean.slice(1)) || 'index.html';
  return posix.normalize(posix.join(posix.dirname(fromFile), clean));
}
function existsLocal(rel) {
  const full = join(ROOT, rel);
  if (!existsSync(full)) return false;
  if (statSync(full).isDirectory()) return existsSync(join(full, 'index.html'));
  return true;
}

const stripComments = (html) => html.replace(/<!--[\s\S]*?-->/g, '');
const attr = (tag, name) => {
  const hit = tag.match(new RegExp(`\\s${name}\\s*=\\s*(?:"([^"]*)"|'([^']*)'|([^\\s>]+))`, 'i'));
  return hit ? (hit[1] ?? hit[2] ?? hit[3]) : undefined;
};
const hasAttr = (tag, name) => new RegExp(`\\s${name}(?:\\s|=|>|/|$)`, 'i').test(tag);

// ---- page parsing ------------------------------------------------------------------------------
function parsePage(page) {
  const html = stripComments(read(join(ROOT, page)));
  const refs = []; // {url, kind: html|css|js|asset|link|meta, via}
  const inlineJs = [];
  const inlineCss = [];
  for (const m of html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)) {
    const type = attr(m[1], 'type') || '';
    const src = attr(m[1], 'src') || attr(m[1], 'data-src');
    if (src !== undefined) refs.push({ url: src, kind: 'js', via: '<script>' });
    else if (!/json|template|importmap/i.test(type)) inlineJs.push(m[2]);
  }
  const body = html.replace(/<script\b[\s\S]*?<\/script>/gi, '');
  for (const m of body.matchAll(/<style\b[^>]*>([\s\S]*?)<\/style>/gi)) inlineCss.push(m[1]);
  for (const m of body.matchAll(/<link\b[^>]*>/gi)) {
    const href = attr(m[0], 'href');
    if (href === undefined) continue;
    const rel = (attr(m[0], 'rel') || '').toLowerCase();
    if (/\bstylesheet\b/.test(rel)) refs.push({ url: href, kind: 'css', via: '<link stylesheet>' });
    else if (/\b(preload|prefetch|modulepreload)\b/.test(rel)) {
      const as = (attr(m[0], 'as') || '').toLowerCase();
      refs.push({ url: href, kind: as === 'style' ? 'css' : as === 'script' ? 'js' : 'asset', via: `<link ${rel}>` });
    } else if (/\b(icon|apple-touch-icon|manifest|mask-icon)\b/.test(rel)) refs.push({ url: href, kind: 'asset', via: `<link ${rel}>` });
    else if (/\b(preconnect|dns-prefetch)\b/.test(rel)) refs.push({ url: href, kind: 'preconnect', via: `<link ${rel}>` });
  }
  for (const m of body.matchAll(/<(img|source|video|audio|track|iframe|embed|input)\b[^>]*>/gi)) {
    for (const name of ['src', 'poster']) {
      const v = attr(m[0], name);
      if (v !== undefined) refs.push({ url: v, kind: m[1].toLowerCase() === 'iframe' ? 'frame' : 'asset', via: `<${m[1].toLowerCase()} ${name}>` });
    }
    const srcset = attr(m[0], 'srcset');
    if (srcset) for (const part of srcset.split(',')) {
      const u = part.trim().split(/\s+/)[0];
      if (u) refs.push({ url: u, kind: 'asset', via: `<${m[1].toLowerCase()} srcset>` });
    }
  }
  for (const m of body.matchAll(/<a\b[^>]*>/gi)) {
    const href = attr(m[0], 'href');
    if (href !== undefined) refs.push({ url: href, kind: 'link', via: '<a href>' });
  }
  for (const m of body.matchAll(/<form\b[^>]*>/gi)) {
    const action = attr(m[0], 'action');
    if (action) refs.push({ url: action, kind: 'link', via: '<form action>', request: true });
  }
  for (const m of body.matchAll(/<meta\b[^>]*>/gi)) {
    if ((attr(m[0], 'http-equiv') || '').toLowerCase() === 'refresh') {
      const to = (attr(m[0], 'content') || '').match(/url=(.+)$/i);
      if (to) refs.push({ url: to[1].trim(), kind: 'link', via: '<meta refresh>', request: true });
    }
  }
  for (const css of inlineCss) refs.push(...cssRefs(css, 'inline <style>'));
  for (const m of body.matchAll(/\sstyle\s*=\s*"([^"]*)"/gi)) refs.push(...cssRefs(m[1], 'style=""'));
  return { page, html, body, refs, inlineJs, inlineCss };
}

function cssRefs(css, via) {
  const out = [];
  const bare = css.replace(/\/\*[\s\S]*?\*\//g, '');
  for (const m of bare.matchAll(/url\(\s*(?:"([^"]*)"|'([^']*)'|([^)\s]*))\s*\)/gi)) {
    const url = m[1] ?? m[2] ?? m[3];
    if (url) out.push({ url, kind: 'asset', via: `${via} url()` });
  }
  for (const m of bare.matchAll(/@import\s+(?:url\(\s*)?(?:"([^"]*)"|'([^']*)')/gi)) out.push({ url: m[1] ?? m[2], kind: 'css', via: `${via} @import` });
  return out;
}

// ---- main walk ---------------------------------------------------------------------------------
const files = new Map(); // rel path -> {kind, size, brotli}
function fileInfo(rel) {
  if (files.has(rel)) return files.get(rel);
  const ext = extname(rel).toLowerCase();
  const kind = ext === '.css' ? 'css' : ext === '.js' || ext === '.mjs' ? 'js' : ext === '.html' ? 'html' : IMAGE.has(ext) ? 'image' : FONT.has(ext) ? 'font' : CLIP.has(ext) ? 'clip' : 'other';
  const buf = readFileSync(join(ROOT, rel));
  const info = { rel, kind, size: buf.length, brotli: kind === 'css' || kind === 'js' || kind === 'html' || ext === '.svg' ? brotliCompressSync(buf).length : buf.length, text: kind === 'css' || kind === 'js' ? buf.toString('utf8') : '' };
  files.set(rel, info);
  return info;
}

const pages = listPages();
if (!pages.length) {
  console.log(`check-sito FAIL: no .html page found in ${ROOT}`);
  process.exit(1);
}
const isVendor = (rel) => /(^|\/)vendor\//.test(rel);
const pageReports = [];
const used = new Set();

for (const page of pages) {
  const parsed = parsePage(page);
  const closure = new Set([page]); // files the page loads
  const queue = [];
  const visit = (ref, from) => {
    if (isSkippable(ref.url)) return;
    if (isExternal(ref.url)) {
      if (ref.kind !== 'link' || ref.request) externalRequest(page, ref.url, `${from} ${ref.via}`);
      return;
    }
    const rel = resolveLocal(ref.url, from);
    if (rel === null) return;
    if (!existsLocal(rel)) {
      fail('d', page, `${ref.via} "${ref.url}" points to a file that does not exist (${from === page ? '' : `in ${from}: `}${rel})`);
      return;
    }
    if (ref.kind === 'link') {
      if (rel.endsWith('.html') || !extname(rel)) used.add(rel);
      return;
    }
    if (statSync(join(ROOT, rel)).isDirectory()) return;
    if (closure.has(rel)) return;
    closure.add(rel);
    if (/\.(css|js|mjs)$/i.test(rel)) queue.push(rel);
  };
  for (const ref of parsed.refs) visit(ref, page);
  for (let i = 0; i < queue.length; i++) {
    const rel = queue[i];
    const info = fileInfo(rel);
    if (info.kind === 'css') for (const ref of cssRefs(info.text, rel)) visit(ref, rel);
    else if (info.kind === 'js' && !isVendor(rel)) {
      // assets named in our own scripts (photos built at run time): a literal that exists is loaded, one that does not is ignored
      for (const m of info.text.matchAll(/["'`]([\w@./-]+\.(?:webp|png|jpe?g|gif|svg|avif|woff2?|mp4|webm|mov))["'`]/gi)) {
        const found = [resolveLocal(m[1], page), resolveLocal(m[1], rel)].find((c) => c && existsLocal(c) && statSync(join(ROOT, c)).isFile());
        if (found && !closure.has(found)) closure.add(found);
      }
      // a folder or a name prefix that the script completes at run time ('img/clip/' + 'g' + n + '.webp'): every file that starts like that is loaded
      for (const m of info.text.matchAll(/["'`]((?:[\w.-]+\/)+[\w.-]*)["'`]/g)) {
        if (/\.\w+$/.test(m[1]) || !/^(?:img|images|fonts|media|video|clips)\b/.test(m[1])) continue;
        const dir = m[1].slice(0, m[1].lastIndexOf('/') + 1);
        const prefix = m[1].slice(dir.length);
        if (!existsSync(join(ROOT, dir)) || !statSync(join(ROOT, dir)).isDirectory()) continue;
        for (const name of readdirSync(join(ROOT, dir))) {
          const rel = dir + name;
          const ext = extname(name).toLowerCase();
          if (name.startsWith(prefix) && (IMAGE.has(ext) || FONT.has(ext) || CLIP.has(ext)) && statSync(join(ROOT, rel)).isFile()) closure.add(rel);
        }
      }
    }
  }
  // inline <img> lists of a page that are written as plain text in own scripts are covered above
  pageReports.push({ page, parsed, closure: [...closure].map((rel) => (rel === page ? { rel, kind: 'html', size: Buffer.byteLength(parsed.html), brotli: brotliCompressSync(Buffer.from(parsed.html)).length, text: '' } : fileInfo(rel))) });
}

function externalRequest(page, url, where) {
  let host = url;
  try { host = new URL(url.startsWith('//') ? `https:${url}` : url).host; } catch { /* keep the raw text */ }
  if (config.allowedExternal.includes(host)) return;
  fail('b', page, `${where} requests ${url} (external domain ${host}): host everything on the site or add the host to allowedExternal`);
}

// ---- (b) external requests inside our own CSS and JS --------------------------------------------
const ownTexts = new Map();
for (const { page, closure } of pageReports) for (const f of closure) if ((f.kind === 'css' || f.kind === 'js') && !isVendor(f.rel)) ownTexts.set(f.rel, { page, text: f.text });
const SAFE_HOSTS = /^https?:\/\/(?:www\.w3\.org|schema\.org|www\.schema\.org)\b/i;
for (const [rel, { page, text }] of ownTexts) {
  const code = rel.endsWith('.css') ? text.replace(/\/\*[\s\S]*?\*\//g, '') : text.replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|[^:"'`\\])\/\/[^\n]*/g, '$1');
  for (const m of code.matchAll(/(?:["'`(]\s*)((?:https?:)?\/\/[\w.-]+\.[a-z]{2,}[^\s"'`)]*)/gi)) {
    if (SAFE_HOSTS.test(m[1])) continue;
    // a plain link in the text of the page (an <a href>) is not a request: only calls and resources count
    const before = code.slice(Math.max(0, (m.index ?? 0) - 60), m.index ?? 0);
    if (rel.endsWith('.js') && !/(fetch|open|import|importScripts|sendBeacon|WebSocket|EventSource|\.src|\.href|Image|loadScript|script)\s*\(?\s*[,=]?\s*$/i.test(before) && !/src\s*[:=]\s*$/i.test(before)) continue;
    externalRequest(page, m[1], rel);
  }
}

// ---- (c) meta tags ------------------------------------------------------------------------------
for (const { page, parsed } of pageReports) {
  const head = parsed.html.split(/<\/head>/i)[0];
  const metas = [...head.matchAll(/<meta\b[^>]*>/gi)].map((m) => m[0]);
  const meta = (key, value) => {
    const hit = metas.find((t) => (attr(t, key) || '').toLowerCase() === value.toLowerCase());
    return hit ? attr(hit, 'content') : undefined;
  };
  const noindex = /noindex/i.test(meta('name', 'robots') || '');
  const missing = [];
  const title = (head.match(/<title>([\s\S]*?)<\/title>/i) || [])[1];
  if (!title || !title.trim()) missing.push('<title>');
  if (!(meta('name', 'description') || '').trim()) missing.push('meta description');
  if (!noindex) { // pages that are shared (not noindex) need the social preview too
    if (!(meta('property', 'og:title') || '').trim()) missing.push('og:title');
    if (!(meta('property', 'og:description') || '').trim()) missing.push('og:description');
    const ogImage = (meta('property', 'og:image') || '').trim();
    if (!ogImage) missing.push('og:image');
    else {
      const path = ogImage.replace(/^(?:https?:)?\/\/[^/]+/, '');
      if (!path || !existsLocal(resolveLocal(path.startsWith('/') ? path : `/${path}`, page))) missing.push(`og:image file (${ogImage} does not exist in the site)`);
    }
    if (!(meta('name', 'twitter:card') || '').trim()) missing.push('twitter:card');
  }
  const icons = [...head.matchAll(/<link\b[^>]*>/gi)].map((m) => m[0]).filter((t) => /\bicon\b/i.test(attr(t, 'rel') || ''));
  if (!icons.length) missing.push('icon (<link rel="icon">)');
  const touch = icons.find((t) => /apple-touch-icon/i.test(attr(t, 'rel') || ''));
  if (!touch) missing.push('apple-touch-icon (the app icon)');
  else {
    const rel = resolveLocal(attr(touch, 'href') || '', page);
    if (rel && existsLocal(rel) && rel.endsWith('.png')) {
      const buf = readFileSync(join(ROOT, rel));
      const w = buf.length > 24 && buf.toString('latin1', 1, 4) === 'PNG' ? buf.readUInt32BE(16) : 0;
      if (w && w < config.minIconSize) missing.push(`apple-touch-icon is ${w}px wide, at least ${config.minIconSize}px needed`);
    }
  }
  if (missing.length) fail('c', page, `missing in <head>: ${missing.join(', ')}`);
}

// ---- (d) internal anchors -----------------------------------------------------------------------
for (const { page, parsed } of pageReports) {
  const ids = new Set([...parsed.body.matchAll(/\sid\s*=\s*(?:"([^"]*)"|'([^']*)')/gi)].map((m) => m[1] ?? m[2]));
  for (const m of parsed.body.matchAll(/<a\b[^>]*>/gi)) {
    const href = attr(m[0], 'href');
    if (href && href.startsWith('#') && href.length > 1 && !ids.has(decodeURIComponent(href.slice(1)))) fail('d', page, `<a href> "${href}" points to an id that does not exist on the page`);
  }
}

// ---- (e) reduced motion -------------------------------------------------------------------------
const ANIM_CSS = /@keyframes|(?:^|[\s;{])animation(?:-name)?\s*:|(?:^|[\s;{])transition\s*:|scroll-behavior\s*:\s*smooth/;
const ANIM_JS = /\bgsap\b|ScrollTrigger|requestAnimationFrame|\.animate\s*\(|\bLenis\b|IntersectionObserver\s*\(/;
const REDUCED = /prefers-reduced-motion/;
const LOW_POWER = /low.?power|power.?sav|save-?data|battery|risparmio energia|energy.?sav/i;
for (const { page, parsed, closure } of pageReports) {
  const css = [...closure.filter((f) => f.kind === 'css').map((f) => f.text), ...parsed.inlineCss].join('\n');
  const js = [...closure.filter((f) => f.kind === 'js' && !isVendor(f.rel)).map((f) => f.text), ...parsed.inlineJs].join('\n');
  const animatesCss = ANIM_CSS.test(css);
  const animatesJs = ANIM_JS.test(js);
  if (!animatesCss && !animatesJs) continue;
  const where = [animatesCss && 'CSS', animatesJs && 'JS'].filter(Boolean).join(' and ');
  if (!REDUCED.test(css) && !REDUCED.test(js)) fail('e', page, `${where} animate but nothing handles prefers-reduced-motion (add @media (prefers-reduced-motion: reduce) or matchMedia)`);
  if (animatesJs && !LOW_POWER.test(css) && !LOW_POWER.test(js)) fail('e', page, `JS animates but there is no low-power fallback ("Risparmio energia": Low Power Mode / Save-Data / #lowpower still page)`);
}

// ---- (f) accessibility --------------------------------------------------------------------------
for (const { page, parsed } of pageReports) {
  const body = parsed.body.replace(/<style\b[\s\S]*?<\/style>/gi, '');
  for (const m of body.matchAll(/<img\b[^>]*>/gi)) {
    if (!hasAttr(m[0], 'alt')) fail('f', page, `<img> without alt: ${m[0].slice(0, 90)}`);
  }
  for (const m of body.matchAll(/<(a|button)\b([^>]*)>([\s\S]*?)<\/\1>/gi)) {
    const tag = m[1].toLowerCase();
    const open = `<${tag}${m[2]}>`;
    if (tag === 'a' && !hasAttr(open, 'href')) continue; // an anchor without href is not a link
    if (/aria-hidden\s*=\s*"true"/i.test(open) || /\shidden(?:\s|=|>|$)/i.test(open)) continue;
    if ((attr(open, 'aria-label') || '').trim() || (attr(open, 'aria-labelledby') || '').trim() || (attr(open, 'title') || '').trim()) continue;
    const inner = m[3];
    const imgAlt = [...inner.matchAll(/<img\b[^>]*>/gi)].some((i) => (attr(i[0], 'alt') || '').trim());
    const svgName = /<svg\b[^>]*aria-label\s*=\s*"[^"]+"|<title>[^<]+<\/title>/i.test(inner);
    const text = inner.replace(/<[^>]*>/g, '').replace(/&nbsp;|&#160;/g, ' ').replace(/&[a-z#0-9]+;/gi, 'x').trim();
    if (!text && !imgAlt && !svgName) fail('f', page, `<${tag}> without accessible text: ${open.slice(0, 90)}`);
  }
}

// ---- (a) weight ---------------------------------------------------------------------------------
const byKind = (closure, kinds, field) => closure.filter((f) => kinds.includes(f.kind)).reduce((n, f) => n + f[field], 0);
const rows = [];
const allFiles = new Map();
for (const { closure } of pageReports) for (const f of closure) allFiles.set(f.rel, f);
for (const profile of ['mobile', 'desktop']) {
  const b = config.budgets[profile];
  for (const { page, closure } of pageReports) {
    const checks = [
      ['code (HTML+CSS+JS brotli)', byKind(closure, ['html', 'css', 'js'], 'brotli'), b.pageCode],
      ['images', byKind(closure, ['image'], 'size'), b.pageImages],
      ['fonts', byKind(closure, ['font'], 'size'), b.pageFonts],
      ['clips', byKind(closure, ['clip'], 'size'), b.pageClips],
    ];
    for (const [label, value, limitKb] of checks) {
      const over = value > limitKb * 1024;
      rows.push({ profile, page, label, value, limitKb, over });
      if (over) fail('a', page, `${profile}: ${label} ${kb(value)} is over the budget of ${limitKb} KB`);
    }
  }
  const total = [...allFiles.values()].reduce((n, f) => n + (f.kind === 'html' || f.kind === 'css' || f.kind === 'js' ? f.brotli : f.size), 0);
  rows.push({ profile, page: '(whole site)', label: 'all files', value: total, limitKb: b.totalSite, over: total > b.totalSite * 1024 });
  if (total > b.totalSite * 1024) fail('a', '(whole site)', `${profile}: all files ${kb(total)} are over the budget of ${b.totalSite} KB`);
}

// ---- report -------------------------------------------------------------------------------------
console.log(`check-sito: ${ROOT}`);
console.log(`${pages.length} pages, ${allFiles.size} files loaded. Weight against the budget (text in brotli, images/fonts/clips raw):`);
for (const profile of ['mobile', 'desktop']) {
  console.log(`\n  ${profile}  (value / budget, KB)`);
  for (const page of [...pages, '(whole site)']) {
    const mine = rows.filter((x) => x.profile === profile && x.page === page && (x.value > 0 || x.page === '(whole site)'));
    const cells = mine.map((r) => `${r.over ? 'OVER ' : ''}${r.label.split(' ')[0]} ${(r.value / 1024).toFixed(1)}/${r.limitKb}`);
    console.log(`    ${page.padEnd(28)} ${cells.join('  ')}`);
  }
}
if (failures.length) {
  console.log(`\ncheck-sito FAIL: ${failures.length} problem${failures.length === 1 ? '' : 's'}`);
  for (const f of failures) console.log(`  [${f.rule}] ${f.where}: ${f.what}`);
  process.exit(1);
}
console.log('\ncheck-sito OK: weight, external requests, meta tags, links, reduced motion and accessibility are all fine.');
