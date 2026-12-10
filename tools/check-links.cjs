#!/usr/bin/env node
// Link check of sito-web/, offline (no network). Run through check-links.sh. Exit 1 if any link is broken.
// Three languages (T1455): the home pages are index.html, it/index.html and es/index.html; a link is read from the
// folder of its page, and a folder address (it/, ../) means the index.html inside it.
'use strict';
const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..');
const HOMES = { en: 'index.html', it: 'it/index.html', es: 'es/index.html' };
const LEGAL = ['support.html', 'privacy.html', 'terms.html', 'delete-data.html', 'licenses.html'];
// 404.html (T1472) is served by Cloudflare Pages for any missing address, at any depth: checked like a page, plus its own rules below.
const NOT_FOUND = '404.html';
// Waiting list landing pages (T1479, written by tools/build-waitlist.py): one per outcome, in the three languages.
const WAITLIST = ['confirmed', 'already-confirmed', 'link-expired', 'unsubscribed', 'unsubscribe-failed']
  .flatMap((name) => ['', 'it/', 'es/'].map((folder) => `${folder}${name}.html`));
// invite.html (T1487) is served at /invite/<token>: its own rules below.
const INVITE = 'invite.html';
const PAGES = [...Object.values(HOMES), ...LEGAL, NOT_FOUND, INVITE, ...WAITLIST];
const SECTIONS = ['hero', 'girato', 'story', 'ultra', 'ai', 'day', 'cine', 'pricing', 'faq', 'calendar', 'download'];
const read = (f) => fs.readFileSync(path.join(ROOT, f), 'utf8');
const exists = (f) => fs.existsSync(path.join(ROOT, f));
const isDir = (f) => exists(f) && fs.statSync(path.join(ROOT, f)).isDirectory();
let failed = 0;
const fail = (msg) => { failed++; console.log('  FAIL  ' + msg); };

let checked = 0, external = 0, placeholders = 0;
const ids = (f) => new Set([...read(f).matchAll(/\bid="([^"]+)"/g)].map((m) => m[1]));
const cssFiles = new Set();
// File a local address of `page` points to, or null when it leaves the site folder.
const resolve = (page, file) => {
  // an address that starts with "/" is read from the site root, wherever the page is
  let target = file === '' ? page : file.startsWith('/') ? path.posix.normalize(file.slice(1)) : path.posix.normalize(path.posix.join(path.posix.dirname(page), file));
  if (target.startsWith('..')) return null;
  if (target === '.' || target === './') target = '';
  if (target === '' || isDir(target)) target = path.posix.join(target, 'index.html');
  return target;
};

for (const page of PAGES) {
  if (!exists(page)) { fail(`${page} is missing`); continue; }
  const html = read(page).replace(/<!--[\s\S]*?-->/g, ''); // notes for the developer are not links
  const urls = new Set([...html.matchAll(/\b(?:href|src|poster)="([^"]*)"|(?:property="og:image"|name="twitter:image") content="([^"]*)"/g)]
    .map((m) => m[1] ?? m[2]));
  for (const url of urls) {
    if (/^https?:/.test(url)) {
      external++;
      console.log(`  external (not fetched)  ${page} -> ${url}`);
      // Our own placeholder domain: the file it points to must already be in the folder.
      const own = url.match(/^https:\/\/\[DOMAIN\]\/(.*)$/);
      if (own) {
        const file = own[1] === '' || own[1].endsWith('/') ? own[1] + 'index.html' : own[1];
        checked++;
        if (!exists(file)) fail(`${page} -> ${url} (no file ${file})`);
      }
      continue;
    }
    if (/^(mailto|tel):/.test(url)) {
      if (url.includes('[')) { placeholders++; console.log(`  placeholder  ${page} -> ${url}`); }
      continue;
    }
    if (/^(data|javascript):/.test(url)) continue;
    checked++;
    if (url === '') { fail(`${page} -> empty link`); continue; }
    const [file, anchor] = url.split('#');
    const target = resolve(page, file);
    if (target === null || !exists(target)) { fail(`${page} -> ${url} (no file ${target})`); continue; }
    if (target.endsWith('.css')) cssFiles.add(target);
    if (anchor !== undefined && anchor !== '' && !ids(target).has(anchor)) fail(`${page} -> ${url} (no id="${anchor}" in ${target})`);
  }
  // No third-party host may be loaded by a page (fonts and libraries are served from our site).
  // rel=canonical and rel=alternate (hreflang) are addresses of our own pages, not downloads.
  for (const m of html.matchAll(/<(?:script|link|img|video|source|iframe)\b[^>]*\b(?:src|href)="(https?:[^"]*)"/g)) {
    if (!/rel="(?:canonical|alternate)"/.test(m[0])) fail(`${page} loads an external resource: ${m[1]}`);
  }
}

