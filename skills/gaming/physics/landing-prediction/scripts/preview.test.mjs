import test from 'node:test'
import assert from 'node:assert/strict'
import { createLandingPreview, previewBudget } from '../assets/landing-prediction.mjs'
import { frameCost, presentationStats } from './frame-cost.mjs'
import { dt, launch, physics, step } from './jump.mjs'

const setup = {
  dt: 0.1, maxSteps: 8,
  fork: live => ({ ...live, pose: { ...live.pose } }),
  key: s => [s.pose.y, s.dy, s.floor, s.world, s.input].join('|'),
  step(s) {
    const gap = s.pose.y - s.floor
    s.pose.y -= s.dy
    return gap <= s.dy ? { id: s.world, y: s.floor, fraction: gap / s.dy } : null
  }
}
const player = () => ({
  pose: { y: 7 }, dy: 2, floor: 0, world: 'ridge', input: 'hold', tricks: 1, score: 900
})
const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-10, a + ' vs ' + b)

test('keeps the live actor and score intact and times the exact contact fraction', () => {
  const live = player()
  Object.freeze(live.pose)
  Object.freeze(live)
  const preview = createLandingPreview(setup)
  const out = preview.sample(live, { tick: 0 })
  assert.equal(out.status, 'hit')
  assert.equal(out.work, 4)
  near(out.seconds, 0.35)
  assert.deepEqual(live, player())
  assert.ok(Object.isFrozen(out.contact))
  assert.equal(preview.sample(live, { tick: 0 }).work, 0)
  preview.clear()
  assert.equal(preview.sample(live, { tick: 0 }).work, 4)
})

test('resumes partial work and then consumes matching future ticks for free', () => {
  const live = player(), preview = createLandingPreview(setup)
  const a = preview.sample(live, { tick: 10, maxWork: 2 })
  assert.equal(a.status, 'pending')
  assert.equal(a.contact, null)
  setup.step(live)
  const b = preview.sample(live, { tick: 11, maxWork: 2 })
  assert.equal(b.work, 2)
  assert.equal(b.reused, true)
  near(b.seconds, 0.25)
  setup.step(live)
  setup.step(live)
  const c = preview.sample(live, { tick: 13 })
  near(c.seconds, 0.05)
  assert.equal(c.work, 0)
  assert.equal(preview.sample(player(), { tick: 14 }).reused, false)
})

test('invalidates on control, terrain, pose, velocity, or clock discontinuities', () => {
  for (const patch of [{input:'steer'}, {world:'bridge'}, {floor:4}, {dy:1}, {pose:{y:9}}]) {
    const live = player(), preview = createLandingPreview(setup)
    preview.sample(live, { tick: 4 })
    Object.assign(live, patch)
    const changed = preview.sample(live, { tick: 4, maxWork: 1 })
    assert.equal(changed.reused, false)
    assert.equal(changed.contact, null)
    const fresh = preview.sample(live, { tick: 4 })
    assert.equal(fresh.contact.id, live.world)
    near(fresh.seconds, (live.pose.y - live.floor) / live.dy * setup.dt)
    assert.equal(preview.sample(live, { tick: 3 }).reused, false)
  }
})

test('time limits yield between steps and zero spare time skips even the fork', () => {
  let time = 0, forks = 0
  const preview = createLandingPreview({ ...setup, now: () => time,
    fork(live) { forks++; return setup.fork(live) },
    step(s) { time += 0.25; return setup.step(s) }
  })
  const live = player()
  const none = preview.sample(live, { tick: 1, budgetMs: 0 })
  assert.equal(forks, 0)
  assert.equal(none.work, 0)
  const a = preview.sample(live, { tick: 1, budgetMs: 0.5 })
  assert.equal(a.work, 2)
  assert.equal(a.status, 'pending')
  const b = preview.sample(live, { tick: 1, budgetMs: 0.5 })
  assert.equal(b.work, 2)
  near(b.seconds, 0.35)
  assert.equal(forks, 1)
})

test('spare CPU time adapts to the measured frame and chosen refresh target', () => {
  const profile = { elapsedMs: 5, reserveMs: 3, capMs: 0.5 }
  near(previewBudget({ ...profile, hz: 60 }), 0.5)
  near(previewBudget({ ...profile, hz: 120 }), 1/3)
  near(previewBudget({ ...profile, hz: 144 }), 0)
  assert.throws(() => previewBudget({ ...profile, hz: 0 }))
})

test('no key means no reuse, a missed horizon never invents a landing', () => {
  const p = createLandingPreview({ ...setup, key: undefined })
  p.sample(player(), { tick: 0, maxWork: 2 })
  assert.equal(p.sample(player(), { tick: 0 }).work, 4)
  const short = createLandingPreview({ ...setup, maxSteps: 2 })
  assert.deepEqual(short.sample(player(), { tick: 3 }),
    { status: 'horizon', contact: null, seconds: null, work: 2, reused: false })
})

