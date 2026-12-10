// node --test scripts/check-sito.test.mjs  (T27): builds a small good site in a temp folder, then breaks one rule at a time.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { after, test } from 'node:test';
import { fileURLToPath } from 'node:url';

const SCRIPT = join(dirname(fileURLToPath(import.meta.url)), 'check-sito.mjs');
const made = [];

// 1x1 PNG padded with a valid header width of 180 px (only the width is read)
const png = (width) => {
  const b = Buffer.alloc(64);
  Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]).copy(b, 0);
  b.writeUInt32BE(13, 8);
  b.write('IHDR', 12, 'latin1');
  b.writeUInt32BE(width, 16);
  b.writeUInt32BE(width, 20);
  return b;
};

const HEAD = `<meta charset="utf-8"><title>Vaultrek</title>
<meta name="description" content="An AI video editor.">
<meta property="og:title" content="Vaultrek"><meta property="og:description" content="An AI video editor.">
<meta property="og:image" content="https://example.com/og.png"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="favicon.svg"><link rel="apple-touch-icon" href="touch.png">
<link rel="stylesheet" href="site.css">`;
const PAGE = `<!doctype html><html><head>${HEAD}</head><body>
<h1>Vaultrek</h1><img src="photo.png" alt="A phone"><a href="about.html">About</a>
<button type="button" aria-label="Menu"></button><a href="#end">Go</a><p id="end">End</p>
<script src="site.js" defer></script></body></html>`;
const CSS = `a { color: red; transition: color .2s; } @media (prefers-reduced-motion: reduce) { a { transition: none; } }
.hero { background: url(photo.png); }`;
const JS = `var calm = matchMedia('(prefers-reduced-motion: reduce)').matches || /lowpower/.test(location.hash);
if (!calm) requestAnimationFrame(function () {});`;

function makeSite(change = () => {}) {
  const dir = mkdtempSync(join(tmpdir(), 'check-sito-'));
  made.push(dir);
  const files = {
    'index.html': PAGE,
    'about.html': PAGE.replace('<h1>Vaultrek</h1>', '<h1>About</h1>'),
    'site.css': CSS,
    'site.js': JS,
    'favicon.svg': '<svg xmlns="http://www.w3.org/2000/svg"></svg>',
    'og.png': png(1200),
  };
  const bin = { 'photo.png': png(8), 'touch.png': png(180) };
  change(files, bin);
  for (const [name, text] of Object.entries(files)) {
    if (text === null) continue;
    mkdirSync(dirname(join(dir, name)), { recursive: true });
    writeFileSync(join(dir, name), text);
  }
  for (const [name, buf] of Object.entries(bin)) writeFileSync(join(dir, name), buf);
  // the og:image URL is a full address: its path (/og.png) must exist in the site
  return dir;
}
const run = (dir) => spawnSync(process.execPath, [SCRIPT, `--dir=${dir}`], { encoding: 'utf8' });
after(() => made.forEach((d) => rmSync(d, { recursive: true, force: true })));

function broken(rule, change, expected) {
  test(`rule ${rule} fails: ${expected}`, () => {
    const out = run(makeSite(change));
    assert.equal(out.status, 1, out.stdout);
    assert.match(out.stdout, new RegExp(`\\[${rule}\\][^\\n]*${expected}`, 'i'), out.stdout);
  });
}

test('a good site passes and prints the weights', () => {
  const out = run(makeSite());
  assert.equal(out.status, 0, out.stdout);
  assert.match(out.stdout, /mobile/);
  assert.match(out.stdout, /desktop/);
  assert.match(out.stdout, /check-sito OK/);
});

broken('a', (f) => { f['check-sito.config.json'] = JSON.stringify({ budgets: { mobile: { pageCode: 0.1 } } }); }, 'over the budget');
broken('a', (f, bin) => { bin['photo.png'] = Buffer.concat([png(8), Buffer.alloc(300 * 1024)]); f['check-sito.config.json'] = JSON.stringify({ budgets: { desktop: { pageImages: 100 } } }); }, 'images');
broken('a', (f) => { f['check-sito.config.json'] = JSON.stringify({ budgets: { mobile: { totalSite: 0.5 } } }); }, 'all files');
broken('b', (f) => { f['site.css'] = `@import url("https://fonts.googleapis.com/css2?family=Inter");\n${CSS}`; }, 'fonts\\.googleapis\\.com');
broken('b', (f) => { f['index.html'] = PAGE.replace('<script src="site.js"', '<script src="https://cdn.example.net/analytics.js"></script><script src="site.js"'); }, 'cdn\\.example\\.net');
broken('b', (f) => { f['site.js'] = `${JS}\nfetch("https://track.example.org/hit");`; }, 'track\\.example\\.org');
for (const missing of ['<title>Vaultrek</title>', '<meta name="description" content="An AI video editor.">', '<meta property="og:title" content="Vaultrek">', '<meta property="og:description" content="An AI video editor.">', '<meta property="og:image" content="https://example.com/og.png">', '<meta name="twitter:card" content="summary_large_image">', '<link rel="apple-touch-icon" href="touch.png">']) {
  broken('c', (f) => { f['index.html'] = PAGE.replace(missing, ''); }, missing.includes('title>') ? '<title>' : (missing.match(/(?:og:\w+|twitter:card|description|apple-touch-icon)/) || [''])[0]);
}
broken('c', (f) => { f['index.html'] = PAGE.replace('og.png', 'missing-og.png'); }, 'og:image file');
broken('d', (f) => { f['index.html'] = PAGE.replace('about.html', 'gone.html'); }, 'gone\\.html');
broken('d', (f) => { f['index.html'] = PAGE.replace('<img src="photo.png"', '<img src="nope.png"'); }, 'nope\\.png');
broken('d', (f) => { f['site.css'] = `${CSS}\n.x { background: url("img/lost.webp"); }`; }, 'lost\\.webp');
broken('d', (f) => { f['index.html'] = PAGE.replace('href="#end"', 'href="#nowhere"'); }, 'nowhere');
broken('e', (f) => { f['site.css'] = CSS.replace(/@media[^}]*\{[^}]*\}\s*\}/, ''); f['site.js'] = JS.replace('(prefers-reduced-motion: reduce)', '(min-width: 1px)'); }, 'prefers-reduced-motion');
broken('e', (f) => { f['site.js'] = JS.replace('|| /lowpower/.test(location.hash)', ''); }, 'low-power');
broken('f', (f) => { f['index.html'] = PAGE.replace('alt="A phone"', ''); }, 'without alt');
broken('f', (f) => { f['index.html'] = PAGE.replace('aria-label="Menu"', ''); }, 'button');
broken('f', (f) => { f['index.html'] = PAGE.replace('>About</a>', '></a>'); }, '<a> without accessible text');

test('the real site passes', () => {
  const real = join(dirname(SCRIPT), '..');
  const out = run(real);
  assert.equal(out.status, 0, out.stdout);
});
