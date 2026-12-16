// Run with node scripts/example.mjs [speed-in-metres-per-second] [degrees]
import assert from 'node:assert/strict'
import { createLandingPreview } from '../assets/landing-prediction.mjs'
import { dt, launch, physics, step } from './jump.mjs'

const speed = Number(process.argv[2] ?? 11)
const angle = Number(process.argv[3] ?? 36)
if (!(speed >= 5 && speed <= 13 && angle >= 20 && angle <= 50)) {
  throw new RangeError('Use a speed of 5–13 m/s and an angle of 20–50 degrees')
}
const live = launch(speed, angle)
const preview = createLandingPreview(physics)
let prediction, work = 0, actual
for (let tick = 0; tick < physics.maxSteps; tick++) {
  // A deterministic work cap demonstrates splitting the prediction across updates.
  const result = preview.sample(live, { tick, maxWork: 24 })
  work += result.work
  if (!prediction && result.status === 'hit') {
    prediction = { contact: result.contact, time: tick * dt + result.seconds }
    console.log('First prediction at tick', tick, prediction)
  }
  // Only the game advances the live actor. The forecast never chooses its path.
  const contact = step(live, dt)
  if (contact) {
    actual = { contact, time: (tick + contact.fraction) * dt }
    break
  }
}
preview.clear()
assert.ok(prediction && actual)
assert.deepEqual(prediction.contact, actual.contact)
assert.ok(Math.abs(prediction.time - actual.time) < 1e-10)
console.log('Actual landing', actual)
console.log('Total preview steps', work)
