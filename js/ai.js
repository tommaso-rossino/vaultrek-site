/* Vaultrek site: "The AI proposes. You stay in charge." (T1449). GSAP 3 + ScrollTrigger, loaded after hero.js.
   Steps and sizes come from layoutAI / paintAI / AIP in design/sito-animato/f-lama/index.html (T1427).
   The section is pinned (280vh desktop, 300vh mobile) and one scrubbed timeline of length 1 plays:
   the prompt types itself, Auto edit is pressed, 8 of 40 tiles are picked one by one, they fly into a row of 12 clips,
   the blade crosses the row and 7 clips stay. Only transform and opacity are animated; texts are swapped, never moved.
   css/ai.css is the end state: with reduced motion this file only builds the wall and the row. */
(function () {
  'use strict';
  var sec = document.getElementById('ai');
  if (!sec) return;

  var hash = location.hash;
  var forced = /(?:#|,)reduced\b/.test(hash);
  var snap = /(?:#|,)snap\b/.test(hash);
  var $ = function (id) { return document.getElementById(id); };
  var n2 = function (i) { return (i < 9 ? '0' : '') + (i + 1); };
  var clamp = function (v) { return v < 0 ? 0 : v > 1 ? 1 : v; };
  var mmss = function (v) { v = Math.round(v); return '0:' + (v < 10 ? '0' : '') + v; };

  /* The app reads "30 seconds" as the length and "fast" as the pace (parseIntent in src/ai/intent.ts). */
  var CMD = 'make it 30 seconds, fast cuts';
  var TILES = 40, PHOTOS = 23;
  var PICK = [4, 0, 3, 6, 1, 13, 7, 11];            // big photo of each of the 8 picks, numbered 1-8
  var POS_DESK = [11, 4, 18, 29, 22, 34, 15, 37];   // where the picks sit in the 8 x 5 wall
  var POS_SMALL = [7, 2, 15, 10, 20, 26, 12, 29];   // and in the 6 x 5 wall
  var ROW = [1, 2, 2, 3, 4, 4, 5, 6, 6, 7, 8, 8];   // 12 clips made from the 8 picks
  var CUT = [0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 1, 1];   // the blade drops 5 of them: clips 1-7 stay
  /* Steps on the 0-1 timeline: type [start, length], press, picks [start, gap], dim [start, length],
     fly into the row [start, length], blade [start, length], close the gaps [start, length]. */
  var T = { type: [0.03, 0.14], press: 0.19, pick: [0.25, 0.028], dim: [0.25, 0.24], fly: [0.5, 0.1], blade: [0.62, 0.2], close: [0.84, 0.08] };
  var END = T.close[0] + T.close[1];

  var typed = $('aiTy'), go = $('aiGo'), status = $('aiSt'), count = $('aiN'), dim = $('aiDim');
  var wall = $('aiWall'), row = $('aiRow'), blade = $('aiBlade'), foot = $('aiFt');
  // languages (T1455): image folder and texts of this page, set by js/site.js
  var ROOT = window.VAULTREK_ROOT || '', TEXT = window.VAULTREK_TEXT || {};
  var qSrc = function (k) { return ROOT + 'img/clip/q' + n2((k * 5) % PHOTOS) + '.webp'; };
  var gSrc = function (i) { return ROOT + 'img/clip/g' + n2(i) + '.webp'; };

  /* ---------- wall of 40 tiles and row of 12 clips: every photo is lazy ---------- */
  function photo(src, w, h) {
    var img = document.createElement('img');
    img.alt = ''; img.width = w; img.height = h; img.decoding = 'async'; img.loading = 'lazy';
    img.src = src;
    return img;
  }
  var tiles = [], clips = [];
  for (var k = 0; k < TILES; k++) {
    var tile = document.createElement('div');
    tile.className = 'aw';
    tile.appendChild(photo(qSrc(k), 200, 200));
    tile.insertAdjacentHTML('beforeend', '<i class="mk"><b></b></i>');
    wall.appendChild(tile);
    tiles.push(tile);
  }
  ROW.forEach(function (nr, i) {
    var clip = document.createElement('div');
    clip.className = CUT[i] ? 'ac cut' : 'ac';
    clip.appendChild(photo(gSrc(PICK[nr - 1]), 480, 854));
    clip.insertAdjacentHTML('beforeend', '<b>' + nr + '</b><i class="x"></i>');
    row.appendChild(clip);
    clips.push(clip);
  });
  function loadNow() {
    [].forEach.call(sec.querySelectorAll('img[loading="lazy"]'), function (img) { img.loading = 'eager'; });
  }
  if (snap) loadNow(); // proof photos: nothing may still be loading

  var spots = null;
  function setPicks(desk) {
    var next = desk ? POS_DESK : POS_SMALL;
    if (next === spots) return;
    tiles.forEach(function (tile, k) {
      if (!tile.classList.contains('pk')) return;
      tile.classList.remove('pk');
      tile.firstChild.src = qSrc(k);
    });
    next.forEach(function (at, i) {
      tiles[at].classList.add('pk');
      tiles[at].firstChild.src = gSrc(PICK[i]);
      tiles[at].querySelector('.mk b').textContent = i + 1;
    });
    spots = next;
  }

  /* ---------- texts: swapped only when they change ---------- */
  var shown = {};
  function write(el, key, html) {
    if (shown[key] === html) return;
    shown[key] = html;
    el.innerHTML = html;
  }
  var finalTexts = { typed: CMD, count: '8', status: status.innerHTML, foot: foot.innerHTML };
  function paintEnd() {
    sec.classList.remove('live', 'full', 'sent');
    go.classList.remove('press');
    write(typed, 'typed', finalTexts.typed);
    write(count, 'count', finalTexts.count);
    write(status, 'status', finalTexts.status);
    write(foot, 'foot', finalTexts.foot);
  }
  function paintTexts(q, chars, picked) {
    var sent = q >= T.press, done = q >= END, cutting = q > T.blade[0];
    sec.classList.toggle('full', !sent && chars >= CMD.length);
    sec.classList.toggle('sent', sent);
    go.classList.toggle('press', q > T.press && q < T.press + 0.035);
    write(typed, 'typed', CMD.slice(0, chars));
    write(count, 'count', String(picked));
    var line = !chars ? '&nbsp;' : !sent ? TEXT.typing : picked < 8 ? TEXT.picking : TEXT.picked;
    if (sent && picked === 8 && q >= T.fly[0]) {
      line = done ? finalTexts.status : cutting ? TEXT.trimming : TEXT.lined;
    }
    write(status, 'status', line);
    var left = 58 - 28 * clamp((q - T.blade[0]) / (END - T.blade[0]));
    write(foot, 'foot', done ? finalTexts.foot : cutting ? TEXT.fast + mmss(left) : q >= T.fly[0] ? TEXT.row : '&nbsp;');
  }

  var gsap = window.gsap, ScrollTrigger = window.ScrollTrigger;
  var deskQuery = matchMedia('(min-width: 900px)');
  if (!gsap || !ScrollTrigger) {
    // No library: the end state stays, with the picks of the current layout.
    setPicks(deskQuery.matches);
    deskQuery.addEventListener('change', function () { setPicks(deskQuery.matches); });
    return;
  }

  /* ---------- everything that moves, rebuilt when the layout or the motion setting changes ---------- */
  var mm = gsap.matchMedia();
  mm.add({ desk: '(min-width: 900px)', small: '(max-width: 899px)', reduce: '(prefers-reduced-motion: reduce)' }, function (ctx) {
    var desk = ctx.conditions.desk;
    var reduced = forced || ctx.conditions.reduce;
    setPicks(desk);
    if (reduced) { paintEnd(); return; }

    sec.classList.add('live');
    var picks = spots.map(function (at) { return tiles[at]; });
    var io = 'power1.inOut';
    var state = { chars: 0, picked: 0 };

    // Layout numbers, read without transforms (offset*), so a refresh in the middle of the scroll gets the same values.
    var step = function () { return clips[1].offsetLeft - clips[0].offsetLeft; };
    var flight = function (i) {
      var clip = clips[i], tile = picks[ROW[i] - 1];
      var from = tile.offsetParent.getBoundingClientRect(), to = row.getBoundingClientRect();
      return {
        x: from.left + tile.offsetLeft + tile.offsetWidth / 2 - (to.left + clip.offsetLeft + clip.offsetWidth / 2),
        y: from.top + tile.offsetTop + tile.offsetHeight / 2 - (to.top + clip.offsetTop + clip.offsetHeight / 2),
        scale: tile.offsetWidth * 1.1 / clip.offsetWidth
      };
    };

    var tl = gsap.timeline({
      defaults: { ease: 'none' },
      onUpdate: function () { paintTexts(tl.progress(), state.chars, state.picked); },
      scrollTrigger: {
        trigger: sec, start: 'top top', end: desk ? '+=180%' : '+=200%',
        pin: '.apin', scrub: snap ? true : 0.6, invalidateOnRefresh: true
      }
    });

    // (a) the prompt types itself, (b) Auto edit is pressed: the classes follow the progress in paintTexts
    tl.to(state, { chars: CMD.length, snap: { chars: 1 }, duration: T.type[1] }, T.type[0]);

    // (c) the wall dims while the 8 picks light up one at a time; the counter steps 0 -> 8 with them
    tl.fromTo(dim, { opacity: 0 }, { opacity: 0.72, duration: T.dim[1], ease: io }, T.dim[0]);
    picks.forEach(function (tile, i) {
      var at = T.pick[0] + i * T.pick[1];
      tl.fromTo(tile, { scale: 1 }, { scale: 1.1, duration: 0.03, ease: io }, at)
        .fromTo(tile.querySelector('.mk'), { opacity: 0 }, { opacity: 1, duration: 0.03, ease: io }, at);
    });
    tl.to(state, { picked: 8, snap: { picked: 1 }, ease: 'steps(8)', duration: 8 * T.pick[1] }, T.pick[0] + 0.015 - T.pick[1]);

    // (d) the picks fly from their tile into the row of 12
    clips.forEach(function (clip, i) {
      var at = T.fly[0] + i * T.fly[1] / 18;
      tl.fromTo(clip,
        { x: function () { return flight(i).x; }, y: function () { return flight(i).y; }, scale: function () { return flight(i).scale; } },
        { x: 0, y: 0, scale: 1, duration: 0.055, ease: io }, at)
        .fromTo(clip, { opacity: 0 }, { opacity: 1, duration: 0.02 }, at);
    });

    // (e) the blade crosses the row: 5 clips get a red frame and drop, the 7 kept ones close the gaps
    var span = 12 + 1.8; // blade travel in clip widths: the row plus 1.8 clips
    tl.fromTo(blade, { x: 0, rotation: 4 }, { x: function () { return 11 * step() + clips[0].offsetWidth * 2.8; }, duration: T.blade[1] }, T.blade[0])
      .set(blade, { opacity: 1 }, T.blade[0] + 0.001)
      .set(blade, { opacity: 0 }, T.blade[0] + T.blade[1]);
    var gone = 0;
    clips.forEach(function (clip, i) {
      if (CUT[i]) {
        var hit = T.blade[0] + T.blade[1] * (i + 0.5) / span, fall = T.blade[1] * 1.2 / span;
        tl.to(clip.querySelector('.x'), { opacity: 1, duration: T.blade[1] / span }, hit - T.blade[1] * 2.5 / span)
          .to(clip, { y: function () { return Math.max(60, clip.offsetWidth * 2.2); }, rotation: i % 2 ? 9 : -8, opacity: 0, duration: fall, ease: io }, hit);
        gone++;
      } else if (gone) {
        var shift = gone;
        tl.to(clip, { x: function () { return -shift * step(); }, duration: T.close[1], ease: io }, T.close[0]);
      }
    });
    tl.set({}, {}, 1); // the timeline is exactly 1 long, so the steps above are fractions of the pinned scroll
    paintTexts(0, 0, 0);

    // The q photos start loading 1000 px before the section reaches the screen.
    ScrollTrigger.create({ trigger: sec, start: 'top bottom+=1000', once: true, onEnter: loadNow });

    return paintEnd;
  });
})();
