/* Vaultrek site: scene A "From footage to first cut" (T1556). GSAP 3 + ScrollTrigger (+ Lenis on a page without hero.js).
   Reference: design/sito-nuovo/A-dal-girato-al-taglio/palco.html and scheda.md (T1553).
   The footage becomes a cloud of dots coloured by the real photos (24 clips x 12 x 21 = 6,048 on desktop, a quarter on
   phones); the scroll gathers them into 24 clips, the dull ones fall away, 7 kept clips turn into photos and close into
   one 9:16 cut; the counter goes from 06:12 of footage to 00:30. One 2D canvas, drawn as a function of the progress p.
   Three versions:
   - live: the canvas (desktop and fast devices);
   - still: three webp frames (img/girato/) cross-faded by the scroll, on iPhone, Save-Data, low memory or few cores,
     and when the live canvas runs under 50 fps in its first 2 s on screen (Low Power Mode caps it at 30);
   - calm: prefers-reduced-motion, #reduced or no GSAP: nothing moves, css/girato.css shows the end state.
   Usage: VaultrekGirato.init('#girato', { root: '', lenis: false }). On the home page it starts by itself (T1557), see the last lines.
   Address options for the proof photos: #snap (no loop, renders on the scroll event), t=4.2 (clock), #reduced,
   #live / #still (force a version), #iphone (pretend to be an iPhone). */
