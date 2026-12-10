/* Vaultrek site: pricing, FAQ, DOWNLOAD banner, progress bar and phone tilt (T1450).
   GSAP 3 + ScrollTrigger from js/vendor/. css/end.css is the end state; this file only adds the motion.
   Only transform and opacity are animated ("count" is the plain number shown in the pricing rows).
   Address options, as in hero.js: #reduced = no motion, #snap = nothing in transition (proof photos). */
(function () {
  'use strict';
  var root = document.documentElement;
  var all = function (sel) { return [].slice.call(document.querySelectorAll(sel)); };

  /* ---------- store link: one value in js/config.js; works without GSAP and with reduced motion ---------- */
  var config = window.VAULTREK_CONFIG || {};
  var storeUrl = String(config.DOWNLOAD_URL || '');
  if (/^https:\/\//.test(storeUrl)) {
    all('a[data-dl]').forEach(function (a) { a.href = storeUrl; a.textContent = (window.VAULTREK_TEXT || {}).dl || 'Download Vaultrek'; });
    all('[data-soon]').forEach(function (el) { el.hidden = true; });
  }

  var gsap = window.gsap, ScrollTrigger = window.ScrollTrigger;
  if (!gsap || !ScrollTrigger) return;

  var hash = location.hash;
  var forced = /(?:#|,)reduced\b/.test(hash);
  var snap = /(?:#|,)snap\b/.test(hash);

  var mm = gsap.matchMedia();
  mm.add({ desk: '(min-width: 900px)', small: '(max-width: 899px)', reduce: '(prefers-reduced-motion: reduce)' }, function (ctx) {
    // Reduced motion: the CSS end state stays as it is (numbers at their value, band at -6 degrees, no bar).
    if (forced || ctx.conditions.reduce) return;
    var cleanups = [];

    /* --- red progress bar: the scroll of the whole page --- */
    gsap.fromTo('.prog', { scaleX: 0 }, { scaleX: 1, ease: 'none', scrollTrigger: { start: 0, end: 'max', scrub: true, invalidateOnRefresh: true } });

    /* --- banner: the band turns from -10 to -2 degrees while it crosses the screen, the word slides the other way --- */
    gsap.timeline({ defaults: { ease: 'none', duration: 1 }, scrollTrigger: { trigger: '#download', start: 'top bottom', end: 'bottom top', scrub: true, invalidateOnRefresh: true } })
      .fromTo('#band', { rotation: -10 }, { rotation: -2 }, 0)
      .fromTo('#bandW', { x: function () { return 0.15 * innerWidth; } }, { x: function () { return -0.15 * innerWidth; } }, 0);

    /* --- pricing and FAQ blocks come in from below; the big numbers count up (ease-out, 1.3 s) --- */
    if (!snap) {
      var counters = all('#pricing .count').map(function (el) {
        var item = { el: el, to: parseFloat(el.getAttribute('data-to')), value: { count: 0 } };
        el.textContent = '0';
        return item;
      });
      gsap.set('.en', { opacity: 0, y: 26 });
      ScrollTrigger.batch('.en', {
        start: 'top 90%', once: true,
        onEnter: function (batch) {
          gsap.to(batch, { opacity: 1, y: 0, duration: 0.6, ease: 'power3.out', stagger: 0.08, overwrite: true });
          counters.forEach(function (c) {
            if (!batch.some(function (el) { return el.contains(c.el); })) return;
            gsap.to(c.value, {
              count: c.to, duration: 1.3, ease: 'power3.out', snap: { count: 1 },
              onUpdate: function () { c.el.textContent = c.value.count; }
            });
          });
        }
      });
      cleanups.push(function () { counters.forEach(function (c) { gsap.killTweensOf(c.value); c.el.textContent = c.to; }); });
    }

    /* --- hero phone follows the mouse: up to 7 degrees sideways and 5 up and down (mouse only) --- */
    if (!snap && matchMedia('(pointer: fine)').matches) {
      var pin = document.querySelector('.pw .pin'), tiltX = null, tiltY = null;
      var tilt = function (e) {
        if (!tiltX) {
          // built on the first move, after the intro has finished with the same element
          gsap.set(pin, { transformPerspective: 1400 });
          tiltX = gsap.quickTo(pin, 'rotationX', { duration: 0.6, ease: 'power3' });
          tiltY = gsap.quickTo(pin, 'rotationY', { duration: 0.6, ease: 'power3' });
        }
        tiltY((e.clientX / innerWidth - 0.5) * 14);
        tiltX(-(e.clientY / innerHeight - 0.5) * 10);
      };
      if (pin) {
        addEventListener('mousemove', tilt, { passive: true });
        cleanups.push(function () { removeEventListener('mousemove', tilt); });
      }
    }

    return function () { cleanups.forEach(function (fn) { fn(); }); };
  });
})();