for (const css of cssFiles) {
  for (const m of read(css).matchAll(/url\(["']?([^)"']+)/g)) {
    if (/^(data:|#)/.test(m[1])) continue;
    if (/^https?:/.test(m[1])) { fail(`${css} loads an external resource: ${m[1]}`); continue; }
    checked++;
    const target = path.join(path.dirname(css), m[1]);
    if (!exists(target)) fail(`${css} -> ${m[1]} (no file ${target})`);
  }
}

// Credits & licenses (T1574): linked from the footer of every page, listed in the sitemap, and its generated tables up to date.
for (const page of PAGES) {
  if (!exists(page)) continue;
  const foot = (read(page).match(/<nav class="flinks"[^>]*>([\s\S]*?)<\/nav>/) || [])[1] || '';
  if (!/href="(?:\/|\.\.\/)?licenses\.html"/.test(foot)) fail(`${page} footer has no link to licenses.html`);
}
if (exists('sitemap.xml') && !read('sitemap.xml').includes('https://[DOMAIN]/licenses.html')) fail('sitemap.xml does not list licenses.html');
{
  const res = require('child_process').spawnSync(process.execPath, [path.join(__dirname, 'make-licenses.mjs'), '--check'], { encoding: 'utf8' });
  console.log('  ' + (res.stdout || '').trim().split('\n').join('\n  '));
  if (res.status !== 0) fail('licenses.html: tools/make-licenses.mjs --check failed ' + (res.stderr || '').trim());
}

// 404.html: English, out of search engines and of the sitemap, links from the site root only, both buttons, no translation key in sight.
if (exists(NOT_FOUND)) {
  const html = read(NOT_FOUND).replace(/<!--[\s\S]*?-->/g, '');
  if (!/<html lang="en"[ >]/.test(html)) fail(`${NOT_FOUND} has no <html lang="en">`);
  if (!/<meta name="robots" content="[^"]*noindex/.test(html)) fail(`${NOT_FOUND} has no meta robots noindex`);
  if (/rel="canonical"/.test(html)) fail(`${NOT_FOUND} must not have a canonical address`);
  if (exists('sitemap.xml') && /404/.test(read('sitemap.xml'))) fail(`sitemap.xml lists ${NOT_FOUND}`);
  for (const m of html.matchAll(/\b(?:href|src)="([^"]*)"/g)) {
    if (!/^(\/|#|https?:|mailto:)/.test(m[1])) fail(`${NOT_FOUND} -> ${m[1]} (must start with "/": the page is served at any depth)`);
  }
  for (const button of ['<a class="pill lg" href="/">Back to home</a>', '<a class="pill lg line" href="/support.html">Contact support</a>']) {
    if (!html.includes(button)) fail(`${NOT_FOUND} has no button ${button}`);
  }
  if (/data-i18n/.test(html)) fail(`${NOT_FOUND} carries data-i18n attributes (it is English only)`);
  const shown = html.replace(/<(script|style)\b[\s\S]*?<\/\1>/g, ' ').replace(/<[^>]+>/g, ' ');
  const keys = Object.keys(JSON.parse(read('lang/texts.json'))).filter((k) => k.includes('.'));
  for (const key of keys) {
    if (shown.split(/\s+/).includes(key)) fail(`${NOT_FOUND} shows the translation key ${key}`);
  }
  if (/\{\{|\}\}/.test(shown)) fail(`${NOT_FOUND} shows a template mark`);
}

// Brand invite page: never listed, no referrer, links from the site root only, no email address.
if (exists(INVITE)) {
  const html = read(INVITE).replace(/<!--[\s\S]*?-->/g, '');
  if (!html.includes('<meta name="robots" content="noindex,nofollow">')) fail(`${INVITE} has no meta robots noindex,nofollow`);
  if (!html.includes('<meta name="referrer" content="no-referrer">')) fail(`${INVITE} has no meta referrer no-referrer`);
  if (/rel="canonical"/.test(html)) fail(`${INVITE} must not have a canonical address`);
  if (exists('sitemap.xml') && read('sitemap.xml').includes('invite')) fail(`sitemap.xml lists ${INVITE}`);
  if (/mailto:|[\w.+-]+@[\w\[]/.test(html)) fail(`${INVITE} shows an email address`);
  for (const m of html.matchAll(/\b(?:href|src)="([^"]*)"/g)) {
    if (!/^(\/|#)/.test(m[1])) fail(`${INVITE} -> ${m[1]} (must start with "/": the page is served under /invite/)`);
  }
}

// Waiting list pages: its own <html lang>, out of search engines and of the sitemap, links from the site root only,
// the switch opens the same page in the other two languages, and the first button of "link expired" opens the form.
for (const page of WAITLIST) {
  if (!exists(page)) continue;
  const html = read(page).replace(/<!--[\s\S]*?-->/g, '');
  const code = page.includes('/') ? page.split('/')[0] : 'en';
  const name = path.posix.basename(page);
  if (!new RegExp(`<html lang="${code}"[ >]`).test(html)) fail(`${page} has no <html lang="${code}">`);
  if (!/<meta name="robots" content="[^"]*noindex/.test(html)) fail(`${page} has no meta robots noindex`);
  if (/rel="canonical"/.test(html)) fail(`${page} must not have a canonical address`);
  if (exists('sitemap.xml') && read('sitemap.xml').includes(name.replace('.html', ''))) fail(`sitemap.xml lists ${name}`);
  for (const m of html.matchAll(/\b(?:href|src)="([^"]*)"/g)) {
    if (!/^(\/|#|https?:|mailto:)/.test(m[1])) fail(`${page} -> ${m[1]} (must start with "/")`);
  }
  const switches = [...html.matchAll(/<nav class="lang"[^>]*>([\s\S]*?)<\/nav>/g)].map((m) => m[1]);
  if (switches.length !== 2) fail(`${page} has ${switches.length} language switches, expected 2 (header and footer)`);
  for (const nav of switches) {
    const links = [...nav.matchAll(/<a href="([^"]*)" hreflang="([a-z]+)"/g)].map((m) => `${m[2]}=${m[1]}`).sort().join(' ');
    const others = Object.keys(HOMES).filter((c) => c !== code).map((c) => `${c}=/${c === 'en' ? '' : c + '/'}${name}`).sort().join(' ');
    if (links !== others || !nav.includes(`<b aria-current="true">${code.toUpperCase()}</b>`)) fail(`${page} language switch is wrong: ${nav}`);
  }
  const home = code === 'en' ? '/' : `/${code}/`;
  if (name === 'link-expired.html' && !html.includes(`<a class="pill lg" href="${home}#download">`)) fail(`${page} first button does not open the form (${home}#download)`);
  if (/\{[a-z_]+\}/.test(html.replace(/<script\b[\s\S]*?<\/script>/g, ''))) fail(`${page} shows a template mark`);
}

// Every language: the 7 sections in the final order, its own <html lang>, canonical, and the hreflang links to all three.
let order = [];
for (const [code, page] of Object.entries(HOMES)) {
  if (!exists(page)) continue;
  const html = read(page);
  order = [...html.matchAll(/<section id="([^"]+)"/g)].map((m) => m[1]);
  if (order.join(' ') !== SECTIONS.join(' ')) fail(`${page} sections are "${order.join(' ')}", expected "${SECTIONS.join(' ')}"`);
  if (!new RegExp(`<html lang="${code}"[ >]`).test(html)) fail(`${page} has no <html lang="${code}">`);
  const own = 'https://[DOMAIN]/' + page.replace('index.html', '');
  if (!html.includes(`<link rel="canonical" href="${own}">`)) fail(`${page} canonical is not ${own}`);
  for (const [other, otherPage] of Object.entries(HOMES)) {
    const link = `<link rel="alternate" hreflang="${other}" href="https://[DOMAIN]/${otherPage.replace('index.html', '')}">`;
    if (!html.includes(link)) fail(`${page} has no hreflang link for ${other}`);
  }
  if (!html.includes('<link rel="alternate" hreflang="x-default" href="https://[DOMAIN]/">')) fail(`${page} has no hreflang x-default`);
  // the switch (header and footer) links the other two languages; the current one is not a link
  const switches = [...html.matchAll(/<nav class="lang"[^>]*>([\s\S]*?)<\/nav>/g)].map((m) => m[1]);
  if (switches.length !== 2) fail(`${page} has ${switches.length} language switches, expected 2 (header and footer)`);
  for (const nav of switches) {
    const links = [...nav.matchAll(/<a href="[^"]*" hreflang="([a-z]+)"/g)].map((m) => m[1]).sort().join(' ');
    const others = Object.keys(HOMES).filter((c) => c !== code).sort().join(' ');
    if (links !== others || !nav.includes(`<b aria-current="true">${code.toUpperCase()}</b>`)) fail(`${page} language switch is wrong: ${nav}`);
  }
}

console.log(`${PAGES.length} pages (${Object.keys(HOMES).join(', ')} + ${LEGAL.length} in English only + ${NOT_FOUND} + ${INVITE} + ${WAITLIST.length} of the waiting list), ${checked} local links checked, ${external} external (listed only), ${placeholders} placeholders, sections: ${order.join(' ')}`);
console.log(failed ? `${failed} broken` : '0 broken');
process.exit(failed ? 1 : 0);
