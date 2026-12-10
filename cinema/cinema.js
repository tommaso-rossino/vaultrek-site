/* Vaultrek cinematic scroll page (T1718). Direction and timings from the approved prototype
   design/sito-cinema/prototipo.html (T1717): 5 pinned scenes, everything a pure function of the scroll position
   (plus the timed intro of scene 1). No libraries.
   - One requestAnimationFrame loop, running only while something changes (scroll, resize, intro).
   - Layout is read only in measure() (load, resize, fonts): each frame uses window.scrollY and cached offsets,
     and writes only transform and opacity.
   - Still page (no class "mo" on <html>): prefers-reduced-motion, Save-Data, #reduced / #still / #lowpower,
     or Low Power Mode on a touch device (requestAnimationFrame capped near 30 fps, see probeLowPower()). */
(function () {
  'use strict';
  var root = document.documentElement;
  var $ = function (s, c) { return (c || document).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || document).querySelectorAll(s)); };
  var mq = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  var STILL_HASH = /(^|[#,])(reduced|still|lowpower)\b/;

  // --- small maths ---
  var clamp = function (v, a, b) { return v < a ? a : v > b ? b : v; };
  var seg = function (p, a, b) { return clamp((p - a) / (b - a), 0, 1); };   // p -> 0..1 between a and b
  var lerp = function (a, b, t) { return a + (b - a) * t; };
  var easeOut = function (t) { return 1 - Math.pow(1 - t, 3); };            // close to "enter" 0,0,0,1
  var easeIO = function (t) { return t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
  var f1 = function (n) { return n.toFixed(1); };
  var f3 = function (n) { return n.toFixed(3); };
  var pad = function (n) { return n < 10 ? '0' + n : '' + n; };

  // --- elements (all looked up once) ---
  var s1 = $('#s1'), s2 = $('#s2'), s3 = $('#s3'), s4 = $('#s4'), s5 = $('#s5');
  var scenes = [s1, s2, s3, s4, s5];
  if (!s1 || !s5) return;
  var phone = $('.phone'), glow = $('.glow'), glowImgs = $$('.glow img'), screens = $$('.screen img');
  var stageVeil = $('.stage .veil');
  var title = $('.title'), sub = $('.sub'), hint = $('.hint'), open = $('.open');
  var steps = $$('.step'), ticks = $$('.ticks i'), ticksBox = $('.ticks'), shade2 = $('.s2 .shade');
  var inner2 = $('.s2 .inner'), veil2 = $('.s2 .veil');
  var inner3 = $('.s3 .inner'), veil3 = $('.s3 .veil');
  var inner4 = $('.s4 .inner'), veil4 = $('.s4 .veil');
  var layers = $$('.s4 .layer').map(function (L) { return { el: L, d: parseFloat(L.getAttribute('data-depth')) || 0 }; });
  var vault = $('.vault'), head4 = $('.priv h2'), kick4 = $('.priv .kick'), items4 = $$('.priv li');
  var strip = $('.strip'), bands = $$('.lb'), h5 = $('.end h2'), lead5 = $('.end .lead'), cta = $('.cta'), small5 = $('.end .small');
  var bar = $('.bar'), hudN = $('.hud-n'), hudName = $('.hud-name'), hudTc = $('.hud-tc');
  var names = scenes.map(function (s) { return s.getAttribute('data-name'); });

  // Title and big sentence: one <span> per word (the text stays text, readable without JS).
  function words(el) {
    var parts = el.textContent.trim().split(/\s+/);
    el.textContent = '';
    return parts.map(function (w, i) {
      var s = document.createElement('span');
      s.className = 'w'; s.textContent = w;
      el.appendChild(s);
      if (i < parts.length - 1) el.appendChild(document.createTextNode(' '));
      return s;
    });
  }
  var titleWords = words(title);
  var sayWords = words($('.line-text')), lines = [];

  var still = !root.classList.contains('mo');
  var vh = 0, vw = 0, narrow = false, intro0 = 0, introDone = false, dirty = true, running = false;
  var top = [0, 0, 0, 0, 0], hgt = [1, 1, 1, 1, 1], maxScroll = 1, stripW = 0;
  var live = [true, true, true, true, true];   // scenes near the screen (IntersectionObserver)
  var lastHud = -1, lastTc = '';

  function measure() {
    vh = root.clientHeight; vw = root.clientWidth; narrow = vw <= 900;
    var y = window.scrollY || window.pageYOffset || 0;
    scenes.forEach(function (s, i) {
      top[i] = s.getBoundingClientRect().top + y;
      hgt[i] = Math.max(s.offsetHeight, 1);
    });
    maxScroll = Math.max(root.scrollHeight - vh, 1);
    stripW = strip ? strip.scrollWidth : 0;
    // group the words of scene 3 by line (it changes with the width)
    lines = []; var t = null, cur = null;
    sayWords.forEach(function (w) {
      if (w.offsetTop !== t) { t = w.offsetTop; cur = []; lines.push(cur); }
      cur.push(w);
    });
    dirty = true;
  }

  function clearInline() {
    $$('[style*="transform"],[style*="opacity"]').forEach(function (el) {
      if (el.classList.contains('scene') || el.classList.contains('tile') || el.tagName === 'IMG' && el.closest('.tile')) return;
      el.style.transform = ''; el.style.opacity = '';
    });
    screens.forEach(function (im) { im.style.opacity = ''; im.style.transform = ''; });
    glowImgs.forEach(function (im) { im.style.opacity = ''; });
  }

  // Switch between the moving page and the still page, keeping the visitor on the same scene.
  function setStill(on) {
    if (on === still) return;
    var y = window.scrollY, at = 0;
    scenes.forEach(function (s, i) { if (top[i] - y <= vh * .5) at = i; });
    still = on;
    root.classList.toggle('mo', !on);
    if (on) clearInline();
    measure();
    if (y > 8) window.scrollTo(0, Math.round(top[at]));
    kick();
  }

  // --- the direction: a pure function of the scroll (plus the intro clock) ---
  function render(now) {
    if (still) return false;
    var y = window.scrollY || window.pageYOffset || 0;

    // INTRO, timed (first arrival only): title words one by one, then the phone rises.
    var it = introDone ? 1 : clamp((now - intro0) / 1700, 0, 1);
    if (y - top[0] > 8) { introDone = true; it = 1; }
    if (it >= 1) introDone = true;
    var ms = it * 1700;

    for (var i = 0; i < titleWords.length; i++) {
      var tw = easeOut(seg(ms, 120 + i * 110, 120 + i * 110 + 520));
      titleWords[i].style.opacity = f3(tw);
      titleWords[i].style.transform = 'translateY(' + f3((1 - tw) * .45) + 'em)';
    }
    var tSub = easeOut(seg(ms, 900, 1500));

    // SCENE 1 -> 2: t1 = 0 when s1 is at the top, 1 when scene 2 pins.
    var t1 = clamp((y - top[0]) / hgt[0], 0, 1);
    // Scenes 2-4 are covered by the next one during the last screen of their pinned stretch: their own
    // timings run on the clean part only (pinned and not covered yet), so no text is read under a cover.
    var t2 = clamp((y - top[1]) / Math.max(hgt[1] - 2 * vh, 1), 0, 1);
    var rise = easeOut(seg(ms, 450, 1700));                     // the phone rises from below

    // title: moves away while the phone reaches the centre
    var away = easeIO(seg(t1, .05, .6));
    open.style.transform = 'translateY(' + f1(-away * vh * .06) + 'px) scale(' + (1 - away * .06).toFixed(4) + ')';
    open.style.opacity = f3(1 - seg(t1, .25, .62));
    sub.style.opacity = f3(tSub * (1 - seg(t1, .05, .3)));
    hint.style.opacity = f3(seg(ms, 1400, 1700) * (1 - seg(t1, 0, .08)));

    // phone: position, rotation and scale along t1 (rises) and t2 (straightens and grows)
    var peek = narrow ? vh * .56 : vh * .5;                     // at rest only its top shows
    var c1 = easeIO(seg(t1, .1, 1)), c2 = easeIO(seg(t2, 0, .3));
    var py = lerp(peek, 0, c1) + (1 - rise) * vh * .7;
    var px = 0;
    if (!narrow) px = lerp(0, vw * .17, c2);
    else py += lerp(0, -vh * .12, c2);
    var rz = lerp(lerp(-14, -6, c1), 0, c2);
    var ry = lerp(lerp(34, 18, c1), 0, c2);
    var rx = lerp(lerp(16, 6, c1), 0, c2);
    var sc = lerp(lerp(.84, .94, c1), narrow ? 1 : 1.1, c2);

    // COVER: each scene slides over the previous one, which darkens and steps back a little.
    function covered(prevInner, veil, nextTop) {
      var o = clamp(1 - (nextTop - y) / vh, 0, 1);
      if (prevInner) prevInner.style.transform = o > 0 ? 'translateY(' + f1(-o * vh * .06) + 'px) scale(' + (1 - o * .05).toFixed(4) + ')' : '';
      if (veil) veil.style.opacity = f3(o * .75);
      return o;
    }
    var o3 = covered(inner2, veil2, top[2]);
    stageVeil.style.opacity = f3(o3 * .75);
    covered(inner3, veil3, top[3]);
    covered(inner4, veil4, top[4]);

    phone.style.transform = 'translate3d(' + f1(px) + 'px,' + f1(py) + 'px,0) perspective(1800px) rotateX(' + rx.toFixed(2) +
      'deg) rotateY(' + ry.toFixed(2) + 'deg) rotateZ(' + rz.toFixed(2) + 'deg) scale(' + sc.toFixed(4) + ')' +
      (o3 > 0 ? ' translateY(' + (-o3 * 4).toFixed(2) + '%)' : '');
    glow.style.transform = 'translate3d(' + f1(px) + 'px,' + f1(py) + 'px,0)';
    glow.style.opacity = f3(seg(t1, .2, .9) * .9);

    // screens: 4 stretches inside t2, with a short fade and a small upward slide
    var span = [.12, .34, .56, .78];                            // where each screen starts
    for (var k = 0; k < 4; k++) {
      var inn = k === 0 ? 1 : seg(t2, span[k] - .05, span[k] + .03);
      var out = k === 3 ? 0 : seg(t2, span[k + 1] - .05, span[k + 1] + .03);
      var w = inn * (1 - out);
      if (screens[k]) {
        screens[k].style.opacity = k === 0 ? '1' : f3(inn);     // each screen covers the previous one
        screens[k].style.transform = 'translateY(' + ((1 - easeOut(inn)) * 6).toFixed(2) + '%)';
      }
      if (glowImgs[k]) glowImgs[k].style.opacity = f3(w);
      if (steps[k]) {
        var cap0 = seg(t2, .06, .14);                           // captions enter after the phone straightens
        var so = w * (k === 0 ? cap0 : 1);
        steps[k].style.opacity = f3(so);
        steps[k].style.transform = (narrow ? '' : 'translateY(-50%) ') + 'translateY(' + f1((1 - so) * 18) + 'px)';
      }
      if (ticks[k]) {
        var fk = k === 3 ? seg(t2, span[3], .98) : seg(t2, span[k], span[k + 1]);
        ticks[k].style.transform = 'scaleX(' + f3(t2 < .06 ? 0 : fk) + ')';
      }
    }
    var cap = seg(t2, .06, .14);
    if (ticksBox) ticksBox.style.opacity = f3(cap);
    if (shade2) shade2.style.opacity = f3(cap);

    // SCENE 3: the sentence lights up line by line
    if (live[2]) {
      var p3 = clamp((y - top[2]) / Math.max(hgt[2] - 2 * vh, 1), 0, 1);
      var q = seg(p3, .05, .78) * lines.length;
      for (var li = 0; li < lines.length; li++) {
        var lo = f3(.2 + .8 * easeOut(clamp(q - li, 0, 1)));
        for (var wi = 0; wi < lines[li].length; wi++) lines[li][wi].style.opacity = lo;
      }
    }

    // SCENE 4: layers at different speeds (parallax) and three lines entering in a row
    if (live[3]) {
      var pv = clamp((vh - (top[3] - y)) / hgt[3], 0, 1);        // 0 = enters from below, 1 = end
      layers.forEach(function (L) { L.el.style.transform = 'translate3d(0,' + f1((.5 - pv) * L.d * vh * 1.2) + 'px,0)'; });
      var pc = clamp((y - top[3] + vh) / Math.max(hgt[3] - vh, 1), 0, 1);  // 0 = enters, 1 = scene 5 starts to cover
      var vt = easeOut(seg(pc, .25, .55));
      vault.style.transform = 'translateY(' + f1((.5 - pv) * vh * .1) + 'px) scale(' + lerp(.8, 1, vt).toFixed(4) + ')';
      vault.style.opacity = f3(vt);
      var ht = easeOut(seg(pc, .3, .5));
      head4.style.opacity = kick4.style.opacity = f3(ht);
      head4.style.transform = 'translateY(' + f1((1 - ht) * 28) + 'px)';
      items4.forEach(function (item, n) {
        var lt = easeOut(seg(pc, .45 + n * .1, .6 + n * .1));
        item.style.opacity = f3(lt);
        item.style.transform = 'translateX(' + f1((1 - lt) * -24) + 'px)';
      });
    }

    // SCENE 5: the strip of screens slides, the cinema bands close, then the button
    if (live[4]) {
      var p5 = clamp((vh - (top[4] - y)) / hgt[4], 0, 1);
      strip.style.opacity = f3(seg(p5, .1, .4) * .55);
      strip.style.transform = 'translate3d(' + f1(lerp(vw * .1, -stripW + vw * .9, p5)) + 'px,0,0)';
      var lb = f3(easeIO(seg(p5, .45, .75)));
      bands.forEach(function (b) { b.style.transform = 'scaleY(' + lb + ')'; });
      var e = easeOut(seg(p5, .42, .62));
      h5.style.opacity = f3(e);
      h5.style.transform = 'translateY(' + f1((1 - e) * 30) + 'px) scale(' + lerp(.96, 1, e).toFixed(4) + ')';
      var e2 = easeOut(seg(p5, .55, .7)), e3 = easeOut(seg(p5, .6, .76));
      lead5.style.opacity = f3(e2);
      cta.style.opacity = f3(e3);
      cta.style.transform = 'translateY(' + f1((1 - e3) * 14) + 'px)';
      small5.style.opacity = f3(e3);
    }

    // top bar (progress = selection, like the app progress bars) and "timecode"
    var pg = clamp(y / maxScroll, 0, 1);
    bar.style.transform = 'scaleX(' + pg.toFixed(4) + ')';
    var cur = 0;
    for (var s = 0; s < 5; s++) if (top[s] - y <= vh * .5) cur = s;
    if (cur !== lastHud) { lastHud = cur; hudN.textContent = '0' + (cur + 1); hudName.textContent = names[cur]; }
    var fr = Math.round(pg * 45 * 24), tc = '00:' + pad(Math.floor(fr / 1440)) + ':' + pad(Math.floor(fr / 24) % 60) + ':' + pad(fr % 24);
    if (tc !== lastTc) { lastTc = tc; hudTc.textContent = tc; }

    return !introDone;                                           // true = the intro needs more frames
  }

  // one rAF loop, on only when needed (scroll, resize, intro)
  function loop(now) {
    var more = render(now);
    if (more || dirty) { dirty = false; requestAnimationFrame(loop); } else running = false;
  }
  function kick() { dirty = true; if (!running && !still) { running = true; requestAnimationFrame(loop); } }

  if ('IntersectionObserver' in window) {
    live = [false, false, false, false, false];
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { live[scenes.indexOf(e.target)] = e.isIntersecting; });
      kick();
    }, { rootMargin: '50% 0px 50% 0px' });
    scenes.forEach(function (s) { io.observe(s); });
  }

  // "Early access" and the skip link: in the moving page, land where scene 5 shows its button.
  function toEnd(smooth) {
    var y = Math.round(top[4] + hgt[4] - vh);
    try { window.scrollTo({ top: y, behavior: smooth ? 'smooth' : 'auto' }); } catch (e) { window.scrollTo(0, y); }
  }
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href="#s5"]');
    if (!a || still) return;
    e.preventDefault();
    toEnd(a.classList.contains('btn2'));
    if (cta) cta.focus({ preventScroll: true });
  });
  // Keyboard focus inside scene 5 (button, footer links): show the scene in its final state.
  s5.addEventListener('focusin', function () {
    if (!still && (window.scrollY || 0) < top[4] + hgt[4] - vh - 2) toEnd(false);
  });

  window.addEventListener('scroll', kick, { passive: true });
  window.addEventListener('resize', function () { measure(); kick(); });
  window.addEventListener('load', function () { measure(); kick(); });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { measure(); kick(); });
  function wantsStill() { return STILL_HASH.test(location.hash) || !!(mq && mq.matches); }
  window.addEventListener('hashchange', function () { setStill(wantsStill() || lowPower); });
  if (mq) {
    var onMq = function () { setStill(wantsStill() || lowPower); };
    if (mq.addEventListener) mq.addEventListener('change', onMq); else if (mq.addListener) mq.addListener(onMq);
  }

  // Low Power Mode on iPhone: there is no API for it, but Safari then caps requestAnimationFrame near 30 fps.
  // After load, on touch screens only, time 40 frames: a median above 25 ms means the still page.
  var lowPower = false;
  function probeLowPower() {
    if (still || !(window.matchMedia && matchMedia('(pointer: coarse)').matches)) return;
    var t = [], prev = 0;
    function tick(now) {
      if (prev) t.push(now - prev);
      prev = now;
      if (t.length < 40) { requestAnimationFrame(tick); return; }
      t.sort(function (a, b) { return a - b; });
      var median = t[20];
      window.__cinemaFrameMs = median;
      if (median > 25 && !document.hidden) {
        lowPower = true;
        try { sessionStorage.setItem('vk-still', '1'); } catch (e) {}
        setStill(true);
      }
    }
    requestAnimationFrame(tick);
  }
  window.addEventListener('load', function () { setTimeout(probeLowPower, 600); });

  // For the scene photos: __go('s2', 0.5) = scene 2 halfway through its pinned stretch.
  window.__go = function (id, p) {
    var i = scenes.indexOf(document.getElementById(id));
    if (i < 0) return -1;
    measure();
    introDone = true;
    // p = 0..1 over the clean pinned part (scenes 2-4 stop before the next scene starts to cover them)
    window.scrollTo(0, Math.round(top[i] + Math.max(hgt[i] - (i > 0 && i < 4 ? 2 : 1) * vh, 1) * p));
    live = [true, true, true, true, true];
    render(performance.now());
    return window.scrollY;
  };
  // For the smoothness check: scroll to y, draw that frame now, return the time the direction took (ms).
  window.__at = function (y) {
    introDone = true;
    window.scrollTo(0, y);
    live = [true, true, true, true, true];
    var t0 = performance.now();
    render(t0);
    return performance.now() - t0;
  };

  intro0 = performance.now();
  measure();
  if (still) clearInline(); else kick();
})();
