# Moving the camera through water

[Watch the three-second example](../demo/transition.mp4) or [open the local frame viewer](../demo/index.html). Follow the white stripe and the ridge behind it. Turn on **Map** to distinguish teal sea contact from amber runoff. The sea reading reaches zero while a thin layer still distorts the view.

## Read the crossing

| In the 24 fps study | What to look for | First adjustment |
| --- | --- | --- |
| 1–10 | A close ridge comes up from the lower right. The buoy is still clear. | Change the near crest’s direction or the camera path. Leave the distant horizon alone. |
| 11–15 | The stripe splits. Different corners cross at different times. | Inspect an outside view of the rising ridge and the port. Change the relative speed along the surface normal. |
| 16–41 | The camera looks up at the mooring and the underside of the sea. | Hold focus at the subject. Check the inner surface normals and the reflected view. |
| 42–45 | The top of the port leaves first. Water clings to the exposed part as the bottom clears. | Sample local release times. Check the entire wet patch including overscan. |
| 46–51 | The open sea is clear of the sampled view. The sheet tears into moving streaks. | Tune thickness, opening times and the wider runs while watching a distant straight edge. |
| 52–58 | A few smaller beads slip down at different speeds. | Hold the seed. Narrow the tails and shorten the runs that keep the subject hidden. |
| 59–72 | A dry hold shows the same subject and distant shore. | Compare an identical frame with the film disabled. Look for a brightness jump at the last drop. |

At frame 43 the sea covers 34.6% of the sampled view and residual film covers 63.8%. At frame 46 the sea is gone from the dome sample but runoff still covers 98.7%. By frame 51 that falls to 15.0%. The map samples a 160 × 90 grid of pupil rays. Amber means the model predicts more than 50 µm of residual water above the carrier at a dry-side sample. The map estimates the footprint by bilinear interpolation. It excludes the aperture and does not predict where those rays finally land.

These are timings for a teaching scene. Choose new timings from the shot. For a fast pass, let the near swell cover the camera *before* the board reaches it so there is time for an underwater reveal. A fast rider can pass over a slowly bobbing camera. Keep the travel of the swell, the camera move and the draining water on the same physical clock.

## Transfer the effect to a shot

1. **Block the near water.** Offset a travelling ridge across the lens and let the camera float up a little before the dip. Keep the rider sharp at the intended distance. A close slope passing the lens should break up in shallow focus. Changing the entire image's blur or grade in one frame makes the transition read as an edit.
2. **Keep air inside the housing.** Work on a duplicate of closed, outward-facing water. Keep the uncut original available to the sampler and exclude it from the render so it cannot fill the cavity. Use `port.cut_port` once, after the moving surface. It follows the camera. Check that the near clip clears the whole pupil cone. See [Port optics](port-optics.md) for the ray test and changing the port size.
3. **Remember contact.** At each point, sample an uncut signed field with positive values inside the water. If consecutive depths go from `a > 0` to `b ≤ 0`, release happened at `t0 + (t1 − t0) × a / (a − b)`. Reset that point on the next contact. Start the history while the lens is still dry, or already submerged. Replay from the last known state when seeking.
4. **Separate release and flow.** Use each point's age to control how much water remains. Use one clock for the downward motion so adjacent folds travel together. In `transition.runoff`, `edge` opens the central window, `left` thickens its rim, the six lines feed longer streaks and the final bead loop moves narrow drops. The direction comes from world up projected onto the port. A strongly rolling or upward-looking housing needs a flow model in the tangent plane.
5. **Use only the air side.** The mesh has an inner and outer surface, a sealed rim and a 40 µm carrier local to the moving water. The study tapers near contact and excludes points within 0.85 mm of the sea. The guard depends on local tessellation, surface slope and the depth field. Recheck the triangles where the sea meets the port. Use a clear 1.333 IOR surface without the deep-water volume.
6. **Preserve depth.** Droplets on the glass follow the housing. Air bubbles, collapsing mist and distant spray stay in the world and shift with parallax. Check these in separate passes. A whiteout in a barrel can clear while a bead remains on the port.

