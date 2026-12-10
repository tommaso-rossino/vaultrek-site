#!/usr/bin/env node
// Writes the generated part of licenses.html ("Credits & licenses", T1574) and DA-CONTROLLARE.md, so the list never goes stale.
//
// Sources (the site has no package.json: the libraries it ships are the files in js/vendor/, fetched by tools/fetch-vendor.py):
// - libraries: the js/vendor/ scripts that index.html loads (<script src> or data-chunk lists; tools/pack.py puts them in core.js / near.js), the version in
//   each file's header, js/vendor/VERSIONS.json (version and license field of the npm package) and the LICENSE-*.txt next to them;
// - fonts: every fonts/*.woff2 and its fonts/OFL-*.txt;
// - photos: design/sito-animato/clip/licenze-pdf/INDICE.md (the 16 photos whose Unsplash license page was saved as a PDF, T1438)
//   and design/sito-animato/clip/LICENZE.md (photographer of each photo).
// Anything this script cannot match to a clear license is written to DA-CONTROLLARE.md ("to show a lawyer") and makes it exit 1.
//
// Usage: node sito-web/tools/make-licenses.mjs           rewrite the block in licenses.html and DA-CONTROLLARE.md
//        node sito-web/tools/make-licenses.mjs --check   exit 1 if licenses.html or DA-CONTROLLARE.md is not up to date
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SITE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const CLIP = path.resolve(SITE, '..', 'design', 'sito-animato', 'clip');
const PAGE = 'licenses.html';
const REVIEW = 'DA-CONTROLLARE.md';
const START = '<!-- licenses:start (written by tools/make-licenses.mjs, T1574): do not edit by hand -->';
const END = '<!-- licenses:end -->';
const check = process.argv.includes('--check');

const read = (...p) => fs.readFileSync(path.join(...p), 'utf8');
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const longDate = (iso) => { const [y, m, d] = iso.split('-').map(Number); return `${d} ${MONTHS[m - 1]} ${y}`; };
const review = []; // { what, why } for DA-CONTROLLARE.md

