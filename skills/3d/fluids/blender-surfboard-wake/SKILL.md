---
name: blender-surfboard-wake
description: Use for a surfboard wake in Blender, including fin-tip bubble trails below the surface, rail spray above it and the transition back into foam. Diagnose detached trails, large beads, a wake that turns with the board or a white strip across the tail.
---

# Blender Surfboard Wake

Watch the release, then the water left behind. The front end of a thread has to follow a particular blade. Its far end has already left the board.

## Start at the contact

1. Identify the tail, the trailing edge of each fin and the last wet section of each rail. Check them in a side view and the shot camera, including the turn. Use the evaluated geometry, with parents, scale, shape keys and constraints applied.
2. Pick a reference with a similar waterline, board speed and viewing angle. Look for the tip threads below the tail, a quieter gap between the banks and the windward fan above the rail. At some angles one fin disappears behind the board.
3. Sample the moving edges at release time. Use one clock for the board, current, spray and bubbles. A variable-speed edit needs physical seconds for each sample.
4. Emit only from wet contact. Give each blade a narrow, intermittent core and a looser fringe. Keep their heights separate. On a rail, throw drops up and out, find the first return to the surface and let the moving water carry the foam.
5. Render with the hull, fins and water in the depth calculation. Check a short sequence at playback size. Start by reading the tip against the actual background. A correctly placed trail can disappear against a pale rail.
6. Check the delivered size after filtering and encoding. For coarse beads, reduce the large-radius tail first. Restore missing coverage with more small particles. Preserve clear water through the middle.

## Use the tools

- [Release and transport](references/method.md) covers marker choice, the NumPy field interface, units, current, turns, limits and a working example for a Blender scene.
- [Check the shot](references/checks.md) covers root visibility, water occlusion, merged streaks, projected size and the matched-image measurement.
- [Rebuild the demonstration](demo/PROMPT.md) for a three-fin board, its wake from below, a close view of the blades and the surface fan.

Run from the skill directory. NumPy is sufficient for the numerical checks. The command-line image check also uses Pillow.

```sh
python3 -B scripts/test_wake.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/test_blender.py
```

Use [wake.py](scripts/wake.py) to sample one emitter at a time. [wake_blender.py](scripts/wake_blender.py) captures evaluated edges, restores the original time and builds small geometry proxies. The helpers use metres and seconds. They model the appearance of aerated water given a known flow. They do not solve the pressure field or predict when air enters a submerged fin vortex.

For an ocean pass, use the receiving scene’s water velocity and surface. A single flat current is useful for an attachment test. In a hollow wave, a height map can choose the roof when the board is riding the face. Supply a local signed distance with a valid normal in the region the wake occupies.

Keep private rigs, footage, charts and renders in the receiving project. The generic fixture checks the release and transport method. Judge a new shot against its own references.
