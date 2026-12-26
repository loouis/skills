---
name: blender-ocean-water
description: Use for Blender Cycles ocean materials, travelling ripples and foam, transmission at a breaking lip, and consistent water colour across camera angles or a loop. Includes shader builders, two lighting presets and matched-lightness diagnostics. Start here if the sea looks like glass or if foam slides across the face.
---

# Blender Ocean Water

Set the light and the scale of the water first. Carry ripples and foam along the moving surface. Judge the wall, the crest and the view through the surface independently.

Everything is procedural. There are no textures and no simulation caches. The scripts were tested in Blender 5.3 with Cycles.

## Pick the relevant workflow

- **Connect a solver mesh or diagnose colour continuity** using [the surface attributes and matched lightness guide](references/water-continuity.md). It includes a runnable comparison of the two study pictures.

- **Water seen from the air**, its colour, ripples, the lip, sky and sun: read [the surface and its colour](references/surface-and-colour.md).
- **White water from above**, foam, drops, spray, mist, clear air round the lens: read [foam, spray and mist](references/foam-spray-mist.md).
- **Spray shot out of a closing barrel**, with a rider coming out of the mist: read [the blast out of the tube](references/spray-out-of-the-tube.md).
- **A camera below the surface**, window and mirror, haze, white water, the trail behind a board: read [under water](references/under-water.md).
- **A camera that crosses the surface**: read [water on the lens](references/lens-water.md).
- **Render settings, speed, measuring colour and movement**, and what was tested: read [render and measure](references/render-and-measure.md).
- **Something looks fake and you cannot say why**: start with [what looked fake](references/mistakes.md).

## Reproduce the demo

From the skill folder, with a new output folder outside this package:

```sh
blender -b --factory-startup --python-exit-code 1 -P scripts/render_demo.py -- --output /tmp/sea-01 --view above
blender -b --factory-startup --python-exit-code 1 -P scripts/render_demo.py -- --output /tmp/sea-02 --view below
```

The first makes a steep swell with the sun behind it. The second makes a plain board seen from under the water, with its trail of bubbles. Both save the picture, the `.blend` and a `run.json`.

- `--size 480x270 --samples 16` is a quick look: about 10 to 20 s on the processor.
- `--look deep` is the dark ocean version. `--azimuth` and `--elevation` move the sun.
- `--bubbles .05` draws a twentieth of the bubbles. `--no-trail` leaves them out.
- `--device gpu` uses the first graphics device Cycles offers. The default is the processor.

Check an installation first; neither test uses the graphics chip:

```sh
python3 scripts/test_numbers.py
blender -b -t 4 --factory-startup --python-exit-code 1 -P scripts/test_water.py
```

The plain Python scripts need `numpy` and `Pillow`.

## Use it on a scene of your own

1. **Collect two or three real clips** with the same light and camera height. Decide what you will compare: wall, foot, flat sea, darkest part.
2. **Give the water mesh its `rest`**: the place where each bit of water was before the wave took it. Nothing else works without it. See [how](references/surface-and-colour.md#ripples-have-to-travel-with-the-water).
3. **Add the shape attributes** you have: `open`, `up`, `pull`, and `lip` and `sheet` for a thrown lip. A missing one counts as 0, so set `open` to 1 on plain sea.
4. **Set the light before the colour.** `sky()`, `add_sun()`, `render_settings()`, sun behind or beside the wave.
5. **Put on the material**: `sea_material(look)` for a camera above, `below_material(look)` for a camera inside a closed water mesh.
6. **Match the colour by measuring** the same patches in the clip and in your render with `scripts/measure.py`. Light first, then red, then hue.
7. **Add white water last**, one kind at a time: lace, rim, drops, foot, mist.
8. **Render three frames in a row early on** and check that ripples and foam stay on the water.
9. **Compare side by side at the same size**, name the first thing that is wrong, look it up in [what looked fake](references/mistakes.md), change that one thing.

## Defaults

| | Tropical | Deep |
| --- | --- | --- |
| Light reach inside the water, red green blue | .45 1.05 1.08 m | .18 .60 .63 m |
| Swallowed per metre, seen from below | .210 .065 .045 | .160 .105 .098 |
| Haze per metre | .036 | .034 |
| Sun, sky on the water, sky for the camera | 13, .23, .14 | the same |
| View | AgX High Contrast, exposure -.9 | the same |
| Samples | 12 to 32 for film above, 36 to 48 below, 64 or more for a still | the same |

All numbers live in `assets/looks/`. They belong to this sun and this exposure.

## Preserve the distinctions

- **One set of coordinates.** Ripples, foam, bubbles and fine detail in white water are all drawn from the water's own place. A pattern fixed to the scene is the fastest way to a fake.
- **Match the camera medium.** The two demonstration materials suit separate views. During a crossing use a single continuous interface with suitable front and back responses.
- **Absorption gives colour, haze gives distance.** Turning up haze to get colour gives milk.
- **White water is water.** It has weight and lands. It never drifts like smoke, and it never glows.
- **Mist has no surface, foam has one.** A cloud with an edge is cream; foam without one is fog.
- **What is random belongs to the drop.** Take it from a number the drop keeps for ever, never from the frame.
- **The trail stays where the water is.** It begins on the tail edge and at the fins, and the board leaves it behind.
- **Water on the lens is optics, not an effect.** Bend rays through a film of water; do not push the picture about.
- **Review without blur or bloom.** Look for slipping foam and false glow. A tested Metal setup stalled with light-linking blockers, so check a small frame before using those settings.

## Checks before you call it done

- Ripples and foam move with the water over three neighbouring frames.
- No grey mirror on the steep wall, no patch with zero red, no milky darks.
- Foam casts a small shadow and lies on the surface, not above it.
- Nothing within half a metre of the lens draws attention.
- From below: a window straight up, a mirror at flat angles, and the bottom's colour in the mirror.
- The sun's direction agrees in the sky, the glints, the light through the crest and the shadows.
- Somebody who did not make it has looked at it next to the real clip.

## Honest limits

- This is a chosen appearance, not a physical model of a sea. Ripples are drawn, not simulated.
- The wave does not break here. Shape, simulation, film clock and camera move are in `blender-barrel-wave`.
- The solver for white water under the wave and the generators for spray are described, not included.
- The board in this study uses a simplified trail. For evaluated fin geometry use `blender-surfboard-wake` if available. Historical still scores in the references describe specific tests.
- Tested on one Mac with Blender 5.3 only.

For a submerged roll use `blender-underwater-barrel`. For ejected drops and a moving splash use `blender-wave-spray`. For an actual port crossing use `blender-waterline-camera`. Each is an optional standalone skill.

For related water, use `water-pool-sunlight` for floor light and sun rays, `water-optics-clear-studio` for clear studio water, `water-product-splash` and `water-pouring` for simulated liquid, and `blender-screen-water` for water on a screen.

Keep this invocation stable across refinements. Add demonstrated lessons and remaining limits to the relevant reference, and keep shot-specific assets and local evidence in the receiving project. Publication does not authorise a deployment, a new render campaign or an app-wide installation.
