// Unit tests of the pure helpers of js/scroll-sequence.js (T1493, T1500).
// Usage: node --test sito-web/tools/test-scroll-sequence.js
const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const seq = require(path.join(__dirname, '..', 'js', 'scroll-sequence.js'));

test('frameIndex maps both ends of the progress to the first and the last frame', () => {
  assert.equal(seq.frameIndex(0, 120), 0);
  assert.equal(seq.frameIndex(1, 120), 119);
  assert.equal(seq.frameIndex(0.5, 121), 60);
});

test('frameIndex clamps what is outside 0..1 and survives bad input', () => {
  assert.equal(seq.frameIndex(-0.2, 120), 0);
  assert.equal(seq.frameIndex(1.7, 120), 119);
  assert.equal(seq.frameIndex(NaN, 120), 0);
  assert.equal(seq.frameIndex(undefined, 120), 0);
  assert.equal(seq.frameIndex(0.5, 0), 0);
  assert.equal(seq.frameIndex(0.9, 1), 0);
});

test('frameIndex never goes back while the progress grows and reaches every frame', () => {
  const count = 97, seen = new Set();
  let last = 0;
  for (let step = 0; step <= 10000; step++) {
    const index = seq.frameIndex(step / 10000, count);
    assert.ok(index >= last, 'went back at ' + step);
    assert.ok(Number.isInteger(index) && index >= 0 && index < count);
    seen.add(index);
    last = index;
  }
  assert.equal(seen.size, count);
});

test('pickVariant: desktop on a good line gets every 1080 frame', () => {
  assert.deepEqual(seq.pickVariant({ viewportWidth: 1440, effectiveType: '4g', downlink: 10 }), { size: '1080', step: 1, still: false });
  assert.deepEqual(seq.pickVariant({ viewportWidth: 1440 }), { size: '1080', step: 1, still: false });
  assert.deepEqual(seq.pickVariant(), { size: '1080', step: 1, still: false });
});

test('pickVariant: a phone gets 720, a slow line gets 720 and half the frames', () => {
  assert.deepEqual(seq.pickVariant({ viewportWidth: 390, effectiveType: '4g' }), { size: '720', step: 1, still: false });
  assert.deepEqual(seq.pickVariant({ viewportWidth: 390, effectiveType: '3g' }), { size: '720', step: 2, still: false });
  assert.deepEqual(seq.pickVariant({ viewportWidth: 1440, saveData: true }), { size: '720', step: 2, still: false });
  assert.deepEqual(seq.pickVariant({ viewportWidth: 1440, downlink: 0.8 }), { size: '720', step: 2, still: false });
});

test('pickVariant: reduced motion asks for a still frame', () => {
  assert.equal(seq.pickVariant({ viewportWidth: 1440, reducedMotion: true }).still, true);
});

test('keptFrames always keeps the first and the last frame', () => {
  assert.deepEqual(seq.keptFrames(5, 1), [0, 1, 2, 3, 4]);
  assert.deepEqual(seq.keptFrames(6, 2), [0, 2, 4, 5]);
  assert.deepEqual(seq.keptFrames(7, 2), [0, 2, 4, 6]);
  assert.deepEqual(seq.keptFrames(0, 2), []);
});

test('firstGroup: the first 12, one out of 8 and the last one, ascending', () => {
  assert.deepEqual(seq.firstGroup(40, 12, 8), [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 16, 24, 32, 39]);
  assert.deepEqual(seq.firstGroup(3, 12, 8), [0, 1, 2]);
  assert.deepEqual(seq.firstGroup(0, 12, 8), []);
  assert.deepEqual(seq.firstGroup(10, 2, 0), [0, 1, 9]);
});

test('firstGroup leaves no scroll position more than every/2 away from a frame of the group', () => {
  const count = 120, group = seq.firstGroup(count, 12, 8);
  assert.equal(group.length, 12 + 13 + 1);
  for (let i = 0; i < count; i++) {
    const gap = Math.min(...group.map((g) => Math.abs(g - i)));
    assert.ok(gap <= 4, 'frame ' + i + ' is ' + gap + ' away');
  }
});

test('nextBatch takes the frames closest to the scroll position, the earlier one on a tie', () => {
  const taken = new Array(40).fill(false);
  [0, 8, 16, 24, 32, 39].forEach((i) => { taken[i] = true; });
  assert.deepEqual(seq.nextBatch(20, taken, 6), [20, 19, 21, 18, 22, 17]);
  assert.deepEqual(seq.nextBatch(38, taken, 4), [38, 37, 36, 35]);
  assert.deepEqual(seq.nextBatch(99, taken, 2), [38, 37]);
});

test('nextBatch, batch after batch, takes every frame exactly once', () => {
  const taken = new Array(50).fill(false), seen = [];
  for (let batch = seq.nextBatch(30, taken, 16); batch.length; batch = seq.nextBatch(30, taken, 16)) {
    assert.ok(batch.length <= 16);
    batch.forEach((i) => { assert.equal(taken[i], false); taken[i] = true; seen.push(i); });
  }
  assert.deepEqual(seen.sort((a, b) => a - b), Array.from({ length: 50 }, (_, i) => i));
});