### Minimal handoff

Work on a copy. Add this skill's `scripts` directory to the Blender Python search path. Supply the animated `water` mesh, a clear `film_material` and a vectorized `water_depth(points, t)` for the **uncut** water. Each sample must evaluate the camera and water at the same time. For an overhanging tube use a distance in metres with a sign such as `np.where(inside, distance_m, -distance_m)`. A Boolean field cannot measure clearance.

Only import `expose` from the demonstration for the visibility keys. The demo's `Timeline` and `setup` functions build a new scene in a fresh Blender process. Run this handoff once in a shot copy that has no existing port or baked film.

```python
import bpy
import numpy as np
import port
from transition import Contact
from render_transition import expose

scene = bpy.context.scene
camera = scene.camera
fps = scene.render.fps / scene.render.fps_base
frame_count = scene.frame_end - scene.frame_start + 1
scene.frame_set(scene.frame_start)
port.cut_port(water, camera)
clock = Contact(resolution=240, span=(1., .65), seed=13)
# This shot has a fixed 26 mm lens, 36 mm horizontal sensor and 16:9 output.
rays = port.pupil_rays(160, 90, lens=26., sensor=36.)
for tick in range(4*(frame_count-1)+1):
    t = tick / (4*fps)
    frame = scene.frame_start + tick//4
    scene.frame_set(frame, subframe=(tick%4)/4)
    deps = bpy.context.evaluated_depsgraph_get()
    cam = camera.evaluated_get(deps)
    world = np.asarray(cam.matrix_world).copy()
    depth = lambda p: water_depth(p, t)
    clock.sample(t, world, depth)
    if tick % 4:
        continue
    port.camera_check(cam, clock.radius, clock.offset)
    field, fraction = port.coverage(rays, world, depth)
    patch, thickness = clock.film(depth)
    if patch is not None:
        expose(port.attach(camera, film_material, patch), frame)
    print(t, fraction, 1000*patch[2] if patch is not None else 0.)
```

`span` is the half-width and half-height of the overscanned grid at unit optical distance. Cover the full frame and aperture. For a larger port or a banked view, set a single `reach` for the shot that exceeds the greatest absolute projected vertical coordinate on the patch by at least 10 mm. The default ±70 mm keeps drop recycling beyond the demo edges. For airborne spray, insert the [optional hit test](surf-pass.md#transfer-a-spray-hit-to-the-port) before the intermediate samples are skipped.

## Check time and optics separately

- **Water sweeps like a straight wipe.** Look at the camera and wave from the side. Freeze the camera, then freeze the swell. One of them should still drive a visible crossing. Check the left and right thirds of the sensor separately.
- **One dry flash on the way up.** Step from the last fully wet frame to clear air. Start the sheet where the surface releases each part of the dome. Check the overscan even after the view is clear.
- **A ripple runs upward.** Increase the render cadence or slow the finest moving terms. Contact substeps improve exit timing. They do not add samples to the rendered motion.
- **The background swims or feet float.** Render the same frame with `--no-film`. If the problem survives, inspect the dome, sea and contact geometry separately. If it disappears, reduce local surface slopes or change focus.
- **The last bead flashes.** Inspect the sheet support. A small bead should leave a small patch. Check the rest of the image against the same dry pose.

The example is an art-directed refractive surface. It omits acrylic, capillary adhesion and a water solver. The animated scene has one visibility-keyed patch per wet frame and absolute shape keys on the uncut sea. Render at integer frames with motion blur off. Rebuild after changing the lens, path, wave, duration or output rate. For shutter integration, evaluate separate times with the same contact history and average the rendered samples in linear light. Rebuild and verification commands are in [the study notes](../demo/PROMPT.md).
