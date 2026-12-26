# Launch, motion and return

## Extract a source history

Record a short section of crest, impact line or tube opening at each source tick. At a moving lip, find connected rim samples between neighbouring frames using carried water coordinates or sampled velocities. A vertex number changes meaning when the surface is remeshed. Space releases along arc length and use local impact speed, curvature or airborne fraction to weight their number.

A moving camera can conceal a perfectly good break. Project the contact and lip into a fixed test camera as well as the shot camera. If their travel disappears only in the shot, let the camera follow less closely before increasing the simulated speeds.

Choose a convention once. The example uses +X towards shore, +Y down the line and +Z up. For a rig moving with the break,

```text
p_world = R(t) p_local + origin(t)
v_world = R(t) v_local + angular_velocity_world × (R(t) p_local) + origin_velocity(t)
```

Apply the velocity conversion to **relative** velocities. Rotating an already absolute fluid velocity only changes its axes. Adding the rig motion again makes the spray race the wave. Keep the camera out of this calculation.

A reliable impact test is a plunging tip meeting the local trough with closing velocity along the trough normal. Use a signed distance field or a separate query for the receiving sheet. A ray from the sky usually hits the roof first. Distinguish a numerical near miss from contact using the grid spacing and neighbouring substeps.

### Adapt a collision track

[contact.py](../scripts/contact.py) linearly interpolates the first positive-to-nonpositive gap crossing on one tracked parcel. It uses the inward part of the **relative** velocity against the receiving surface, keeps a fraction of the tangential slip and adds an adjustable forward-and-up fan. The coefficients are artistic. In a simulation they can be replaced by the resolved outgoing velocity.

```python
from contact import first_impact
from spray import emit

hit = first_impact(
    times=[.1, .2],
    tip_xyz=[[1., 0., .6], [1.2, 0., .1]],
    gap=[.4, -.2],
    inward_velocity=[[2., 0., -5.]] * 2,
    normal=[[0., 0., 1.]] * 2,
    receiver_velocity=[[1., 0., 1.]] * 2,
)
if hit is not None:
    launch = hit.launch([1., 0., 0.])
    burst = emit(72, hit.time, hit.xyz + .002*hit.normal, launch)
```

The trough here rises at 1 m/s. A tip descending at 5 m/s therefore closes at 6 m/s. This crossing occurs about two thirds of the way through the interval. Sample more often where the surface bends rapidly, and test the interpolated position against the actual receiving geometry. Begin each trajectory in air. A submerged start, a near miss or an insufficient closing speed returns `None`. Use one key for the lifetime of the contact. Supply a new track for a genuinely new impact.

## Three sources

| Source | Release | Travel and breakup | Inspect |
|---|---|---|---|
| Crest | Sweep distributed packets over the exposed ridge. Vary the rate in broad patches. | Fine drops quickly approach the local wind. Let a few heavier beads retain more of the sheet velocity. | Small gaps inside one trailing band. Separate vertical jets look like chimneys. |
| Landing | Start at the moving intersection. Use a component from the incoming sheet redirected along the free surface and a smaller fan off the normal. | Interleave low fast sheets with short-lived higher heads. Each head leans forward and falls, then breaks into strands. Let shallow drops touch down early. | Sunlit torn edge, visible water ahead, staggered turnover. A stationary tip that only fades is a hold. |
| Barrel | Use the shrinking cross-section and outward axis of an air pocket. Emit when the cavity closes. | A stronger axial launch near the middle makes a rounded nose. End the source as the pressure pulse passes. | The cloud widens inside the opening. A strip of clear water survives near the lower edge. |

The example's starting values, all in metre-second units, are easy to replace in [packets](../scripts/spray_example.py). They are tuned to its two-metre curl.

- Crest air relaxation time about 0.19 s, wind near 2.3 m/s offshore, drop radii 0.4–2.3 mm.
- Landing relaxation about 0.54 s. Shoreward spray starts around 2–5 m/s. Vertical speeds vary from about 0.5 to 5.5 m/s. A few faster jets travel along the opening. Radii 0.68–4.1 mm.
- Mouth ejection near 13 m/s in the centre. The outer stream travels more slowly and fans sideways. Wind and droplets point out of the tube. The radius here is a rendering weight for a small swarm.

