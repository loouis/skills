# Port optics and timing

Use this page for the dome geometry and the still control. For progressive release during a moving shot, use [Moving the camera through water](transitions.md).

## A measurement for each frame

Blender looks down local −Z, with +Y up. Use metres and seconds. The sampling helper assumes a perspective lens with no shift, a horizontal sensor fit, square pixels and the full frame. For a shifted lens, crop, non-square pixels or panorama, calculate your own normalized local rays. A lens with depth of field has more than one origin. The centre-of-pupil measurement is a diagnostic.

The following runs in Blender with the package's `scripts` directory on `sys.path`. Supply the camera, the closed local water object and a vectorized height function for the uncut sea. For a test with the demo sea, import `height` from `render_demo`.

```python
import bpy
import numpy as np
import port

def measure(camera, scene, height, seconds):
    deps = bpy.context.evaluated_depsgraph_get()
    cam = camera.evaluated_get(deps)
    frame = scene.render
    rays = port.pupil_rays(160, 90, cam.data.lens, cam.data.sensor_width,
                           frame.resolution_x / frame.resolution_y)
    def depth(p):
        return height(p[..., 0], p[..., 1], seconds) - p[..., 2]
    field, fraction = port.coverage(rays, np.asarray(cam.matrix_world), depth)
    return fraction, field.min(), field.max()
```

For a breaking surface that folds back on itself, query a closed volume. A wet flag suffices to count submerged rays. For film clearance and release timing supply a **metric signed depth** in metres to both `Contact.sample` and `Contact.film`. A vertical height lookup can classify the hollow of a tube as solid water. The sampler expects **positive inside**. Reverse a negative-inside field. Keep the lookup in world space and outside the Boolean. Sampling the cavity after cutting measures the cut itself.

`port_points` intersects each unit direction with the spherical port. For radius `r`, centre `(0,0,o)` and local ray `d`, the forward distance is `b + sqrt(b² + r² − o²)`, where `b = o × d.z`. Offset zero puts the pupil at the centre and the rays hit normally. Moving the pupil changes the refraction. Compare the centre ray and an edge ray before using a wide lens. If you change the dimensions, pass the same `radius` and `offset` to each helper.

## The crossing

- Keep the camera in air. Apply `port.cut_port(water, camera)` once. Assign the correct material to the cavity wall. The demonstration uses one material slot, IOR 1.333 and very low roughness. Its short path and water colour are specific to the buoy scene.
- Evaluate the modifier at render time. A dry direction should miss the housing interface. A submerged direction should hit close to the predicted point, with the normal facing the pupil. The example uses 128 segments and checks 1,824 rays. It excludes a 1 mm band around the free surface from the distance comparison because the analytic patch and triangles differ slightly.
- Refine the cutter and surrounding water triangles if the line crawls in steps. Apply no topology-changing operation after the cut without rechecking the normals. Inspect more than one shutter position on fast entries.
- Measure the **last** clearance of the dome. A zero wet fraction only means the sampled directions have cleared. Check corners, housing sides, lens aperture and the space needed by the film. Use a margin larger than the film peak and surface error. The independent rise still has over 240 mm of vertical clearance across the sampled view.

## The water that stays behind

`port.add_film(camera, material, age, resolution=288)` creates a new camera-local mesh for one time. Use a clear water surface with no deep-sea volume. The inner and outer surfaces have opposite winding and a sealed rim beyond the frame. The demo's 40 μm base prevents coincident faces. A constant-thickness coating should bend the view far less than an uneven sheet.

This single-age approximation is for an already clear port. Build one frame at a time from a clean scene. For each test sample compute `age = (frame − last_clear_frame) / effective_fps`, including subframe time. Do not run this clock through the rider's retime. Keep a single seed and drive the field by age, including for motion samples. When the function returns `None`, leave the port clear.

| Age in the still helper | What to inspect |
| --- | --- |
| 0–0.105 s | Fine folds travel down the dome and lose amplitude. |
| 0.105–0.24 s | Wider streaks distort the diagonal waterline and distant verticals. |
| Around 0.3 s | Look for small moving beads where the larger flow has thinned. |
| By 0.64 s | The procedural film is gone. Check a dry frame at the same pose. |

These timings apply to `port.thickness`. The moving study uses a separate local contact clock. The still helper assumes gravity down the image. Rotate the flow into projected gravity for a banked camera. A fixed shell span of `(1, .65)` covers the centred 26 mm demo. For a wider field use half-angle tangents plus overscan and enough vertices across the smallest bead. Test focus at the subject, then vary the aperture before changing the mesh.

## Isolate a false contact gap

1. Compare the evaluated sole or rail with its support in 3D.
2. Fix time, aperture, view transform and camera. Hide only the draining sheet, then separately test the sea boundary.
3. If the gap disappears under one change, check cavity winding, transmission depth, nested glass and the local surface slope. Keep real foot contact intact.
4. If the gap survives, inspect contact and deformation at subframes. A clean silhouette from one angle can hide a displaced toe.

The generic study uses a small moving height field, a procedural light pattern on the floor and stylized scenery. It isolates the port. It does not solve water adhesion, lens glass or focused caustics.
