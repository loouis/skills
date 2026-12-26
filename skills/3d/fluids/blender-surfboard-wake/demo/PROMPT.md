# Three-fin release study

Make an original ivory shortboard with a dark teal tail, a thin gold stripe and three swept fins. Look up through rippled blue water as the board turns. The tiny broken threads behind the fins should remain separate from the two fans of droplets kicked up by the wet rails. Keep the same pose when changing cameras.

In the comparison, drag the divider over the fin tips. The same underside view is shown with and without air. Look for a quiet gap between the trails and compare the width of individual grains with the stripe on the board.

## Rebuild

From the skill directory use Blender 5.3 in a fresh background process. The script uses Blender’s bundled NumPy and Cycles on CPU. Give each call a new output directory outside this skill. These examples use siblings of the skill folder.

```sh
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 -P scripts/render_demo.py -- --help
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 -P scripts/render_demo.py -- --output ../wake-draft --view under --width 480 --samples 8
```

The small render checks camera placement and gross contact. Use the full pixel size to judge the grains.

```sh
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 -P scripts/render_demo.py -- --output ../wake-under --view under --samples 64 --save-still
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 -P scripts/render_demo.py -- --output ../wake-fins --view fins --samples 64
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 -P scripts/render_demo.py -- --output ../wake-rail --view rail --samples 64
```

- **Under** shows all three fin streams and both rails. Reopen `still.blend` to inspect the five batches. This is a single pose with the rig frozen.
- **Fins** isolates the three submerged trails. The closer camera sees the same grains at a larger projected diameter.
- **Rail** isolates the two surface fans. A small illustrative lift in the visible surface and foam tint follow the returning grains. Fin trails are hidden. The opaque top material and the refracting underside are separate looks.

Each folder includes a JPEG and `measurements.json`. The report includes counts for every source, even a hidden stream, and the estimated 90th percentile diameter in pixels for sampled particles in front of the camera before the illustrative rail adjustment. It does not measure a rendered white spot. `closest_px` gives the distance from the projected tip to the nearest sampled centre. `direct_px` additionally checks a straight unobstructed segment from the camera. Neither guarantees that a viewer can see the contact. See [the measurement guide](../references/checks.md).

As a scale check, in the original 1280 × 720 underside study the nearest centres with an unobstructed camera ray measured approximately 0.81, 0.44 and 0.18 pixels from the three projected tips. Across the seven geometric probes at frames −3 to 3 the largest gap was about 1.2 pixels. These observations apply to the fixture, with no refraction between the camera and the source. They do not set a threshold for another camera.

Use `--frame -1` and `--frame 1` to inspect the nearby releases, each 1/160 s from the central pose. The fixed cameras were composed for frame zero. Add `--build-only` to check the geometry without rendering. For a same-camera control use `--no-air` in another fresh folder. To compare the close-up against that control with NumPy and Pillow, use the same render settings and run

```sh
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 -P scripts/render_demo.py -- --output ../wake-control --view fins --samples 64 --no-air
python3 -B scripts/measure_wake.py ../wake-fins/fins.jpg ../wake-control/fins.jpg --box 630 307 1070 540 --threshold 24
```

In this crop of the demo the test at 24 code values found about 4% brighter pixels. The 90th percentile diameter of complete bright regions was about 3 pixels. The corresponding geometric grain estimates for the three blades were only 1.4–1.7 pixels. Adjacent grains, the pixel filter and JPEG compression all affect that difference. Repeating at thresholds of 16 and 32 gave about 5.1% and 3.1% coverage. A clear patch in the upper left showed no hits at 24. Use these figures to check the method, then judge the new shot at its own delivery size.

The study uses a uniform current, an analytic board path and a procedural rippled surface above a flat contact model. The proxy grains use a translucent shader for unresolved air. Surface displacement and foam tint are illustrations of where droplets return. The fixture does not simulate a breaking wave or establish the hydrodynamics of a real board.
