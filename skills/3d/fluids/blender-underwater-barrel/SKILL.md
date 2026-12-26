---
name: blender-underwater-barrel
description: Use for a submerged Blender Cycles view of a plunging wave. Build the refracting underside of the tube, diagnose the window and mirrored wall, and light rolling plumes of aerated water beneath the impact. Includes an OpenVDB air exporter, a sky visibility probe and a procedural study.
---

# Blender Underwater Barrel

Look for a compressed patch of sky, the darker reflection of the bed and a plume of bubbles in front of both. Isolate each one before changing the water colour.

## Choose the right control

- **Flat, opaque or broken sky window.** Read [Light and refraction](references/optics.md). Check exit rays, including the second wall, then aim a sky patch and inspect its footprint.
- **Pale curtain, smoke or repeated folds.** Read [Building the underwater roll](references/air.md). It includes the contact-to-volume workflow, a density budget and fixes for motion.
- **A first test in a new file.** Follow [the study](demo/PROMPT.md). Compare one camera with and without the aerated plume. To replace the proxy, supply a measured contact strip or a normalised air grid.
- For an actual breaking-wave solve, use a suitable fluid solver. The separate `blender-barrel-wave` skill covers a peeling break. Keep atmospheric spray, the board wake and drops on the lens separate until this view works.

## Work in this order

1. **Check which side is breaking.** Mark the approaching lip, first impact and open face in a cross-section. Track those world locations through the camera. They can change sides on screen as the camera turns.
2. **Keep the air cavity.** For an overhanging wave, one vertical line can cross water, air, water and air again. A height field loses the underside. Build a closed, outward-facing boundary from the full liquid field or a folded profile. Keep the lens and near clip in water.
3. **Light the clear pass.** Keep a single sky and sun direction. Check the orientation of the local normals, the reflection of the bed and the part of the sky visible through the lip. Use a shaded bed even if the camera never looks down directly.
4. **Find first contact in space and time.** Start the deep air where the falling sheet reaches water. Let new air plunge, then turn with the local roll. The narrow white skin against the ceiling moves differently from the heavy columns beneath.
5. **Keep clear water between folds.** Check the first scattering depth, thickness of bright rims and light in the dark slots. Compare at the same exposure before and after making the upper rolls denser. Tiny individual bubbles belong around the edge of the plume.
6. **Check a short run.** At final field of view, compare consecutive frames using the same camera and presentation times. Follow one high and one low tuft. Look for bands snapping into existence, gaps becoming solid, or a direction reversal on re-entry. A sharp foreground object under water and the part seen through the surface should distort differently.

## Tools

Run commands from this skill directory. Substitute fresh, writable destinations for the two sibling folders.

```sh
python3 -B scripts/test_roll.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/render_demo.py -- --output ../roll-study --width 480 --samples 12 --step .04 --save
blender -b --factory-startup --disable-autoexec ../roll-study/study.blend --python-exit-code 1 -P scripts/check_window.py -- --max-depth 35 --output ../roll-window
blender -b --factory-startup --disable-autoexec ../roll-study/study.blend --python-exit-code 1 -P scripts/test_scene.py
```

The first test needs NumPy. The Blender tools were checked with Blender 5.3 on CPU, using its Python bindings for OpenVDB and OpenImageIO. For geometry checks alone, `--build-only` skips rendering and saves the scene. Keep `air.vdb` beside the saved file.

## Limits

The study uses a moving analytic profile and an authored vortex. Each time sample produces a new scene. It does not solve pressure, collisions, bubble size evolution or wave speed. Its brightness and mixing settings are artistic controls. The visibility probe checks geometric paths and omits shader normals and volume extinction. Verify the receiving shot in Cycles at playback speed.