test('rejects broken forks, invalid clocks, keys, contacts and coordinates', () => {
  for (const bad of [{dt:0}, {dt:Infinity}, {maxSteps:0}, {maxSteps:1.25}]) {
    assert.throws(() => createLandingPreview({ ...setup, ...bad }))
  }
  for (const bad of [{fork:s => s}, {key:s => s}, {step:() => ({id:''})},
    {step:() => ({id:'x', fraction:1.25})}, {step:() => ({id:'x',x:NaN})}]) {
    assert.throws(() => createLandingPreview({ ...setup, ...bad }).sample(player(), { tick: 0 }))
  }
  const preview = createLandingPreview(setup)
  for (const bad of [{tick:NaN}, {maxWork:-1}, {budgetMs:NaN}]) {
    assert.throws(() => preview.sample(player(), {tick: 0, ...bad}))
  }
})

test('sweeps the finite deck even when one step crosses both edges', () => {
  const hit = step({x:8, y:1, vx:30, vy:-19.5095}, 0.1)
  assert.equal(hit.id, 'Deck')
  near(hit.x, 9.5)
  assert.equal(step({x:8.7, y:-0.1, vx:1, vy:5}, 0.1), null)
})

test('forecasts agree with independently advanced demo actors across speeds and angles', () => {
  const surfaces = new Set()
  for (let speed = 5; speed <= 13; speed += 0.5) {
    for (let angle = 20; angle <= 55; angle += 5) {
      const live = launch(speed, angle)
      const preview = createLandingPreview(physics)
      const start = preview.sample(live, {tick: 0})
      assert.equal(start.status, 'hit')
      let actual
      for (let tick = 0; tick < physics.maxSteps; tick++) {
        const result = preview.sample(live, {tick})
        assert.equal(result.work, 0)
        near(result.seconds, start.seconds - tick * dt)
        actual = step(live, dt)
        if (!actual) continue
        near(start.seconds, (tick + actual.fraction) * dt)
        assert.deepEqual(start.contact, actual)
        surfaces.add(actual.id)
        break
      }
      assert.ok(actual)
    }
  }
  assert.deepEqual([...surfaces].sort(), ['Deck', 'Downslope', 'Flat', 'Front face', 'Gully'])
})

test('a moving platform and a mid-flight steer invalidate the right actor only', () => {
  const moving = {
    dt: 0.1, maxSteps: 24, fork: s => ({ ...s }),
    key: s => [s.y, s.x, s.vx, s.deck, s.rise].join('|'),
    step(s) {
      const gap = s.y - s.deck
      s.x += s.vx
      s.y--
      s.deck += s.rise
      return gap <= 1 + s.rise ? {
        id: s.x < 3 ? 'left' : 'right', x: s.x, y: s.deck, fraction: gap / (1 + s.rise)
      } : null
    }
  }
  const a = createLandingPreview(moving), b = createLandingPreview(moving)
  const one = { x: 0, y: 8, vx: 1, deck: 0, rise: 1 }, two = { ...one }
  const expected = a.sample(one, { tick: 0 })
  assert.equal(expected.contact.id, 'right')
  near(expected.seconds, 0.4)
  b.sample(two, { tick: 0 })
  moving.step(one)
  moving.step(two)
  one.vx = -1
  one.rise = 0
  const pending = a.sample(one, { tick: 1, maxWork: 2 })
  assert.equal(pending.contact, null)
  assert.equal(pending.reused, false)
  const next = a.sample(one, { tick: 1 })
  near(next.seconds, 0.6)
  assert.equal(next.contact.id, 'left')
  const other = b.sample(two, { tick: 1 })
  assert.equal(other.work, 0)
  near(other.seconds, 0.3)
  assert.equal(other.contact.id, 'right')
})

test('a four-tick frame can show the rider 10 cm past the correct first impact', () => {
  const flight = { x: 0, height: 2, speed: 6 }
  function advance(s, dt) {
    s.x += s.speed * dt
    if (s.height > 0 && --s.height === 0) return { id: 'deck', x: s.x }
    return null
  }
  const preview = createLandingPreview({
    dt, maxSteps: 8, fork: s => ({ ...s }), step: advance,
    key: s => [s.x, s.height, s.speed].join('|')
  })
  const prediction = preview.sample(flight, { tick: 0 })
  function replay(ticksPerPicture) {
    const live = { ...flight }
    let tick = 0, first
    while (!first && tick < 8) {
      for (let i = 0; i < ticksPerPicture; i++) {
        const hit = advance(live, dt)
        tick++
        if (hit && !first) first = { ...hit, seconds: tick * dt }
      }
    }
    return { first, renderedX: live.x }
  }
  const single = replay(1), grouped = replay(4)
  assert.deepEqual(single.first, grouped.first)
  assert.equal(prediction.contact.id, grouped.first.id)
  near(prediction.contact.x, grouped.first.x)
  near(prediction.seconds, grouped.first.seconds)
  near(grouped.renderedX - prediction.contact.x, 0.10)
  advance(flight, dt)
  const reused = preview.sample(flight, { tick: 1 })
  assert.equal(reused.work, 0)
  near(dt + reused.seconds, grouped.first.seconds)
})

