---
name: blender-waterline-camera
description: Use for a Blender camera going through the sea surface, a split above and below water shot, or the wet lens as the camera rises. Cut a dry dome into a closed water mesh, measure its submerged area, then drain a thin refractive film across the port.
---

# Blender Waterline Camera

Follow a single object as the water crosses it. A stripe on a buoy or the rail of a surfboard makes a useful witness. It should split at the waterline, bend in the remaining wash, then come back into focus at its original position.

## Choose the boundary

- For a moving housing with the lens partly submerged, follow this skill. Use **Blender Underwater Barrel** for a collapsing air pocket beyond it. Use **Blender Ocean Water** for the body of the sea.
- Start from a closed local water mesh at metre scale. Preserve the original sea and camera. Confirm surface orientation and check for overlapping volumes, missing sides, zero thickness and open edges before cutting.
- Establish lens, sensor, roll, shutter and focus before adjusting waves. Keep scale off the camera and its parents. Use Cycles. Render a dry control with a foreground object and a horizon.

## Cross the surface

1. Choose a port radius and entrance pupil. The study uses a 120 mm radius and a centre 45 mm behind the pupil. It leaves 75 mm of air looking forward. Put the near clip inside that distance. This is a single water–air boundary, with no acrylic thickness.
2. Use `scripts/port.py` from Blender. Call `cut_port(water, camera)` **once**, after any deformation or remeshing. It adds an Exact Boolean difference with a hidden, camera-parented cutter. The cavity normals should point into the air. Inspect the evaluated geometry.
3. Sample `coverage` on each frame with the current camera transform and signed depth of the original water. Plot the fraction wet, then look at the actual crossing. Covered rays can see sky and uncovered rays can still hit the sea farther away.
4. Keep the same sea and background through the crossing. Check the distance to the nearest surface on both sides of the housing. A timed change of background, fog or exposure at half coverage can make a visible cut.
5. Once the port fully clears, set film age to zero. Use `add_film` with a transmissive water material in a fresh frame build. The double surface drains into streaks and beads. Keep its seed stable. On re-entry, remove the residual film from the wet area before adding fresh wash. For a simple rig, end the effect before the next contact.
6. Pair the wet frame with the identical camera, world and surface without the film. Watch both at delivery size. Check the horizon, object edges and any apparent gap under the subject. If contact is correct in geometry and the dry control, test refraction and focus before moving the subject.

Read [Port optics and timing](references/port-optics.md) for the depth function, limits, code and debugging sequence.

## Verify

Run `python3 -B scripts/test_port.py` with NumPy. Follow the [rebuild and reopen commands](demo/PROMPT.md) for a four-view Cycles study. Check that a partial cut, a complete immersion, a wet rise and a dry rise all read differently. Review the full transition in motion in the receiving scene. Report times, actual wet fractions, any excluded views and whether the result uses the demo approximation or measured housing optics.
