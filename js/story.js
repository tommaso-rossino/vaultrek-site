/* Vaultrek site: #story (3 pinned steps) and #ultra (giant word cut by the blade), T1448.
   Motion table: design/sito-animato/f-lama/NOTE.md (T1414), scroll lengths from T1427. Texts: marketing/sito-lama-testi.md (T1421).
   GSAP + ScrollTrigger from js/vendor/ (Lenis and the #snap scroll sync live in hero.js, which runs before this file).
   Only transform and opacity are written, plus stroke-dashoffset on the red lines. Sizes are written on resize only.
   css/story.css is the still page; this file adds html.sa to switch the pinned layout on. */
(function () {
  'use strict';
  var root = document.documentElement;
  var gsap = window.gsap, ScrollTrigger = window.ScrollTrigger;
  var story = document.getElementById('story'), ultra = document.getElementById('ultra');
  var heroScr = document.querySelector('#hero .scr');
  if (!story || !ultra || !heroScr) return;

  var hash = location.hash;
  var forced = /(?:#|,)reduced\b/.test(hash);
  var snap = /(?:#|,)snap\b/.test(hash);

  var one = function (R, sel) { return R.querySelector(sel); };
  var all = function (R, sel) { return [].slice.call(R.querySelectorAll(sel)); };
  var clamp = function (v) { return v < 0 ? 0 : v > 1 ? 1 : v; };
  var ease = function (v) { return v < 0.5 ? 2 * v * v : 1 - Math.pow(-2 * v + 2, 2) / 2; };
  var n2 = function (i) { return (i < 9 ? '0' : '') + (i + 1); };
  var fmt = function (t) { return '0:' + (t < 10 ? '0' : '') + t.toFixed(1); };
  var ROOT = window.VAULTREK_ROOT || ''; // '../' on the /it/ and /es/ pages (T1455)
  var g = function (i) { return ROOT + 'img/clip/g' + n2(i) + '.webp'; };
  var m = function (i) { return ROOT + 'img/clip/m' + n2(i) + '.webp'; };
  // The big photos of the three screens wait for the load event, so the first screen of the page is not slowed down
  // (at once for the proof photos and with reduced motion). Until then the img carries data-late instead of src.
  var late = !(snap || forced || document.readyState === 'complete');
  var gImg = function (i) { return (late ? 'data-late="' : 'src="') + g(i) + '"'; };
  if (late) {
    addEventListener('load', function () {
      late = false;
      [].forEach.call(document.querySelectorAll('img[data-late]'), function (img) {
        img.src = img.getAttribute('data-late');
        img.removeAttribute('data-late');
      });
    });
  }

  /* ---------- the three phone screens (same app chrome as the hero phone) ---------- */
  var SB = one(heroScr, '.sb').outerHTML, TB = one(heroScr, '.tb').outerHTML;
  var tabs = one(heroScr, '.tabs').cloneNode(true);
  tabs.children[3].classList.add('sel');
  var TABS = tabs.outerHTML;
  var SPARK = '<svg class="ico" viewBox="0 0 24 24"><path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/></svg>';
  var CLOSE = '<svg class="ico" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg>';
  var MSG = 'Make a 15 s summer reel. Open with the sunset, keep it upbeat.';
  var TOTAL = 15.0; // the bubble asks for 15 s and the first cut is 0:15.0, like the hero
  var FILM = 'sepia(.38) contrast(1.2) saturate(1.3) hue-rotate(-12deg) brightness(.95)';
  var LOOKS = [['Original', 'none'], ['Warm', 'sepia(.25) saturate(1.45)'], ['Film', FILM], ['Mono', 'grayscale(1) contrast(1.1)']];
  var ORDER = [4, 0, 3, 6, 1, 13, 7, 11]; // the 8 clips of the first cut, sunset first
  // Fixed geometry of screen 2 (the phone is always laid out 300 px wide; only its scale changes).
  var FLY_W = 262, TILE_W = 61, TILE_H = 86, SLOT_W = FLY_W / 8, SLOT_H = 44, LANE_Y = 222;
  var BOX_W = 250 * 9 / 16, TRACK = 132;

  function screenHTML(k) {
    var h = '';
    if (k === 0) {
      h = '<div class="sc sc1">' + SB + '<div class="c-top"><span class="cb"><svg class="ico" viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7"/></svg></span><b>Summer reel</b><span class="cb">' + SPARK + '</span></div>' +
        '<div class="sheet"><div class="grab"></div><div class="sh-h"><b>Chat</b><span class="cb">' + CLOSE + '</span></div>' +
        '<div class="ccard"><div class="cc-h"><b>Your clips</b><span>14 of 30</span></div><div class="cc-g">';
      [[4, '0:04'], [0, '0:09'], [3, '0:03'], [6, '0:06'], [13, '0:05']].forEach(function (c, i) {
        h += '<div><img alt="" decoding="async" src="' + m(c[0]) + '"><span>' + (i + 1) + ' · ' + c[1] + '</span></div>';
      });
      h += '<div class="more">+9</div></div></div><div class="msgs"><div class="bub ai"><span class="av">' + SPARK + '</span><span class="bt">What should I make?</span></div>' +
        '<div class="bub me"><span class="bt">' + MSG + '</span></div><div class="bub ai a2"><span class="av">' + SPARK + '</span><span class="bt">On it: 15 s, sunset first, upbeat.</span></div></div>' +
        '<div class="inp"><div class="fld"><span class="typed"></span><i class="caret"></i><span class="phd">Describe your video (optional)</span></div><span class="send"><svg class="ico" viewBox="0 0 24 24"><path d="M12 19V5M6 11l6-6 6 6"/></svg></span></div>' +
        '<div class="fmt2">Reel · 9:16 · all your good clips, any length</div><div class="auto">' + SPARK + 'Auto edit</div></div></div>';
    } else if (k === 1) {
      h = '<div class="sc sc2">' + SB + TB + '<div class="video v2">';
      ORDER.forEach(function (c, i) {
        h += '<div class="fr' + (i ? '' : ' on') + '"><div class="bl" style="background-image:url(' + m(c) + ')"></div><img alt="" decoding="async" ' + gImg(c) + '></div>';
      });
      h += '<span class="badge">FIRST CUT</span></div><div class="c2h"><span><b class="ccount">0:00.0</b>first cut</span><span>from 14 clips</span></div><div class="fly"><div class="lane"></div><div class="wave">';
      for (var b = 0; b < 48; b++) h += '<i style="height:' + (b % 6 === 5 ? 100 : 25 + ((b * 37) % 50)) + '%"></i>';
      h += '</div>';
      ORDER.forEach(function (c) { h += '<div class="tile"><img alt="" decoding="async" ' + gImg(c) + '></div>'; });
      for (var j = 1; j < 8; j++) h += '<i class="tick" style="left:' + (j * SLOT_W).toFixed(1) + 'px"></i>';
      h += '<div class="ready">' + SPARK + 'First cut ready · 8 clips</div></div></div>';
    } else {
      h = '<div class="sc sc3">' + SB + TB + '<div class="video v3"><div class="fr on"><div class="bl" style="background-image:url(' + m(4) + ')"></div></div>' +
        '<div class="box"><img alt="" decoding="async" ' + gImg(4) + '><div class="fw"><img class="filt" alt="" decoding="async" ' + gImg(4) + ' style="filter:' + FILM + '"></div><i class="wipe"></i><div class="ov3">SUMMER 2026</div></div></div>' +
        '<div class="row2"><span class="sz"><svg class="ico" viewBox="0 0 24 24"><rect x="4" y="4" width="16" height="16" rx="2" stroke-dasharray="3 3"/></svg>Safe zones</span><span class="fmt lkl">Look · Original</span></div>' +
        '<div class="tl3"><div class="strip3">';
      ORDER.concat([2, 9]).forEach(function (c) { h += '<img alt="" decoding="async" src="' + m(c) + '">'; });
      h += '</div><div class="txt3"><span>Aa&nbsp; SUMMER 2026</span></div><div class="ph"></div></div><div class="looks"><b>Look</b><div class="lks">';
      LOOKS.forEach(function (l, i) { h += '<div class="lk' + (i ? '' : ' sel') + '"><span><img alt="" decoding="async" src="' + m(4) + '" style="filter:' + l[1] + '"></span>' + l[0] + '</div>'; });
      h += '</div></div>' + TABS + '</div>';
    }
    return h;
  }

  /* ---------- paint1/2/3(root, s): read only s (0-1 inside the step), write styles, keep no state ---------- */
  // Element lookups are cached on the root, so a frame does no queries.
  function refs(R, key, make) { var c = R.__story || (R.__story = {}); return c[key] || (c[key] = make()); }
  function setText(el, text) { if (el.textContent !== text) el.textContent = text; }

  /* screen 1: the sentence types itself letter by letter, then leaves as a message and the AI answers */
  function paint1(R, s) {
    var r = refs(R, 'p1', function () { var sc = one(R, '.sc1'); return { sc: sc, typed: one(sc, '.typed') }; });
    var n = Math.round(clamp((s - 0.06) / 0.58) * MSG.length), sent = s > 0.74;
    setText(r.typed, sent ? '' : MSG.slice(0, n));
    r.sc.classList.toggle('full', n >= MSG.length && !sent);
    r.sc.classList.toggle('sent', sent);
    r.sc.classList.toggle('ans', s > 0.86);
  }
  /* screen 2: 8 photos fly from the grid to the timeline one after the other, then the blade cuts them (7 red cuts) */
  function paint2(R, s) {
    var r = refs(R, 'p2', function () {
      var sc = one(R, '.sc2');
      return { tiles: all(sc, '.tile'), ticks: all(sc, '.tick'), frames: all(sc, '.v2 .fr'), ready: one(sc, '.ready'), count: one(sc, '.ccount') };
    });
    var landed = 0, cuts = Math.floor(clamp((s - 0.56) / 0.3) * 7.999);
    r.tiles.forEach(function (el, i) {
      var e = ease(clamp((s - 0.04 - i * 0.045) / 0.3));
      var gx = (i % 4) * (TILE_W + 6), gy = 6 + Math.floor(i / 4) * 92;
      var cutL = i > 0 && i <= cuts, cutR = i < 7 && i + 1 <= cuts;
      var ex = i * SLOT_W + (cutL ? 2 : 0), ew = SLOT_W - (cutL ? 2 : 0) - (cutR ? 2 : 0);
      if (e >= 1) landed++;
      var x = gx + (ex - gx) * e, y = gy + (LANE_Y - gy) * e, w = TILE_W + (ew - TILE_W) * e, h = TILE_H + (SLOT_H - TILE_H) * e;
      // The box keeps its grid size: position and size are one transform around its centre (61x86 and 33x44 have almost the same shape).
      el.style.transform = 'translate(' + (x + (w - TILE_W) / 2).toFixed(1) + 'px,' + (y + (h - TILE_H) / 2).toFixed(1) + 'px) rotate(' +
        (Math.sin(e * Math.PI) * (i % 2 ? 7 : -7)).toFixed(1) + 'deg) scale(' + (w / TILE_W).toFixed(4) + ',' + (h / TILE_H).toFixed(4) + ')';
    });
    r.ticks.forEach(function (el, j) { el.classList.toggle('on', j < cuts); });
    var shown = Math.min(7, Math.max(0, landed - 1));
    r.frames.forEach(function (f, i) { f.classList.toggle('on', i === shown); });
    r.ready.classList.toggle('on', landed === 8 && s > 0.6);
    setText(r.count, fmt(TOTAL * ease(clamp((s - 0.3) / 0.6))));
  }
  /* screen 3: the title lands on the video and its track grows, then the Film look spreads from the left behind a blade */
  function paint3(R, s) {
    var r = refs(R, 'p3', function () {
      var sc = one(R, '.sc3');
      return { ov: one(sc, '.ov3'), track: one(sc, '.txt3'), trackIn: one(sc, '.txt3 span'), win: one(sc, '.fw'), filt: one(sc, '.filt'), wipe: one(sc, '.wipe'), looks: all(sc, '.lk'), label: one(sc, '.lkl') };
    });
    var a = ease(clamp((s - 0.06) / 0.22)), f = ease(clamp((s - 0.42) / 0.4));
    r.ov.style.opacity = a.toFixed(2);
    r.ov.style.transform = 'scale(' + (0.7 + 0.3 * a).toFixed(3) + ')';
    var hid = ((1 - a) * TRACK).toFixed(1);
    r.track.style.transform = 'translateX(-' + hid + 'px)';
    r.trackIn.style.transform = 'translateX(' + hid + 'px)';
    var off = ((1 - f) * 100).toFixed(1);
    r.win.style.transform = 'translateX(-' + off + '%)';
    r.filt.style.transform = 'translateX(' + off + '%)';
    r.wipe.style.transform = 'translateX(' + (f * BOX_W).toFixed(1) + 'px)';
    r.wipe.style.opacity = f > 0 && f < 1 ? 1 : 0;
    var on = s > 0.36 ? 2 : 0;
    r.looks.forEach(function (l, i) { l.classList.toggle('sel', i === on); });
    setText(r.label, 'Look · ' + LOOKS[on][0]);
  }
  var PAINT = [paint1, paint2, paint3];

  var spin = one(story, '.spin'), scr2 = document.getElementById('scr2'), pw2 = one(story, '.pw2');
  var stEls = all(story, '.st'), sidx = all(story, '.sidx li'), scount = all(story, '.scount');
  var lines = stEls.map(function (el) { return one(el, '.sl line'); }), bars = sidx.map(function (el) { return one(el, 'i'); });
  var upin = one(ultra, '.upin'), blade = one(ultra, '.ublade');
  var uTop = one(ultra, '.uh.top'), uBot = one(ultra, '.uh.bot'), uImgs = all(ultra, '.ui');

  /* ULTRA sizes: the blade runs along the diagonal of the cut (22 % -> 78 % of the height), the photo is a band behind the letters */
  function sizeUltra() {
    var w = upin.clientWidth, h = upin.clientHeight, angle = -Math.atan2(0.56 * h, w) * 180 / Math.PI;
    blade.style.width = Math.hypot(w, 0.56 * h).toFixed(0) + 'px';
    blade.style.setProperty('--ua', angle.toFixed(2) + 'deg');
    uImgs.forEach(function (img) {
      img.setAttribute('x', (-0.12 * w).toFixed(0)); img.setAttribute('width', (1.24 * w).toFixed(0));
      img.setAttribute('y', (h / 2 - 0.194 * w).toFixed(0)); img.setAttribute('height', (0.388 * w).toFixed(0));
    });
    return angle;
  }

  /* ---------- still page: no JS library, or reduced motion. One phone per step, already at its last state ---------- */
  function stillOn() {
    var added = stEls.map(function (st, k) {
      var pc = document.createElement('div');
      pc.className = 'pc';
      pc.setAttribute('aria-hidden', 'true');
      pc.innerHTML = '<div class="phone"><div class="body"></div><div class="scr">' + screenHTML(k) + '</div></div>';
      st.appendChild(pc);
      one(pc, '.sc').classList.add('on');
      PAINT[k](pc, 1);
      return pc;
    });
    scount[0].textContent = '14'; scount[1].textContent = TOTAL.toFixed(1);
    sizeUltra();
    // the blocks only fade in (0.3 s in css, opacity only) the first time they come into view
    var waiting = all(document, '#story .rv, #ultra .rv');
    function reveal() {
      waiting = waiting.filter(function (el) {
        if (el.getBoundingClientRect().top > innerHeight * 0.9) return true;
        el.classList.add('in');
        return false;
      });
      if (!waiting.length) removeEventListener('scroll', reveal);
    }
    addEventListener('scroll', reveal, { passive: true });
    addEventListener('resize', sizeUltra);
    reveal();
    return function () {
      removeEventListener('scroll', reveal);
      removeEventListener('resize', sizeUltra);
      added.forEach(function (pc) { pc.parentNode.removeChild(pc); });
    };
  }

  if (!gsap || !ScrollTrigger) { stillOn(); return; }
  ScrollTrigger.config({ ignoreMobileResize: true }); // the address bar of iOS Safari must not re-measure the pins

  /* ---------- pinned page ---------- */
  function movingOn(desk) {
    root.classList.add('sa');
    scr2.innerHTML = screenHTML(0) + screenHTML(1) + screenHTML(2);
    scr2.__story = null;
    var scEls = all(scr2, '.sc');

    // phone scale: 78 % of the screen height on desktop; on mobile 0.5-0.72, centred under the copy and never past the bottom
    function size() {
      var vh = spin.clientHeight;
      var k = desk ? Math.min(1.02, vh * 0.78 / 650) : Math.min(0.72, Math.max(0.5, (vh - 300) / 650));
      pw2.style.setProperty('--k', k.toFixed(3));
      if (desk) pw2.style.removeProperty('--top');
      else pw2.style.setProperty('--top', Math.min(vh - 325 * k - 10, 250 + (vh - 250) / 2).toFixed(0) + 'px');
      gsap.set(blade, { rotation: sizeUltra() });
    }
    size();
    addEventListener('resize', size);

    /* story: q = 0-1 over the pinned scroll; k = step 0-2, s = progress inside the step */
    var lastK = -1;
    function paintStory(q) {
      var k = Math.min(2, Math.floor(q * 3)), s = clamp(q * 3 - k);
      if (k !== lastK) {
        stEls.forEach(function (el, j) { el.classList.toggle('on', j === k); });
        scEls.forEach(function (el, j) { el.classList.toggle('on', j === k); });
        sidx.forEach(function (el, j) { el.classList.toggle('on', j === k); });
        lastK = k;
      }
      lines.forEach(function (el, j) { el.style.strokeDashoffset = (1 - (j < k ? 1 : j > k ? 0 : ease(clamp(s / 0.45)))).toFixed(3); });
      bars.forEach(function (el, j) { el.style.transform = 'scaleX(' + (j < k ? 1 : j > k ? 0 : s).toFixed(3) + ')'; });
      paint1(scr2, k > 0 ? 1 : s);
      paint2(scr2, k > 1 ? 1 : k < 1 ? 0 : s);
      paint3(scr2, k < 2 ? 0 : s);
      var c = k > 1 ? 1 : k < 1 ? 0 : ease(clamp((s - 0.3) / 0.6));
      setText(scount[0], String(Math.round(14 * clamp(c * 1.6))));
      setText(scount[1], (TOTAL * c).toFixed(1));
    }
    // A plain number is tweened (no style): the scrub smooths it and every update repaints the three screens.
    var state = { q: 0 };
    gsap.to(state, {
      q: 1, ease: 'none',
      scrollTrigger: {
        trigger: story, start: 'top top', end: 'bottom bottom', pin: spin, pinSpacing: false, anticipatePin: 1,
        scrub: snap ? true : 0.5, invalidateOnRefresh: true
      },
      onUpdate: function () { paintStory(state.q); }
    });
    paintStory(0);

    /* ULTRA: three layers at three speeds while the section crosses the screen */
    var vw = function (f) { return function () { return innerWidth * f; }; };
    var vh = function (f) { return function () { return innerHeight * f; }; };
    gsap.timeline({
      defaults: { ease: 'none', duration: 1 },
      scrollTrigger: { trigger: ultra, start: 'top bottom', end: 'bottom top', scrub: snap ? true : 0.5, invalidateOnRefresh: true }
    })
      .fromTo('#ultra .ug span', { x: vw(-0.18) }, { x: vw(0.18) }, 0)   // outline, the other way
      .fromTo('#ultra .ul', { x: vw(0.11) }, { x: vw(-0.11) }, 0)        // filled letters
      .fromTo('#ultra .ui', { x: vw(-0.05) }, { x: vw(0.05) }, 0);       // photo inside the letters
    /* ...and while it is pinned the blade grows along the diagonal (12-52 %), then the two halves move apart (50-80 %) */
    gsap.timeline({
      defaults: { ease: 'power1.inOut' },
      scrollTrigger: {
        trigger: ultra, start: 'top top', end: 'bottom bottom', pin: upin, pinSpacing: false, anticipatePin: 1,
        scrub: snap ? true : 0.5, invalidateOnRefresh: true
      }
    })
      .fromTo(blade, { scaleX: 0 }, { scaleX: 1, duration: 0.4 }, 0.12)
      .fromTo(uTop, { x: 0, y: 0 }, { x: vw(-0.016), y: vh(-0.028), duration: 0.3 }, 0.5)
      .fromTo(uBot, { x: 0, y: 0 }, { x: vw(0.016), y: vh(0.028), duration: 0.3 }, 0.5)
      .to({}, { duration: 0.2 }, 0.8);

    return function () {
      removeEventListener('resize', size);
      root.classList.remove('sa');
      scr2.innerHTML = '';
      scr2.__story = null;
      pw2.style.removeProperty('--k'); pw2.style.removeProperty('--top');
      stEls.concat(sidx).forEach(function (el) { el.classList.remove('on'); });
      lines.concat(bars).forEach(function (el) { el.removeAttribute('style'); });
    };
  }

  var mm = gsap.matchMedia();
  mm.add({ desk: '(min-width: 900px)', small: '(max-width: 899px)', reduce: '(prefers-reduced-motion: reduce)' }, function (ctx) {
    return forced || ctx.conditions.reduce ? stillOn() : movingOn(ctx.conditions.desk);
  });
})();
