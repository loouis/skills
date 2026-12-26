# Follow the water through a cut

## Read a surface before shading it

For a breaking wave use a mesh per sample. In Edit Mode or the spreadsheet, verify a point-domain **vector** called `rest` with real variation along all three axes of a curled surface. For a level sea two varying coordinates are sufficient. A static UV projected onto an animated mesh can look convincing in one frame while the wave slides through it.

The optional neighbouring barrel exporter preserves both `rest` and `origin`. For a legacy mesh, copy a known point-vector attribute only after confirming its units. This snippet expects a local editable mesh and stores one address per vertex.

```python
import numpy as np

def adopt_rest(mesh, source="origin"):
    src = mesh.attributes.get(source)
    if not src or src.domain != 'POINT' or src.data_type != 'FLOAT_VECTOR':
        raise ValueError("Choose a carried point vector in metres")
    if mesh.attributes.get("rest") is not None:
        raise ValueError("Inspect the existing rest attribute first")
    a = np.empty((len(mesh.vertices), 3), np.float32)
    src.data.foreach_get("vector", a.ravel())
    if len(a) == 0 or not np.isfinite(a).all() or (np.ptp(a,axis=0)>1e-6).sum()<2:
        raise ValueError("Missing or collapsed water addresses")
    mesh.attributes.new("rest","FLOAT_VECTOR","POINT").data.foreach_set("vector",a.ravel())
    mesh.update()
```

To reveal the flow, render a temporary mottled colour driven by `rest` only. Track a mark from trough to wall, one on the crest and a quiet patch in front. Match the same ages of the wave in the material and the spray solver. If all three marks follow the lens, inspect the projection. If only the lip slips, inspect its launch coordinates.

## Match colour without crushing the roof

The wall can look green while the roof is almost white under exactly the same sky. A long path absorbs red, fine trapped air scatters light back and a thin sun-facing lip can be much brighter. Preserve the direction of the light when rotating the camera.

1. Compare images with one view transform and one display conversion. For video, honour the source primaries, matrix and range. Convert the decoded frames to opaque, display-referred 8-bit sRGB samples before using the helper. Keep exposure fixed in the comparison.
2. Select corresponding face patches. Exclude sky, skin, fins, the foam line, the glint path and wet glass. Give the two patches different positions when the camera turns. Inspect both at native resolution.
3. Run the helper from this folder. The packaged example deliberately compares two different views. It tests the readout. For grading use the same physical region, ideally in the last and first frames of a loop.

```sh
python3 -B scripts/match_water.py demo/above.jpg demo/below.jpg --a .10 .60 .60 .95 --b .30 .20 .80 .70
python3 -B scripts/test_match_water.py
```

The two median L* values include all sampled pixels. The hue comparison removes near-neutrals and gives each common lightness band the same weight on both sides, limited to the smaller population. It uses circular HSV hue. A red patch crossing 360° should read as a small change. Positive shifts go from cyan towards blue near 180°. The number is a hue diagnostic, **not** a perceptual colour error or proof of continuity.

Check `bands` before the overall shift. Each band lists its L* interval, two sample counts and two circular concentrations. A mixed band has no reported angle. A +15° shift in the shadows and −15° in the highlights can nearly cancel in the average. `largest_band_shift_degrees` retains the sign of the largest reliable difference. Inspect a sparsely sampled band at full size before changing the grade.

- Set `--lightness 38 46` to check a shadow. Use `--bin-width` to change the default four lightness units. The two patches must have samples in common. With no overlap the result is inconclusive.
- Low concentration means colours disagree within a crop. Isolate a smaller coherent patch and inspect the mattes. The helper rejects a concentration below .75 by default. It cannot identify two wrong objects of similar colour.
- A matching hue with a brighter roof often means transmission or visibility has changed. Check reflected sky, the path through the back of the lip and air density before changing the whole grade.
- If the subject looks pasted on after denoising, check the filtered and raw passes together. The direct and refracted images can show different visibility. An opaque object mask borrowed from a dry pass will cut out real water.

## A moving seam

Choose a repeat point during clean travel. Keep a second internal transition hidden under dense spray if the camera has to change sides. Track one highlight and two foam ridges across both joins. Measure frame-to-frame change across the restart and on its two neighbours. A repeated first frame holds still for one exposure, and a very low difference in a whiteout can hide reversed travel. Check the direction at speed and step through the decoded movie.

Use physically new samples when shortening a ride. Preserve lens age in seconds. Match the first and last visible poses, then let the intermediate board and foam clocks catch up smoothly. Recompute emission histories from the new path. Simply dropping a block of frames can make a draining lens jump back to full coverage.