test('the same predicted point can give different outcomes after a midair rotation', () => {
  // The host owns the outcome. Translation and rotation evolve independently here.
  function advance(s) {
    s.x++
    s.height--
    s.angle += s.turn
    if (s.height > 0) return null
    return { id: 'ramp', x: s.x, y: 0, grade: Math.abs(s.angle) < 15 ? 'clean' : 'fall' }
  }
  const preview = createLandingPreview({
    dt, maxSteps: 4, step: advance, fork: s => ({ ...s }),
    key: s => [s.height, s.x, s.angle, s.turn].join('|')
  })
  const held = { height: 3, x: 2, angle: 0, turn: 0 }
  const turning = { ...held, turn: 20 }
  const a = preview.sample(held, { tick: 12 })
  const b = preview.sample(turning, { tick: 12 })
  assert.equal(b.reused, false)
  assert.deepEqual(a.contact, b.contact)
  assert.equal(a.seconds, b.seconds)
  assert.equal(Object.hasOwn(b.contact, 'grade'), false)
  for (const [actor, grade] of [[held, 'clean'], [turning, 'fall']]) {
    let result
    for (let i = 0; i < 3; i++) result = advance(actor)
    assert.equal(result.x, a.contact.x)
    assert.equal(result.grade, grade)
  }
})

test('a shorter preview can coincide with longer update intervals', () => {
  const run = (intervalMs, updateMs, previewMs) => frameCost([
    { intervalMs: 8, updateMs: 6, previewMs: 0 },
    { intervalMs, updateMs, previewMs }
  ], { targetHz: 100 })
  const old = run(10, 9, 2)
  const next = run(14, 8, 1)
  assert.equal(next.meanPreviewMs, old.meanPreviewMs / 2)
  assert.equal(next.meanOtherUpdateMs, old.meanOtherUpdateMs)
  assert.equal(next.meanOutsideUpdateMs, 4)
  assert.equal(next.meanIntervalMs, 11)
  assert.equal(next.p95IntervalMs, 14)
  assert.ok(next.updatesPerSecond < old.updatesPerSecond)
  assert.equal(next.overBudget, 1)
  assert.equal(next.overDuringUpdate, 0)
  near(next.updatesPerSecond, 2000 / 22)
})

test('missing preview timings stay unknown and overlapping measurements are rejected', () => {
  const read = rows => frameCost(rows, { targetHz: 120 })
  const item = { intervalMs: 12, updateMs: 9 }
  const out = read([item])
  assert.equal(out.meanPreviewMs, null)
  assert.equal(out.meanOtherUpdateMs, null)
  assert.equal(out.meanOutsideUpdateMs, 3)
  assert.equal(out.overDuringUpdate, 1)
  assert.throws(() => read([]), TypeError)
  assert.throws(() => frameCost([item], { targetHz: 0 }), RangeError)
  assert.throws(() => read([item, { ...item, previewMs: 0 }]), RangeError)
  assert.throws(() => read([{ ...item, previewMs: 10 }]), RangeError)
  assert.throws(() => read([{ ...item, intervalMs: 8 }]), RangeError)
  assert.throws(() => read([{ ...item, previewMs: -1 }]), RangeError)
})

test('shared presentations count once and missing evidence stays visible', () => {
  const times = Object.freeze([8333, 0, null, 8333, 25000])
  assert.deepEqual(presentationStats(times), {
    confirmed: 4, missing: 1, distinct: 3, repeats: 1,
    intervals: 2, spanUs: 25000, confirmedFps: 80
  })
})

test('one or zero confirmed times cannot establish a rate', () => {
  for (const times of [[null], [0, 0, null], [17]]) {
    const stats = presentationStats(times)
    assert.equal(stats.confirmedFps, null)
    assert.equal(stats.intervals, 0)
    assert.equal(stats.spanUs, 0)
  }
  assert.equal(presentationStats([0, 1000000, 1000001]).spanUs, 1000001)
})

test('ambiguous values and imprecise timestamps fail closed', () => {
  assert.throws(() => presentationStats([]))
  for (const bad of [NaN, Infinity, undefined, -1, 0.5, '2', 2 ** 53]) {
    assert.throws(() => presentationStats([0, bad]), RangeError)
  }
})
