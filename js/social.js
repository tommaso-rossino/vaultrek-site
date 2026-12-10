/* Vaultrek site: "Post it. Plan it. See how it did." (T1571). GSAP 3 + ScrollTrigger, same pattern as js/ai.js.
   The markup and css/social.css are the calm end state (three screens in a row). With motion allowed this file adds .live:
   the section is pinned (+=200% desktop, +=190% mobile), one phone stays in the middle and one scrubbed timeline of length 1
   changes its screen three times with a red blade (wrapper up, content down: a wipe, only transforms).
   Steps on the 0-1 timeline are in T below and in design/sito/ibrido-social/scheda.md. */
(function () {
  'use strict';
  var sec = document.getElementById('social');
  if (!sec) return;

  var hash = location.hash;
  var forced = /(?:#|,)reduced\b/.test(hash);
  var snap = /(?:#|,)snap\b/.test(hash);
  var q = function (s) { return sec.querySelector(s); };
  var qa = function (s) { return [].slice.call(sec.querySelectorAll(s)); };

  var pin = q('.xpin'), xl = q('.xl'), xr = q('.xr'), xpw = q('.xpw'), scr = q('.xscr'), shots = q('.xshots');
  var blade = q('.xblade'), steps = qa('.xs'), nets = qa('.xnets li'), one = q('.xone'), ex = q('.xex');
  var shot = {};
  qa('.xw').forEach(function (w) { shot[w.getAttribute('data-shot')] = w; });
  var hl = function (k) { return shot[k].querySelector('.xhl'); };

  /* phone in (0-0.08), networks (0.06-0.20), tap on Connect Instagram, cuts [start, length], notes, steps, closing line */
  var T = {
    phone: [0, 0.08], nets: [0.06, 0.14], tap: 0.15,
    cut1: [0.20, 0.05], hl1: 0.255,
    step2: 0.29, cut2: [0.34, 0.06], hl2: 0.44, call2: 0.46, out2: 0.58,
    step3: 0.59, cut3: [0.64, 0.06], hl3: 0.74, call3: 0.76,
    one: [0.86, 0.08]
  };

  function loadNow() { qa('img[loading="lazy"]').forEach(function (img) { img.loading = 'eager'; }); }
  if (snap) loadNow(); // proof photos: nothing may still be loading

  var gsap = window.gsap, ScrollTrigger = window.ScrollTrigger;
  if (!gsap || !ScrollTrigger) return; // no library: the calm version stays

  // The screens live in the row (calm) or inside the live phone, under the status bar.
  function toPhone() { if (shots.parentNode !== scr) scr.appendChild(shots); }
  function toRow() { if (shots.parentNode !== xr) xr.insertBefore(shots, xr.querySelector('.xnets')); }

  // Mobile: the phone goes under the texts and is scaled to the room left, 64 px above the bottom.
  function fitSmall() {
    var top = xl.querySelector('.xsteps').getBoundingClientRect().bottom - pin.getBoundingClientRect().top + 14;
    var room = pin.offsetHeight - top - 64;
    xr.style.top = Math.round(top) + 'px';
    xpw.style.setProperty('--k', Math.min(1, room / 650).toFixed(3));
  }
  // Desktop (T1573): the text column is centred in the pinned screen; on short screens (a 4-line Italian title, 720 px high)
  // it is scaled down so it stays between the fixed header and the bottom. At 1440x900 nothing changes.
  var head = document.getElementById('top');
  function fitDesk() {
    xl.style.top = ''; xl.style.transform = ''; xl.style.transformOrigin = '';
    var h = xl.offsetHeight, H = pin.offsetHeight, top = (head ? head.offsetHeight : 0) + 16;
    var k = Math.min(1, (H - top - 24) / h);
    if (k >= 1 && H / 2 - h / 2 >= top) return; // fits as designed: centred by css
    xl.style.top = Math.round(Math.max(top, H / 2 - h * k / 2)) + 'px';
    xl.style.transform = k < 1 ? 'scale(' + k.toFixed(3) + ')' : 'none';
    xl.style.transformOrigin = '0 0';
  }
  function unfit() {
    xr.style.top = ''; xpw.style.removeProperty('--k');
    xl.style.top = ''; xl.style.transform = ''; xl.style.transformOrigin = '';
  }

  var mm = gsap.matchMedia();
  mm.add({ desk: '(min-width: 900px)', small: '(max-width: 899px)', reduce: '(prefers-reduced-motion: reduce)' }, function (ctx) {
    var desk = ctx.conditions.desk;
    if (forced || ctx.conditions.reduce) return;

    sec.classList.add('live');
    toPhone();
    var fit = desk ? fitDesk : fitSmall;
    fit(); addEventListener('resize', fit);
    var io = 'power2.inOut', out = 'power3.out';
    var SH = function () { return shots.offsetHeight; };

    var tl = gsap.timeline({
      defaults: { ease: 'none' },
      scrollTrigger: {
        trigger: sec, start: 'top top', end: desk ? '+=200%' : '+=190%',
        pin: pin, scrub: snap ? true : 0.6, invalidateOnRefresh: true,
        onRefreshInit: fit
      }
    });

    // (1) the phone comes up, the four networks light up around it, a tap on Connect Instagram
    tl.fromTo(xpw, { y: 90, opacity: 0 }, { y: 0, opacity: 1, duration: T.phone[1], ease: out }, T.phone[0]);
    if (desk) {
      nets.forEach(function (li, i) {
        tl.fromTo(li, { opacity: 0, x: i % 2 ? -24 : 24 }, { opacity: 1, x: 0, duration: 0.05, ease: out }, T.nets[0] + i * 0.03);
      });
      tl.to(nets, { opacity: 0, duration: 0.04 }, T.step2 - 0.01);
    }
    var tap = shot.connect.querySelector('.xtap');
    tl.fromTo(tap, { opacity: 0, scale: 0.5 }, { opacity: 0.55, scale: 1, duration: 0.02, ease: out }, T.tap)
      .to(tap, { opacity: 0, scale: 1.5, duration: 0.025 }, T.tap + 0.025);

    // the cut: the new screen wipes up from the bottom, its content stays still (moved back in px: .xin is as tall as
    // the image, not as the screen), the blade rides the edge
    function cut(k, at) {
      var w = shot[k], inner = w.querySelector('.xin');
      tl.fromTo(w, { yPercent: 100 }, { yPercent: 0, duration: at[1], ease: io }, at[0])
        .fromTo(inner, { y: function () { return -w.offsetHeight; } }, { y: 0, duration: at[1], ease: io }, at[0])
        .fromTo(blade, { y: SH }, { y: 0, duration: at[1], ease: io, immediateRender: false }, at[0])
        .set(blade, { opacity: 1 }, at[0] + 0.001)
        .set(blade, { opacity: 0 }, at[0] + at[1]);
    }
    cut('connected', T.cut1);
    cut('plan', T.cut2);
    cut('results', T.cut3);

    // the highlights and the notes of moments 2 and 3
    function ring(el, at) {
      if (el.classList.contains('u')) tl.fromTo(el, { scaleX: 0 }, { scaleX: 1, duration: 0.04, ease: out }, at); // underline: drawn left to right (origin in css)
      else tl.fromTo(el, { opacity: 0, scale: 1.12 }, { opacity: 1, scale: 1, duration: 0.04, ease: out }, at);
    }
    ring(hl('connected'), T.hl1);
    ring(hl('plan'), T.hl2);
    ring(hl('results'), T.hl3);
    if (desk) {
      var c2 = q('.xcall.c2'), c3 = q('.xcall.c3');
      tl.fromTo(c2, { opacity: 0, x: 24 }, { opacity: 1, x: 0, duration: 0.06, ease: out }, T.call2)
        .to(c2, { opacity: 0, duration: 0.04 }, T.out2)
        .fromTo(c3, { opacity: 0, x: 24 }, { opacity: 1, x: 0, duration: 0.06, ease: out }, T.call3);
    }

    // the steps: desktop = red mark + full colour on the active one; mobile = only the active one is shown
    function step(from, to, at) {
      if (desk) {
        // .xm grows from its top (transform-origin in css/social.css); it shrinks towards its bottom by moving down as
        // much as it is tall, so only transforms are tweened (proof-end.py ALLOWED)
        var mark = from.querySelector('.xm');
        tl.to(mark, { scaleY: 0, y: function () { return mark.offsetHeight; }, duration: 0.04, ease: io }, at)
          .to(from.querySelector('.xb'), { opacity: 0.32, duration: 0.04 }, at)
          .fromTo(to.querySelector('.xm'), { scaleY: 0, y: 0 }, { scaleY: 1, y: 0, duration: 0.04, ease: io, immediateRender: false }, at + 0.02)
          .fromTo(to.querySelector('.xb'), { opacity: 0.32 }, { opacity: 1, duration: 0.04, immediateRender: false }, at + 0.02);
      } else {
        tl.to(from, { opacity: 0, y: -12, duration: 0.03 }, at)
          .fromTo(to, { opacity: 0, y: 12 }, { opacity: 1, y: 0, duration: 0.03, immediateRender: false }, at + 0.025);
      }
    }
    step(steps[0], steps[1], T.step2);
    step(steps[1], steps[2], T.step3);

    // (4) the closing line: publishing is in the plan
    tl.fromTo(one, { opacity: 0, y: 16 }, { opacity: 1, y: 0, duration: T.one[1], ease: out }, T.one[0]);
    if (!desk) tl.to(ex, { opacity: 0, duration: 0.03 }, T.one[0]);
    tl.set({}, {}, 1); // exactly 1 long: the steps above are fractions of the pinned scroll
    // This pin is created after end.js, whose triggers sit below it: refresh in page order (not creation order), so they
    // count its spacer (otherwise the closing banner is 2 screens early) and it counts the pins above it.
    ScrollTrigger.sort();

    // the screens start loading 1000 px before the section reaches the screen
    ScrollTrigger.create({ trigger: sec, start: 'top bottom+=1000', once: true, onEnter: loadNow });

    return function () {
      sec.classList.remove('live');
      removeEventListener('resize', fit);
      unfit();
      toRow();
    };
  });
})();
