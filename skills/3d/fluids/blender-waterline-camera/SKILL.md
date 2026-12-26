---
name: blender-waterline-camera
description: Use in Blender for water transitions across the camera, split-level shots, a dive through the surface or a wet lens on resurfacing. Trace the waterline over a dry dome, then let a clinging sheet tear into streaks and drops as the scene comes back into focus.
---

# Blender Waterline Camera

Follow a single object as the water crosses it. A stripe on a buoy or the rail of a surfboard makes a useful witness. It should split at the waterline, bend in the remaining wash, then come back into focus where the camera motion predicts. Start with the [moving study](demo/transition.mp4). For frame stepping and a matched wet and dry comparison, open the [local viewer](demo/index.html).

## Choose the boundary

- For a moving housing with the lens partly submerged, follow this skill. Use **Blender Underwater Barrel** for a collapsing air pocket beyond it. Use **Blender Ocean Water** for the body of the sea.
- Start from a closed local water mesh at metre scale. Preserve the original sea and camera. Confirm surface orientation and check for overlapping volumes, missing sides, zero thickness and open edges before cutting.
- Establish lens, sensor, roll, shutter and focus before adjusting waves. Keep scale off the camera and its parents. Use Cycles. Render a dry control with a foreground object and a horizon.

## Cross the surface

1. Choose a port radius and entrance pupil. The study uses a 120 mm radius and a centre 45 mm behind the pupil. It leaves 75 mm of air looking forward. Put the near clip closer than the nearest **axial** port point, including sensor corners and aperture offsets. The example uses 5 mm. This is a single water–air boundary, with no acrylic thickness.
2. Use `scripts/port.py` from Blender. Call `cut_port(water, camera)` **once**, after any deformation or remeshing. It adds an Exact Boolean difference with a hidden, camera-parented cutter. The cavity normals should point into the air. Inspect the evaluated geometry.
3. Sample `coverage` on each frame with the current camera transform and signed depth of the original water. Plot the fraction wet, then look at the actual crossing. Covered rays can see sky and uncovered rays can still hit the sea farther away.
4. Keep the same sea and background through the crossing. Check the distance to the nearest surface on both sides of the housing. A timed change of background, fog or exposure at half coverage can make a visible cut.
5. **Dive.** Lead with a foreground swell. Let it cut the bottom corner, cross the subject at an angle and fill the lens before the underwater reveal. Keep the distant surface moving. If a line just scrolls up the frame, check the housing against the near crest from the side.
6. **Rise.** Record when each point on the dome leaves the sea. Let a sheet of water cling to newly exposed regions, pull apart into thick rims and run down into streaks and beads. Keep the part below the surface free of extra glass. Sample again on re-entry. The [transition recipe](references/transitions.md) includes a portable contact clock and Blender example.
7. Hold the lens, aperture, exposure, time and subject fixed for a wet versus dry pair. Follow the stripe and horizon through the last drops. If a foot seems to float, check refraction and focus with the film hidden before moving the foot.

Use [Port optics](references/port-optics.md) for ray conventions, the one-frame helper and contact checks. Use [Moving the camera through water](references/transitions.md) for a sequence. For a board passing overhead, drops hitting the dome or a separate lens pass, follow [Shooting a surf pass](references/surf-pass.md).

## Verify

Run `python3 -B scripts/test_port.py` and `python3 -B scripts/test_transition.py` with NumPy. Follow the [rebuild and reopen commands](demo/PROMPT.md) for the motion study and four control views. Review both crossings at speed and step through the wet edge. Report the first and last contact, how long water remains on the lens, any excluded rays and whether the shot uses measured optics or the dome approximation.
