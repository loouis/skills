# Building the underwater roll

## Start at contact

Compare the first two clips in [the references](../REFERENCES.md). Scrub through a single overturn and follow one fork at the edge of the white water. Check whether its root is still being fed while its tip turns. Then mark the same events in the shot.

Track the lip **before** adding foam. In a vertical section through the break, mark the underside of the falling sheet and the first liquid surface beneath it. Find the instant those touch, including a check on either side of that instant. The highest surface alone does not identify the collision. If a voxel field has a single liquid body, a thin pocket of air can still separate two portions of that body.

For each point along the crest, retain a source position, physical contact time, and the path the newly entrained air follows after the collision. Distinguish these clocks.

- **Wave phase** sets where the impact happens. At a constant peel speed `V`, a station `y` metres along a straight crest sees the event `y / V` seconds later.
- **Parcel age** sets what happened to the bubbles since then. A station moving with the breaking front is a convenient coordinate for rendering. It is a poor anchor for a bubble already left behind.
- **Presentation time** sets how much physical time goes by between two pictures. Sample both the water and the light there. A camera retime alone must not change the simulated lifetime.

## Separate the air by behaviour

| Contribution | Where it belongs | Control to inspect |
|---|---|---|
| Old froth on the roof | Pulled into long groups on the wet skin | Attach to carried water coordinates. Use distinct long, medium and fine streaks with clear openings |
| Aerated column | Begins at the impact and dives under the tube | Follow the water velocity, including downward carry. The tips can lag far behind the turn near the surface |
| Irregular outer tufts | At the edge of each high-density fold | Shape them in 3D. Allow narrower forks at multiple depths, including behind the nearest curtain |
| Individual bubbles | Along the torn perimeter and in a few gaps | Stable IDs, softened birth and decay. A moving camera should reveal parallax |
| Distant haze | In long paths through water | Control with a low background scattering coefficient. Keep the foreground clear |

For a measured simulation, advect the air fraction with liquid velocity before applying subgrid detail. Use the strand direction in the moving wave to orient the fine folds. A useful short-lived coordinate is a backtrace along the current for a fraction of a second. As it stretches, introduce another trace with an offset lifetime. For two independent zero-mean noises with weights `a` and `b`, divide the sum by `sqrt(a*a + b*b)` to keep the contrast steady. A density or an amount of air has different units. For that use weights adding to one.

The example keeps the curved glass boundary continuous with a small gap between the lip and trough. A prescribed clock places the plume below the trough and phases the breaking front along the crest. Replace that clock with measured contacts when you have a liquid field.

The example uses an inverse rotation in a section normal to the crest. It increases the depth and width of the white region after the lip turns. Three scales interrupt the rounded core, leave clear lanes and split the lower tips. The point cloud uses the forward rotation, keyed by the same material addresses. Setting the point count to zero isolates what the OpenVDB field contributes.

## Supply a different wave

The exporter accepts two input formats in an unpickled NumPy `.npz` archive. Use these common fields.

| Key | Value |
|---|---|
| `origin` | XYZ location in metres of the centre of cell [0, 0, 0] |
| `step` | Positive scalar metre spacing, equal on all three axes |
| `wet` | Boolean [nx, ny, nz] interior mask, required for the contact mode and optional for supplied air |

**Existing air.** Add `air`, a finite array [nx, ny, nz] from 0 to 1. If your simulation stores occupied volume per cell, divide by cell volume first. When a wet mask is provided, air outside it must be zero. A normalised aesthetic field has no calibrated relation to a true air fraction. Calibrate the peak independently. Use `--strength 0` to export unchanged field values apart from optical scaling and sparse-grid tolerance.

**Contact proxy.** Omit `air`. Add `impact`, a finite [ny, 2] array of shoreward X and vertical Z anchors in the same coordinate system as the grid. Use the measured contact advanced to the time of this sample. Supply `age`, a finite [ny] array in seconds since first contact. Set zero or negative ages on unreached sections. Use finite placeholders for the unused positions. This mode adds a local rotating plume around each active contact. Keep it to the near field of the landing. It is an art-directed approximation and cannot recover trajectories far downstream.

