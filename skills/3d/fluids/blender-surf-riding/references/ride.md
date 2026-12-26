# Stance, timing and the camera

## Get the board onto the face

Use right-handed coordinates. In the study, local +X points at the nose, +Y crosses the left rail and +Z points out of the deck. The origin is on the flat part of the deck. Work in metres. The **Blender Surfboard Wake** example has its origin at the tail and +X pointing aft. Transfer evaluated world points and check the axes on the receiving board.

Choose one way to get the deck pose. Keep support placement separate from animation of the character.

### A measured support patch

With `scripts` on the Python path, use a vectorized local surface query. This small example is executable with NumPy.

```python
import numpy as np
from ride import seat

samples = [[x, y, -.055 + .015*(y/.2)**2]
           for x in (-.45, 0., .45) for y in (-.2, 0., .2)]
position, axes, gap = seat([1., .1], [6., -.3],
                            lambda x, y: .26*y + .018*x,
                            samples, roll=np.deg2rad(4.0))
world_points = position + np.asarray(samples) @ axes.T
print(gap.min(), gap.max())
```

The basis follows the local tangent and the direction of travel over the water. Positive trim raises the nose. Positive roll raises the left rail. The height fits a selected fraction of sampled points below the water. The returned vertical gaps are positive above water. Inspect bow clearance and tail support separately. Increase the sampling density or fit a local plane for noisy surfaces. Use the **riding face** below the lip. A lookup of the highest wet point can jump to the roof.

This is a posing control. It omits buoyancy, planing lift and forces on the fins. Test rail pressure against reference and compare with a second view. A steep pitch change over a narrow trough can put the deck below water even when the support samples look reasonable.

### A trajectory from Blender Barrel Wave

```python
import json
from pathlib import Path
import numpy as np
from ride import from_track

track = json.loads(Path("line.json").read_text())
row = track["24"]
centre, axes = from_track(row, deck_clearance=.046)
pose = np.eye(4)
pose[:3, :3], pose[:3, 3] = axes, centre
```

One row of `ride_path.py` is in riding coordinates. `loc` lies on the water, `nose` sets direction and `deck` is the deck normal. `up` is a balance cue for the rider. Adjust clearance to the actual distance from the supporting waterline to your object origin. Transform the position with the same `Clock` as the wave and rotate the basis if the receiving scene rotates the axes. For example, `riding_to_scene` adds the along-crest translation only. In Blender assign `Matrix(pose)` from `mathutils` to the unparented board's `matrix_world` after converting coordinates. Keep quaternion signs continuous when keying rotations.

## Make a turn have weight

- Mark the soles on the board. Lock heel and toe for the duration of a planted phase. If a foot pivots, measure it as a new phase about its planted point.
- Block a light counterpressure, a deeper rear knee, a changing rail angle and then extension onto the front leg. Track the hips over the support area. Delay the torso a few samples only where the material should flex. Let the gaze lead the nose toward the opening.
- `knee(hip, ankle, pole, thigh, shin)` solves with fixed segment lengths. Keep all three points in one space. Put the pole toward the bend. A collinear pole has no unique bend. A failed reach calls for moving the hip or resetting the stance. Stretching a leg to hide the reach will read as a sliding sole.
- Study the board against the horizon. A barrel exit can be fast even if the character stays low. Position the camera to retain both the silhouette and some lateral run. A head-on departure shortens the visible board. A perfectly tracking camera can cancel the remaining screen movement.

## Shorten a continuous shot

At 24 fps, half a second is 12 frames and three quarters is 18. For a 15-frame trim, one possible mapping advances the performance by 0.625 seconds over a 1.75-second retained interval.

```python
import numpy as np
from ride import pose_time

output = np.arange(0, 73)/24
source = pose_time(output, start=.375, end=2.125, skip=15/24)
print(source[0], source[-1])   # 0 and 3.625 seconds
```

The mapping has unit slope at both joins. Derivatives are continuous. Peak speed is `1 + 1.875 × skip / (end − start)`, about 1.67 here. If that rushes the compression, lengthen the ramp or remove a quieter hold. Shorten the output range by the skip, rather than reading beyond the available keys. Interpolate rotations on the shortest continuous quaternion path.

Perform this edit in **screen seconds**. The water uses its own physical time. At 80 output frames per simulated second and 24 fps display, 24 frames advance water by 0.30 s. Resample the rider's path, solve its contact against the new water, recalculate velocities in physical seconds and rebuild dependent wake releases. Keep an emerged camera film on its own elapsed-time clock. Never speed up the lip, bubbles and spray a second time to match a pose edit.

## Measure a real shot

Use a fresh background process. A read-only inspection can omit contact probes and report the projected hull alone. To sample the soles, supply a JSON list like this with indices from the **evaluated** mesh. Omit `vertex` to use the origin of a planted marker.

```json
[{"object":"Rear sole","vertex":12},{"object":"Rear toe marker"}]
```

```sh
blender -b --factory-startup --disable-autoexec shot.blend --python-exit-code 1 -P scripts/inspect_ride.py -- ../report.json --board "Board" --probes contacts.json --first 10 --last 32 --substeps 2
```

The rigid board must have unit scale, a deck normal near local +Z and consistent face winding. For each sample the script searches up to 15 cm above and below a sole along deck Z. `gap_mm` is the signed distance along the local hit normal. Positive is a gap. `slip_mm` is tangential movement from the first sampled position in board space. It cannot detect a constant misplaced anchor. A changing topological index or a sliding marker invalidates the test. Inspect the rear and front contact patches visually too.

Pixel coordinates use a top-left origin. `width_px` is the horizontal span of all projected hull vertices, including clipped sides. `centre_px` projects the board origin. The tool rejects near or far clip intersections and reports bounds for edge checks. Use one active camera and the full sensor. Projection is before optics, occlusion, depth of field, compositing and spray.

| Observation | Useful isolation |
| --- | --- |
| Centre barely moves while width falls | Test a diagonal path with the original camera, then the same path with delayed follow. |
| Centre advances while visible width collapses | Compare a clear-air frame, points only and mist only. Test transmission to the leading shoulder, front foot and tail. |
| Sole gap vanishes when the lens clears | Trace the wet port before changing the deck. |
| Return to the first frame feels like a freeze | Check travel direction on both sides, including the last highlight and first visible wake. Avoid repeating the same endpoint. |

Measure before the rider disappears. A real whiteout can conceal a reset. A low average pixel difference in that whiteout cannot confirm a convincing loop.
