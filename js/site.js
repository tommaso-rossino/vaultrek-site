/* Vaultrek site: skeleton behaviour (T1445). No libraries yet: GSAP + ScrollTrigger and Lenis arrive with the hero.
   Address options for the proof photos: #reduced = no motion, #snap = no transitions. */
(function () {
  'use strict';
  var root = document.documentElement;
  var hash = location.hash;
  var reduced = /(?:#|,)reduced\b/.test(hash) || matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduced) root.classList.add('rm');
  if (/(?:#|,)snap\b/.test(hash)) root.classList.add('snap');

  /* Languages (T1455): /it/ and /es/ are the same page one folder down, so the scripts build image paths from
     VAULTREK_ROOT and take their texts from the JSON block of the page (written by tools/build-lang.py).
     The language of the home page last opened is remembered for the English-only pages. Nothing is redirected. */
  window.VAULTREK_ROOT = root.getAttribute('data-root') || '';
  var texts = {};
  try { texts = JSON.parse(document.getElementById('i18n').textContent); } catch (e) { /* no block: scripts keep the markup texts */ }
  window.VAULTREK_TEXT = texts;
  try { localStorage.setItem('vaultrek-lang', root.lang || 'en'); } catch (e) { /* private mode: nothing to remember */ }

  /* Script chunks (T1585): the page itself loads GSAP, Lenis, this file and the hero. The other scripts are listed in
     <script data-chunk="near|far" data-src="..."> tags, which run nothing (tools/pack.py turns each list into one file).
     "near" (ScrollTrigger, #girato, #story, end.js) is fetched once the page is parsed; "far" (the scenes from #ai down)
     when #ai is two screens from the top of the window (one below its bottom), before following a link to a section
     below #ai, at the first Tab key, and at once when the address opens below #ai or asks for the proof photos (#snap, #reduced).
     A scroll check, not an IntersectionObserver: the off-screen web views of the proof tools still get scroll events.
     The pins of "far" make the page longer: once it is in (and the page has loaded) everything is measured again, a
     visitor who got below #ai first (a fast fling, the scroll bar) is kept on the section they were looking at, and an
     address that opened below #ai is followed again, unless the visitor has already moved. */
  var chunks = {}, farReady = false, parsed = false, moved = false;
  var firstFar = document.getElementById('ai');
  var sections = [].slice.call(document.querySelectorAll('main > section'));
  function tops() { return sections.map(function (el) { return el.getBoundingClientRect().top + scrollY; }); }
  var loaded = new Promise(function (done) {
    if (document.readyState === 'complete') done();
    else addEventListener('load', function () { setTimeout(done, 0); }); // after the load handler of ScrollTrigger
  });
  ['wheel', 'touchstart', 'keydown', 'pointerdown'].forEach(function (type) {
    addEventListener(type, function () { moved = true; }, { passive: true, capture: true, once: true });
  });
  function chunk(name) {
    if (chunks[name]) return chunks[name];
    var tags = [].slice.call(document.querySelectorAll('script[data-chunk="' + name + '"]'));
    var before = null; // where the sections were before the scenes of "far" ran
    chunks[name] = (name === 'far' ? chunk('near') : Promise.resolve()).then(function () {
      if (name === 'far') before = tops();
      return Promise.all(tags.map(function (tag) {
        return new Promise(function (done) {
          var s = document.createElement('script');
          s.src = tag.getAttribute('data-src');
          s.async = false; // run in the listed order
          s.onload = s.onerror = function () { done(); }; // a missing file leaves its section in the calm end state
          document.body.appendChild(s);
        });
      }));
    }).then(function () {
      // The load event measures every ScrollTrigger again; pins added after it need the same, in page order.
      var ST = window.ScrollTrigger;
      if (name !== 'far') {
        // js/hero.js builds its pin in its own .then of this promise, so after this callback: sort once that pin is in,
        // or #story and #ultra would start one screen early (measured without the hero pin) until "far" arrives (T1588).
        setTimeout(function () {
          if (!ST) return;
          ST.sort();
          if (document.readyState === 'complete') ST.refresh();
        }, 0);
        return;
      }
      return loaded.then(function () {
        if (ST) { ST.sort(); ST.refresh(); } // js/hero.js resizes Lenis on every refresh
        farReady = true;
        // the section edge nearest to the top of the window (old layout) moved by the pins added above it: follow it
        var k = 0;
        before.forEach(function (top, i) { if (Math.abs(top - scrollY) < Math.abs(before[k] - scrollY)) k = i; });
        var shift = tops()[k] - before[k];
        if (Math.abs(shift) > 1) scrollTo(0, scrollY + shift);
        var target = document.getElementById(hash.slice(1));
        if (!moved && location.hash === hash && belowFar(target)) target.scrollIntoView();
      });
    });
    return chunks[name];
  }
  window.VaultrekChunk = chunk;
  function belowFar(el) {
    return !!(el && firstFar && (el === firstFar || firstFar.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING));
  }
  // A link to a section below #ai: its place is only right once the scenes above it are in, so wait for them.
  addEventListener('click', function (e) {
    var a = !farReady && e.target.closest && e.target.closest('a[href*="#"]');
    if (!a || a.pathname !== location.pathname || !belowFar(document.getElementById(a.hash.slice(1)))) return;
    e.preventDefault();
    e.stopImmediatePropagation(); // capture on window runs before the Lenis anchor handler
    chunk('far').then(function () { a.click(); });
  }, true);
  // Keyboard: the scenes of "far" hide some links until their moment (the button of #day); fetched at the first Tab,
  // a focus that walks down the page never lands on a link that is about to be hidden.
  var wantFar = false;
  addEventListener('keydown', function (e) {
    if (e.key !== 'Tab' || wantFar) return;
    wantFar = true;
    if (parsed) chunk('far');
  }, true);
  addEventListener('focusin', function (e) { if (parsed && belowFar(e.target)) chunk('far'); }, true);

  var header = document.getElementById('top');
  var hero = document.getElementById('hero');
  var foot = document.getElementById('foot');
  var desktop = matchMedia('(min-width: 900px)');

  // Two cheap reads per scroll event: no frame throttling needed.
  function paint() {
    // Desktop: transparent over the hero, solid once the hero has gone. Mobile: solid as soon as the page moves.
    header.classList.toggle('solid', desktop.matches ? hero.getBoundingClientRect().bottom < 80 : scrollY > 12);
    if (foot.getBoundingClientRect().top < innerHeight * 0.85) foot.classList.add('seen');
    if (parsed && !chunks.far && firstFar && firstFar.getBoundingClientRect().top < innerHeight * 2) chunk('far');
  }

  addEventListener('scroll', paint, { passive: true });
  addEventListener('resize', paint);
  paint();
  // After the hero has run (deferred scripts run before this event), so its pin is the first one ScrollTrigger measures.
  document.addEventListener('DOMContentLoaded', function () {
    parsed = true;
    chunk('near');
    if (wantFar || /(?:#|,)(?:snap|reduced)\b/.test(hash) || belowFar(document.getElementById(hash.slice(1)))) chunk('far');
    paint();
  });
})();