Scale by the measured reach and time to peak in footage. A four-metre wave is a new case. At equal gravity the first estimate for speeds and durations scales with the square root of length. Droplet radii and relaxation time depend on breakup and air drag, so retune those separately.

## Persistent release and drag

Use one key per packet, unique across **all** three sources. Seed it with source and tick identifiers independent of the viewport, frame count, camera and culling. Keep the number of groups and members constant across evaluations of that packet. The generator in [spray.py](../scripts/spray.py) assigns a shared velocity offset to each group, then gives each member a slightly different angle, speed, life and drag time.

```text
terminal = wind + (0, 0, -9.81) × tau
fraction = 1 - exp(-age/tau)
position = p0 + terminal × age + (v0 - terminal) × tau × fraction
velocity = v0 + (terminal - v0) × fraction
```

This integrates linear drag with constant wind exactly for each drop. It omits collisions between drops and two-way coupling to air. If wind varies sharply in space, integrate the variation in substeps with the same release keys.

Keep the entire preceding lifetime in the history, including before the first visible frame. Make fresh packets at **source ticks** even between output frames. Fractional retiming samples the same trajectories. Redrawing new random origins per frame makes the spray boil. Changing the release rate changes the volume too. Hold it fixed while testing appearance.

## Return to water

`sample()` expects a vectorised clearance function returning one signed distance per point, positive in air. Supply the position and **that point’s test time** to the moving-surface query. The script rejects submerged births and retires each droplet at the first sampled water hit from birth. Choose a smaller `step` than the time needed to traverse a thin sheet at the greatest relative speed. A complete immersion between substeps can escape detection. Test convergence by halving the step. For grazing contacts and very thin rims, precompute intersections against the swept sheet.

The demonstration tests the moving trough under the splash. The folded roof is a separate mesh for shading and occlusion. A production clearance field should include the roof, the wall and the trough.

For a sequence, include the whole observation schedule, even if rendering backwards or in chunks. This prevents a small wave that covers a drop on one exposure from letting the same ID return on the next. A step check is still needed for contacts hidden between all samples.

```python
import numpy as np
import spray_example as example
from spray import join, sample

times = example.TIMES["impact"] + np.arange(-6, 7)/72
history = join(example.packets(times[-1], "impact", since=times[0]))
for t in times:
    frame = sample(history, t, example.gap, step=.032, observations=times)
    # Use this instant for both individual points and unresolved mist.
```

The CLI passes these observation times automatically. In a custom shot include subframes and the previous visible interval. An isolated call with only a clearance function tests birth-relative steps and the current instant. The `late` column in `audit.py` counts identifiers appearing with an age greater than the interval. Investigate any above zero before increasing the spray density. With no shared IDs, the helper cannot infer time and leaves this count unset.

Recheck the time step by comparing a single release history on two schedules.

```python
import numpy as np
import spray_example as example
from spray import join, sample

t = example.TIMES["impact"]
history = join(example.packets(t, "impact"))
a, b = (sample(history, t, example.gap, step=h) for h in (.032, .008))
lost = ~np.isin(a.ids, b.ids)
print(lost.sum(), (a.radius[lost]**2).sum() / (a.radius**2).sum())
```

For this study, the finer check retired 27 more grains, about 0.024% of the coarse sample’s summed disc area. Inspect where those misses occur. A tiny fraction across the whole shot can still be conspicuous next to a sharp silhouette.

If the splash has a flat lower shelf, look at particle counts and projected area in narrow bands normal to the receiving surface. Check an untreated view and hide foam, droplets and mist one at a time. Clamping all points to a shared minimum clearance piles up a bright ledge. Keep the falling velocity, spread re-entry times and retire at the surface. Adding more mist conceals a real ripple as well.

## Verify positions

`audit.compare(a, b)` intersects the stable identities before measuring travel and the fraction descending. It also reports the 95th percentile distance between the actual displacement and average endpoint velocity times elapsed time. This approximation is useful at short steps. For nonlinear acceleration expect a nonzero residual. Halve the interval to see whether the residual shrinks. Missing IDs and clipping need separate inspection.

The Blender point cloud stores each 55-bit key as `spray_packet` and `spray_member`. Recover the full key as `(packet << 24) + member` in a 64-bit integer. `spray_velocity` and `spray_age` are world metres per second and seconds. Those attributes are for inspection and adaptation. The example renders instantaneous samples.
