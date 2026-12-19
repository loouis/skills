# A glance, then a grin

Build a small green sea dragon in Blender. Let the eyes lead a head turn. Blink, lift the cheeks and open a grin while two upper fangs stay fixed to the skull. Use clay surfaces, warm fins, amber eyes and an apricot background. Show how the controls work together in a two-second study that can be scrubbed a frame at a time.

## Try the demo

Open [index.html](index.html) directly in a browser. It starts paused. Use **Gaze**, **Blink** and **Smile** to jump to a pose. Drag the timeline or the graph. Use the arrow keys on either slider, or use the step buttons. The speed button cycles between full, half and quarter speed.

The demo shows 48 Cycles renders at 24 fps. Each displayed pose comes from the saved rig. The graph connects sampled driver values and control inputs normalized to 0–1. Playback shows individual exposures. Use the Blender file for arbitrary poses, camera changes and subframes.

## Rebuild the rig

From the skill folder, use a fresh directory outside the package. The generator needs Blender with Cycles and its bundled NumPy. It creates the meshes, camera, lights, custom properties, drivers, relative keys and animation. It saves and reopens the scene before rendering.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/test_rig.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
  -P scripts/render_study.py -- ../study --size 720 --samples 32
blender -b --factory-startup --disable-autoexec ../study/study.blend \
  --python-exit-code 1 -P scripts/audit_face.py -- ../study/plan.json ../study/check.json
blender -b --factory-startup --disable-autoexec ../study/study.blend \
  --python-exit-code 1 -P scripts/inspect_eye.py -- ../study/plan.json L \
  ../study/inspection --frames 18 19 24 --scales 1 2
```

For a quick look, add `--frames 7 18 20 27` to the generator command. A partial render cannot be packed as a complete demo. CPU is the default. Use `--metal` only with a supported device.

Open `study.blend`, select **Controls** and find the six sliders under Object Properties → Custom Properties. Scrub the existing keys. For a new performance, work on a copy and duplicate or unlink the action before rekeying it. Select the lid meshes to inspect their relative shape keys. The aim pivots and jaw hinge are empties parented under the head. The teeth have no facial deformation. This example uses custom properties, transform drivers and shape keys and needs no running add-on.

| Frames | What to check |
| --- | --- |
| 07–13 | Eye aim arrives before the head finishes turning. |
| 17–18 | Arc support keeps the upper lid moving around the eye. At a blink weight of 0.74 its corrective weight is 0.7696. |
| 19–22 | Both openings are covered. The lower lid releases its smile lift at closure. |
| 24–28 | The arc reverses. The jaw reaches 0.29 radians. Watch the upper fangs as the lip moves. |
| 45–48 | The face settles. The checker uses pose 48 as a duplicate of pose 0, excluded from playback. |

The checker evaluates 97 whole and half-frame poses and tests both camera openings at each whole frame. Inspect the actual motion and contact edges separately. The study demonstrates a stylized face for one camera. It does not cover facial capture, phonemes or every combination of sliders.

## Rebuild the page assets

Only the packing and browser tests need Node.js and the packages `sharp` and `playwright`. Use an existing development environment with Chromium available to Playwright, or set `CHROME_PATH` to a local Chrome executable. These tools are separate from the Blender helpers and the browser demo.

```sh
node scripts/pack_demo.cjs ../study ../study/check.json ../study/packed
```

After inspecting the study, copy the four WebP sheets and `poses.js` from the fresh packed directory into `demo/frames/`. Each sheet contains four columns and three rows of 720-pixel square frames. The player draws the selected rectangle at native size.

```sh
node scripts/verify_demo.cjs ../study/layout-check
```

Inspect desktop, tablet, phone and narrow layouts. The browser check also scrubs all 48 poses and exercises the controls. Use the 1280 × 720 desktop capture for `demo/preview.jpg`. Keep the generated Blender scene, reports, raw frames and temporary screenshots in the working folder.
