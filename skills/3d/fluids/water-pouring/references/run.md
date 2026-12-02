# Run the portable example

The scripts create a generic straight-sided tumbler and a free jet. The camera looks along +X, so +Y appears on the left. Run from the skill folder. Replace `blender` with the actual executable. Use new output directories outside the package. The renderer creates its own scene in memory, writes 16-bit PNGs and adds a manifest only after completion. It never reads or saves a product scene.

## First try

Use Blender with Cycles, Python and NumPy, as packaged in Blender 5.3. External Python with NumPy is needed only for the model tests. FFmpeg with libx264 and ffprobe are needed for encoding. The CPU path is the portable default. Budget time, memory and storage before a full run. For example, 205 RGB 640 × 700 exposures at 16 bits are roughly 550 MB before compression. Run jobs serially.

```sh
python3 -B scripts/test_pour.py
blender -b --factory-startup -t 6 --python-exit-code 1 -P scripts/render.py -- --out ../glass-check
blender -b --factory-startup -t 6 --python-exit-code 1 -P scripts/render.py -- --out ../film-check --view surface
```

These are six **nonuniform** image samples per view. Use `--times 0 0.66 3.29 5.78 8.5` to inspect specific instants in seconds. `--view path` frames the source point and the glass, without tap geometry. `--view surface` puts the camera just inside the front wall and concentrates on the last few millimetres either side of the waterline. Check final delivery from the external camera as well.

## Continuous movie

```sh
blender -b --factory-startup -t 6 --python-exit-code 1 -P scripts/render.py -- --out ../glass-run --movie --fps 24
python3 -B scripts/encode.py ../glass-run
blender -b --factory-startup -t 6 --python-exit-code 1 -P scripts/render.py -- --out ../pop-run --view surface --movie --fps 96
python3 -B scripts/encode.py ../pop-run --playback 24
```

The first clip runs at 1× and includes the dry start and the clear end. The surface clip begins at last arrival and plays at ¼×. Omit `--playback` for native speed. The encoder checks cadence, input hashes, decoded size, fps and frame count. It requires hard-link support in the destination filesystem. Inspect the MP4 for loss of glints and flicker. A truncated run has no manifest. Retry in another empty directory. GPU is optional via `--device METAL`, `CUDA`, `OPTIX`, `HIP` or `ONEAPI`. Check availability on the host. Retake isolated changes in noise level with matching sample settings.

## Adapt the example

Use `--config round.json` with an object like this.

```json
{"exponent":2,"radius":28,"rim":72,"gap":80,"tilt":0,"speed":1400,"headroom":10,"duration":4.1,"seed":15}
```

Dimensions are mm. `radius` is the inner half-width, `rim` the height above the flat inner floor and `gap` the outlet-to-rim distance. `tilt` is degrees from vertical toward –Y. `speed` is mm/s. `duration` is valve time including both ramps. `exponent` ranges from 2 for a round glass to 5 for a rounded square. Omitted fields use defaults. The example centers the jet slightly to one side at mid-depth. Final depth equals rim minus headroom. Check the derived opening radius `p.r0` and center `(0,p.y0,p.Z)` against the real nozzle. Parameter bounds in `Pour` limit implausible extrapolation. They do not guarantee containment for every combination.

If the specified time is **first contact to full**, set valve duration to `requested + p.flight(0) - p.flight(p.H)`. For **opening to full**, use `requested - p.flight(p.H)`. Rebuild `Pour` with that duration. A 62 mm diameter cylinder, 88 mm depth, 115 mm gap, 5° tilt, 10 mm headroom and 1400 mm/s needs 4.78442 s of valve time for 4.75 s from contact to full. Also sample `p.jet(np.array([p.Z]), t)` through the plateau. Surface texture can make the actual exit appreciably wider than `2*p.r0`.

The last cap starts to rupture 1.75 s after last arrival. At 96 Hz the film can open completely between exposures. For detailed review use `--fps 192` and `--playback 48` for ¼× speed or `--playback 24` for ⅛×. In the 192 Hz surface clip, inspect frames 336–337 for opening, 342–343 for the apex and 347–348 for landing. Recompute indices if you change the schedule.

## Integrate in an existing production

Use a fresh Blender process, a verified copy or an in-memory override of the source and a new output path. Put the skill's `scripts` directory on the Python import path. Use the following inside a production render driver after loading the correct scene.

```python
import bpy
from pour import Pour, Settings
from render import Interfaces

scene = bpy.context.scene
p = Pour(Settings(gap=125, tilt=7))
root = bpy.data.objects.new('Pour origin', None)
scene.collection.objects.link(root)
root.location = (0, 0, 0.004)  # inner floor, if the counter is at z=0
interfaces = Interfaces(scene.collection, p, parent=root)
# For every exposure, set any production scene frame FIRST, then:
interfaces.update(3.29)
bpy.context.view_layer.update()
```

Use a dedicated import environment if module names overlap. The interface parent uses metres. Translate or rotate the whole assembly around vertical to align the exit center and tangent. Map a Blender frame to seconds by `(frame - first_frame) * fps_base / fps`. Call `interfaces.update(t)` before each exposure. The returned meshes are snapshots. Saving one pose does not bake motion or register a timeline handler. The geometry changes topology, so use actual subframe evaluations and a linear-light shutter average when motion blur is needed.

The script creates a glass too. For an existing vessel, replace `Pour.glass` and the area/volume mapping with its measured inner and outer profiles. Split the actual wall at the contact. Render only one optical shell. Preserve the source object and any external droplets or labels. For standing liquid, implement the initial V(h) offset and add an approaching jet separate from the pool until first contact. The supplied CLI starts dry. For a non-axis-aligned cup, moving bottle or overturning flow, see [Build the pour](build.md).

Adjust waves and pocket in `Pour.waves` and `surface`, gas in `_seed` and `air`, and the cap schedule in `caps.EVENTS`. Changing cap sizes, positions or lifetimes requires checks for overlap, framing, wall clearance and a clear end. If you extend the longest hold, extend `p.end` through the final landing. For new designs keep overrides and evidence in the receiving project.
