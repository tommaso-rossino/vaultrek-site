/* Vaultrek site: hero (T1447). GSAP 3 + ScrollTrigger (no ScrollSmoother) and Lenis, all served from js/vendor/.
   Motion table: design/sito-animato/f-lama/NOTE.md (T1413). Texts: marketing/sito-lama-testi.md (T1421).
   Only transform and opacity are animated (plus stroke-dashoffset on the red lines).
   Address options: #reduced = no motion, #snap = intro already over and nothing in transition (proof photos),
   #t=4.2 = phone timeline frozen at 4.2 s. */
(function () {
  'use strict';
  var root = document.documentElement;
  var gsap = window.gsap, ScrollTrigger;
  if (!gsap) { root.classList.remove('pre'); return; }
  // ScrollTrigger comes with the "near" chunk (js/site.js, T1585) and registers itself on load: the intro, the phone and
  // Lenis start without it, the scroll parts once it is in. No chunk loader (a test page): only what is already there.
  function withST(fn) {
    var run = function () { ScrollTrigger = window.ScrollTrigger; if (ScrollTrigger) fn(); };
    if (window.VaultrekChunk) window.VaultrekChunk('near').then(run); else run();
  }

  var hash = location.hash;
  var forced = /(?:#|,)reduced\b/.test(hash);
  var snap = /(?:#|,)snap\b/.test(hash);
  var tm = hash.match(/(?:#|,)t=([\d.]+)/);
  var tHash = tm ? parseFloat(tm[1]) : null;

  var $ = function (id) { return document.getElementById(id); };
  var q = function (sel) { return document.querySelector(sel); };
  var n2 = function (i) { return (i < 9 ? '0' : '') + (i + 1); };
  var fmt = function (t) { return '0:' + (t < 10 ? '0' : '') + t.toFixed(1); };
  // languages (T1455): image folder and texts of this page, set by js/site.js
  var ROOT = window.VAULTREK_ROOT || '', TEXT = window.VAULTREK_TEXT || {};

  /* ---------- phone: 14 real clips, 15.0 s in all (the bubble asks for "a 15 s summer reel") ---------- */
  var DUR = [1.2, 1.0, 1.1, 1.1, 1.0, 1.3, 1.0, 1.1, 1.1, 1.0, 1.1, 1.0, 1.0, 1.0];
  var PPS = 26, GAP = 2, TITLE_END = 5;
  var START = [], total = 0;
  DUR.forEach(function (d) { START.push(total); total += d; });
  total = Math.round(total * 10) / 10;

  var video = $('video'), strip = $('strip'), ruler = $('ruler'), blur = $('blur');
  var mv = $('mv'), nowEl = $('now'), ov = $('ov'), txt = $('txt');
  var frames = [video.querySelector('.fr')], pending = [];
  DUR.forEach(function (d, i) {
    if (i) {
      var f = document.createElement('div');
      f.className = 'fr';
      var big = document.createElement('img');
      big.alt = ''; big.width = 480; big.height = 854; big.decoding = 'async';
      f.appendChild(big);
      video.insertBefore(f, ov);
      frames.push(f);
      pending.push([big, ROOT + 'img/clip/g' + n2(i) + '.webp']);
    }
    var thumb = document.createElement('img');
    thumb.alt = ''; thumb.height = 44; thumb.width = Math.round(d * PPS - GAP);
    thumb.style.width = (d * PPS - GAP) + 'px';
    thumb.src = ROOT + 'img/clip/m' + n2(i) + '.webp';
    strip.appendChild(thumb);
  });
  // Only the first big photo is urgent: the other 13 start after the page has loaded (at once for the proof photos).
  function loadFrames() { pending.forEach(function (p) { p[0].src = p[1]; }); pending = []; }
  if (snap || forced || document.readyState === 'complete') loadFrames(); else addEventListener('load', loadFrames);

  for (var s = 0; s <= 14; s += 2) {
    ruler.insertAdjacentHTML('beforeend', '<span style="left:' + s * PPS + 'px">0:' + (s < 10 ? '0' : '') + s + '</span><i style="left:' + (s + 1) * PPS + 'px"></i>');
  }
  txt.style.width = (TITLE_END * PPS - GAP) + 'px';
  $('tot').textContent = fmt(total);

  var half = mv.parentNode.clientWidth / 2; // layout width: the scale of the phone does not change it
  var setX = gsap.quickSetter(mv, 'x', 'px');
  var cur = 0, label = '';
  function showClip(i, instant) {
    frames[cur].classList.remove('on');
    frames[i].classList.add('on');
    cur = i;
    var url = 'url(' + ROOT + 'img/clip/m' + n2(i) + '.webp)';
    if (instant) { gsap.killTweensOf(blur); blur.style.opacity = ''; blur.style.backgroundImage = url; return; }
    // the single blurred layer dips to black and comes back with the new photo, inside the 0.55 s cross-fade
    gsap.to(blur, {
      opacity: 0, duration: 0.27, ease: 'none', overwrite: true,
      onComplete: function () { blur.style.backgroundImage = url; gsap.to(blur, { opacity: 1, duration: 0.28, ease: 'none' }); }
    });
  }
  function paintPhone(t, instant) {
    t = ((t % total) + total) % total;
    var i = 0;
    while (i < DUR.length - 1 && t >= START[i + 1]) i++;
    if (i !== cur) showClip(i, instant);
    setX(half - t * PPS);
    var text = fmt(t);
    if (text !== label) { nowEl.textContent = label = text; }
    ov.classList.toggle('off', t >= TITLE_END);
  }

  /* ---------- points 01/02/03 and the bubble next to the phone ---------- */
  var steps = [].slice.call(document.querySelectorAll('#steps li'));
  var chip = $('chip'), chipN = $('chipN'), chipT = $('chipT');
  // the first bubble is the request typed in the app: it stays in English like the app (see LINGUE.md)
  var CHIPS = [chipT.textContent, TEXT.chip2, TEXT.chip3];
  var lit = 0, act = -1;
  function writeChip() { if (act < 0) return; chipN.textContent = '0' + (act + 1); chipT.textContent = CHIPS[act]; }
  function setAct(p, instant) {
    var a = lit === 0 ? -1 : Math.min(lit - 1, p < 0.3 ? 0 : p < 0.62 ? 1 : 2);
    if (a === act) return;
    var swap = act !== -1 && a !== -1 && !instant;
    act = a;
    steps.forEach(function (li, k) { li.classList.toggle('act', k === a); });
    if (!swap) { writeChip(); return; }
    gsap.to(chip, {
      opacity: 0, y: 6, duration: 0.2, ease: 'power1.in', overwrite: true,
      onComplete: function () { writeChip(); gsap.to(chip, { opacity: 1, y: 0, duration: 0.28, ease: 'power1.out' }); }
    });
  }
  function light(count, p, instant) {
    while (lit < count) steps[lit++].classList.add('on');
    setAct(p, instant);
  }
  function resetSteps() {
    steps.forEach(function (li) { li.classList.remove('on', 'act'); });
    lit = 0; act = -1;
  }

  /* ---------- phone scale: 74 % of the screen height on desktop, never above 1.02 ---------- */
  var pw = q('.pw'), deskQuery = matchMedia('(min-width: 900px)');
  function sizePhone() {
    if (deskQuery.matches) pw.style.setProperty('--k', Math.min(1.02, innerHeight * 0.74 / 650).toFixed(3));
    else pw.style.removeProperty('--k');
  }
  sizePhone();
  addEventListener('resize', sizePhone);

  /* ---------- everything that moves, rebuilt when the layout or the motion setting changes ---------- */
  var mm = gsap.matchMedia();
  mm.add({ desk: '(min-width: 900px)', small: '(max-width: 899px)', reduce: '(prefers-reduced-motion: reduce)' }, function (ctx) {
    var desk = ctx.conditions.desk;
    var reduced = forced || ctx.conditions.reduce;
    root.classList.toggle('rm', reduced);
    root.classList.remove('pre');
    resetSteps();

    if (reduced) {
      // End state, nothing pinned, nothing running: points lit, lines drawn (CSS), timeline still at 2.0 s.
      light(3, 0, true);
      paintPhone(tHash != null ? tHash : 2.0, true);
      return resetSteps;
    }

    var still = snap;
    var tFix = tHash != null ? tHash : still ? 4.2 : null;
    var lines = desk ? '.lines.d' : '.lines.m';
    var p = 0;
    var cleanups = [resetSteps];

    /* --- intro, 1.9 s --- */
    var out = 'power3.out', cut = 'power3.inOut', side = innerWidth * 0.07;
    var intro = gsap.timeline({ defaults: { ease: out } });
    intro
      .from('.r1 span', { x: -side, opacity: 0, duration: 0.9 }, 0)
      .from('.r2 span', { x: side, opacity: 0, duration: 0.9 }, 0.08)
      .from(lines + ' .i1', { strokeDashoffset: 1, duration: 0.8, ease: cut }, 0.35)
      .from(lines + ' .i2', { strokeDashoffset: 1, duration: 0.8, ease: cut }, 0.55)
      .from('.pw .pin', { y: 34, opacity: 0, duration: 0.9 }, 0.45)
      .from('.copy .kick', { y: 34, opacity: 0, duration: 0.6, ease: 'power1.out' }, 0.2)
      .from('#hero h1', { y: 34, opacity: 0, duration: 0.7, ease: 'power1.out' }, 0.3)
      .from('.copy .sub, .copy .cta', { y: 34, opacity: 0, duration: 0.6, ease: 'power1.out' }, 0.55)
      .from('#top', { opacity: 0, duration: 0.6, ease: 'none' }, 0.9)
      .from('#chip', { opacity: 0, duration: 0.5, ease: 'none' }, 1.3)
      // the blade crosses "good part", then fades while the red band opens from it
      .fromTo('.hl .blade', { rotation: -4, scaleX: 0, opacity: 1 }, { scaleX: 1, duration: 0.41, ease: cut }, 1.0)
      .to('.hl .blade', { opacity: 0, duration: 0.34, ease: 'none' }, 1.41)
      .fromTo('.hl .band', { opacity: 0 }, { opacity: 1, duration: 0.02, ease: 'none' }, 1.42)
      .fromTo('.hl .band', { skewX: -8, scaleY: 0.05 }, { scaleY: 1, duration: 0.35 }, 1.42)
      .fromTo('.hl .hl-k', { opacity: 1 }, { opacity: 0, duration: 0.25, ease: 'none' }, 1.5)
      .from('.hl .hl-t', { opacity: 0, duration: 0.25, ease: 'none' }, 1.5);
    if (desk) {
      // points 01, 02, 03 one after the other
      [0, 1, 2].forEach(function (k) { intro.call(function () { light(k + 1, p, still); }, null, 1.4 + 0.32 * k); });
    }
    if (still) { intro.progress(1); light(3, p, true); }

    var visible = true; // the phone only runs while the hero is on screen (known once ScrollTrigger is in)
    function scrollParts() {
      if (!desk) {
        // mobile: the points light up when the list enters the screen
        ScrollTrigger.create({
          trigger: '#steps', start: 'top 88%', once: true,
          onEnter: function () {
            [0, 1, 2].forEach(function (k) { gsap.delayedCall(0.1 + 0.32 * k, function () { light(k + 1, p, still); }); });
          }
        });
      }

      /* --- scroll: desktop pins the stage for one more screen (hero = 200vh); mobile uses the first 900 px, no pin --- */
      var scroll = gsap.timeline({
        defaults: { ease: 'none', duration: 1 },
        scrollTrigger: {
          trigger: '#hero', start: 'top top', end: desk ? '+=100%' : '+=900',
          pin: desk ? '.stage' : false, scrub: still ? true : 0.6, invalidateOnRefresh: true,
          onUpdate: function (self) {
            p = self.progress;
            setAct(p, still);
            if (tFix != null) paintPhone(tFix, true);
          }
        }
      });
      // parallax at 3 speeds: lines fast, giant word medium, phone slow
      scroll
        .to('.r1', { x: function () { return -0.16 * innerWidth; }, y: -60 }, 0)
        .to('.r2', { x: function () { return 0.12 * innerWidth; }, y: desk ? 50 : 20 }, 0)
        .to(lines, { y: desk ? -90 : -120 }, 0)
        .to('.pw', { y: desk ? -34 : -50 }, 0)
        .to(lines + ' .s1', { strokeDashoffset: 0, duration: 0.45 }, 0.04);
      if (desk) scroll.to(lines + ' .s2', { strokeDashoffset: 0, duration: 0.45 }, 0.45);

      if (tFix == null) ScrollTrigger.create({ trigger: '#hero', start: 'top bottom', end: 'bottom top', onToggle: function (self) { visible = self.isActive; } });

      /* --- proof photos: an off-screen web view never fires requestAnimationFrame, so every scroll renders by hand --- */
      if (still) {
        var sync = function () { ScrollTrigger.update(); gsap.ticker.tick(); };
        var settle = function () { ScrollTrigger.refresh(); sync(); };
        addEventListener('scroll', sync);
        if (document.readyState === 'complete') settle(); else addEventListener('load', settle);
        cleanups.push(function () { removeEventListener('scroll', sync); removeEventListener('load', settle); });
      }
    }
    // Everything that needs ScrollTrigger, built inside this matchMedia context so a layout change reverts it too.
    var alive = true;
    cleanups.push(function () { alive = false; });
    withST(function () { if (alive) ctx.add(scrollParts); });

    /* --- phone timeline: runs slowly on its own (0.6x) and the scroll pushes it 7 s further --- */
    if (tFix != null) {
      paintPhone(tFix, true);
    } else {
      var t0 = gsap.ticker.time;
      var onTick = function (time) { if (visible) paintPhone((time - t0) * 0.6 + p * 7, false); };
      gsap.ticker.add(onTick);
      cleanups.push(function () { gsap.ticker.remove(onTick); });
    }

    /* --- Lenis smooth scroll, wired to ScrollTrigger once it is in --- */
    if (window.Lenis && !still) {
      var lenis = new window.Lenis({ autoRaf: false, anchors: true });
      var raf = function (time) { lenis.raf(time * 1000); };
      lenis.on('scroll', function () { if (ScrollTrigger) ScrollTrigger.update(); });
      gsap.ticker.add(raf);
      gsap.ticker.lagSmoothing(0);
      cleanups.push(function () { gsap.ticker.remove(raf); lenis.destroy(); });
      // The scenes of the "far" chunk add pins after Lenis has measured the page (T1585): measure it again with them,
      // or an anchor link below #ai stops where the page used to end.
      var fit = function () { lenis.resize(); };
      withST(function () {
        if (!alive) return;
        ScrollTrigger.addEventListener('refresh', fit);
        cleanups.push(function () { ScrollTrigger.removeEventListener('refresh', fit); });
      });
    }

    /* --- custom cursor: red dot + ring that follows late (mouse only) --- */
    if (!still && matchMedia('(pointer: fine)').matches) {
      var dot = q('.cur'), ring = q('.ring');
      var ringX = gsap.quickTo(ring, 'x', { duration: 0.35, ease: 'power3' }), ringY = gsap.quickTo(ring, 'y', { duration: 0.35, ease: 'power3' });
      var big = false;
      var move = function (e) {
        root.classList.add('in');
        gsap.set(dot, { x: e.clientX, y: e.clientY });
        ringX(e.clientX); ringY(e.clientY);
      };
      var over = function (e) {
        var on = !!(e.target.closest && e.target.closest('a,button'));
        if (on === big) return;
        big = on;
        ring.classList.toggle('big', on);
        gsap.to(ring, { scale: on ? 1.67 : 1, duration: 0.25, ease: 'power2.out' });
      };
      var leave = function () { root.classList.remove('in'); };
      root.classList.add('cc');
      addEventListener('mousemove', move, { passive: true });
      document.addEventListener('mouseover', over, { passive: true });
      root.addEventListener('mouseleave', leave);
      cleanups.push(function () {
        removeEventListener('mousemove', move);
        document.removeEventListener('mouseover', over);
        root.removeEventListener('mouseleave', leave);
        root.classList.remove('cc', 'in');
        ring.classList.remove('big');
      });
    }

    return function () { cleanups.forEach(function (fn) { fn(); }); };
  });

  // The web fonts change the size of the copy: measure the pin again once they are in.
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { withST(function () { ScrollTrigger.refresh(); }); });
})();