test('one frame out of two: the progress still reaches the first and the last frame of the story', () => {
  const kept = seq.keptFrames(120, 2);
  assert.equal(kept.length, 61);
  assert.equal(kept[seq.frameIndex(0, kept.length)], 0);
  assert.equal(kept[seq.frameIndex(1, kept.length)], 119);
  assert.equal(kept[seq.frameIndex(0.5, kept.length)], 60);
  assert.equal(kept[seq.frameIndex(-1, kept.length)], 0);
  assert.equal(kept[seq.frameIndex(2, kept.length)], 119);
  assert.ok(kept.every((frame, i) => i === 0 || frame > kept[i - 1]));
});

test('pickVariant: reduced motion wins over every other rule', () => {
  assert.deepEqual(seq.pickVariant({ viewportWidth: 390, effectiveType: '2g', reducedMotion: true }), { size: '720', step: 2, still: true });
});

test('decodeWindow covers `size` positions around the centre, shifted inward at the ends', () => {
  assert.deepEqual(seq.decodeWindow(60, 120, 48), { from: 37, to: 84 });
  assert.deepEqual(seq.decodeWindow(0, 120, 48), { from: 0, to: 47 });
  assert.deepEqual(seq.decodeWindow(119, 120, 24), { from: 96, to: 119 });
  assert.deepEqual(seq.decodeWindow(500, 120, 24), { from: 96, to: 119 });
  assert.deepEqual(seq.decodeWindow(-3, 120, 24), { from: 0, to: 23 });
  assert.deepEqual(seq.decodeWindow(5, 14, 48), { from: 0, to: 13 });
  assert.deepEqual(seq.decodeWindow(0, 0, 48), { from: 0, to: -1 });
  for (let c = 0; c < 120; c++) {
    const w = seq.decodeWindow(c, 120, 24);
    assert.equal(w.to - w.from + 1, 24);
    assert.ok(w.from <= c && c <= w.to);
  }
});

test('decodeLimit: 48 bitmaps for the 1080 files, 24 for the 720 ones', () => {
  assert.equal(seq.decodeLimit('1080'), 48);
  assert.equal(seq.decodeLimit('720'), 24);
});

test('lineMbps and needsMeasure: the speed is measured only where the browser says nothing', () => {
  assert.equal(seq.lineMbps(187500, 1000), 1.5);
  assert.equal(seq.lineMbps(0, 1000), 0);
  assert.equal(seq.lineMbps(1000, 0), 0);
  assert.equal(seq.needsMeasure({ viewportWidth: 1440 }), true); // Safari: no navigator.connection
  assert.equal(seq.needsMeasure({ viewportWidth: 1440, effectiveType: '4g', downlink: 10 }), false);
  assert.equal(seq.needsMeasure({ saveData: true }), false);
  assert.equal(seq.needsMeasure({ reducedMotion: true }), false);
});

test('nearestLoaded picks the closest loaded frame, the earlier one on a tie', () => {
  const loaded = [true, false, false, false, true, false, false];
  assert.equal(seq.nearestLoaded(4, loaded), 4);
  assert.equal(seq.nearestLoaded(1, loaded), 0);
  assert.equal(seq.nearestLoaded(2, loaded), 0);
  assert.equal(seq.nearestLoaded(3, loaded), 4);
  assert.equal(seq.nearestLoaded(6, loaded), 4);
  assert.equal(seq.nearestLoaded(2, [false, false, false]), -1);
});

test('percent is the real share of bytes and says 100 only at the end', () => {
  assert.equal(seq.percent(0, 1000), 0);
  assert.equal(seq.percent(500, 1000), 50);
  assert.equal(seq.percent(999, 1000), 99);
  assert.equal(seq.percent(9999, 10000), 99);
  assert.equal(seq.percent(1000, 1000), 100);
  assert.equal(seq.percent(1200, 1000), 100);
  assert.equal(seq.percent(10, 0), 0);
});

test('canvasSize caps the pixel ratio at 2', () => {
  assert.deepEqual(seq.canvasSize(390, 844, 3), { width: 780, height: 1688, ratio: 2 });
  assert.deepEqual(seq.canvasSize(1440, 900, 1), { width: 1440, height: 900, ratio: 1 });
  assert.deepEqual(seq.canvasSize(1440, 900, undefined), { width: 1440, height: 900, ratio: 1 });
  assert.deepEqual(seq.canvasSize(0, 0, 2), { width: 1, height: 1, ratio: 2 });
});

test('coverRect fills the canvas and keeps the frame centred', () => {
  assert.deepEqual(seq.coverRect(1920, 1080, 1920, 1080), { x: 0, y: 0, width: 1920, height: 1080 });
  const tall = seq.coverRect(1920, 1080, 780, 1688);
  assert.equal(tall.height, 1688);
  assert.ok(tall.width > 780);
  assert.equal(Math.round(tall.x * 2 + tall.width), 780);
  assert.equal(tall.y, 0);
});