// ---------- libraries ----------
// Packages we know how to read. `clear` = a license a lawyer does not need to read again for this use (OSI or OFL).
const PACKAGES = {
  gsap: {
    name: 'GSAP', home: 'https://gsap.com', files: /^(gsap|ScrollTrigger)\.min\.js$/,
    header: /^\/\*!\s*\n \* (?:GSAP|ScrollTrigger) (\d+\.\d+\.\d+)/,
    license: 'gsap-standard',
  },
  lenis: {
    name: 'Lenis', home: 'https://github.com/darkroomengineering/lenis', files: /^lenis\.min\.js$/,
    header: /^\(function\(\)\{var e=`(\d+\.\d+\.\d+)`/,
    license: 'MIT',
  },
};
const LICENSE_TEXTS = {
  MIT: { file: 'js/vendor/LICENSE-lenis.txt', clear: true },
  'gsap-standard': { file: 'js/vendor/LICENSE-gsap-standard.txt', clear: false },
};

function libraries() {
  const versions = JSON.parse(read(SITE, 'js', 'vendor', 'VERSIONS.json'));
  const shipped = [...read(SITE, 'index.html').matchAll(/<script (?:src|data-chunk="[a-z]+" data-src)="js\/vendor\/([^"]+)"/g)].map((m) => m[1]);
  if (!shipped.length) throw new Error('index.html loads no js/vendor/ script: update make-licenses.mjs');
  const out = new Map();
  for (const file of shipped) {
    const key = Object.keys(PACKAGES).find((k) => PACKAGES[k].files.test(file));
    if (!key) { review.push({ what: `js/vendor/${file}`, why: 'a library file in the bundle that make-licenses.mjs does not know: its license is not on the page yet' }); continue; }
    const pkg = PACKAGES[key];
    const header = read(SITE, 'js', 'vendor', file).slice(0, 400).match(pkg.header);
    const npm = versions[key];
    if (!npm) { review.push({ what: `${pkg.name} (${file})`, why: 'missing in js/vendor/VERSIONS.json: version and license field unknown' }); continue; }
    if (!header || header[1] !== npm.version) {
      review.push({ what: `${pkg.name} (${file})`, why: `the file header says ${header ? header[1] : 'no version'}, VERSIONS.json says ${npm.version}: run tools/fetch-vendor.py again` });
    }
    const entry = out.get(key) || { ...pkg, key, version: npm.version, npmLicense: npm.license, shipped: [] };
    entry.shipped.push(file);
    out.set(key, entry);
  }
  for (const lib of out.values()) {
    const text = LICENSE_TEXTS[lib.license];
    if (!fs.existsSync(path.join(SITE, text.file))) {
      review.push({ what: lib.name, why: `${text.file} is missing: the full license text must be saved next to the code` });
      continue;
    }
    const body = read(SITE, text.file);
    if (lib.license === 'MIT') {
      if (lib.npmLicense !== 'MIT' || !/^The MIT License/.test(body)) review.push({ what: lib.name, why: `npm says "${lib.npmLicense}", ${text.file} does not start with "The MIT License"` });
      lib.copyright = (body.match(/^Copyright \(c\) (.+)$/m) || [])[1];
      lib.licenseName = 'MIT License';
    } else {
      // GSAP: the dated copy saved in T1490, read word for word
      const eff = body.match(/Effective date on page: ([A-Za-z]+) (\d+), (\d{4})/);
      lib.effective = eff && `${eff[2]} ${eff[1]} ${eff[3]}`; // "April 30, 2025" -> "30 April 2025", as the other dates
      lib.saved = (body.match(/^Read on: (\d{4}-\d{2}-\d{2})/m) || [])[1];
      lib.source = (body.match(/^Source URL: (\S+)/m) || [])[1];
      lib.copyright = (read(SITE, 'js', 'vendor', lib.shipped[0]).match(/@license Copyright (\d{4}, [^.]+)\./) || [])[1];
      lib.licenseName = 'Standard “No Charge” GSAP License';
      if (!lib.effective || !lib.saved || !lib.source) review.push({ what: lib.name, why: `${text.file} has no source address, date read or effective date` });
    }
    lib.licenseFile = text.file;
    if (!text.clear) {
      review.push({
        what: `${lib.name} ${lib.version} (${lib.shipped.join(', ')}): ${lib.licenseName}`,
        why: 'not an open source license: the points in legale/gsap-licenza.md are still open (the "no fee for end users" line of the summary for a free site of a paid app, serving the files to visitors, the "visual builder" restriction, termination)',
      });
    }
  }
  return [...out.values()];
}

// ---------- fonts ----------
function fonts() {
  const dir = path.join(SITE, 'fonts');
  const licenses = fs.readdirSync(dir).filter((f) => /^OFL-.+\.txt$/.test(f));
  const out = [];
  for (const file of fs.readdirSync(dir).filter((f) => f.endsWith('.woff2')).sort()) {
    // archivo-black-latin.woff2 -> ArchivoBlack, jetbrains-mono-latin-var.woff2 -> JetBrainsMono
    const stem = file.replace(/-latin.*$/, '').replace(/-/g, '').toLowerCase();
    const lic = licenses.find((l) => l.slice(4, -4).toLowerCase() === stem);
    if (!lic) { review.push({ what: `fonts/${file}`, why: 'no fonts/OFL-*.txt with the same name: license unknown' }); continue; }
    const body = read(dir, lic);
    const copyright = (body.match(/^Copyright (.+?)(?: \((https?:[^)]+)\))?$/m) || []);
    if (!/licensed under the SIL Open Font License, Version 1\.1/.test(body)) {
      review.push({ what: `fonts/${file}`, why: `fonts/${lic} does not say "SIL Open Font License, Version 1.1"` });
      continue;
    }
    const family = (copyright[1] || '').match(/The (.+) Project Authors/);
    out.push({ file, license: `fonts/${lic}`, family: family ? family[1] : lic.slice(4, -4), copyright: copyright[1], home: copyright[2] });
  }
  return out;
}

// ---------- photos ----------
function photos() {
  const index = read(CLIP, 'licenze-pdf', 'INDICE.md');
  const authors = new Map();
  for (const m of read(CLIP, 'LICENZE.md').matchAll(/^\| ([a-z]\d\d-[a-z-]+)\.jpg \| [^|]+ \| ([^|]+?) \| (https:\/\/unsplash\.com\/photos\/\S+) \|/gm)) {
    authors.set(m[1], { author: m[2].trim(), url: m[3] });
  }
  const out = [];
  for (const m of index.matchAll(/^\| ([a-z]\d\d-[a-z-]+) \| (\S+\.pdf) \| (https:\/\/unsplash\.com\/photos\/\S+) \| (\d{4}-\d{2}-\d{2}) [\d:]+ \| (.+) \|$/gm)) {
    const [, id, pdf, url, date, result] = m;
    const who = authors.get(id);
    const problem =
      !/^OK: free to use under the Unsplash License/.test(result) ? `the saved page does not say "free to use under the Unsplash License" (${result})`
        : !fs.existsSync(path.join(CLIP, 'licenze-pdf', pdf)) ? `licenze-pdf/${pdf} is missing`
          : !who ? 'no photographer in clip/LICENZE.md'
            : who.url !== url ? 'clip/LICENZE.md and licenze-pdf/INDICE.md give two different addresses' : null;
    if (problem) { review.push({ what: `photo ${id}`, why: problem }); continue; }
    // Unsplash address: /photos/<title words>-<11 character id>; the title is Unsplash's own English description
    const slug = url.split('/photos/')[1];
    const title = slug.slice(0, -12).replace(/-/g, ' ');
    out.push({ id, url, date, author: who.author, title: title.charAt(0).toUpperCase() + title.slice(1) });
  }
  if (!/unsplash-license\.pdf \| https:\/\/unsplash\.com\/license \| [\d-]+ [\d:]+ \| OK/.test(index)) {
    review.push({ what: 'Unsplash License', why: 'licenze-pdf/INDICE.md has no OK row for unsplash-license.pdf' });
  }
  return out;
}

// ---------- page ----------
function block(libs, fontList, photoList) {
  const L = [];
  L.push(START);
  L.push('<h2 id="libraries">Code libraries</h2>');
  L.push('<p>These libraries are in the files our site sends to your browser. We serve them from our own site, with their copyright notices kept as they are. Everything else in our code is written by us.</p>');
  L.push('<div class="table-scroll"><table>');
  L.push('<thead><tr><th scope="col">Library</th><th scope="col">Files on this site</th><th scope="col">Copyright</th><th scope="col">License</th></tr></thead>');
  L.push('<tbody>');
  for (const lib of libs) {
    const license = `<a href="${esc(lib.licenseFile)}">${esc(lib.licenseName)}</a>`;
    L.push(`<tr><td><a href="${esc(lib.home)}">${esc(lib.name)}</a> ${esc(lib.version)}</td><td>${lib.shipped.map((f) => `<code>${esc(f)}</code>`).join(' ')}</td><td>${lib.copyright ? 'Copyright ' + esc(lib.copyright) : ''}</td><td>${license}</td></tr>`);
  }
  L.push('</tbody></table></div>');
  for (const lib of libs.filter((l) => l.key === 'gsap')) {
    L.push(`<p><strong>About GSAP.</strong> GSAP is made by GreenSock, part of Webflow. It is free to use under the ${esc(lib.licenseName)}. We keep the <a href="${esc(lib.licenseFile)}">full text</a> we rely on next to the code: it is the version effective from ${esc(lib.effective)}, saved from <a href="${esc(lib.source)}">gsap.com</a> on ${esc(longDate(lib.saved))}. We use the GSAP core and ScrollTrigger only, to animate this page as you scroll. No other GSAP plugin is on this site.</p>`);
  }
  L.push('<h2 id="fonts">Fonts</h2>');
  L.push('<p>The three typefaces are served from our own site. Each one is licensed under the SIL Open Font License, Version 1.1. The link opens the full license text that comes with the font.</p>');
  L.push('<div class="table-scroll"><table>');
  L.push('<thead><tr><th scope="col">Font</th><th scope="col">File</th><th scope="col">Copyright</th><th scope="col">License</th></tr></thead>');
  L.push('<tbody>');
  for (const f of fontList) {
    const name = f.home ? `<a href="${esc(f.home)}">${esc(f.family)}</a>` : esc(f.family);
    L.push(`<tr><td>${name}</td><td><code>${esc(f.file)}</code></td><td>Copyright ${esc(f.copyright)}</td><td><a href="${esc(f.license)}">SIL Open Font License 1.1</a></td></tr>`);
  }
  L.push('</tbody></table></div>');
  const saved = [...new Set(photoList.map((p) => p.date))].map(longDate).join(', ');
  L.push('<h2 id="photos">Photos</h2>');
  L.push(`<p>The example clips on our home page are cropped, colour-graded copies of ${photoList.length} photos from Unsplash, used under the <a href="https://unsplash.com/license">Unsplash License</a>. The license does not require credit, but we credit the photographers anyway. We saved a copy of each photo’s license page on ${esc(saved)}. The other images on this site are made by us, some of them from these photos.</p>`);
  L.push('<div class="table-scroll"><table>');
  L.push('<thead><tr><th scope="col">Photo (title on Unsplash)</th><th scope="col">Photographer</th><th scope="col">License</th></tr></thead>');
  L.push('<tbody>');
  for (const p of photoList) {
    L.push(`<tr><td><a href="${esc(p.url)}">${esc(p.title)}</a></td><td>${esc(p.author)}</td><td>Unsplash License</td></tr>`);
  }
  L.push('</tbody></table></div>');
  L.push(END);
  return L.join('\n');
}

function reviewFile() {
  const lines = [
    '# DA-CONTROLLARE: licenses to show a lawyer (T1574)',
    '',
    'Written by `tools/make-licenses.mjs` (do not edit by hand: change the sources and run it again).',
    'Each line is a license the script could not call clear, or a source it could not match. Nothing here is guessed.',
    '',
  ];
  if (!review.length) lines.push('Nothing to check.');
  for (const r of review) lines.push(`- **${r.what}**: ${r.why}.`);
  return lines.join('\n') + '\n';
}

const libs = libraries();
const fontList = fonts();
const photoList = photos();
const html = read(SITE, PAGE);
const at = html.indexOf(START);
const to = html.indexOf(END);
if (at < 0 || to < at) { console.error(`${PAGE}: the licenses:start / licenses:end markers are missing`); process.exit(1); }
const page = html.slice(0, at) + block(libs, fontList, photoList) + html.slice(to + END.length);
const notes = reviewFile();
const reviewPath = path.join(SITE, REVIEW);
const stale = [];
if (page !== html) stale.push(PAGE);
if (!fs.existsSync(reviewPath) || read(reviewPath) !== notes) stale.push(REVIEW);
if (check) {
  console.log(stale.length ? `not up to date: ${stale.join(', ')} (run node sito-web/tools/make-licenses.mjs)` : `${PAGE} and ${REVIEW} up to date`);
} else {
  fs.writeFileSync(path.join(SITE, PAGE), page);
  fs.writeFileSync(reviewPath, notes);
  console.log(`${PAGE}: ${libs.length} libraries, ${fontList.length} fonts, ${photoList.length} photos (${stale.includes(PAGE) ? 'written' : 'already there'})`);
}
console.log(`${REVIEW}: ${review.length} item(s) for a lawyer`);
for (const r of review) console.log(`  - ${r.what}`);
// The GSAP license is a known, saved, still-open item: only an unknown or broken source is a failure.
const unknown = review.filter((r) => !/legale\/gsap-licenza\.md/.test(r.why));
process.exit((check && stale.length) || unknown.length ? 1 : 0);
