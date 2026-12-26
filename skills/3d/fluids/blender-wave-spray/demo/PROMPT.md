# Rebuild the wave spray study

## Example request

Use $blender-wave-spray to show three different sources of white water on a curling wave. Give me a close look at the crest, the first splash that runs ahead of the lip and the pulse of mist coming through the opening. Keep the camera still within each motion check.

## Render the three views

Use Blender 5.3 with Cycles, NumPy and OpenVDB. Run from the skill folder in a fresh background process. Supply a new output directory outside the package.

```sh
blender -b --factory-startup --disable-autoexec -t 5 --python-exit-code 1 -P scripts/render_demo.py -- --out ../wave-spray-study --width 1280 --samples 32
```

The three cameras suit different parts of the spray. Each sees the same procedural break at a different time. The time origin is when the moving contact passes Y = 0. All velocities refer to real seconds.

| File | Time | What to watch |
|---|---|---|
| `crest.jpg` | −0.12 s | The finer spray lags behind the moving ridge. |
| `impact.jpg` | −0.076 s | One fan rises from the trough while older droplets fall forward. |
| `spit.jpg` | +0.40 s | The mouth directs a soft pulse into clear air, with individual grains at the edge. |

Copy only these three JPEGs beside the demo page. Keep the render caches outside the package. Add `--save` for individual editable scenes. Each scene depends on its own VDB file in the same folder.

## Check temporal coherence

```sh
python3 -B scripts/audit.py --layer impact --study
blender -b --factory-startup --disable-autoexec -t 5 --python-exit-code 1 -P scripts/render_demo.py -- --out ../wave-spray-steps --view impact --frames 5 --rate 72 --width 480 --samples 12
```

With `--study`, the audit checks thirteen samples around the selected view. Without that flag, every layer uses the same interval centred at +0.13 s, when all three sources are active. At the illustrated moment of impact, about 88,000 droplets keep their identity from the previous sample. Their median displacement is roughly 54 mm. About half are descending. These figures describe this particular example.

Five pictures at 72 simulated samples per second span 1/18 second. At 24 fps that plays three times slower. `--frames` centres the interval on the selected study time, within 0.25 seconds per side. Each frame is constructed from original release events. Compare adjacent frames in order. Check that one spray head rises as earlier drops descend.

For a layer check, repeat one view into fresh folders with `--layers wave`, `--layers points` or `--layers mist`. The latter two retain the water and isolate one spray component. The default shows both.

These are analytic profiles, prescribed launches and an artist-lit volume. The three stills illustrate the methods at different scales. A production wave needs its own measured source history, water intersections and moving-camera review.

## Rebuild the playback sheet

The interactive example uses a set of 25 renders, sampled 72 times per simulated second and played at 15 fps to make a short movement easy to study. Both the mist field and the flying points use the same history. The front edge of each fan is easier to follow here than in an isolated view.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/render_demo.py -- --out ../impact-motion --view impact --width 512 --samples 14 --frames 25 --rate 72
ffmpeg -n -start_number 0 -framerate 24 -i ../impact-motion/impact-%04d.jpg -vf "tile=5x5:nb_frames=25" -frames:v 1 -q:v 3 -update 1 ../impact-motion/impact-sheet.jpg
```
