# Connect the game's physics

Start from [the runnable example](../scripts/example.mjs). Its [small course](../scripts/jump.mjs) has five finite surfaces and a single point of contact. Keep the course in the test harness. A real game supplies its own step and collider.

## Host adapter

Copy [landing-prediction.mjs](../assets/landing-prediction.mjs) only if the game needs a new predictor. Create one instance per actor. The host supplies the callbacks below. They are local adapter names, with no required engine or plugin registry.

```js
import { createLandingPreview } from './landing-prediction.mjs'

const preview = createLandingPreview({
  dt: physicsSecondsPerTick,
  maxSteps: Math.ceil(lookAheadSeconds / physicsSecondsPerTick),
  fork: copyFlight,
  step: advanceFlight
})

const result = preview.sample(currentFlight, { tick: physicsTick })
const marker = result.status === 'hit' ? result.contact : null
```

- `dt` is in seconds. Use the simulation interval even if the display refreshes at a different rate. `maxSteps` bounds the search starting at the first snapshot. Pick the shortest horizon covering the requested approaches.
- `fork(live)` returns an isolated simulation object. Own all mutable state, including vectors, wheel suspension, control latches, simulation time, moving bodies, random state and contact history. A shallow copy works only for flat scalar state. Share truly immutable collision data. Suppress sound, scoring, particles, network traffic, nested predictions and callbacks into the live world.
- `step(copy, dt)` advances the copy by one native tick. Use the same order for forces, collision tests and integration. Advance the copy's clock and moving geometry. Return `null` while airborne. On the first landing return `{ id, x, y, z, fraction }` with a stable nonempty string ID and finite coordinates in the game's units. Omit unused axes. The module keeps only those scalar fields. If an obstacle ends the attempt, end or invalidate the forecast there. Never continue through it to find a nicer landing.
- `fraction` is the portion of the final tick at contact, from 0 to 1. Omit it for end-of-tick resolution. A hit halfway through tick 4 at 100 ticks/s is 35 ms away. For thin features use the game's swept shape query. A height test at the two endpoints can miss a narrow platform completely.
- `sample` takes the current integer physics tick. All callbacks are synchronous. The result has `status`, `contact`, `seconds` remaining, `work` (newly simulated steps) and `reused` (continued or reused a verified path). Only `hit` carries a contact. `pending` means the allowance ran out. `horizon` means no contact was found within the original search window. Clear any old marker for either. Call `preview.clear()` when the flight ends.

## Adapt to the current machine

Measure the original game first. Keep an existing performance controller in charge of the optional CPU allowance. Pass its spare milliseconds as `budgetMs` and its step cap as `maxWork`. Where there is no controller, `previewBudget` calculates a conservative allowance from timings supplied by the host.

```js
import { createLandingPreview, previewBudget } from './landing-prediction.mjs'

// Same fixed-step adapter as above, plus a verified state key.
const preview = createLandingPreview({ ...physicsAdapter, key: exactFlightKey })
function readPreview(live, tick, frame) {
  const budgetMs = previewBudget({
    hz: frame.targetHz,
    elapsedMs: frame.cpuUsedMs,
    reserveMs: frame.remainingCpuP95Ms + frame.safetyMs,
    capMs: frame.previewCapMs
  })
  return preview.sample(live, { tick, budgetMs, maxWork: frame.stepCap })
}
```

Use measurements for the current device and scene. Reserve time for the rest of the frame, even when the predictor runs early. If multiple actors share an allowance, debit elapsed time before the next actor. For a 120 Hz target, 5 ms spent, 3 ms reserved and a 0.5 ms cap leave about 0.33 ms. These are example inputs. A CPU allowance cannot guarantee presentation time.

`budgetMs` defaults to unlimited and `maxWork` defaults to the full horizon. A zero allowance skips the copy. The module checks time between synchronous steps. One expensive copy or step can exceed the allowance. Bound work by steps as well, especially on coarse timers. If a slow device cannot finish a reliable preview, retain the native fallback. Never stretch the physics step to catch up.

## When reuse is safe

Without a `key`, every call starts fresh. Prefer this for cheap work. An unfinished call can only resume with a key. Choose an allowance that finishes a useful search or skip the preview.

For a deterministic simulation, `key(state)` must produce a nonempty string representing **every** value that affects future contact, identically for the live actor and the simulation copy. Include controls, collision revisions, moving surfaces, physics tuning and time-dependent forces. Store revisions with the copied state. An in-place edit must change the live revision. Rounded coordinates, object identity and a tick number alone are unsafe. If you cannot prove equivalence, leave reuse off.

Each simulated tick stores one key until the hit or search limit. A matching tick can resume unfinished work or reuse a hit with the remaining time adjusted. A mismatch discards the prediction. Benchmark a complete pass including key creation and comparison. Serialising every field at every simulated step can take longer than the steps saved. Compare with reuse disabled, and try sharing a smaller repeated calculation first. Never drop a required field to improve the hit rate. Clear on rollback, teleports, level changes and replacement of a physics adapter.

## Look inside the simulation step

Before adding a cache, count calls at three levels. Track how often the game requests a warning, how many simulated steps each request advances, and how many times each simulated step calls another solver. A camera, a balance controller and a pitch indicator might each ask for an approximate arc. Running the full physics step on a copy can repeat that same arc calculation many more times. Disable recursive requests for the full preview on the copy. Keep any calculations the physics actually uses.

Try sharing a repeated, read-only calculation at its existing call sites. For example, a short arc estimate can still use its original coarse interval while a landing warning keeps the exact simulation interval.

- Use a tick to choose a cache slot. Before accepting a hit, compare every value that the specific calculation reads and the revision of the relevant world data. Preserve its coordinate system, precision, time convention and collision order. A live actor and its simulated copy can reach the same tick with different velocities or controls.
- Cache only deterministic results that callers treat as immutable. Bypass on a changed course, unsupported input or missing dependencies. A cached miss is valid only under the same checks as a cached hit.
- In a separate audit, recompute each accepted hit with the original function. Check the entire result, including missing hits and times. Remove that extra computation from timed runs. A whole-flight key and an inner calculation cache have different costs. Measure each before combining them.
