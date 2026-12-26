# Dive past a buoy and come back up

Use $blender-waterline-camera for a continuous dive beside a striped buoy. The water should cross from the lower right. On the rise, keep the buoy bent behind an uneven sheet, let a clear window open through it, then leave a few drops behind. Give me the moving shot and a dry control at the same instant.

[Watch the clip](transition.mp4) or open [the viewer](index.html) locally. Use **Motion** to jump between phases. Press play or space, switch to quarter speed, or step the slider with the arrow keys. Turn on **Map** for the lens area under the sea (teal) and the remaining film (amber). The graph tracks both over time. They measure physical contact at the port. You may still see open ocean across a dry part of the lens. **Still views** opens the four diagnostic poses. **Compare rise stills** uses an independent pair with a matched camera, water, focus and background. Use `--no-film` below for the exact moving frame. Press Escape to return.

## Rebuild the move

Run from the skill root with NumPy, Blender 5.3 and Cycles. Use a fresh output folder outside the skill for each command that generates a study. The background generator creates an empty scene. It refuses to start with a saved file open.

```sh
python3 -B scripts/test_port.py
python3 -B scripts/test_transition.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/render_transition.py -- ../port-move --timeline --build-only --width 768 --samples 28
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_transition.py -- ../port-move
```

Open `../port-move/crossing.blend` and scrub frames 1–72. The camera, swell, buoy and runoff are editable with automatic script execution disabled. Markers identify the dive, immersion, rise, drain and dry hold. The sea has absolute shape keys and a live Boolean. Inspect the local sheet objects named `Runoff` at their active frames. `coverage.json` records seconds, wet fraction, signed extrema in metres and peak residual thickness in millimetres including overscan.

The reopen check evaluates the camera, wave time, buoy position and active shell on each frame. It tests closure and winding on each sheet, checks clearance against the mesh at release, and ray-tests the submerged and air sides on both crossings. It excludes a 1 mm strip around the analytic waterline from the ray comparison. Inspect that strip in the renders.

To render a few frames first and test a matching dry control, use the saved scene and the same output settings.

```sh
blender -b ../port-move/crossing.blend --disable-autoexec -o //frame-### -f 12,13,14,42,43,46,49,51,56
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/render_transition.py -- ../port-dry --width 768 --samples 28 --frames 43 46 49 51 56 --no-film
```

For the whole sequence and a silent 24 fps MP4, run the following commands with FFmpeg available.

```sh
blender -b ../port-move/crossing.blend --disable-autoexec -o //frame-### -a
ffmpeg -n -framerate 24 -start_number 1 -i ../port-move/frame-%03d.png -frames:v 72 -an -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -crf 16 -g 6 -colorspace bt709 -color_primaries bt709 -color_trc iec61966-2-1 -movflags +faststart ../port-move/transition.mp4
```

Omit `--timeline` and `--build-only` from the generator to render fresh scenes directly without a saved file. Use `--frames 13 43 51` to limit the images. `--fps 48` doubles the samples over the same three seconds. Match playback to the new rate. `--substeps 8` doubles the contact cadence without changing playback. After changing the path or water, regenerate the viewer data with the default settings using `python3 -B scripts/lens_map.py ../port-move/contact.js`. Check the sea percentages against `coverage.json` before pairing the new map and clip. In a separate folder, place the rebuilt `contact.js` and `transition.mp4` beside `index.html` and its four stills. For other grid sizes or frame rates, update the sampler, frame labels and chapter positions too.

Read [Moving the camera through water](../references/transitions.md) before adapting the move. The film is baked at integer frames. Editing the path in the saved file moves the camera and cutter but cannot recompute old film contacts.

## Rebuild the four control poses

These are separate lighting and optics checks with the sea held at one instant.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/render_demo.py -- ../port-study --width 1040 --samples 40 --save
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_port.py -- ../port-study
```

For geometry alone add `--build-only` and keep `--save`. For one pose add `--take split`, `under`, `rise` or `clear`. The reopen test expects all four scenes. Use `--time 0.1` to advance the swell by a tenth of a second and pass the same value to `check_port.py` as its second argument.

At the default phase about 67% of sampled rays are wet in the split view, 100% below and 0% in both rising views. Residual water at 0.19 s still bends the scene. At 0.80 s the port is clear.
