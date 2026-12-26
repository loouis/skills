# Check the shot in camera

## Find the first failure

Choose three views of the same action. A low side view separates the submerged thread and the wet rail. A view along the board exposes missing depth and overly bright overlapping banks. An oblique turn reveals whether old particles swing around with the board. Compare the moment before first contact, the peak load and the first clear frame after the spray.

| Symptom | First test | Correction to try |
|---|---|---|
| Gap at the fin | Project the evaluated tip and sample the first centimetres of the release. Check actual visibility against the blade and hull. | Repair the source geometry or clock. If the points project correctly, compare contrast on the pale rail and the darker sea. |
| All three trails leave one place | Isolate each emitter, then orbit the camera. | Restore individual trailing edges, depths and the bank at each birth. |
| Bright strand through the board | Disable the wake and test foreground depth. | Use mesh occlusion or the same lens and depth convention for all layers. |
| Comb-like tracks | Watch a parcel through a turn. | Open a small irregular fringe around a narrower core. Give neighbouring particles shared impulses. |
| Opaque white ribbon | Check the space between banks on the original paths. | Lower central coverage and make overlap saturate. Preserve the first few millimetres of each thread. |
| Broad snow or giant pearls | Compare projected diameters and actual bright footprints. | Reduce the upper tail of the radius distribution. Preserve the spaces between threads. |
| A stripe floats above the water | Check the sign of the interface after the ballistic arc. | Trace the first return, then carry the foam on the moving interface. |

### Projection and depth

An emitter can be attached and hidden at the same time. Project the **evaluated** tip and nearby releases with the same camera transform, render border, shift and distortion. Test the nearest visible particle, then check continuity along its thread. A single point at the tip proves little. If the first stretch is occluded, measure from the first visible segment instead of forcing a mark through the blade.

In the Blender helper call `probe_tip(edge, data, time)` **before** adding any proxy geometry. It uses the full-frame perspective projection including the camera shift. The release report gives the tip in pixels from the upper left, the nearest projected nonzero centre (`closest_px`), and the nearest centre with a clear straight line from the camera (`direct_px`). It searches up to 32 of the closest candidates from the lower half of the blade in the last 12 ms. A null direct result can mean obstruction, an out-of-view tip or insufficient recent samples. Any ray-cast hit, including the free surface, blocks this test. It ignores transparency, motion blur, volume and post-processing. A blocked probe is a reason to inspect the render, not a reason to move particles.

With native geometry let the renderer occlude the particles. For a separate pass, compare depths at pixel centres using a common linear quantity. Camera-axis depth and distance along the view ray diverge at the edges. Check the board, the fins and the first water interface separately. For a refracted view, use the bent ray or render through the same glass. A straight depth pass cannot establish submerged visibility from above. Apply volume transmittance along the unobstructed path. Retest after any deflection.

### Size on screen

For a small sphere near the optical axis, estimate its unfiltered diameter as `2 * radius_m * focal_px / axial_depth_m`. For a horizontal fit and square pixels, `focal_px = focal_mm * image_width_px / sensor_width_mm`. A 0.8 mm radius at 1.6 m and 900 px focal length spans about 0.9 px. In macro shots the same radius can cover several pixels. Use camera projection of an actual footprint at wide angles.

Run a matched pair with the same seed, exposure, geometry and lens. Disable only the candidate stream in the control. Inspect an unclipped native crop and the delivered frame. A diagnostic comparison in a box written as left, top, right, bottom looks like this.

```sh
python3 scripts/measure_wake.py wet.png control.png --box 650 240 950 420 --threshold 24
```

Choose the box inside the wake, away from the board and the rolling foam. The helper tests positive weighted RGB change in 8-bit code values. It counts connected bright regions with diagonal neighbours and excludes border-touching components from diameter statistics. Its 90th percentile is an area-equivalent diameter of **regions**, including merged highlights and filtering. It is not a bubble radius. No complete components yields a null result. Record the box and threshold, repeat at another threshold, examine the largest component and check whether unrelated fine texture moved. A tiny percentile amid one large merged blob can conceal the problem. JPEG noise, denoiser variance and new shadows also affect the count. Use lossless matching plates for a controlled test.

For unresolved grains conserve projected area. Halving the radius needs about four times the count to keep similar coverage at low density. Overlap changes this relationship. If compositing, distribute each grain’s projected area across its neighbouring pixels and bound accumulated opacity, for example with `1-exp(-optical_depth)`. Avoid a minimum one-pixel white disc. Judge the final filter at playback speed. Smooth only a noisy field or marker path that is known to be unstable.

### Finish the motion check

Scrub a release ID backwards to its original blade. Play the same range forwards at delivery speed. Compare the tip, the translucent channel, any flicker in nearby foam and the last disappearing particle. On a rapid turn look at a fixed old patch of water. The earlier wake should keep flowing away while a new curve leaves the board. Separate physical contact, apparent contrast and artistic judgement in the review.
