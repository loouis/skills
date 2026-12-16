# Verify a landing preview

Choose tolerances from the receiving game's units, collision resolution and intended display before comparing results. A camera hint and an exact contact marker have different tolerances.

1. **Record the control.** Use repeatable launches with the feature absent or disabled. Save the input schedule, initial state, level revision and actual first contact from the live game. Record position, time, surface, trick state, grade, score and exit speed. Keep recordings in the receiving project.
2. **Replay without looking ahead.** The live game receives the same inputs at their original ticks. At takeoff, near the apex and on descent, give the predictor just the current snapshot. Store the prediction before the contact happens. Compare against the real collision event, including the same wheel or contact point. A second call to the predictor cannot validate the physics.
3. **Separate changed plans.** First test held input. Then steer away, release a held action, start a trick and change a moving platform. Count changed inputs separately. Ensure any prior result disappears or updates on the first affected tick. Check a short jump, a flat landing, two close ramps, a thin edge, a wall before a ramp, no landing within range, a reset and two actors predicting at once when applicable.
4. **Check isolation.** Compare enabled and disabled runs at each simulation tick. A matching landing alone can hide a changed score, control or random sequence. Compare the whole event stream, including duplicate callbacks. Test with a frozen or checksummed live snapshot. Fix any divergence before enabling the feature.
5. **Compare cost.** Alternate baseline and candidate runs on the same build, input, device, screen settings and camera. Include the first jump and busy approaches separately from warm steady play. Try fresh predictions, exact reuse and time slicing individually. Count forks, new steps, reused paths, unfinished calls and allocations. Measure median, 95th percentile and worst CPU time for the whole preview call. Measure frame intervals and late frames separately in the running game. Report which clock the numbers use.

Report a denominator for every rate. Include the percentage of jumps with a useful prediction at each lead time, missed or wrong surfaces, spatial error in game units and absolute timing error in milliseconds. Count withheld predictions so a method cannot look accurate merely by staying silent. Disclose if only the supplied example was tested. Lower predictor CPU time alone does not establish an FPS improvement.

## Test position and outcome separately

Branch from one airborne snapshot. First hold the current controls. Then repeat from the same tick with a steering or rotation command. Save the prediction before the change, refresh it after input and record the eventual native contact and outcome. Verify the unchanged game and the instrumented game against each other on each branch.

Check both ways the comparison can mislead you. Two trajectories may arrive at different points inside the same broad landing zone. Two riders may touch the same point at the same time with different wheel angles, trick completion or fall outcomes. Compare the numeric position, time and surface independently of score and landing grade. A target marker can be accurate even when a success indicator would be wrong.

## Catch the first impact even if the next picture is late

A game can advance four physics ticks before drawing one picture. If the player lands on tick two, the position on tick four already includes two ticks of rolling. At 6 m/s and 120 ticks/s that adds 10 cm of apparent error to a correct forecast.

- Observe the native contact event inside each simulation step. Copy the contact coordinates, surface ID, tick and within-step fraction immediately. An event object or actor reference may be reused. Keep one record for the first accepted touchdown of each flight, even if the rider bounces or the second wheel touches in the same update.
- Compare in one coordinate system and with one clock. For a forecast made at the end of tick `k`, the contact time is `k * dt + result.seconds`. For a touchdown inside tick `j` with fraction `f`, it is `(j - 1 + f) * dt` when tick one starts at zero. An end-of-step event uses `f = 1`. The module’s `work` counts new steps on this call. A reused forecast can have zero work and substantial time left.
- Replay the same controls at one tick per update and several ticks per update. Compare the contact event independently from any rendered position. If the engine exposes only the rendered pose, report that sampling limit and avoid sub-tick accuracy claims.
- Group forecasts by flight. Hundreds of forecasts from one jump still represent one outcome. Report both counts and the earliest useful lead time for each flight.

The [regression tests](../scripts/preview.test.mjs) include an example that rolls after touchdown before the screen updates.

## When a cheaper forecast still feels slower

Time one complete update from entry to return. Time the interval from that entry to the next entry using the same monotonic clock. Include every update, including grounded stretches where a forecast is never requested. Count the calls. A saving per prediction applies only when that calculation runs.

Use the [offline timing helper](../scripts/frame-cost.mjs) after a run. Keep each uninterrupted recording separate. Supply milliseconds for complete intervals only. Exclude a final update if there is no next start. If you timed the preview, sum its non-overlapping synchronous calls inside that update, including copies, checks and cache misses. Use zero when no call ran. Omit the field throughout if that timer was off. A worker or GPU timer can overlap the update and belongs in a separate analysis.

```js
import { frameCost } from './scripts/frame-cost.mjs'

// Illustrative samples. Real recordings need repeated full runs.
const costs = frameCost([
  { intervalMs: 8, updateMs: 6, previewMs: 0 },
  { intervalMs: 14, updateMs: 8, previewMs: 1 }
], { targetHz: 120 })
```

Here the second update spends 1 ms predicting, 7 ms on other update work and 6 ms between returning and the next start. Those 6 ms can include normal refresh pacing, browser work, scheduling or waiting for graphics. They cannot identify a GPU bottleneck. The helper counts game updates. Confirm presented frames separately with a browser trace, deduplicate presentation timestamps and disclose missing matches.

- If the solver is cheaper but the rest of the update grew, inspect the cost of publishing the result and every consumer. Compare like-for-like calls at the same throttle setting. Never scale a normal-speed result by the throttle factor to claim measured savings.
- If time grew outside the update, check long gaps individually. Inspect layout, paint and presentation, including grounded periods and an unchanged repeat. Compare a run without tracing. Avoid adding durations from overlapping parts of the pipeline.
- If a warning label is a plain, unobserved text leaf, compare its current text with the desired string before writing. Keep every real change immediate, including clearing a stale warning. Preserve native behaviour for live regions, structured content, mutation listeners or intentional animation restarts. Verify the actual interface separately from the rendered game canvas. Keep interface changes in the host and benchmark them individually.
- Alternate the original, predictor and predictor with the host optimisation. Compare matched runs in both orders. Keep slow runs, record the spread and check whether one stall explains the apparent gain or loss. Report mixed evidence as inconclusive.

### Check how many pictures reached the display pipeline

A renderer can accept two game updates that share one presentation time. Match each update to a confirmed presentation of the game surface. Keep repeated timestamps, and use `null` for a missing match. If the host only provides callbacks, report update rate and leave presented FPS unknown.

```js
import { presentationStats } from './scripts/frame-cost.mjs'

// Four matched updates and one unknown, with three distinct timestamps.
const seen = presentationStats([0, 8333, 8333, null, 25000])
```

Use integer microseconds from a single trace clock, one uninterrupted run at a time. The example gives two known intervals in 25 ms, or 80 confirmed presentations per second over that span. It cannot tell whether a missing match hides another presentation. Check the confirmed fraction and span against the recording duration. For several runs, add interval counts and divide by the sum of their spans. Never count the pause between runs. Do not infer physical scanout from browser feedback.

Repeat an identical build back to back and vary which build runs first. Compare grounded stretches with zero preview requests against the jumps. If a deficit also occurs before prediction starts, investigate startup, scheduling and graphics load. System-wide GPU use includes other apps. A difference smaller than the swings between identical runs needs more evidence.

When only a text warning reads the result, the host can try queuing an already finalised 3D view before computing that warning, within the same update. Keep the usual order if a camera, visible marker, physics step or trick can read it. Check both the warning and the picture on the same tick. Compare the change with switching identical code paths under the same timing hooks. Keep the original order when uncertain.
