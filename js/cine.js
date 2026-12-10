/* Vaultrek site: cinematic chapter on the home page (T1567). Glue between #cine and js/scroll-sequence.js (T1493-T1500):
   reads img/seq/manifest.json, mounts the engine when the chapter is about to come on screen, shows the real percentage
   (bytes of the first group) in the preloader and takes it away when the first group is on the canvas.
   Reduced motion (system setting or #reduced): the engine draws ONE frame and creates no pin, and the page reserves no
   scroll space. Without GSAP/ScrollTrigger the chapter is the same single frame.
   Address options for the proofs: #reduced, #slow (pretend a 3g line), #phone (pretend a 390 px screen). */
(function () {
  'use strict';

  var sec = document.getElementById('cine');
  var Seq = window.VaultrekSequence;
  if (!sec || !Seq) return;

  var root = document.documentElement;
  var hash = location.hash;
  var flag = function (k) { return new RegExp('(?:#|,)' + k + '(?:,|$)').test(hash); };
  var reduced = root.classList.contains('rm') || matchMedia('(prefers-reduced-motion: reduce)').matches;
  var canPin = !reduced && !!(window.gsap && window.ScrollTrigger);
  var pin = sec.querySelector('.cine-pin');
  var canvas = sec.querySelector('canvas');
  var load = sec.querySelector('.cine-load');
  var number = load.querySelector('b');
  var bar = load.querySelector('progress');
  var started = false;
  var api = window.VaultrekCine = { mounted: false, ready: false, percent: 0, steps: [], reduced: reduced, error: '', seq: null };

  var env = Seq.readEnv(window);
  if (reduced) env.reducedMotion = true;
  if (flag('slow')) env.effectiveType = '3g';
  if (flag('phone')) env.viewportWidth = 390;

  // the scroll space of the pin is reserved before anything loads, so the pin appearing moves nothing below it
  if (canPin) sec.classList.add('c-live');

  function show(p) {
    api.percent = p;
    api.steps.push(p);
    number.textContent = p + '%';
    load.setAttribute('aria-valuenow', String(p));
    bar.value = p; // an attribute, not a style: a scroll that starts the engine changes no inline style
  }

  function fail(error) {
    api.error = (error && error.message) || String(error);
    if (api.ready) return; // a frame missing in the background: the engine covers it with the nearest one, the pin stays
    sec.classList.remove('c-live'); // no pin to wait for: the still photo stays and the page keeps its height
    sec.classList.add('c-ready');
  }

  function start() {
    if (started) return;
    started = true;
    sec.classList.add('c-on');
    var base = new URL(root.getAttribute('data-root') || '', location.href);
    var manifestUrl = new URL('img/seq/manifest.json', base).href;
    fetch(manifestUrl).then(function (res) {
      if (!res.ok) throw new Error('manifest answered ' + res.status);
      return res.json();
    }).then(function (manifest) {
      // frame paths in the manifest are relative to the manifest itself
      Object.keys(manifest.variants).forEach(function (size) {
        var v = manifest.variants[size];
        v.path = new URL(v.path.replace('{n}', 'NUMBER'), manifestUrl).href.replace('NUMBER', '{n}'); // {n} would be escaped
      });
      api.mounted = true;
      api.seq = Seq.mount({
        canvas: canvas,
        trigger: pin,
        manifest: manifest,
        scrub: true,
        stillAt: 0.5,
        env: env,
        onProgress: show,
        onReady: function () {
          show(100);
          api.ready = true;
          sec.classList.add('c-ready');
          if (canPin && window.ScrollTrigger) window.ScrollTrigger.refresh();
        },
        onError: fail
      });
    }).catch(fail);
  }

  // starts one screen before the chapter shows up; a page opened below it starts when the visitor scrolls back up
  if (typeof IntersectionObserver === 'function') {
    var watcher = new IntersectionObserver(function (entries) {
      if (entries.some(function (e) { return e.isIntersecting; })) { watcher.disconnect(); start(); }
    }, { rootMargin: '100% 0px 100% 0px' });
    watcher.observe(sec);
  } else {
    start();
  }
})();
