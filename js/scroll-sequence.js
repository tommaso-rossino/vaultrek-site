/* Vaultrek site: scroll-driven frame sequence on a <canvas> (T1493).
   Loaded by index.html since T1567: js/cine.js mounts it on the cinematic chapter.
   One file, two halves:
   - pure helpers (no DOM), tested by tools/test-scroll-sequence.js with `node --test`;
   - mount(): loads the first group (T1500: the first 12 frames + one out of 8, at most 1.5 MB, declared by the
     manifest) counting its bytes, then opens the page and loads the rest in the background in batches of 16, the
     ones closest to the scroll position first; a frame not loaded yet is replaced by the nearest loaded one.
     Draws on the canvas and follows the scroll with ScrollTrigger (scrub + pin). Reduced motion: one still frame, no pin.
     T1497 (choice "canvas" of ricerca/sito-scroll-video.md): every downloaded frame is kept as a compressed blob, but at
     most 48 (1080) / 24 (720) of them are decoded, the ones around the wanted frame; the others are closed. Where the
     browser says nothing about the line (Safari, Firefox) the first group measures it, and under 1.5 Mbps the
     background loads one frame out of two.
   The manifest (tools/make-sequence-manifest.py) lists the byte size of every frame, so the percentage is
   bytes received / bytes expected, never a timer. */
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.VaultrekSequence = api;
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  var MAX_DPR = 2;
  var MOBILE_WIDTH = 768;
  var SLOW_TYPES = { 'slow-2g': 1, '2g': 1, '3g': 1 };
  var SLOW_DOWNLINK_MBPS = 1.5;
  var MAX_DECODED_1080 = 48, MAX_DECODED_720 = 24;

  /* progress 0..1 -> index 0..count-1. Both ends are reachable: 0 is the first frame, 1 is the last. */
  function frameIndex(progress, count) {
    if (!(count > 0)) return 0;
    var p = Number(progress);
    if (!(p > 0)) return 0; // also NaN and negatives
    if (p >= 1) return count - 1;
    return Math.round(p * (count - 1));
  }

  /* Which files to ask for. env: { reducedMotion, viewportWidth, saveData, effectiveType, downlink }.
     size: '1080' or '720'; step: 1 keeps every frame, 2 keeps one out of two; still: one frame only. */
  function pickVariant(env) {
    env = env || {};
    var slow = !!env.saveData || !!SLOW_TYPES[env.effectiveType] ||
      (typeof env.downlink === 'number' && env.downlink > 0 && env.downlink < SLOW_DOWNLINK_MBPS);
    var mobile = typeof env.viewportWidth === 'number' && env.viewportWidth < MOBILE_WIDTH;
    return {
      size: mobile || slow ? '720' : '1080',
      step: slow ? 2 : 1,
      still: !!env.reducedMotion
    };
  }

  /* Indexes of the frames kept with a step: always the first and the last one, so the story ends where it should. */
  function keptFrames(count, step) {
    var out = [];
    step = step > 1 ? Math.floor(step) : 1;
    for (var i = 0; i < count; i += step) out.push(i);
    if (count > 0 && out[out.length - 1] !== count - 1) out.push(count - 1);
    return out;
  }

  /* Positions of the first group, the only one the preloader waits for: the first `head` positions in a row (what the
     visitor sees first), one out of `every` after them and the last one, so any scroll position already has a frame at
     most every/2 away. Ascending, so position 0 comes first. tools/make-sequence-manifest.py applies the same rule to
     declare the bytes of this group. */
  function firstGroup(count, head, every) {
    var out = [];
    head = Math.max(0, head | 0);
    every = every > 0 ? Math.floor(every) : 0;
    for (var i = 0; i < count; i++) {
      if (i < head || (every && i % every === 0) || i === count - 1) out.push(i);
    }
    return out;
  }

  /* Next background batch: the `size` positions not taken yet that are closest to `center` (the earlier one on a tie),
     nearest first. */
  function nextBatch(center, taken, size) {
    var out = [], count = taken.length;
    center = Math.max(0, Math.min(count - 1, center | 0));
    for (var d = 0; d < count && out.length < size; d++) {
      if (center - d >= 0 && !taken[center - d]) out.push(center - d);
      if (d > 0 && out.length < size && center + d < count && !taken[center + d]) out.push(center + d);
    }
    return out;
  }

  /* Decode window (T1497, ricerca/sito-scroll-video.md section 5): the `size` positions around `center` that may hold
     a decoded bitmap, shifted inward at the ends so it always covers `size` positions. Inclusive bounds. */
  function decodeWindow(center, count, size) {
    if (!(count > 0)) return { from: 0, to: -1 };
    size = Math.max(1, Math.min(count, size | 0));
    center = Math.max(0, Math.min(count - 1, center | 0));
    var from = Math.max(0, Math.min(count - size, center - Math.floor((size - 1) / 2)));
    return { from: from, to: from + size - 1 };
  }

  /* Most decoded bitmaps kept in memory: 48 for the 1080 files (about 380 MB), 24 for the 720 ones (about 84 MB). */
  function decodeLimit(size) {
    return size === '720' ? MAX_DECODED_720 : MAX_DECODED_1080;
  }

  /* Line speed in Mbps from `bytes` received in `ms` milliseconds; 0 when it cannot be told. */
  function lineMbps(bytes, ms) {
    if (!(bytes > 0) || !(ms > 0)) return 0;
    return bytes * 8 / (ms * 1000);
  }

  /* True when the browser says nothing about the line (Safari and Firefox have no navigator.connection): then the
     speed is measured on the first group itself. */
  function needsMeasure(env) {
    env = env || {};
    return !env.reducedMotion && !env.saveData && !env.effectiveType && !(typeof env.downlink === 'number' && env.downlink > 0);
  }

  /* Closest position that is already loaded (ties go to the earlier one); -1 when nothing is loaded. */
  function nearestLoaded(index, loaded) {
    if (loaded[index]) return index;
    for (var d = 1; d < loaded.length; d++) {
      if (index - d >= 0 && loaded[index - d]) return index - d;
      if (index + d < loaded.length && loaded[index + d]) return index + d;
    }
    return -1;
  }

  /* Whole percent of bytes received. 100 only when everything has arrived, never above. */
  function percent(loadedBytes, totalBytes) {
    if (!(totalBytes > 0)) return 0;
    if (loadedBytes >= totalBytes) return 100;
    if (!(loadedBytes > 0)) return 0;
    return Math.min(99, Math.floor(loadedBytes / totalBytes * 100));
  }

  /* Backing store of the canvas: CSS size times the pixel ratio, with the ratio capped at 2. */
  function canvasSize(cssWidth, cssHeight, dpr) {
    var ratio = Math.min(MAX_DPR, Math.max(1, Number(dpr) || 1));
    return { width: Math.max(1, Math.round(cssWidth * ratio)), height: Math.max(1, Math.round(cssHeight * ratio)), ratio: ratio };
  }

  /* Rectangle that makes the frame cover the canvas, centred (same as object-fit: cover). */
  function coverRect(srcW, srcH, dstW, dstH) {
    var scale = Math.max(dstW / srcW, dstH / srcH);
    var w = srcW * scale, h = srcH * scale;
    return { x: (dstW - w) / 2, y: (dstH - h) / 2, width: w, height: h };
  }

  function readEnv(win) {
    var c = win.navigator.connection || win.navigator.mozConnection || win.navigator.webkitConnection || {};
    return {
      reducedMotion: win.matchMedia('(prefers-reduced-motion: reduce)').matches,
      viewportWidth: win.innerWidth,
      saveData: c.saveData,
      effectiveType: c.effectiveType,
      downlink: c.downlink
    };
  }

  /* Downloads one frame and reports every chunk of bytes as it arrives. Resolves with the compressed blob: decoding
     happens later, only inside the decode window. */
  function fetchFrame(url, onBytes) {
    return fetch(url).then(function (res) {
      if (!res.ok) throw new Error('frame ' + url + ' answered ' + res.status);
      if (!res.body || !res.body.getReader) {
        return res.blob().then(function (blob) { onBytes(blob.size); return blob; });
      }
      var reader = res.body.getReader(), chunks = [];
      var type = res.headers.get('content-type') || '';
      function pump() {
        return reader.read().then(function (step) {
          if (step.done) return new Blob(chunks, { type: type });
          chunks.push(step.value);
          onBytes(step.value.byteLength);
          return pump();
        });
      }
      return pump();
    });
  }

  function release(img) {
    if (img && typeof img.close === 'function') img.close(); // ImageBitmap: frees the decoded pixels now
  }

  function decode(blob) {
    if (typeof createImageBitmap === 'function') return createImageBitmap(blob);
    return new Promise(function (resolve, reject) {
      var img = new Image(), url = URL.createObjectURL(blob);
      img.onload = function () { URL.revokeObjectURL(url); resolve(img); };
      img.onerror = function () { URL.revokeObjectURL(url); reject(new Error('frame could not be decoded')); };
      img.src = url;
    });
  }

  /* Runs the jobs with at most `limit` downloads at a time. */
  function pool(jobs, limit) {
    var next = 0;
    function worker() {
      if (next >= jobs.length) return Promise.resolve();
      return jobs[next++]().then(worker);
    }
    var workers = [];
    for (var i = 0; i < Math.min(limit, jobs.length); i++) workers.push(worker());
    return Promise.all(workers);
  }

  var FIRST_HEAD = 12, FIRST_EVERY = 8, BATCH = 16;

  /* options:
       canvas      the <canvas>; its CSS size decides the drawing size (give it height:100svh in the stylesheet)
       trigger     the section that gets pinned (default: the parent of the canvas)
       manifest    { count, first: { head, every, maxBytes }, variants: { '1080': { path: 'img/seq/1080/f{n}.webp',
                   digits: 3, bytes: [..], firstBytes: { '1': .., '2': .. } }, '720': {..} } }  (make-sequence-manifest.py)
       firstGroup  overrides manifest.first.head (default 12); firstEvery overrides manifest.first.every (default 8)
       stillAt     progress of the frame shown with reduced motion (default 0)
       end, scrub  passed to ScrollTrigger (defaults '+=300%' and 0.5)
       env         override of what the browser says (tests and proofs)
       maxDecoded  overrides the decode window (default 48 for 1080, 24 for 720)
       onProgress(percent, loadedBytes, totalBytes)   bytes of the first group, as they arrive; the percent never goes back
       onReady()   the first group is on the canvas: the preloader can go (the rest keeps loading in the background)
       onBatch(frames, wantedFrame)   a background batch starts (proofs)
       onError(error)
     returns { variant, frames, group, line(), progress(p), current(), wanted(), loadedCount(), loadedFrames(),
               decodedFrames(), peakDecoded(), destroy() } */
  function mount(options) {
    var win = window, doc = document;
    var canvas = options.canvas, ctx = canvas.getContext('2d');
    var env = options.env || readEnv(win);
    var variant = pickVariant(env);
    var files = options.manifest.variants[variant.size] || options.manifest.variants['1080'];
    var total = options.manifest.count;
    var stillIndex = frameIndex(options.stillAt || 0, total);
    var frames = variant.still ? [stillIndex] : keptFrames(total, variant.step);
    // blobs: compressed frames, all of them; images: decoded bitmaps, only inside the decode window
    var blobs = new Array(frames.length), images = new Array(frames.length), decoding = new Array(frames.length);
    var limit = options.maxDecoded || decodeLimit(variant.size);
    var view = decodeWindow(0, frames.length, limit);
    var line = { measured: !variant.still && variant.step === 1 && needsMeasure(env), mbps: 0 };
    var rule = options.manifest.first || {};
    var head = options.firstGroup || rule.head || FIRST_HEAD;
    var every = options.firstEvery || rule.every || FIRST_EVERY;
    var group = variant.still ? [0] : firstGroup(frames.length, head, every);
    var requested = new Array(frames.length);
    var drawn = -1, wanted = 0, loadedCount = 0, decodedCount = 0, peak = 0, dead = false, trigger = null, observer = null;
    var clock = win.performance && win.performance.now ? function () { return win.performance.now(); } : Date.now;

    function url(position) {
      var n = String(frames[position] + (files.start || 0));
      while (n.length < (files.digits || 3)) n = '0' + n;
      return files.path.replace('{n}', n);
    }

    function draw(force) {
      var position = nearestLoaded(wanted, images); // nearest decoded frame
      if (position < 0 || (position === drawn && !force)) return; // redraw only when the frame changes
      var img = images[position], rect = coverRect(img.width, img.height, canvas.width, canvas.height);
      ctx.drawImage(img, rect.x, rect.y, rect.width, rect.height);
      drawn = position;
    }

    function resize() {
      var size = canvasSize(canvas.clientWidth, canvas.clientHeight, win.devicePixelRatio);
      if (canvas.width === size.width && canvas.height === size.height) return;
      canvas.width = size.width;
      canvas.height = size.height;
      draw(true); // a resized canvas is blank
    }

    function inView(position) {
      return position >= view.from && position <= view.to;
    }

    function decodeAt(position) {
      decoding[position] = true;
      return decode(blobs[position]).then(function (img) {
        decoding[position] = false;
        if (dead || !inView(position) || images[position]) { release(img); return; }
        images[position] = img;
        decodedCount++;
        peak = Math.max(peak, decodedCount);
        draw(false);
      }, function (error) {
        decoding[position] = false;
        throw error;
      });
    }

    // moves the decode window to the wanted frame: closes the bitmaps that fell out, decodes the loaded ones that came
    // in, nearest first; the blobs stay, so a frame that comes back is decoded again without a download
    function refresh() {
      view = decodeWindow(wanted, frames.length, limit);
      for (var position = 0; position < frames.length; position++) {
        if (images[position] && !inView(position)) {
          release(images[position]);
          images[position] = null;
          decodedCount--;
        }
      }
      for (var d = 0; d < limit; d++) {
        [wanted - d, d ? wanted + d : -1].forEach(function (p) {
          if (inView(p) && blobs[p] && !images[p] && !decoding[p]) decodeAt(p).catch(fail);
        });
      }
    }

    function setProgress(p) {
      var next = frameIndex(p, frames.length);
      if (next !== wanted) {
        wanted = next;
        refresh();
      }
      draw(false);
    }

    function job(position, onBytes) {
      return function () {
        return fetchFrame(url(position), onBytes).then(function (blob) {
          if (dead) return;
          blobs[position] = blob;
          loadedCount++;
          if (inView(position) && !images[position] && !decoding[position]) return decodeAt(position);
        });
      };
    }

    // first group: the percentage is the share of its bytes that has arrived (never the share of frames)
    var firstBytes = 0, got = 0, shown = 0;
    group.forEach(function (position) { requested[position] = true; firstBytes += files.bytes[frames[position]] || 0; });
    function report(p) {
      shown = Math.max(shown, p); // never goes back
      if (options.onProgress) options.onProgress(shown, Math.min(got, firstBytes), firstBytes);
    }
    function count(bytes) {
      got += bytes;
      report(percent(got, firstBytes));
    }

    // the rest, in the background, batch after batch, each one the frames closest to where the visitor is now
    function background() {
      if (dead) return Promise.resolve();
      var batch = nextBatch(wanted, requested, BATCH);
      if (!batch.length) return Promise.resolve();
      batch.forEach(function (position) { requested[position] = true; });
      if (options.onBatch) options.onBatch(batch.map(function (position) { return frames[position]; }), frames[wanted]);
      return pool(batch.map(function (position) {
        var load = job(position, function () {});
        return function () { return load().catch(fail); }; // a missing frame is covered by the nearest loaded one
      }), 3).then(background);
    }

    resize();
    if (typeof ResizeObserver === 'function') {
      observer = new ResizeObserver(resize);
      observer.observe(canvas);
    } else {
      win.addEventListener('resize', resize);
    }
    report(0);

    // no line speed from the browser: the first group measures it, and on a slow line the background skips one frame
    // out of two (the ones keptFrames(total, 2) would drop); a skipped frame is covered by the nearest loaded one
    function measureLine(bytes, ms) {
      line.mbps = lineMbps(bytes, ms);
      if (!(line.mbps > 0 && line.mbps < SLOW_DOWNLINK_MBPS)) return;
      variant.step = 2;
      var keep = {};
      keptFrames(total, 2).forEach(function (frame) { keep[frame] = true; });
      frames.forEach(function (frame, position) { if (!keep[frame]) requested[position] = true; });
    }

    // frame 0 alone first (it is on screen at once), then the rest of the first group
    var started = clock();
    job(group[0], count)().then(function () {
      return pool(group.slice(1).map(function (position) { return job(position, count); }), 6);
    }).then(function () {
      if (dead) return;
      if (line.measured) measureLine(got, clock() - started);
      got = Math.max(got, firstBytes);
      report(100);
      if (!variant.still && win.ScrollTrigger) {
        trigger = win.ScrollTrigger.create({
          trigger: options.trigger || canvas.parentNode,
          start: 'top top',
          end: options.end || '+=300%',
          pin: true,
          scrub: options.scrub === undefined ? 0.5 : options.scrub,
          onUpdate: function (self) { setProgress(self.progress); }
        });
      }
      draw(true);
      if (options.onReady) options.onReady();
      if (variant.still) return;
      var start = function () { background(); }; // not counted by the preloader
      if (doc.readyState === 'complete') start(); else win.addEventListener('load', start, { once: true });
    }).catch(fail);

    function fail(error) {
      if (!dead && options.onError) options.onError(error);
    }

    return {
      variant: variant,
      frames: frames,
      group: group.map(function (position) { return frames[position]; }),
      line: function () { return { measured: line.measured, mbps: line.mbps }; },
      progress: setProgress,
      current: function () { return drawn < 0 ? -1 : frames[drawn]; },
      wanted: function () { return frames[wanted]; },
      loadedCount: function () { return loadedCount; },
      loadedFrames: function () { return frames.filter(function (frame, position) { return !!blobs[position]; }); },
      decodedFrames: function () { return frames.filter(function (frame, position) { return !!images[position]; }); },
      peakDecoded: function () { return peak; },
      destroy: function () {
        dead = true;
        if (trigger) trigger.kill();
        if (observer) observer.disconnect(); else win.removeEventListener('resize', resize);
        images.forEach(release);
      }
    };
  }

  return {
    frameIndex: frameIndex,
    pickVariant: pickVariant,
    keptFrames: keptFrames,
    firstGroup: firstGroup,
    nextBatch: nextBatch,
    decodeWindow: decodeWindow,
    decodeLimit: decodeLimit,
    lineMbps: lineMbps,
    needsMeasure: needsMeasure,
    nearestLoaded: nearestLoaded,
    percent: percent,
    canvasSize: canvasSize,
    coverRect: coverRect,
    readEnv: readEnv,
    mount: mount
  };
});
