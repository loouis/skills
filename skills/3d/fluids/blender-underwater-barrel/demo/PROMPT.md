# Underwater barrel study

## Minimal prompt

Use $blender-underwater-barrel to place a fixed camera beneath a plunging wave. Let a bright strip of sky break into fragments in the moving ceiling. Show the fold first in clear water, then with a rolling plume of air under the right side. Advance the water by 0.18 seconds so I can compare the shape and light.

## Rebuild

Use Blender 5.3 with Cycles and the bundled NumPy, OpenVDB and OpenImageIO modules. Run from the skill directory. Choose fresh writable destinations outside the skill. This is a CPU study with original procedural geometry, a world ramp and a sun. It needs no external images, simulation cache or video.

```sh
blender -b -t 5 --factory-startup --disable-autoexec --python-exit-code 1 \
  -P scripts/render_demo.py -- --output ../underwater-demo \
  --comparison --width 960 --samples 42 --step .018 --save
```

| Render | What changed | Demo file |
|---|---|---|
| `clear/view.jpg` | Folded skin, surface streaks and water attenuation at 0 s. The dense roll and individual bubbles are off | `clear.jpg` |
| `roll/view.jpg` | Same camera, time, exposure and skin. Add an air volume and carried points | `roll.jpg` |
| `later/view.jpg` | Advance the skin, surface coordinates, air and points by 0.18 s | `later.jpg` |

Inspect the three native JPEGs at full size. To update the public comparison, copy those JPEGs under the names above into `demo/` without retouching them. Keep each working scene beside its `study.json` and, where present, `air.vdb`. Leave these working files outside the skill.

## Check the light

```sh
python3 -B scripts/test_roll.py
blender -b --factory-startup --disable-autoexec ../underwater-demo/roll/study.blend \
  --python-exit-code 1 -P scripts/test_scene.py
blender -b --factory-startup --disable-autoexec ../underwater-demo/roll/study.blend \
  --python-exit-code 1 -P scripts/check_window.py -- --width 384 \
  --max-depth 35 --sky 110 8 12 --output ../underwater-exits
```

On this view the camera looks partly at the distant enclosure. The 35 m cutoff keeps those far surfaces out of the diagnostic. At 384 × 216 the example gave 3,531 unobstructed single sky exits and 10,249 rays meeting the water a second time. A small change in the mesh can shift those counts, especially at grazing angles.

Rerun the last command with `--sky 130 8 12` and a fresh output directory. Compare the two `sky.png` files. The centre of the bright patch shifts left and down while the exit classes in `exits.png` stay put. The patch is a measurement with a directional source. The Cycles renders use a broader sky band. See [the optical guide](../references/optics.md) for the conventions.

## Tune the shot

- Run a single study by omitting `--comparison`. Set `--time` in seconds from −0.5 to +0.5. For a comparison choose a starting time at or before +0.32 s.
- Try `--air 0` for clear water, `--bubbles 0` for a volume without point detail, and `--ripples 0` for the smooth underlying profile. The starting values are 34 per metre, 465,000 candidate points and a ripple multiplier of one. The number of visible points varies with the moving mask.
- For fast checks try `--width 480 --samples 12 --step .04`. A coarser grid softens narrow gaps. Denoising can hide small bubbles.
- Use `--build-only` to save scenes without rendering. Each file represents a single sampled instant. Moving the frame slider in the saved file will not advance the wave.

This comparison tests lighting and art direction on a moving analytic fold. Its air source and velocity are prescribed. It does not establish fluid accuracy, flicker-free playback or how the result will look in a different wave.

## Remix prompt

Use $blender-underwater-barrel on my evaluated liquid boundary. Find where my camera can see sky through one exit and where the falling lip blocks it. Show a clear pass, an air pass driven by the measured impact and the next few frames at my actual playback speed. Tell me where the glints come from and which parts are procedural.
