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