(function () {
  'use strict';

  var DESK_Q = '(min-width: 900px)';
  var KEPT_AT = [2, 5, 9, 12, 16, 19, 22];          // where the 7 kept clips sit among the 24
  var KEPT_G = [1, 2, 3, 4, 5, 6, 7];               // their photos: img/clip/gNN.webp, colours from mNN.webp
  var OTHERS = ['m08', 'q01', 'm09', 'q03', 'm10', 'q05', 'm11', 'q07', 'm12', 'q09', 'm13', 'q11', 'm14', 'q13', 'q15', 'q17', 'q19'];
  var GRID = { desk: [12, 21], small: [6, 11] };    // dots per clip: 6,048 on desktop, 1,584 on phones
  var FPS_MIN = 50, FPS_WINDOW = 2000;              // scheda.md: under 50 fps in the first 2 s -> frames
  var STILLS = { cloud: 0, grid: 0.315, kept: 0.635 }; // progress of the 3 webp frames (tools/make-girato-stills.py)
  var CUT_EVERY = 0.7;                              // seconds per clip when the cut plays

  var hash = location.hash;
  var flag = function (k) { return new RegExp('(?:#|,)' + k + '(?:,|$|=)').test(hash); };
  var hashNum = function (k, d) { var m = new RegExp('(?:#|,)' + k + '=([0-9.]+)').exec(hash); return m ? +m[1] : d; };

  var clamp = function (x) { return x < 0 ? 0 : x > 1 ? 1 : x; };
  var seg = function (p, a, b) { return clamp((p - a) / (b - a)); };
  var ease = function (t) { return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
  var lerp = function (a, b, t) { return a + (b - a) * t; };
  /* window of a text block: 0 outside, 1 inside, fade of f at the edges */
  var win = function (p, a, b, f) {
    if (a <= 0) return p <= b ? 1 : clamp(1 - (p - b) / f);
    if (b >= 1) return clamp((p - a) / f);
    return Math.min(clamp((p - a) / f), clamp(1 - (p - b) / f));
  };
  var rng = function (s) {
    return function () {
      s |= 0; s = s + 0x6D2B79F5 | 0;
      var t = Math.imul(s ^ s >>> 15, 1 | s);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  };
  var mmss = function (s) { s = Math.round(s); return ('0' + Math.floor(s / 60)).slice(-2) + ':' + ('0' + s % 60).slice(-2); };
  var n2 = function (i) { return (i < 10 ? '0' : '') + i; };

  /* the 24 clips: kept ones use the small copy of their big photo, the others the small and square photos */
  function clipNames() {
    var names = [], o = 0;
    for (var c = 0; c < 24; c++) {
      var k = KEPT_AT.indexOf(c);
      names.push(k >= 0 ? 'm' + n2(KEPT_G[k]) : OTHERS[o++]);
    }
    return names;
  }

  /* ---------- colours and dots ---------- */
  function sample(images, gx, gy) {
    var cv = document.createElement('canvas');
    cv.width = gx; cv.height = gy;
    var ctx = cv.getContext('2d', { willReadFrequently: true });
    return images.map(function (im) {
      ctx.clearRect(0, 0, gx, gy);
      var iw = im.naturalWidth || 1, ih = im.naturalHeight || 1, s = Math.min(iw / 9, ih / 16);
      try { ctx.drawImage(im, (iw - 9 * s) / 2, (ih - 16 * s) / 2, 9 * s, 16 * s, 0, 0, gx, gy); } catch (e) { /* broken photo: grey */ }
      var px;
      try { px = ctx.getImageData(0, 0, gx, gy).data; } catch (e) { px = null; } // file:// pages taint the canvas
      var out = [];
      for (var i = 0; i < gx * gy; i++) {
        out.push(px ? 'rgb(' + px[i * 4] + ',' + px[i * 4 + 1] + ',' + px[i * 4 + 2] + ')' : 'rgb(128,128,128)');
      }
      return out;
    });
  }
  function makeDots(colours, gx, gy) {
    var r = rng(7), dots = [];
    for (var c = 0; c < 24; c++) {
      var st = r(), kept = KEPT_AT.indexOf(c);
      for (var y = 0; y < gy; y++) for (var x = 0; x < gx; x++) {
        dots.push({ c: c, gx: x, gy: y, rgb: colours[c][y * gx + x], ang: r() * 6.283, rad: Math.pow(r(), 0.75), d: r(), ph: r() * 6.283, st: st, kept: kept });
      }
    }
    return { dots: dots, gx: gx, gy: gy };
  }

  /* ---------- layout inside the art box (w x h), as in palco.html ---------- */
  function layout(w, h, desk) {
    var L = { w: w, h: h, cx: w / 2, cy: h / 2 };
    if (desk) {
      var g = w * 0.012, tw = (w - 7 * g) / 8, th = tw * 16 / 9, gy0 = (h - 3 * th - 2 * g) / 2;
      L.grid = function (c) { return [(c % 8) * (tw + g), gy0 + Math.floor(c / 8) * (th + g), tw, th]; };
      var kg = w * 0.014, kw = (w - 6 * kg) / 7, kh = kw * 16 / 9;
      L.row = function (k) { return [k * (kw + kg), (h - kh) / 2, kw, kh]; };
      L.frame = [w * 0.2975, h * 0.02, w * 0.405, h * 0.96];
      L.rx = w * 0.48; L.ry = h * 0.46; L.dot = Math.max(1.6, w * 0.0036);
    } else {
      var sg = w * 0.022, gw = (w - 5 * sg) / 6, gh = gw * 16 / 9, sy0 = (h - 4 * gh - 3 * sg) / 2;
      L.grid = function (c) { return [(c % 6) * (gw + sg), sy0 + Math.floor(c / 6) * (gh + sg), gw, gh]; };
      var mg = w * 0.028, mw = (w - 3 * mg) / 4, mh = mw * 16 / 9, my0 = (h - 2 * mh - mg * 1.2) / 2;
      L.row = function (k) {
        var rr = k < 4 ? 0 : 1, cc = rr ? k - 4 : k, n = rr ? 3 : 4, x0 = (w - (n * mw + (n - 1) * mg)) / 2;
        return [x0 + cc * (mw + mg), my0 + rr * (mh + mg * 1.2), mw, mh];
      };
      L.frame = [w * 0.14, h * 0.02, w * 0.72, h * 0.96];
      L.rx = w * 0.47; L.ry = h * 0.45; L.dot = Math.max(1.4, w * 0.006);
    }
    return L;
  }

  /* a photo drawn "cover" in a rectangle with round corners */
  function cover(ctx, im, x, y, w, h, r, a) {
    if (!im || !im.naturalWidth || w < 1 || h < 1 || a <= 0.01) return;
    var iw = im.naturalWidth, ih = im.naturalHeight, s = Math.max(w / iw, h / ih), sw = w / s, sh = h / s;
    ctx.save();
    ctx.globalAlpha = a;
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(x, y, w, h, r); else ctx.rect(x, y, w, h);
    ctx.clip();
    ctx.drawImage(im, (iw - sw) / 2, (ih - sh) / 2, sw, sh, x, y, w, h);
    ctx.restore();
  }

  /* the whole canvas picture at progress p and clock t; the 9:16 cut after p .78 is HTML (.g-cut) */
  function draw(ctx, L, set, photos, p, t) {
    ctx.clearRect(0, 0, L.w, L.h);
    var img = seg(p, 0.55, 0.63), merge = seg(p, 0.645, 0.78);
    if (merge >= 1) return;
    var dots = set.dots, gx = set.gx, gy = set.gy, drift = 1 - seg(p, 0.1, 0.2);
    for (var i = 0; i < dots.length; i++) {
      var D = dots[i], kept = D.kept >= 0;
      if (kept && img >= 1) continue;
      var spin = t * 0.05 * (D.d - 0.5);
      var x = L.cx + Math.cos(D.ang + spin) * D.rad * L.rx + Math.sin(t * 0.7 + D.ph) * 6 * drift;
      var y = L.cy + Math.sin(D.ang + spin) * D.rad * L.ry + Math.cos(t * 0.6 + D.ph) * 6 * drift;
      var g = L.grid(D.c), cw = g[2] / gx;
      var a = ease(seg(p, 0.1 + D.st * 0.07 + D.d * 0.03, 0.21 + D.st * 0.07 + D.d * 0.03));
      x = lerp(x, g[0] + (D.gx + 0.5) * cw, a);
      y = lerp(y, g[1] + (D.gy + 0.5) * (g[3] / gy), a);
      var sz = lerp(L.dot, cw * 0.78, a), alpha = lerp(0.75, 1, a);
      if (!kept) { // the dull clips go dark and fall
        var f = ease(seg(p, 0.32 + D.st * 0.08, 0.42 + D.st * 0.08));
        y += f * f * L.h * 0.55 * (0.6 + D.d * 0.6);
        x += f * (D.d - 0.5) * 40;
        alpha *= 1 - f;
      } else {
        var rw = L.row(D.kept), b = ease(seg(p, 0.47, 0.58)), kc = rw[2] / gx;
        x = lerp(x, rw[0] + (D.gx + 0.5) * kc, b);
        y = lerp(y, rw[1] + (D.gy + 0.5) * (rw[3] / gy), b);
        sz = lerp(sz, kc * 0.82, b);
        alpha *= 1 - img;
      }
      if (alpha <= 0.01) continue;
      ctx.globalAlpha = alpha;
      ctx.fillStyle = D.rgb;
      ctx.fillRect(x - sz / 2, y - sz / 2, sz, sz);
    }
    ctx.globalAlpha = 1;
    // the 7 kept clips become real photos, then fly into the 9:16 frame
    if (img > 0) {
      var fr = L.frame;
      for (var k = 0; k < 7; k++) {
        var rk = L.row(k), mk = ease(seg(p, 0.645 + k * 0.012, 0.72 + k * 0.012));
        cover(ctx, photos[k], lerp(rk[0], fr[0], mk), lerp(rk[1], fr[1], mk), lerp(rk[2], fr[2], mk), lerp(rk[3], fr[3], mk), lerp(4, 14, mk), img);
      }
    }
  }

  /* ---------- the section ---------- */
  function init(sec, opts) {
    sec = typeof sec === 'string' ? document.querySelector(sec) : sec || document.getElementById('girato');
    if (!sec || sec.girato) return sec && sec.girato;
    opts = opts || {};
    var root = opts.root != null ? opts.root : window.VAULTREK_ROOT || '';
    var snap = flag('snap'), forcedCalm = flag('reduced');
    var gsap = window.gsap, ScrollTrigger = window.ScrollTrigger;
    // woken: the scene has started its canvas or frames; requested: images it asked for; frames: its ticker calls (T1562)
    var api = { mode: 'calm', why: forcedCalm ? 'reduced' : '', woken: false, requested: 0, frames: 0 };
    sec.girato = api;
    if (snap) [].forEach.call(sec.querySelectorAll('.g-cut img'), function (im) { im.loading = 'eager'; }); // proof photos: nothing still loading
    if (!gsap || !ScrollTrigger) { api.why = 'no gsap'; return api; } // the end state stays

    var $ = function (s) { return sec.querySelector(s); };
    var box = $('.g-box'), cv = $('canvas'), cut = $('.g-cut'), logo = $('.g-logo');
    // Bridge (home page, T1554): the scene is not the end of the page, so the 9:16 cut and the counter stay and there is no logo.
    var bridge = sec.classList.contains('g-bridge') || !logo;
    var blocks = [].map.call(sec.querySelectorAll('.g-blk'), function (el) { return { el: el, w: el.getAttribute('data-w').split(',').map(Number) }; });
    var count = $('.g-count b'), label = $('.g-count span');
    var labels = [label.getAttribute('data-a'), label.getAttribute('data-b')];
    var photos = [].slice.call(cut.querySelectorAll('img'));
    var bars = [].slice.call(sec.querySelectorAll('.g-bar b'));
    var cap = $('.g-cap');
    var stills = {};
    [].forEach.call(sec.querySelectorAll('.g-still'), function (im) { stills[im.getAttribute('data-k')] = im; });
    var endTexts = { count: count.textContent, label: label.textContent };

    // colours: small photos, loaded once, sampled per grid size
    var names = clipNames(), sources = null, sets = {};
    function loadSources(done) {
      if (sources) { if (sources.ready) done(); else sources.wait.push(done); return; }
      sources = { list: [], ready: false, wait: [done] };
      var left = names.length;
      api.requested += left;
      names.forEach(function (n) {
        var im = new Image();
        im.decoding = 'async';
        im.onload = im.onerror = function () {
          if (--left) return;
          sources.ready = true;
          sec.setAttribute('data-ready', '1');
          sources.wait.splice(0).forEach(function (f) { f(); });
        };
        im.src = root + 'img/clip/' + n + '.webp';
        sources.list.push(im);
      });
    }
    function dotsFor(desk) {
      var key = desk ? 'desk' : 'small';
      if (!sets[key] && sources && sources.ready) {
        var g = GRID[key];
        sets[key] = makeDots(sample(sources.list, g[0], g[1]), g[0], g[1]);
      }
      return sets[key];
    }
    function loadPhotos() {
      photos.forEach(function (im) {
        var s = im.getAttribute('data-src');
        im.loading = 'eager';
        if (s && !im.getAttribute('src')) { im.src = s; api.requested++; }
        if (im.decode) im.decode().catch(function () { /* broken photo: the frame stays empty */ });
      });
    }

    // inline styles are written only when they change
    function put(el, prop, v) {
      var memo = el.gMemo || (el.gMemo = {});
      if (memo[prop] === v) return;
      memo[prop] = v;
      el.style[prop] = v;
    }
    function text(el, v) { if (el.textContent !== v) el.textContent = v; }

    /* texts, counter, cut and logo: the same in both moving versions */
    var playingNow = -1;
    function paintHTML(p, t, live) {
      blocks.forEach(function (B) {
        var o = win(p, B.w[0], B.w[1], 0.025);
        put(B.el, 'opacity', String(+o.toFixed(3)));
        put(B.el, 'transform', 'translateY(' + ((1 - o) * 18).toFixed(1) + 'px)');
      });
      var foot = p < 0.32 ? 372 : lerp(372, 108, ease(seg(p, 0.32, 0.5)));
      if (p >= 0.5) foot = lerp(108, 30, ease(seg(p, 0.66, 0.8)));
      text(count, mmss(foot));
      text(label, p > 0.64 ? labels[1] : labels[0]);
      put(count.parentNode, 'opacity', bridge ? '1' : String(+(1 - seg(p, 0.84, 0.88)).toFixed(3)));
      var merge = seg(p, 0.645, 0.78), shrink = bridge ? 0 : ease(seg(p, 0.86, 0.95));
      var shown = live ? (merge >= 1 ? 1 : 0) : seg(p, 0.62, 0.66);
      put(cut, 'opacity', String(+(shown * (1 - shrink)).toFixed(3)));
      put(cut, 'transform', 'scale(' + lerp(1, 0.28, shrink).toFixed(3) + ')');
      put(cap, 'opacity', String(+clamp(1 - shrink / 0.3).toFixed(3)));
      var playing = live && merge >= 1 ? Math.floor(t / CUT_EVERY) % 7 : 0;
      if (playing !== playingNow) {
        photos.forEach(function (im, k) { im.classList.toggle('on', k === playing); });
        bars.forEach(function (b, k) { b.classList.toggle('on', k <= playing); b.classList.toggle('now', k === playing); });
        playingNow = playing;
      }
      if (!logo) return;
      var lo = seg(p, 0.9, 0.96);
      put(logo, 'opacity', String(+lo.toFixed(3)));
      put(logo.firstElementChild, 'transform', 'scale(' + lerp(0.9, 1, lo).toFixed(3) + ')');
    }
    function paintStills(p) {
      var o = {
        cloud: 1 - seg(p, 0.1, 0.16),
        grid: seg(p, 0.1, 0.16) * (1 - seg(p, 0.45, 0.52)),
        kept: seg(p, 0.45, 0.52) * (1 - seg(p, 0.62, 0.66))
      };
      Object.keys(o).forEach(function (k) { if (stills[k]) put(stills[k], 'opacity', String(+o[k].toFixed(3))); });
    }

    function progress() {
      var r = sec.getBoundingClientRect(), span = r.height - innerHeight;
      return span > 0 ? clamp(-r.top / span) : 0;
    }

    /* one moving version; returns its cleanup */
    function start(desk, mode, why) {
      api.mode = mode; api.why = why;
      sec.classList.add('gx', mode);
      sec.setAttribute('data-mode', mode);
      sec.setAttribute('data-why', why);
      var live = mode === 'live';
      var size = { w: 0, h: 0, dpr: 1 }, L = null, ctx = null, woken = false;
      var t0 = performance.now(), lastP = -1, ready = !live;
      var meter = { frames: 0, ms: 0, last: 0, done: snap || why === 'forced' };
      var triggers = [], off = [];

      function measure() {
        size.w = box.clientWidth; size.h = box.clientHeight;
        size.dpr = Math.min(2, window.devicePixelRatio || 1);
        if (live && woken) { // the canvas gets its pixels only when the scene is reached
          cv.width = Math.round(size.w * size.dpr); cv.height = Math.round(size.h * size.dpr);
          L = layout(size.w, size.h, desk);
          lastP = -1;
        }
      }
      function render(p, t) {
        if (live && ready) {
          // the cloud drifts with the clock; after p .2 the canvas changes only with the scroll
          if (p !== lastP || p < 0.2) {
            ctx.setTransform(size.dpr, 0, 0, size.dpr, 0, 0);
            draw(ctx, L, dotsFor(desk), photos, p, t);
            lastP = p;
          }
        } else if (!live) {
          paintStills(p);
        }
        paintHTML(p, t, live);
      }
      function clock() { return snap ? hashNum('t', 0) : (performance.now() - t0) / 1000; }
      function now() { render(progress(), clock()); }

      function tick() {
        api.frames++;
        var at = performance.now();
        if (!meter.done && ready && !document.hidden) {
          var dt = meter.last ? at - meter.last : 0;
          if (dt > 0 && dt < 250) { meter.ms += dt; meter.frames++; } // long gaps: tab switch or a stall, not the frame rate
          if (meter.ms >= FPS_WINDOW) {
            meter.done = true;
            var fps = meter.frames * 1000 / meter.ms;
            sec.setAttribute('data-fps', String(Math.round(fps)));
            if (fps < FPS_MIN) { gsap.delayedCall(0, function () { swap('still', 'fps'); }); return; }
          }
        }
        meter.last = at;
        now();
      }

      /* T1562: nothing is loaded or drawn before the scene comes on screen (it sits right under the hero, so a margin
         ahead would fire at load); the 9:16 photos are needed only at p .55, well after this */
      function wake() {
        if (woken) return;
        woken = api.woken = true;
        if (live) {
          ctx = cv.getContext('2d');
          measure();
          loadSources(function () { ready = true; dotsFor(desk); now(); });
        } else {
          // decoded up front: an image at opacity 0 is not painted, so WebKit would decode it only when it fades in
          Object.keys(stills).forEach(function (k) {
            stills[k].decoding = 'sync';
            stills[k].src = root + 'img/girato/' + (desk ? 'd' : 'm') + '-' + k + '.webp';
            api.requested++;
            if (stills[k].decode) stills[k].decode().catch(function () { /* missing frame: the cut still shows */ });
          });
        }
        loadPhotos();
      }

      measure();
      var r0 = sec.getBoundingClientRect();
      if (snap || (r0.top < innerHeight && r0.bottom > 0)) wake(); // proof photos, or a page opened inside the scene

      var resize = function () { measure(); now(); };
      addEventListener('resize', resize);
      off.push(function () { removeEventListener('resize', resize); });
      if (snap) {
        // proof photos: an off-screen web view never fires requestAnimationFrame, so draw on the scroll event itself
        addEventListener('scroll', now, { passive: true });
        off.push(function () { removeEventListener('scroll', now); });
      } else {
        var on = false;
        var toggle = function (active) {
          if (active === on) return;
          on = active;
          meter.last = 0;
          if (on) wake();
          if (on) gsap.ticker.add(tick); else gsap.ticker.remove(tick);
        };
        triggers.push(ScrollTrigger.create({ trigger: sec, start: 'top bottom', end: 'bottom top', onToggle: function (st) { toggle(st.isActive); } }));
        off.push(function () { toggle(false); });
      }
      now();

      return function () {
        triggers.forEach(function (st) { st.kill(); });
        off.forEach(function (f) { f(); });
        sec.classList.remove('gx', mode);
        sec.removeAttribute('data-mode');
        // back to the end state of the markup
        sec.querySelectorAll('[style]').forEach(function (el) { el.removeAttribute('style'); el.gMemo = null; });
        photos.forEach(function (im, k) { im.classList.toggle('on', k === 0); });
        bars.forEach(function (b, k) { b.classList.toggle('on', k === 0); b.classList.toggle('now', k === 0); });
        playingNow = -1;
        text(count, endTexts.count);
        text(label, endTexts.label);
        api.mode = 'calm';
      };
    }

    /* which version: forced by the address, then the cheap device checks; fps decides later */
    function pick() {
      if (flag('still')) return ['still', 'forced'];
      if (flag('live')) return ['live', 'forced'];
      var ua = flag('iphone') ? 'iPhone' : navigator.userAgent;
      if (/iPhone|iPod/.test(ua)) return ['still', 'iphone'];
      var c = navigator.connection;
      if (c && c.saveData) return ['still', 'save-data'];
      if (navigator.deviceMemory && navigator.deviceMemory < 4) return ['still', 'memory'];
      if (navigator.hardwareConcurrency && navigator.hardwareConcurrency < 4) return ['still', 'cpu'];
      return ['live', 'fast'];
    }

    var stop = null, deskNow = true;
    function swap(mode, why) {
      if (stop) stop();
      stop = start(deskNow, mode, why);
      ScrollTrigger.refresh();
    }

    var mm = gsap.matchMedia();
    mm.add({ desk: DESK_Q, small: '(max-width: 899px)', reduce: '(prefers-reduced-motion: reduce)' }, function (ctx) {
      if (forcedCalm || ctx.conditions.reduce) { api.mode = 'calm'; api.why = 'reduced'; return; }
      deskNow = ctx.conditions.desk;
      var m = pick();
      stop = start(deskNow, m[0], m[1]);
      return function () { if (stop) stop(); stop = null; };
    });

    var lenis = null;
    if (opts.lenis && window.Lenis && !snap && !forcedCalm && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
      lenis = new window.Lenis({ autoRaf: false, anchors: true });
      lenis.on('scroll', ScrollTrigger.update);
      var raf = function (time) { lenis.raf(time * 1000); };
      gsap.ticker.add(raf);
      gsap.ticker.lagSmoothing(0);
    }

    /* proof tools: one picture of the scene at p, w x h pixels, transparent background (webp frames of the fallback) */
    api.frame = function (p, w, h, desk) {
      var set = dotsFor(desk);
      if (!set) return '';
      var c = document.createElement('canvas');
      c.width = w; c.height = h;
      draw(c.getContext('2d'), layout(w, h, desk), set, photos, p, 0);
      return c.toDataURL('image/png');
    };
    /* proof tools: average ms to draw one frame at the current box size, over n frames across the scroll */
    api.bench = function (n) {
      var desk = matchMedia(DESK_Q).matches, set = dotsFor(desk);
      if (!set) return -1;
      var dpr = Math.min(2, window.devicePixelRatio || 1), w = box.clientWidth, h = box.clientHeight;
      var c = document.createElement('canvas');
      c.width = Math.round(w * dpr); c.height = Math.round(h * dpr);
      var x = c.getContext('2d'), L = layout(w, h, desk);
      var run = function () {
        var t0 = performance.now();
        for (var i = 0; i < n; i++) {
          x.setTransform(dpr, 0, 0, dpr, 0, 0);
          draw(x, L, set, photos, (i / n) * 0.64, i / 60);
        }
        x.getImageData(0, 0, 1, 1); // wait for the GPU to finish
        return (performance.now() - t0) / n;
      };
      run(); // warm-up: the first frames include compiling the draw loop
      var times = [run(), run(), run()].sort(function (a, b) { return a - b; });
      return +times[1].toFixed(2); // median of 3 runs: the Mac runs other jobs too
    };
    api.stills = STILLS;
    api.loadAll = function () { loadPhotos(); loadSources(function () { dotsFor(true); dotsFor(false); }); };
    api.destroy = function () { mm.revert(); if (lenis) { gsap.ticker.remove(raf); lenis.destroy(); } sec.girato = null; };
    return api;
  }

  window.VaultrekGirato = { init: init };

  // Home page (T1557): the scene starts by itself. hero.js owns Lenis there and has already run (script order), so no second Lenis.
  // The proof page prove/7-girato/ has no hero and calls init from its own start.js.
  if (document.getElementById('hero') && document.getElementById('girato')) init('#girato', { lenis: false });
})();
