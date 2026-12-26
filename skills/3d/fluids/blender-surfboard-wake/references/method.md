# Moving release points

## Capture the path

A pivot near the tail is convenient for steering. It often sits centimetres away from any trailing edge. Measure the blade in its **evaluated** pose. A swept side fin can sit well ahead of the rear one.

For each blade, select vertices along its trailing edge from tip towards the board. Use several roughly equally spaced points, particularly on a curved tip. For a rail, select a run from the tail towards the nose along the wet edge. A strip on the underside works when the visible rim lifts clear. Check both banks on a loaded turn.

A positive side is the direction of `cross(surface_normal, board_velocity_minus_water_velocity)`. Facing forward on a level board, this points to the left. Use zero for fins. The code derives travel from the velocity of the sampled marker. For a strongly sideslipping board inspect the vector before using it for spray.

Use one metre per Blender unit in the bundled functions. For a centimetre rig, convert every sample to metres, including the current and signed distance. Convert particle centres and radii back before adding them to the scene.

### Connect another rig

The wake demonstration puts the origin near the tail and local +X points aft. In the separate Blender Surf Riding study +X points to the nose. Transfer evaluated positions into the same world space as the current. Verify the wet edge and the sign of its outward vector on that board before reusing either side label. Similarly, one sample in a 160 Hz wake study and one in an 80 Hz wave study are different durations. Map both to the same physical release time.

## Blender example

The following runs in Blender after the scripts directory has been added to `sys.path`. Set the object names, indices and the release clock from your own scene. Use integer or subframe samples on a strictly increasing physical time axis. The example assumes a simple constant playback rate, a world +Z up and the plane z=0 as the waterline.

```python
import bpy
import numpy as np
from wake import FlatWater, cloud, capture_grid
from wake_blender import capture, add_cloud

scene = bpy.context.scene
fps = scene.render.fps / scene.render.fps_base
# Example names and vertex indices, read after stable-topology modifiers.
specs = [
    (1, scene.objects["Rear fin"], [14, 21, 38, 42], 0),
    (2, scene.objects["Board"], [401, 410, 418, 426], +1),
    (3, scene.objects["Board"], [554, 560, 568, 578], -1),
]
f = scene.frame_current + scene.frame_subframe
life = .21
slowdown = 1.0
seconds_per_frame = 1 / (fps * slowdown)
# Four fixed samples per frame, with enough history and a bracketing sample.
frames, times, now = capture_grid(f, scene.frame_start, seconds_per_frame, life)
edges = capture(specs, frames, times)
water = FlatWater((.25, .05))
mist = bpy.data.materials["Aerated water"]
created = []
for edge in edges:
    p = cloud(edge, now, water, life=life)
    obj = add_cloud(f"Release {edge.key}", p, mist)
    if obj is not None:
        created.append(obj)
```

The last capture can lie **ahead** of a fractional evaluation time. Pass `now` to `cloud`. Moving the grid to keep the last sample at the current shutter time changes the old interpolated release points and can make the trail vibrate. For a nonlinear retime, map a single common set of acquisition frames through the new time function and bracket each requested time from that set.

The result is **one instant** of an independently sampled wake. For animation, build fresh geometry from the same absolute clock at each render time. Restore or remove only objects and meshes created by that pass before generating the next. Never parent the resulting cloud to the board.

- Give every emitter a unique integer key. With fixed `seed`, `key` and `rate`, the pair of key and slot ID identifies a release across frames and reverse seeks. A whole-number change in frame count is harmless if physical time is preserved. Changing the emission rate resamples the slots.
- `capture` reads the evaluated object matrix and mesh, including parents and nonuniform scale. It checks vertex counts, indices and the sampling interval. Equal counts cannot detect an index permutation. For remeshed blades use a stable marker strip driven by the rig or supply measured positions to `Edge` directly.
- A whole-frame video sample can be too coarse during a fast bank. Double the marker sampling rate and compare the projected tip positions and turn arc. Pad the animation with valid earlier motion for at least one particle lifetime. A held pose before frame one does not seed a moving wake.
- When mapping a retimed shot to seconds, use the same time origin for **all** frames, including pre-roll. For a moving coordinate system, subtract the motion of the coordinate frame from both board and fluid, accounting for rotation when relevant.

