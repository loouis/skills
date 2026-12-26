# Shooting a surf pass at water level

Use the [moving buoy study](../demo/transition.mp4) to isolate the crossing. Then add the rider, the real wave, airborne spray and underwater white water one at a time. Keep the camera housing, the open sea and the lip falling farther away as separate things to inspect.

## Establish the line of sight

- **Approach.** Follow a board rail against the horizon. Raise a choppy foreground slope from one side while the camera bobs up. Let the swell run across the lens before the board reaches it. Carry narrow folds up with the water. Use broken clusters of foam at the edge where the reference shows aeration. A continuous white stripe makes the crossing look cut out.
- **Pass underneath.** Give the camera operator a small delay as the rider goes overhead. Keep the same background, water colour and exposure through the split. If the underside opens onto sky at the wrong time, check for a second surface above the apparent exit. Keep small bubble clouds near impact and leave clear channels between them.
- **Look back.** Turn under the board and through the tail wake. Track the board, the reflected sky and the far wall separately. As the camera rises, let a swell lift against the housing. On a breaking wave, keep the falling curtain in the distance when replacing water close to the lens.
- **Resurface.** The top of the housing clears while the bottom is still in water. Give the exposed portion a broken sheet with thicker edges. Let one clear opening reveal the subject, then allow narrower drops to cross it. Keep the horizon and subject moving smoothly underneath. Separate the spray flying past the lens from the film attached to it.

## Transfer a spray hit to the port

`scripts/spray_contact.py` accepts two adjacent samples of the **same** flight. It works with Blender Wave Spray's `Sample` or objects with one-dimensional integer `ids`, `xyz` of shape (N, 3) and `radius` of shape (N,). Supply positions and radii in world metres. Match the time, camera and coordinate system first. Retain a different ID for each droplet over the whole shot.

Use this in the [contact loop](transitions.md#minimal-handoff) if airborne spray reaches dry glass. Initialize `previous = None` and `hits = {}` before the loop. Run detection at every contact sample, before skipping the intermediate times. Here `spray_at(t)` supplies the flight sample. Keep only one call to `clock.film` and one `port.attach` per rendered time.

```python
from spray_contact import strikes, deposits

spray = spray_at(t)
if previous is not None:
    last_spray, last_t, last_world = previous
    for hit in strikes(last_spray, spray, last_t, t, last_world, world):
        hits.setdefault(hit.source, hit)
previous = spray, t, world.copy()
# At each rendered time, replace the ordinary clock.film call.
if tick % 4:
    continue
layer = deposits(clock, hits.values())
patch, thickness = clock.film(depth, extra=layer)
```

Remove the original flying particle from the render from its first hit onward. Keep flight sampling independent of visibility. Check that its screen position just before impact matches the start of the camera-local bead. A quiet shot can have zero hits. Avoid adding random drops to fill it.

The test solves the entering intersection of the moving drop and sphere in camera space, including a fast drop whose endpoints are both outside. It approximates each short interval with a straight segment and linearly changing radius. Subdivide fast rotations and curves. Sample births and deaths as well as integer frames. Match `radius`, `offset` and `span` to the chosen housing. The helper spreads the drop, narrows it into a vertical run, then removes it at the next bath or after 0.48 s. For long shots, prune old hits after removing their particles. Retain the consumed IDs.

The bundled movie isolates the swell and runoff. Spray hits are an optional separate input. Keep them off for the initial comparison.

## When to separate the lens pass

While a wave cuts the picture, render the cavity, wet patch, sea and subject in 3D together. A near rail, a breaking curtain or foam between the lens and subject can reveal new surfaces with a small change in ray origin.

After the visible housing has fully cleared, a distant scene can support a faster lens-only pass. Keep a wider dry render at the same instant and trace through the film into it. Preserve the central framing by increasing the render dimensions and sensor width by the same factor at a fixed focal length. For example, a 10% margin on each side takes 1920 × 1080 to 2304 × 1296 and a 36 mm horizontal sensor to 43.2 mm. Check the largest deflected ray and enlarge the margin if it leaves the render.

Sample the aperture, trace both water interfaces, and account for reflected light and rays that remain inside the water. Sample several positions across a narrow bead so it cannot blink out between pixels. Average in linear light and keep the same display transform. Compare against a fully traced frame at the handoff. Return to the full scene if near and far objects shift differently or refraction reveals missing detail. The supplied Blender study uses the full scene throughout.

## Timing checks

Record the moment the foreground first touches the housing, when it crosses the subject, full immersion, first emergence, last visible sea contact and last moving bead. Review four adjacent frames around each crossing. Compare the wet sequence to a matching dry render at the same shutter times. If a rider is retimed during the shot, keep a separate elapsed-time value for the lens water so a bead never restarts or waits in mid-run.
