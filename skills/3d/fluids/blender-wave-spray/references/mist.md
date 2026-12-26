# From bright grains to a soft pulse

## Choose a representation by projected size

Start with a moving incidence line and a few visible trajectories. For a perspective camera looking down −Z, a sphere of radius `r` at positive camera depth `z` projects to roughly

```text
radius_px = r × width_px / (2 × z × tan(horizontal_fov / 2))
```

For millimetre scales against a distant face this is often a fraction of a pixel. Group particles into narrow filaments with a brighter head and a widening tail. Keep some water visible between groups. Use a nearly white mix of diffuse and translucent scattering to read these distant groups in backlight. A separate refractive material suits close, resolved drops when focus allows.

In [blender_spray.py](../scripts/blender_spray.py), `points` takes a Blender camera, actual output width and an optional radius cap in pixels. It assumes square pixels, horizontal sensor fit and an unscaled perspective camera. The example uses a smooth minimum and fades from zero at 25 cm to normal size at 50 cm. This is a visibility choice for the fixture. Set those distances from the actual field of view, focus and clipping planes. Leave the camera argument out for an uncapped cloud. Test with and without denoising. A narrow strand can become a white worm or vanish.

## Scatter the unresolved fraction

`density()` in [spray.py](../scripts/spray.py) places the area of each representative drop in a fixed world grid. Supply coordinates in metres and a voxel size `h`. The lower coordinate is the **centre** of the first voxel. The array has XYZ axis order.

1. Split `gain × πr² / h³` between the eight surrounding voxel centres according to fractional position. A nearest-cell assignment makes the mist pulse at cell boundaries.
2. Apply two normalised box filters per axis. The resulting tent filter gives a soft edge. For motion along Y, try an extra cell or two of blur along Y. Rotate into a local flight frame before depositing if the launch is oblique and you need aligned streaks. Rotate the volume back into world space too.
3. Pad every side by at least `2 × blur + 1` cells, excluding any additional animation travel. The grid uses zero outside the bounds. Check edge planes and extend them if you see a box. The helper limits allocations to 16 million cells. Use a tighter moving domain with compensated transform or tiled volumes for larger shots.
4. Multiply the field by a smooth air mask before saving. Use the same water field as for re-entry. Keep the volume in air and feather the near-lens region. For a blast, narrow the cloud at the mouth and loosen that mask as the nose clears the lip.
5. Store the result as the `density` grid in an OpenVDB file. The adapter checks the world origin before export. Lighting and geometry are editable after saving the scene with its grid.

The demonstration reuses point samples as proxies for finer spray, with per-source gain chosen by eye. Rendering both taps the same distribution twice. For a budget based on mass or extinction, split the input into resolved and unresolved contributions and compensate for the number of real drops represented per sample.

## Keep the front readable

At first, let a few strands outrun the mist. Start the volume narrower and thinner than the points, then build density behind the nose. A barrel viewed from the front needs one bow at about mid-height. To measure its reach, use a high percentile of particle distance along the mouth axis within a central radius. A single fast bead is a poor marker. When the bow clears, stretch the trailing lanes along the flight. Bind the lane pattern to release time and source coordinates so it moves with the drops.

Run `python3 -B scripts/audit.py --layer spit --study` to check this shape. The [front estimator](../scripts/audit.py) measures the 92nd percentile of travel along the tube, weighted by drop cross-section in each 30 cm radial band. Measure from the moving mouth. In the example at +0.40 s, the central band reaches about 2.4 m, the outermost about 1.9 m. A rim as far forward as the centre produces a flat end. A single file of fast grains escaping the centre produces a spike. Inspect a side view before changing speeds. An empty band reads `nan`.

A camera behind the blast sees a different shape. Round off the folds moving towards the viewer and reduce fast, high streaks near the optical axis. Let one uneven edge work across the view while the subject moves sideways. A hard radial burst to every edge looks like zooming through snow.

## Read optical depth before grading

For coefficients in inverse metres and a ray with steps `ds`, direct transmission is `exp(-sum(sigma × ds))`. At optical depths of 0.25, 1 and 3 the straight-through component is about 78%, 37% and 5%. Scattered light changes the final brightness. The simple `transmission()` helper sums complete grid columns along one principal axis. For a subject, integrate only the part from camera to its **first visible hit**, with the true ray lengths. [probe.py](../scripts/probe.py) clips each eye-to-landmark segment to the axis-aligned grid and integrates the interpolated coefficients in world metres.

```python
from probe import to_points

# Synthetic cloud 1 m thick. The first object is halfway inside it.
import numpy as np
sigma = np.ones((10, 10, 10))
T = to_points(sigma, [.05]*3, .1, eye=[.5, -2., .5],
              hits=[[.5, .5, .5], [.5, 1.5, .5]])
# About 0.61 reaches the nearer point directly and 0.37 the farther one.
```

Choose visible, unmatted landmarks on the nose, deck and far rail, and the clear surface just ahead. Get their first-hit positions from the same camera and frame. A landmark hidden behind a solid should be flagged occluded instead of reported as faint. Trace a short series and compare the measured falloff with the corresponding image patches. This probe only covers an unobstructed, straight segment through mist, before any water interface.

- Lock density gain and exposure across the shot. A fresh maximum or percentile per frame makes old spray flash when a new clump appears.
- Compare the clear face, cloud core and thin edge. The shaded rim should carry some sea colour. Neutral highlights belong where sunlight reaches it. Adjust sun direction and scattering before colouring the cloud. Inside a shaded tube the demonstration uses a volume-only fill from the open end. Set the light’s diffuse, glossy and transmission visibility off. Test the volume against a version without the fill.
- If the rider appears as a sharp cutout, check that foreground folds cover fine texture, shadows, shoes and board together. An undimmed detail pass survives long after the shape disappears. When the board emerges from the cloud, track each point along the rail. The nose can emerge while the tail remains almost hidden.
- At a change in visibility, inspect reflected sun flecks as well as direct illumination. Project their paths through the incoming mist, retaining IDs. Ease out only paths that lose visibility. A single cloud mask switched on at one frame can erase a whole band of reflections together.

## Diagnose a failed render

| Symptom | First test |
|---|---|
| Impact is a white block | Hide the VDB. Check the moving heads and reduce initial volume width or gain. |
| Glitter across the whole sky | Isolate the widest spray grains, halve their coverage and tighten the angular spread of each group. |
| Bright horizontal shelf above the sea | Measure disc area by local clearance. Inspect compression and floor offsets before changing the colour. |
| Tube fills like fog | Keep the first volume inside the mouth. Fade old particles and clear a low band ahead of the front. |
| Creamy opaque volume | Inspect the first few steps of optical depth and compare against a version with finer density and more volume bounces. |
| A few dark points against a white wall | Examine those points in a no-mist pass. If the bright cloud behind them is deep, move their contribution into the unresolved layer. |
| Mist appears offset | Compare a known high-density voxel in index and world space. Confirm unit scale, axis order, parent transform and VDB path. |
