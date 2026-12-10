/* Vaultrek site: "A day of editing" (T1537 + T1538, parts 1 and 2 of 3). GSAP 3 + ScrollTrigger, loaded after ai.js (page order).
   Positions and moves come from design/sito-animato/giorno-di-montaggio/prototipo.html: one timeline of 100 positions,
   scrubbed by the scroll over a sticky screen:
   1 (0-18) the line is on a dark screen and the phone rises; 2 (18-42) 12 clips fall into the phone, the column runs,
   the counter goes 0 -> 24, 4 clips keep a red tick and fill the timeline; 3 (42-60) the finished reel is on the
   screen, the phone grows until its screen covers the page and the sunset becomes the background.
   4 (60-86) three words over the sunset, each one at three speeds: colour blocks fast, the word medium, the line
   under it slow. CUT. is cut in two by the blade, RHYTHM. has bars on the beat, POST. has three ticks;
   5 (86-100) the page goes dark, the last line and the button come in (the button breathes in css/giorno.css).
   The height of #day.live in css/giorno.css is 7svh of scroll for each position, plus one screen.
   css/giorno.css is the end state: with reduced motion or without the libraries this file changes nothing. */
(function () {
  'use strict';
  var sec = document.getElementById('day');
  var gsap = window.gsap, ScrollTrigger = window.ScrollTrigger;
  if (!sec || !gsap || !ScrollTrigger) return;

  var hash = location.hash;
  var forced = /(?:#|,)reduced\b/.test(hash);
  var snap = /(?:#|,)snap\b/.test(hash);
  var END = 100, CLIPS = 24;
  var one = function (sel) { return sec.querySelector(sel); };
  var all = function (sel) { return [].slice.call(sec.querySelectorAll(sel)); };

  var stage = one('.dstage'), line = one('#dayLine'), counter = one('#dayN');
  var phone = one('#dayPhone'), screen = one('.dscr'), well = one('.dwell'), column = one('.dcol');
  var strip = one('.dtl'), playhead = one('.dplay');

  /* ---------- the line types itself: every text node becomes typed + not typed yet, so nothing moves ---------- */
  function splitLine() {
    var parts = [], walker = document.createTreeWalker(line, NodeFilter.SHOW_TEXT, null), node;
    var found = [];
    while ((node = walker.nextNode())) found.push(node);
    found.forEach(function (text) {
      var done = document.createElement('span'), rest = document.createElement('span');
      rest.className = 'dun';
      rest.textContent = text.data;
      text.parentNode.insertBefore(done, text);
      text.parentNode.insertBefore(rest, text);
      text.parentNode.removeChild(text);
      parts.push({ text: rest.textContent, done: done, rest: rest });
    });
    return parts;
  }

  var mm = gsap.matchMedia();
  mm.add({ desk: '(min-width: 900px)', small: '(max-width: 899px)', reduce: '(prefers-reduced-motion: reduce)' }, function (ctx) {
    if (forced || ctx.conditions.reduce) return;
    var desk = ctx.conditions.desk;
    sec.classList.add('live');

    var lineHTML = line.innerHTML;
    var parts = splitLine();
    var letters = parts.reduce(function (sum, part) { return sum + part.text.length; }, 0);
    var caret = document.createElement('i');
    caret.className = 'dcaret';
    var caretAt = null;
    function type(n) {
      var left = Math.round(n), at = parts[0];
      parts.forEach(function (part) {
        var take = Math.max(0, Math.min(part.text.length, left));
        left -= take;
        if (take) at = part;
        if (part.done.textContent.length === take) return;
        part.done.textContent = part.text.slice(0, take);
        part.rest.textContent = part.text.slice(take);
      });
      if (at !== caretAt) { caretAt = at; at.rest.parentNode.insertBefore(caret, at.rest); }
    }

    var state = { chars: 0, count: 0 };
    var shown = '';
    function paintCount() {
      var text = String(Math.round(state.count));
      if (text !== shown) { shown = text; counter.textContent = text; }
    }

    // Layout numbers are read without transforms (offset*), so a refresh in the middle of the scroll gets the same values.
    var high = function () { return stage.offsetHeight; };
    // on a phone the caption sits above, so the phone rests lower: at least 0.095 of the screen, and always 20 px under the
    // tallest caption (a short Safari window or a longer language would push the caption onto the phone)
    var captions = [one('#dayCapA'), one('#dayCapB')];
    var rest = function () {
      if (desk) return 0;
      var below = Math.max.apply(null, captions.map(function (cap) { return cap.offsetTop + cap.offsetHeight; }));
      return Math.max(high() * 0.095, below + 20 - (high() - phone.offsetHeight) / 2);
    };
    var vh = function (n) { return function () { return high() * n; }; };
    var cover = function () { return Math.max(stage.offsetWidth / screen.offsetWidth, high() / screen.offsetHeight) * 1.04; };

    if (snap) {
      type(letters); // proof photos: the line is already written
    } else {
      // text only, about 2 s, with a breath at the end of each sentence; starts when the chapter comes into view
      var typing = gsap.timeline({ paused: true, defaults: { ease: 'none' }, onUpdate: function () { type(state.chars); } });
      var upTo = 0;
      parts.forEach(function (part) {
        upTo += part.text.length;
        typing.to(state, { chars: upTo, duration: part.text.length * 0.046 }, upTo === part.text.length ? 0 : '+=0.42');
      });
      type(0);
      ScrollTrigger.create({ trigger: sec, start: 'top 55%', once: true, onEnter: function () { typing.play(); } });
    }

    var tl = gsap.timeline({
      defaults: { ease: 'none' },
      onUpdate: paintCount,
      scrollTrigger: { trigger: sec, start: 'top top', end: 'bottom bottom', scrub: snap ? true : 0.6, invalidateOnRefresh: true }
    });

    // 1 · dark, the line, the phone rises (0-18)
    tl.to('#dayHint', { opacity: 0, duration: 3 }, 0)
      .to('#dayOne', { y: function () { return -0.18 * high(); }, opacity: 0, duration: 7 }, 9)
      .fromTo(phone, { y: high }, { y: rest, duration: 10, ease: 'power2.out' }, 7)
      .fromTo('#dayCapA', { opacity: 0, y: 24 }, { opacity: 1, y: 0, duration: 4 }, 15);

    // 2 · clips land and run inside the screen, 4 are kept (18-42)
    all('.dclip').forEach(function (clip, i) {
      tl.fromTo(clip, { y: function () { return -well.offsetHeight * 1.1; }, rotation: i % 2 ? 7 : -6, opacity: 0 },
        { y: 0, rotation: 0, opacity: 1, duration: 3, ease: 'power3.out' }, 18 + i * 1.15);
    });
    tl.to(state, { count: CLIPS, duration: 18 }, 18)
      .fromTo(column, { y: 0 }, { y: function () { return well.offsetHeight - column.offsetHeight; }, duration: 16 }, 22)
      .to('#dayCapA', { opacity: 0, y: -16, duration: 2 }, 32)
      .fromTo('#dayCapB', { opacity: 0, y: 16 }, { opacity: 1, y: 0, duration: 2 }, 33.5)
      .fromTo(all('.dclip:not(.pk) .ddim'), { opacity: 0 }, { opacity: 0.62, duration: 3 }, 33)
      .fromTo(all('.dclip.pk .ddim'), { opacity: 0 }, { opacity: 1, duration: 2 }, 34)
      .fromTo(playhead, { x: 0 }, { x: function () { return strip.offsetWidth - 2 * playhead.offsetLeft - playhead.offsetWidth; }, duration: 6 }, 35);

    // one tween for each tick and each block of the timeline (a stagger would draw the start state of the first one only)
    all('.dok').forEach(function (tick, i) {
      tl.fromTo(tick, { scale: 0 }, { scale: 1, duration: 2, ease: 'back.out(2)' }, 34 + i * 0.5);
    });
    all('.dtl i').forEach(function (block, i) {
      tl.fromTo(block, { scaleX: 0 }, { scaleX: 1, duration: 1.6 }, 35 + i);
    });

    // 3 · the screen becomes the page (42-60)
    tl.to('#dayCapB', { opacity: 0, y: -16, duration: 3 }, 42)
      .fromTo(one('.dreel.in'), { opacity: 0 }, { opacity: 1, duration: 3 }, 41)
      .to(phone, { y: 0, scale: cover, duration: 14, ease: 'power2.inOut' }, 45)
      .to(one('.disl'), { opacity: 0, duration: 2 }, 45)
      .to(all('.dreel.in span, .dreel.in p'), { opacity: 0, duration: 4 }, 50) // phone-size labels would grow with the zoom
      .fromTo('#dayReel', { opacity: 0 }, { opacity: 1, duration: 2 }, 57.5)
      .set(phone, { opacity: 0 }, 59.6);

    // 4 · three words, three speeds (60-86)
    tl.fromTo('#dayShade', { opacity: 0 }, { opacity: 0.5, duration: 3 }, 59)
      .to('#dayReel .dchip, #dayReel .dtime', { opacity: 0, duration: 2 }, 59.5)
      .fromTo('.dfly i', { y: 0 }, { y: vh(-2.9), duration: 27 }, 59);
    [60, 69, 78].forEach(function (t, i) {
      var word = '#dayW' + (i + 1), said = '#dayS' + (i + 1);
      tl.fromTo(word, { yPercent: -50, y: vh(0.62), opacity: 0 }, { y: vh(0.04), opacity: 1, duration: 3, ease: 'power2.out' }, t)
        .to(word, { y: vh(-0.04), duration: 4 }, t + 3)
        .to(word, { y: vh(-0.62), opacity: 0, duration: 3, ease: 'power2.in' }, t + 7)
        .fromTo(said, { y: vh(0.26), opacity: 0 }, { y: vh(0.02), opacity: 1, duration: 3.4, ease: 'power2.out' }, t + 0.4)
        .to(said, { y: vh(-0.02), duration: 3.4 }, t + 3.8)
        .to(said, { y: vh(-0.24), opacity: 0, duration: 2.2, ease: 'power2.in' }, t + 7.2);
    });
    var beat = [0.9, 0.4, 0.7, 1, 0.3, 0.8, 0.5, 1, 0.6, 0.35, 0.95, 0.45, 0.75, 1, 0.4, 0.65];
    var drift = [0, -14, 6];
    tl.fromTo('.dblade', { scaleX: 0 }, { scaleX: 1, duration: 1.6, ease: 'power2.inOut' }, 62.2)
      .to('.dhi', { xPercent: -3.5, duration: 2 }, 63.6)
      .to('.dlo', { xPercent: 3.5, duration: 2 }, 63.6)
      .to('.dblade', { opacity: 0, duration: 1.5 }, 66.5)
      .fromTo('.dbeats', { y: vh(0.4), opacity: 0 }, { y: vh(-0.4), opacity: 1, duration: 10 }, 69)
      .to('.dbeats', { opacity: 0, duration: 1.5 }, 77.5)
      .to('.dbeats i', { scaleY: function (i) { return beat[i]; }, duration: 1.2, stagger: { each: 0.12, repeat: 5, yoyo: true } }, 69.5)
      .fromTo('.dchips', { y: vh(0.7), opacity: 0 }, { y: vh(-0.46), opacity: 1, duration: 9.5 }, 78)
      .to('.dchips span', { y: function (i) { return drift[i]; }, duration: 9 }, 78)
      .to('.dchips', { opacity: 0, duration: 2 }, 85.5);

    // 5 · the end (86-100); hidden until then, so the button cannot be tapped while it is not there
    tl.to('#dayShade', { opacity: 0.93, duration: 4 }, 86)
      .to('#dayReel', { scale: 1.12, duration: 14 }, 86)
      .fromTo('#dayEnd', { autoAlpha: 0, y: vh(0.1) }, { autoAlpha: 1, y: 0, duration: 6, ease: 'power2.out' }, 88)
      .fromTo('#dayGo', { opacity: 0, scale: 0.8 }, { opacity: 1, scale: 1, duration: 3, ease: 'back.out(2)' }, 92)
      .set({}, {}, END); // the timeline is exactly END long, so the positions above are the ones of the prototype
    paintCount();

    return function () {
      sec.classList.remove('live');
      line.innerHTML = lineHTML;
      counter.textContent = String(CLIPS);
    };
  });
})();