The contact tool uses X towards shore, Y along the peeling crest and Z up. The demonstration camera uses a quarter-turn of that frame, with the crest along negative X and shore along positive Y. The optional scalar `crest_offset` in metres converts the host Y coordinate to a carried address. If the local frame translates by +Vt along the crest, use the matching offset so a parcel fixed in the sea retains the same address. Optional `scale` multiplies the size of the synthetic vortex, with 1 as the unscaled case.

A signed liquid field such as an evenly sampled XYZ array with water below zero can supply the wet mask. Reserve enough room for interpolation. For a **true** distance field in metres, `phi < -2 * step` is a conservative trilinear starting point. A level set in cell units, a field sampled on uneven axes and a deformed mesh require their own conversion. For uneven axes, sample the actual world positions into a uniform crop first. Check the transformed surface against the rendered mesh. The zero surface alone does not contain air data.

Try a synthetic strip first. Run the following in Python with NumPy inside a fresh writable directory next to the skill named `sample-data`.

```python
import numpy as np

h = .04
origin = np.array([-2., -2., -2.4])
wet = np.ones((100, 100, 64), dtype=bool)
wet[:, :, -6:] = False
along = origin[1] + h*np.arange(100)
impact = np.column_stack((.10*np.sin(3*along), 0.*along))
age = .18 - along/4.
with open("strip.npz", "xb") as f:
    np.savez(f, origin=origin, step=h, wet=wet, impact=impact, age=age)
```

Pass the archive to Blender. Run this command from the skill directory with paths to your data and a fresh output directory.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/export_air.py -- ../sample-data/strip.npz ../roll-test --peak 32 --strength .6
```

Import `../roll-test/air.vdb` as a Volume at identity transform. The grid already contains the translation, voxel size and coefficient scale. Feed a Shader Attribute node named `density`, Fac output, into Volume Scatter density. Connect the shader to Material Output → Volume. Use near-white scattering and modest positive anisotropy as a starting point. For automation, `add_air(path)` in [the scene builder](../scripts/render_demo.py) creates the object and material. Mounting this on a scaled parent changes its depth and effective extinction.

## Preserve the dark water

At each face between adjacent cells, the optional correction in [roll.py](../scripts/roll.py) transfers a bounded amount from the thinner cell to the thicker one. The sender and receiver use equal and opposite values. Input zeros stay empty, saturated cells remain at one, and no air crosses a dry gap. All transfers for one pass read the same field. This approximates the effect of gathering air into a thicker shoulder. The integral is conserved **within this pass** on equal-volume cells. Neither the prescribed source nor the evolving proxy conserves air over time.

Read `audit.json`. The before and after integrals count cubic metres of normalised density before conversion to extinction. A true air-volume interpretation needs a measured fraction. `moved_fraction` is half the integrated absolute change divided by the input integral. A large movement on an already clean field can create bright ribs. Back off the strength. The VDB writer drops optical values at or below 0.0001 per metre. The audit precedes that sparse conversion.

For a camera ray, accumulate `tau = sum(density * length)` through each interval. The unscattered fraction is `exp(-tau)`. Follow the depth where tau first reaches one. A broad, flat span at the same depth suggests a shell. A change confined to dark slots should leave the bright foreground face and any separate wake alone. Absolute brightness also depends on how many times the light scatters. Compare a short and a long bounce budget at fixed density before increasing albedo.

## Troubleshoot in motion

- **Flat white bottom line.** Hide the surface. Check whether the density hits the last row of its box. Taper it before every face. If using nested grids, use complementary near/far weights and include enough overlap to hide the transition.
- **Even ropes.** Trace one whole fold through several frames. Vary the air source and phase from one section to the next, fork the ends and leave darker passages at several depths. Changing only the lamp rarely solves regular geometry.
- **A bright rim appears for one frame.** At constant exposure and scale, compare the longest connected highlight on the same moving boundary before, during and after that instant. Verify whether two distinct ridges briefly merged. Try a smaller transfer before blurring those highlights.
- **Popping grains.** Regenerate a repeated frame out of order and compare particle IDs. Choose size and angular coverage at the delivery resolution. Keep fine detail below the grid scale in the shader or carried points. Check raw samples as well as the denoised image.
- **Camera fills with murk.** Measure the nearest white point against the lens path. If the camera should pass outside the roll, move the path or thin the edge gradually. When the camera really enters the plume, let the view close up.
