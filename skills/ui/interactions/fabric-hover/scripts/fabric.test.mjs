import assert from "node:assert/strict";
import test from "node:test";
import api from "../assets/fabric-hover.js";
const { fabrics, membrane, fabricScale, deferFilmUpdate, HANDOFF, pullTime, returnTime, pullExit } = api;

test("Fabric keeps type at native laptop density and limits oversized rows", () => {
  assert.equal(fabricScale(1464, 545, 2), 2);
  assert.equal(fabricScale(1464, 545, 1), 1);
  assert.equal(fabricScale(800, 320, 3), 2);
  for (const [width, height] of [[2538, 1157], [5120, 320], [300, 6500]]) {
    const scale = fabricScale(width, height, 2);
    assert.ok(width * height * scale ** 2 <= 3_500_001);
    assert.ok(Math.max(width, height) * scale <= 4096);
  }
});

for (const fabric of fabrics) {
  test(`${fabric} follows rounded 120 Hz timestamps without skipping a fold`, () => {
    const sheet = () => membrane(600, 240, fabric);
    const exact = sheet(), rounded = sheet(), sixty = sheet();
    const brush = { x: 0, y: 110, vx: .25, vy: .2, pressure: .5 };
    let previous = 0;
    for (let frame = 1; frame <= 240; frame++) {
      // Hold the same input over each pair of ticks to compare display rates.
      if (frame % 2) brush.x = 300 + 210 * Math.sin(frame / 35);
      exact.step(1 / 120, brush);
      const now = Math.round(frame * 10000 / 120) / 10000;
      rounded.step(now - previous, brush);
      previous = now;
      assert.deepEqual(rounded.depth, exact.depth);
      if (frame % 2 === 0) {
        sixty.step(1 / 60, brush);
        assert.deepEqual(sixty.depth, exact.depth);
      }
    }
    assert.ok(exact.depth.some(value => value !== 0));
    assert.ok(exact.depth.every(Number.isFinite));
  });

  test(`${fabric} sleeps only after the folds and their momentum subside`, () => {
    const sheet = membrane(600, 240, fabric);
    const brush = { x: 310, y: 122, vx: .4, vy: 0, pressure: 1 };
    assert.ok(sheet.settled());
    sheet.step(1 / 120, brush);
    assert.ok(!sheet.settled());
    // At a zero crossing, a flat sheet can still be moving.
    sheet.depth.fill(0);
    assert.ok(!sheet.settled());
    brush.pressure = 0;
    for (let i = 0; i < 360 && !sheet.settled(); i++) sheet.step(1 / 120, brush);
    assert.ok(sheet.settled());
    sheet.step(1 / 120, { ...brush, pressure: 1 });
    assert.ok(!sheet.settled());
  });
}

test("simultaneous film updates spread over two fast draws without starving a film", () => {
  const waiting = new Set();
  function draw(dt, films) {
    const uploaded = [];
    for (const film of films) {
      if (deferFilmUpdate(dt, uploaded.length, waiting.has(film))) {
        waiting.add(film);
      } else {
        waiting.delete(film);
        uploaded.push(film);
      }
    }
    return uploaded;
  }
  const films = [1, 2, 3, 4];
  assert.deepEqual(draw(1 / 120, films), [1, 2]);
  assert.deepEqual(draw(1 / 120, [...waiting]), [3, 4]);
  assert.equal(waiting.size, 0);
  assert.deepEqual(draw(1 / 120, films), [1, 2]);
  // Even if new frames arrive for 1 and 2, 3 and 4 cannot wait again.
  assert.deepEqual(draw(1 / 120, films), films);
  assert.deepEqual(draw(1 / 60, films), films);
  assert.deepEqual(draw(.05, films), films);
});

test("the picked print pulls first and the last edge lands before the fade", () => {
  for (let distance = -4; distance <= 4; distance++) {
    assert.equal(pullTime(0, distance), 0);
    assert.equal(pullTime(1, distance), 1);
    assert.equal(pullTime(.3, distance), pullTime(.3, -distance));
    if (distance) assert.ok(pullTime(.3, distance) < pullTime(.3, 0));
    // The vertex at the trailing edge has the largest delay.
    assert.ok(pullTime(HANDOFF, distance) >= .85);
  }
});

test("the return pulls from the current gallery frame to a flat grid before handoff", () => {
  for (let distance = -4; distance <= 4; distance++) {
    assert.equal(returnTime(0, distance), .85);
    assert.equal(returnTime(HANDOFF, distance), 0);
    assert.equal(returnTime(1, distance), 0);
    if (distance) assert.ok(returnTime(.3, distance) > returnTime(.3, 0));
    for (let i = 1; i <= 100; ++i) {
      assert.ok(returnTime(i / 100, distance) <= returnTime((i - 1) / 100, distance));
    }
  }
});

test("offscreen prints stop drawing only once the trailing crest has cleared the viewport", () => {
  const height = 900;
  for (const box of [{ top: -200, width: 450, height: 340 }, { top: 800, width: 250, height: 550 }]) {
    for (const top of [0, 800, 901, 1000, 2100, 4500]) {
      const page = { top, height: 1200 };
      const exit = pullExit(box, page, height);
      if (top <= height + .06 * page.height) {
        assert.equal(exit, 1);
        continue;
      }
      assert.ok(exit < HANDOFF);
      // Test the most delayed vertex with maximum upward displacement.
      const x = (exit - .135) / .64;
      const travelled = x * x * (3 - 2 * x);
      const start = box.top - Math.max(box.width, box.height);
      assert.ok(start * (1 - travelled) + page.top * travelled - .06 * page.height >= height - 1e-6);
    }
  }
});

// Depth in CSS-space simulation units sampled from the original implementation.
// Include a 50 ms stall and a point beyond the end of the stroke.
const reference = {
  original: [2.09885, 5.23853, .65988, -.69269, -.03928],
  silk: [-.06593, 2.54473, -.54709, -.05727, -.26318],
  canvas: [2.85765, 6.97872, 2.30896, -.56383, .04016],
  pleats: [-6.46456, 2.44683, 12.57963, 2.55162, .41196],
  flag: [2.48510, 8.29288, 4.73821, -2.44976, .54512],
};

test("each weave preserves the original response along and beyond a brush stroke", () => {
  for (const fabric of fabrics) {
    const sheet = membrane(600, 240, fabric);
    const steps = [5, 18, 31, 47, 76];
    for (let i = 0; i <= steps.at(-1); i++) {
      sheet.step(i === 47 ? .05 : 1 / 120, {
        x: 180 + Math.min(22, i) * 4, y: 120, vx: .55, vy: -.2, pressure: i < 25 ? .92 : 0,
      });
      const sample = steps.indexOf(i);
      if (sample === -1) continue;
      const x = i > 25 ? 300 : 240;
      const actual = sheet.depth[(1 + 120 / 15) * sheet.cols + 1 + x / 15];
      assert.ok(Math.abs(actual - reference[fabric][sample]) < .0001, fabric + " at step " + i);
    }
  }
});