## Read a particle batch

The arrays returned by `cloud` have the same row order. Keep the edge key beside the data and join by `(key, id)` when comparing samples. A row number alone is unstable.

| Array | Meaning |
|---|---|
| `id`, `born` | Integer slot within this emitter, possibly negative, and its physical release time in seconds |
| `source`, `span` | Original evaluated world point in metres and the fraction along the marker sequence. A rail drop launches from its surface projection. |
| `position`, `radius` | Current world centre and effective outer radius, both in metres. Ageing and coverage affect the rendered radius. |
| `wet` | For fins, immersed on this sample. For rails, already returned to the surface. |

The Blender helper omits zero radii. Its smooth 20-face proxy is economical for a small study. It can use considerable memory for a large, long-lived wake. Process one emitter at a time and use renderer instances or a point cache with the same centres and radii for larger production jobs.

## Supply real water

Each call receives `t` with shape `(N,)` and positions `p` with shape `(N,3)`. Different rows may refer to different instants. The arrays may be empty. Interpolate the matching pair of simulation snapshots for each row.

| Method | Return | Meaning |
|---|---|---|
| `water.velocity(t, p)` | `(N,3)` | velocity in world metres per second, also near the interface |
| `water.surface(t, p)` | `(N,)`, `(N,3)` | signed distance in metres, negative in water, and unit normal pointing towards air |

Sample velocity a small distance into the water if a solver stores empty velocities just above the interface. Extend this smoothly across the narrow contact band. Convert a level set in cell units to metres and normalise its gradient. Use a field that resolves the actual sheet under the tail. A distant second crossing cannot substitute for local contact. Diagnose an invalid field rather than extrapolating across a cache boundary.

## Tune by mechanism

**Fin release.** Slot times are jittered once and sampled on the moving edge. The default tip bias raises a uniform span coordinate to the fourth power. A few roots remain along the blade. A wetness gate opens over 6 mm. Relative tangential speed controls the fraction of slots used. The default full-rate scale of 7 m/s is an example for a fast board, not a critical speed for aeration. Suppress an emitter entirely when the shot has no source of entrained air.

**Transport.** The code integrates `velocity` with a midpoint step from the release time. The default step is 10 ms. Start smaller for a thin sheet or a rapidly varying flow. Halve it until the curved path and the first landing agree in camera. Extra winding, widening and rise are local approximations in the release basis. They start at zero offset and grow with distance. For large changes of normal over the life of the trail, use a shorter life or transport the basis with the local flow. Particles beyond the wet boundary are invisible on that sample. The example has no persistent air exchange or collision solver.

**Two levels.** A fin trial starts near the tip at its actual depth. A rail trial starts on the interface along the wet edge. The rail gate fades towards zero above the surface and below about 5 cm of immersion. This is a tuning band for a shortboard. Adjust for the draft of the board. The initial fan inherits some forward speed, an outward impulse and local lift. World gravity bends each path. The first bracketed return is refined by bisection. On landing, the flow carries the foam and its centre returns to the local interface after each integration step. A narrow crest crossed within a single step can be missed.

**Age.** Start with about 0.2 s in the water. At 7 m/s that is roughly 1.4 m before local current and turning. Older particle cross-sections diminish continuously. For a stronger visible trail, alter the spread and release density before extending its lifetime. Separate the spray and foam materials using the returned rail field `wet` if both phases resolve in the shot.

**Optional deflection.** A blade tip can project onto the bright underside while the actual attachment is correct. After checking geometry and lighting, try a signed `peel` of a few millimetres for one emitter. Only a subset of particles moves sideways. The displacement vanishes at release and again 14 cm behind it, measured by initial relative speed times age. Repeat the occlusion and motion checks. Keep zero when an intervention would detach the root.
