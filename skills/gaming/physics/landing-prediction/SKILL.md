---
name: landing-prediction
description: Predict where and when a player, bike or vehicle will first touch down in a game. Use for jump landing previews, camera look-ahead, trajectory markers and debugging wrong landing surfaces. Replay the game's physics on an isolated copy, check the result against actual contacts and fit optional work to the available frame time.
---

# Landing prediction

Answer one question. **If the player keeps these inputs, what will they land on, where and how soon?** A prediction is a read-only observation. Leave steering, tricks, collision response, landing grade, speed, scoring and rider animation with the game. Report landing position separately from landing quality. A player can reach the intended ramp and crash because the wheels or board are still rotating. Keep a point marker neutral unless the game also predicts the outcome.

## Find the source of truth

1. Trace a real jump from takeoff to the first event the game counts as a landing. Identify the simulation clock, contact point, coordinate system, units and surface ID. Check who reads the current forecast. Even an apparently visual camera helper can feed trick eligibility.
2. Reuse an accurate, read-only result if one exists. Otherwise isolate the game's real physics step. Capture the state **after** the current input is applied and before the next step. Advance only the copy. Hold current continuous commands, consume one-shot actions once and never read future controls or replay answers.
3. Follow native contact order, including wheel offsets, slopes, moving platforms and intervening collisions. Use the earliest valid contact, even when another ramp is closer to the desired target. If the game only exposes an approximation, label it and name what it omits. Return unknown when the path cannot be resolved.

## Integrate the preview

- For a JavaScript game, read [Wiring and budgets](references/integration.md). Use [the standalone module](assets/landing-prediction.mjs) when useful. It has no renderer dependency. In another language carry over the same isolation, timing and verification rules.
- Identify each consumer’s contract before sharing an answer. A camera may want a smooth approximate arc while a warning needs the full contact solver. Replace the matching calculation, leaving unrelated consumers alone. Share results only when inputs and required outputs agree. Keep the native path available. A renderer, camera or HUD may observe a completed result. Keep optional work off the authoritative update path.
- Count any extra trajectory calculations inside each simulated step. Measure the cost of copying, stepping and checking the result on the target setup. When necessary, split the work across frames. Resume only when the current state matches the simulated state at that exact tick. Invalidate on changed controls, physics or world state. With no time left, keep the native behaviour or hide the marker.
- A missing result does not mean the player will miss. Distinguish work in progress from a search that reached its limit. Clear predictions on landing, reset, respawn and disposal.

## Prove it in the receiving game

Run [the replay checks](references/verification.md) on the same inputs with prediction off and on. Capture the first contact inside the physics loop. One rendered update can advance several ticks beyond touchdown. Compare predicted ID, position and time against that event. Check that the live actor, event stream, tricks and score remain unchanged. Report unknowns, mismatches, lead time and CPU cost alongside any measured frame rates. Keep the original path if the preview changes gameplay or its cost outweighs its benefit.

When a faster forecast coincides with lower frame rates, [separate update time from frame delivery](references/verification.md#when-a-cheaper-forecast-still-feels-slower). Use the [offline timing helper](scripts/frame-cost.mjs) on recorded update intervals and, when available, confirmed presentation times. Repeat the same build to measure ordinary variation before assigning a change in FPS to prediction. Check the cost of consumers such as a warning label. Keep host-specific rendering and interface changes outside the predictor.

To exercise the included example from this skill folder, run `node scripts/example.mjs` and `node --test scripts/preview.test.mjs`. The example uses a point on an arcade course. It is a way to test the interface before connecting a game's own colliders.
