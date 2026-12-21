# Measuring motion

A moving lid can uncover a connected pupil so quickly that it looks like a cut. A patch of skin can pulse even when the average colour across the face stays steady. Test the change that reaches the camera as well as the rig controls.

## Measure the reveal

Add `"motion": {}` inside an eye window in the [audit plan](checks.md#check-a-moving-eye). Include three or more distinct times in increasing order. The window times must also be in the top-level frame list. Sample both shoulders of the blink. Include fractions of a frame near contact.

1. Use one camera box and grid throughout. Include every cover mesh. Leave a margin around the target and check that it never leaves the box. Declare truly closed times. If the first slit may reveal zero samples, use a separate measurement window with `"min_visible": 0`. Keep the original opening and closure checks too.
2. Run the saved-scene audit. The report's `motion` section gives the highest absolute change, its sign and the source frames for each enabled window. Increasing area is positive. Read the matching `samples` entries to check the components.
3. Review the worst pair of frames along with their neighbours. Repeat with a denser grid. A split may come from coarse sampling of a curved edge. Inspect native renders and the final encode at the flagged times.
4. Once an artist accepts a timing, use measurements from that version to choose optional limits for the same shot. The helper accepts any subset of `max_step`, `max_rate` and `max_acceleration` inside `motion`. An empty object measures without a pass threshold. Limits must be finite and non-negative. Existing checks on the number of islands and closed-eye leakage still apply.

Each area is the visible target count divided by the number of grid cells. A value of 0.01 covers one percent of the window. Keep camera framing and sample spacing consistent across comparisons.

| Metric | Meaning | Units |
| --- | --- | --- |
| `max_step` | Biggest change between consecutive samples | Fraction of box |
| `max_rate` | Change divided by elapsed frames | Fraction of box per frame |
| `max_acceleration` | Change in rate divided by time between interval midpoints | Fraction of box per frame squared |

For an opaque pupil mesh, the target can be the pupil. A painted pupil and its eye share one mesh. Mesh rays alone can measure only the visible globe in that case. Use a material ID pass or evaluate the pupil coordinates at the first visible surface. Keep the catchlight independent. Feed the resulting fractions and their times into `motion_checks.reveal(times, area)`. Confirm that the material and camera match the render before interpreting a difference.

If the globe moves steadily but its visible area jumps, inspect the spacing of the rolled lid as it leaves contact. Adjust the path of the lid around the eye, preserving a sealed blink. If two eyes have different seats, test small local corrections under one blink control. Check both sides throughout the range. Moving the pupil to compensate for occlusion can make the glance slide.

### Measure the eye white too

If a connected pupil seems to jump out, inspect the two corners of the opening. Compare the amount of visible white on either side of the iris. Measure the white exposed in the same instant as the dark centre. A small change to how the side walls of the socket clear the eye can expose more white without appreciably changing the pupil.

Use `motion_checks.aperture(times, globe, iris, pupil)` for a single eye. Divide each count by the same total number of rays in the fixed window. Include the iris and pupil in the globe, and the pupil in the iris. Assign a catchlight to the underlying surface. Do not estimate visible white by thresholding the brightest pixels. A highlight inside the pupil would bias the result.

The report includes the separate area curves and the white share of the visible eye. A shut lid has no share. When only a few samples are visible, the ratio is sensitive to small errors. Inspect the counts, the shapes at both corners, their separation and the contact shadow. A visible strip on one side can mask a missing strip on the other. Some designs intentionally show very little white.

### Retime a blink from the visible opening

A curved lid may travel for several frames behind the other lid, then expose most of the pupil in one interval. Measure the visible globe, iris and pupil separately. If the path is sound and contact is sealed, changing the timing of the blink may solve the problem without moving the eyeball.

1. Work in a copy of the action. Sample the existing control at playback exposures, between exposures and just outside each interval you intend to change. Record the adjacent handles and the times of full closure, hold and release. Preserve the artist's asymmetry.
2. At a troublesome instant, freeze every other control at that pose. Sweep the opening control in increasing order and measure visible area with a fixed camera and sampling grid. Repeat at a denser grid. A crease catching light and an actual opening can look alike. Confirm the nearest surface under each ray.
3. Choose the intended reveal at that instant from the performance. The helper below estimates a control value between samples. A flat response gives a range of choices. It suggests the closest point in that range. Inspect the exact contact before accepting a value. Check reversals for a collision or a sampling error before fitting a shorter monotone section.
4. Put the new key on the opening control only. Adjust tangent lengths on the inside of the interval. Preserve the neighbouring handles on the outside. Check both eyes and the cheek at playback speed. Repeat the sweep at other times if the head, gaze or smile changes. The response measured at one pose may fail at another.

```python
from motion_checks import opening_control, outside_edits, reveal

# Four samples in a single frozen pose. The current drive is 0.5.
key = opening_control([0, .3, .7, 1], [0, .02, .1, .12], .04, .5)
assert key["kind"] == "interpolated" and abs(key["value"] - .4) < 1e-8

# Synthetic playback samples from one opening. Use the evaluated curve
# after saving and reopening the action, including the neighbouring holds.
times = [0, 1, 1.5, 2, 2.5, 3, 4]
before = [0, 0, .25, .5, .75, 1, 1]
after = [0, 0, .24, .4, .6, 1, 1]
assert outside_edits(times, before, after, [(1, 3)]) == []
old_area = [0, 0, .01, .06, .105, .12, .12]
new_area = [0, 0, .01, .04, .08, .12, .12]
def peak_rate(area):
    return reveal(times, area)["max_rate"]["magnitude"]
assert peak_rate(new_area) < peak_rate(old_area)
```

`outside_edits` reports changed sample times outside the intervals and at their ends. Pass each other control with an empty interval list to check it throughout. An unchanged key value can hide a changed handle. Sample between keys and inspect the neighbouring motion. A lower peak rate alone can mask a sluggish blink, a lost seal or a new problem on the other eye. Compare the native frames and the encoded clip.

### Inspect the same contact at several sampling densities

A thin corner of eye white can be missed by a coarse grid. A coarse grid can also skip a narrow bridge to the main opening. Trace from the same camera through the same window, change only the sampling density, and record the grid origin and connectivity rule. Use the nearest visible surface. For a painted pupil, apply its material coordinates to each visible hit.

Call `motion_checks.sampling_grids(densities, samples, exposures)` once per eye and feature. Supply positive integer samples per output pixel **along each axis**. Each measurement is a tuple of frame time, density, visible cell count and the number of cells outside the largest connected region. Include closed poses with zero counts. List the actual exposure times under review, in increasing order. Extra samples between exposures belong in the measurements too. With motion blur, include the times the shutter samples and note their contribution.

```python
from motion_checks import sampling_grids

grids = sampling_grids(
    [2, 4],
    [(0, 2, 0, 0), (0, 4, 0, 0),
     (0.25, 2, 2, 1), (0.25, 4, 9, 0),
     (0.5, 2, 12, 1), (0.5, 4, 48, 4)],
    [0, 0.5],
)
assert grids["intermediate_flags"] == [0.25]
assert grids["exposure_flags"] == [0.5]
```

One cell at density two covers a quarter of a pixel in area. Four cells at density four cover the same area. A flag on every grid means each grid found a detached region. Compare their positions before treating them as the same defect. A clean finer grid does not erase a coarse flag. Inspect the actual rendered contribution, including a small shift of sampling phase where the result changes. Keep exposure findings and intervening geometry findings separate. Test any correction against the full path, especially narrow triangles and stationary measuring points.

### Verify a changing shader input

A node can have a valid link and still deliver a constant. On a disposable copy of the saved scene, expose one input as emission, disable display transforms, dither and denoising, and read a high-precision linear pass. Preserve the mapping from the scalar to the stored channel. Keep the pass separate from the beauty render.

For a depth-driven fold, evaluate the mesh after modifiers. Transform the visible hit into the intended local space using the inverse evaluated head matrix. Check the same units, sign and endpoints used by the material. Test a fully extended pose, a middle value and the compressed pose. Keep probes clear of feature boundaries and verify which object owns each hit. Repeat after moving the head without changing the expression. If the result changes with the camera or head, inspect the coordinate source. One option is a UV-independent coordinate origin parented to the head. Check its evaluated world matrix and relative offset after reopening the file.

```python
from motion_checks import field_response

report = field_response([(0, 0, 0), (0.5, 0.4, 0.41), (1, 1, 1)])
assert report["frame"] == 0.5
```

Each row gives time, independently predicted scalar and observed scalar. Check the signed error at the worst pose and compare the two spans. A zero observed span with a changing prediction merits investigation. Check for clipping, a missing attribute, a constant factor or a coordinate in the wrong space. Pick a tolerance from quantisation, projection and subpixel coverage. Restore the normal shader, recheck the packed file and watch the result at delivery speed.

## Compare skin and highlights

Run from the skill directory using Python 3.9 or later. Keep the input and output private.

```sh
python3 -B scripts/test_motion.py
python3 -B scripts/motion_checks.py skin.json skin-report.json
```

The second command reads measurements you supply. It does not extract skin or identify faces. Use one small region per input. Use matching frame times, topology, camera, colour transform and RGB scale in all takes. To compare a render with its encode, decode with the matching range and colour metadata.

- Track named points on the same material surface through deformation. Project evaluated vertices or stable triangle coordinates at each time. Omit a point while it is hidden, outside the frame or close enough to a silhouette to mix materials. Use an eroded visibility mask for this core sample.
- Record the perimeter independently as `edge`. For example, follow a strip just inside a lid. Exclude other surfaces. Measure both sides of a contact separately. Trace any movement of the boundary before editing the colour.
- Choose `minimum_common` for the size and density of the patch. The tool intersects visible point names across every take and frame. It stops if too few survive. Inspect their coverage before drawing conclusions. When a passing brow hides most of a region, move or widen the patch consistently across all takes.
- Each RGB triple is display-referred and lies between 0 and 255. Choose `near` for the upper end of that output scale. The edge report records counts and fractions for each channel independently. A red highlight can flatten while overall brightness remains moderate.

A small synthetic input follows. Real comparisons should include both takes and enough samples to cover the feature.

```json
{
  "minimum_common": 1,
  "near": 250,
  "takes": {
    "sample": [
      {"frame": 0,   "points": {"a": [170,120,92], "b": [172,121,94]}, "edge": [[201,154,117]]},
      {"frame": 0.5, "points": {"a": [192,120,92]}, "edge": [[255,155,117]]},
      {"frame": 1,   "points": {"a": [170,120,92], "b": [172,121,94]}, "edge": [[201,154,117]]}
    ]
  }
}
```

Only point `a` is visible throughout. In this example its red channel jumps by 22 at the middle sample. The edge reaches the chosen threshold once. The report shows mean RGB, the largest individual point change, a weighted display luma step, the largest red minus blue step and the strongest luma deviation from the straight line between neighbouring samples. These are review cues. Moving shadows and intentional motion can produce real changes. Examine the signed change, location and neighbouring frames before deciding what to correct.

For a seamless loop include the repeated starting pose at the next time after the last sample. For a centred check across the seam, include the preceding and following samples with increasing times. Compare newly exposed skin under brows and props separately because a continuously visible set necessarily excludes it.

### Keep the grain on a moving cheek

If grain slides or disappears during a smile, separate coordinate drift from stretch and lighting. Inspect the pattern with a flat material under the same camera. Track the same patch from a relaxed cheek to a raised one and back. Inspect both the lit and shaded side. A denoiser or the final encode may erase fine relief that survives in the raw render.

For a procedural pattern, try a fixed vector attribute on the undeformed points. When a rest pose packs the pattern too tightly on the raised cheek, calculate that field once from matching points on both poses in the same local space. Remove rigid head travel first. Verify point correspondence and compare the lengths of neighbouring edges before choosing the mixture. Drive pigment and shallow relief from the same fixed coordinates. Recheck the rounded silhouette in another view. Pose averaging can collapse a fold if the surfaces turn in opposite directions.

For a texture comparison, work at matched scale with a patch clear of the mouth, lid and cast shadow. Subtract a gently smoothed luminance field and compare the variation of the remainder with the reference. Inspect the original colours as well. Noise can produce the right contrast while the surface still looks speckled. Use stable point tracks over time to tell a moving fleck of pigment from a changing reflection.

## Check a narrow corrective

A rim can flash for a single frame while both end poses look clean. A small displacement across a very thin triangle can turn its normal through 90 degrees. Inspect the **change in displacement across the surface** as well as the largest vertex movement.

1. At every time sample, capture the same posed mesh twice, once with just that correction disabled and once with it active at the animated weight. Use two isolated copies or restore the exact mute state in a `finally` block. Evaluate after each change. Keep the camera, lights and all other influences identical.
2. Use the same coordinate system and vertex IDs for both. Include every triangle touching a moved vertex, including faces crossing the patch boundary. Check identical connectivity before passing arrays. Keep a fixed triangulation for the comparison. If the renderer changes diagonals, inspect those faces in both triangulations.
3. Check combinations of controls. Sample fractional times near contact and either side of the active interval. A short trigger can peak between frames. Use the same test on closing and opening.

From a Blender script with this skill's scripts folder on the import path, pass matching XYZ arrays and integer triangle indices. `samples` can be a generator of triples of frame number, points with the correction muted and points with it active. NumPy ships with Blender.

```python
from patch_checks import motion

report = motion(samples, triangles)
for key in ("min_cosine", "min_area_ratio", "max_area_ratio", "max_gradient"):
    print(key, report[key])
if report["collapsed"] or report["turned"]:
    raise ValueError("Inspect the affected triangles before accepting this corrective")
```

Each extreme includes a time, triangle index and vertex IDs. The counters count triangle observations, so a single triangle may contribute at multiple times. A collapse means the corrected area is at most one trillionth of its original area. The helper rejects numerically unresolved baseline faces. A nonpositive normal cosine on a surviving face flags a turn of at least 90 degrees. It can also come from a large intended rotation. Isolate the correction in a common local frame before attributing it to a fold.

The gradient is the Frobenius norm of the change in position per unit of distance along two orthogonal tangents of the uncorrected triangle. A shared translation has zero gradient. A value below one bounds the change in length of every unit tangent to less than its starting length during a straight interpolation of that correction on that triangle. Higher values call for inspection. They do not establish an inversion.

Protect the rig's measuring points. A small rim correction may reach a nearby vertex that controls an unrelated wrinkle or material response. Check `patch_checks.fixed_probes(before, after, indices, tolerance)` on paired full surfaces using the exact vertex indices read by the measurement. Review any entries in `moved`. Taper the correction away from those points, or measure the intended motion on an upstream surface. Read back the final driven value too. A genuinely coupled control may need to move.

When an offset spikes on a narrow edge, taper it over a wider neighbourhood, protect the outer boundary and constrain the change across the shortest altitude. Recheck the contact line and the moving silhouette. In a blink, also measure how much eye white is exposed beside the iris. A pupil can stay connected and still appear to pop if the sides remain covered until the centre is almost fully revealed.

This test cannot detect self-intersections between distant faces, a change of vertex identity, moving pigment or a problem between untested times. Run `python3 scripts/test_patch.py` for examples of a reversal between matching end poses, a softened correction and invalid inputs.

### Check the combined turn

A corner may look fine in a render even when a thin triangle turns too far. Measuring only the last edit can miss this. For example, two successive 55° changes in the same plane can leave the final normal 110° from its original direction.

At each time, evaluate three copies of the **same moving pose** in one local space. Keep ordinary expression, head and gaze controls live. In the first copy mute the group of edits under review, in the second mute only the newest edit, and in the third use the final rig. Restore original mute states in a `finally` block. Copy coordinates before advancing the dependency graph. Include the union of the affected triangles and their boundary. Preserve vertex IDs and triangle order.

```python
import numpy as np
from patch_checks import stack_motion

def sheet(degrees):
    a = np.deg2rad(degrees)
    return np.array([[0., 0., 0.], [1., 0., 0.],
                     [.5, .002*np.cos(a), .002*np.sin(a)]])

def poses():
    for frame, bend in [(0., 0.), (.375, 55.), (1., 0.)]:
        yield frame, sheet(0), sheet(bend), sheet(2*bend)

report = stack_motion(poses(), [[0, 1, 2]])
assert report["prior"]["turned"] == report["latest"]["turned"] == 0
assert report["combined"]["turned"] == 1
assert report["combined"]["min_cosine"]["frame"] == .375
```

The helper streams the three comparisons together. Compare the worst normal angles, area ratios and gradients. A turn of 90° or more calls for a visual check. The example rotates a hinge without collapsing it. Inspect the neighbouring triangles and the intended bend before deciding whether to repair a fold. For an unwanted fold, distribute the smallest change across the thin direction, protect measurements and test the combined result again. Reopen the rig and sample both sides of contact at fractional times. The result covers only the poses you sampled.

### Preserve a split in the lid edge

Inspect the worst triangle in the actual 3D cage. A small triangle may have a middle point almost on a long edge. If the two ends and that point sample a curved corrective independently, the extra displacement can exceed the tiny altitude during a blink. Check the same pose with the edit muted. Keep an intentional fold, silhouette control or measurement point independent.

For a confirmed split, preserve the middle vertex’s position across the edge by interpolating **only the new displacement**. For example, a point one quarter of the way along the edge takes three quarters of the first endpoint offset and one quarter of the other. Its existing distance above the edge stays in the original geometry.

```python
from patch_checks import split_offsets

proposal = split_offsets(posed_xyz, new_delta, [(7, 11, 9)],
                         max_aspect=.005, protected=[2, 7, 9])
```

Each triple gives the two ends with the middle vertex between them. Supply matching local XYZ arrays in a consistent metric and a reviewed list of splits. The example limit allows an altitude up to 0.5% of the edge length. Choose it from the patch. The helper rejects a protected middle, conflicting assignments, chains, degeneracy and projections outside the edge. It cannot infer adjacency or intended topology.

Apply the proposed delta to a copy of the corrective once. Keep its relative key and the original driver. Rebuilding the offsets from each moving pose can introduce a new twitch. Use `motion` on all incident triangles with the edit muted and active, including the fastest part of closure and reopening. Verify the driven weight and visible contact after saving and reopening. Check the companion lid and the extreme gaze. If the motion still folds, revise the surrounding topology or control region.

### Share a correction across a thin fold

A lid can keep its outline and still flash when several thin triangles carry most of the change. If moving one split transfers the kink to its neighbour, fit a **single** set of offsets across the affected patch. Drive it with the existing control. A fresh solve at each frame can make highlights swim.

1. Record the local cage with just this corrective muted. Sample the largest influence, the fastest changes on either side and any unusually thin poses. Read the actual scalar weight for each sample. Keep the same triangulation. Include every triangle touching the free vertices and leave the outer ring, measurement points and deliberate hard edges anchored.
2. In a shared metric space, minimise the squared change to the requested XYZ offsets plus a penalty for their variation along each triangle's two tangents. Each triangle contributes the squared gradient multiplied by the squared product of the driver weight and a length you choose. Thin triangles resist change across their short altitude. A common translation costs no gradient. Repeating a sample increases its influence.
3. Start with a length near the troublesome altitude. Increase it only until the surface passes inspection. Preserve the original key, test the proposal on a copy, then save, reopen and check all contacts again.

```python
import numpy as np
from patch_checks import share_offsets, patch

p = np.array([[0., 0., 0.], [1., 0., 0.], [.5, .001, 0.], [.5, .6, .2]])
faces = [[0, 1, 2], [0, 2, 3], [2, 1, 3]]
delta = np.zeros_like(p)
delta[2, 1] = -.0015
fit = share_offsets([(p, .5), (p, 1.)], faces, delta, [2, 3], distance=.003)
assert patch(p, p+delta, faces)["turned"] == 1
assert patch(p, p+fit, faces)["turned"] == 0
```

The NumPy helper uses a dense solve for up to 512 free vertices. Other vertices keep the requested offsets unchanged. This model assumes the same additive XYZ offset reaches each pose at the stated weight. Bake measurements in the shape key's space before nonlinear modifiers, or account for the deformation in your own solver. Test the actual evaluated result downstream. It cannot guarantee clearance, continuity between samples or preservation of a crease.

A blink may need separate controls for pressing shut and peeling open. Use another measured channel to distinguish the two paths when the opening alone is ambiguous. A compact weight like `max(0, 1-u*u)` multiplied by itself has zero slope at both ends of its support. Check the support limits, the first visible eye white, the crease width and the catchlight after reloading with automatic scripts disabled.

## Check the surface that receives the shadow

For a forehead, lid or collar that samples another moving mesh, test the distance passed to the shader. A rest pose can hide a missing transform, reversed sign or stale target. Measure a hold, a fast change and an intermediate pose on each side. Include the point where the nearest feature changes.

1. Keep both objects evaluated in the same dependency graph. Use the point positions that the proximity calculation saw. If another modifier moves them later, sample at the appropriate modifier boundary on a disposable copy.
2. For a mesh proximity node in face mode, bring the driving triangles into the local space of the mesh receiving the shadow. Store its distance on a named float point attribute. If the shader uses direction, also store the signed component of the vector from the receiver to the nearest point.
3. Run [the contact check](../scripts/contact_field.py) in Blender. Choose an error tolerance in that local space after measuring precision and the narrowest intended contact. Include the moving perimeter. Use all points for a small patch.

```python
from contact_field import check_contact

scene.frame_set(frame, subframe=part)
result = check_contact(
    cheek, brow, bpy.context.evaluated_depsgraph_get(), "gap",
    height="rise", axis=2, tolerance=epsilon,
)
if result["failed"]:
    print(frame, part, result["failed"][:10])
```

The helper compares unsigned distances and optionally a signed component. It expects realized mesh faces, a separate target and a field measured in receiver units. Zero distance alone cannot diagnose penetration. A nearly symmetric crease can have more than one nearest point. Review the indices in `other_nearest` where a different triangle explained the signed height. A change of side can still flash if the shader uses that height. Inspect the raw input and the rendered highlight across the switch.

### Separate a sharp fold from a pigment jump

Take a short cross section perpendicular to the crease. Follow the same skin triangles and barycentric coordinates as the expression changes. Record surface slope, raw diffuse input and rendered colour on both sides. Check a neutral clay copy under the original lighting and a second copy with the pigment isolated. Keep the camera fixed. An abrupt shift that survives the pigment test deserves a material inspection even if the sculpt has a tight bend. Preserve fine grain. Fit one bounded response to a measured span and check the two holds plus the return. Look for a reversal of the light and dark bands between poses.

### Reconstruct several correctives

With a fixed topology and a linear modifier stack at a fixed pose, compare the combined result to a muted baseline plus the weighted displacements. Read evaluated weights and verify them against the control rules. A driven value can remain at an endpoint near a hold. Sample neighbouring subframes in both directions and record the actual change before treating this as a discontinuity.

Repeatedly subtracting the same rounded baseline from many nearly coincident shapes can accumulate numerical error. On a disposable copy of a linear stack, measure a symmetric perturbation of each isolated delta around the same basis. Divide the difference by twice the probe amplitude. First compare that displacement with the actual unit response. Restore and recheck the original coordinates. Keep the original error limits on the combined poses and projected outline. For nonlinear modifiers, collisions, a changing cage or constrained keys, compare direct evaluations at each tested weight instead.

## Verify a thin corner

A sample grid can split a sliver of visible eye white from the main eye. Save the original flag. Probe the same exposure with several grid offsets and densities. Test a segment from the reported sample centre to a known connected point on the visible eye. Intersect the segment with the projected triangles, split at triangle boundaries and depth crossings, and check the frontmost surface over every interval. Use camera depth for an orthographic camera and reciprocal depth for perspective. Handle clipping, ties and occlusion explicitly.

A continuous visible path establishes a connection for that camera and pose. An obstructed straight line is inconclusive because a curved route may still exist. Check the corner in the actual render, including other approved camera angles. Keep any unresolved samples on the review list. A higher sampling rate alone cannot clear a flag.

From the skill folder, run [sight_line.py](../scripts/sight_line.py) on the evaluated, opaque surfaces from a single exposure. A narrow obstacle can cover the middle of a line even when both ends look clear.

```python
from scripts.sight_line import sight_line

eye = [[[0, 0, 2], [2, 0, 2], [0, 2, 2]]]
lid = [[[.48, 0, 1], [.52, 0, 1], [.5, 1, 1]]]
result = sight_line((.1, .2), (.9, .2), eye, lid,
                    projection="perspective", near=.1)
assert result["first_issue"]["state"] == "covered"
```

- Project a triangulated copy using the render camera. Give each vertex image x, image y and positive axial depth in common units. In Blender camera space use the negative of camera-local z. Keep pixel centres consistent. Supply the actual near and far limits. Clip faces that cross the camera origin **before** projection.
- Include the eyeball patch as the target and every opaque surface that can hide it as an occluder. For large meshes, preselect faces whose projected bounds intersect the path. Checking only vertices inside the strip can miss a large covering triangle. Keep a map back to the original face indices.
- The helper starts from binary64 coordinates, then uses rational arithmetic to split the segment and compare depth. It checks every boundary and the interior of each interval. It counts zero-area candidates separately and treats tied depth as uncertain. Increase the relative tolerance to reflect projection uncertainty if needed. Always preserve the original flag.
- A clear segment proves a path only under the supplied assumptions. A missing target, occlusion or tie needs inspection. Camera distortion, transparency, motion blur, shader displacement absent from the mesh and filter footprints need separate render checks. Run `python3 -B scripts/test_sight_line.py` for synthetic examples.

## Check whether a speck is separate

When a corner shows a lone fleck, record the original grid and repeat at finer spacings and shifted pixel centres. A denser grid may reveal a connection. It can also miss an even narrower break. Test the actual visible surface in the same pose.

Choose a point inside the fleck and another inside the main opening. Supply the triangles as above, including every face that could cross the path or the boundary. Here a short obstruction blocks the straight line. A path above it stays on the same visible opening.

```python
from sight_line import trace_opening

eye = [[[-1, -1, 2], [3, -1, 2], [-1, 3, 2]]]
lid = [[[.45, -.2, 1], [.55, -.2, 1], [.5, .2, 1]]]
test = dict(target=eye, occluders=lid, projection="perspective", near=.1)
assert trace_opening([(0, 0), (1, 0)], **test)["status"] == "inconclusive"
assert trace_opening([(0, 0), (.5, .4), (1, 0)], **test)["status"] == "connected"
```

- **Connected** means the whole proposed path is visible in projection, including corners. The surface can still have a distracting notch. Inspect the actual contrast and outline through closure and release.
- **Separate** requires two visible endpoints and a complete barrier. Pass `box=(left, top, right, bottom)` with increasing image coordinates. Place the first point strictly inside and the last strictly outside. The test checks every side, including the vertices. If the target is absent or covered along the entire boundary, any path to the outside must leave the visible opening.
- **Inconclusive** means no proof either way. Inspect `endpoints`, `segments` and `boundary` for tied depths, hidden samples or a different route. Move a witness only after checking which part of the mesh it hits.

These tests describe the projected opening at one instant. They cannot establish connectivity of the 3D topology. Check the neighbouring poses, subframes and final encoded frames separately.

## Trace both edges of the upper lid

A pupil can stay seated while the top of the eye turns square in a glance. Register the images to the head using stable points away from the lid. Keep the same camera and scale. Compare the crease under the brow and the edge against the eye separately. Trace both on clean renders and decoded frames. Stop a trace where the edge disappears. Never infer a hidden curve through a blink.

1. Mark the corners, the highest part of the fold and both places where the slope changes. Compare the rise above the chord between the endpoints, the width of the lid and the direction of the turn. Check the skin beyond the crease as well as the lid.
2. If the rim fits and the fold flattens, inspect the lid and the adjacent socket together in plain clay. Let the socket travel with the upper roll, preserve contact at the rim and taper the correction before the corners. Follow the reference's asymmetry. Forcing a circle can erase the expression.
3. If a point of light or shadow remains, identify the surface nearest the camera on each side at the failing pose. Check a plain material, a wider lamp and the original material separately. Test any change to local bounce throughout the movement. Check that the surface stays opaque and the pupils remain seated.
4. Keep any vertices used to measure compression outside the correction, or recalibrate those measurements. Check the triangles touching changed vertices on both sides of the blink, including subframes. Compare the whole portrait again.

From the skill folder, use [lid_contour.py](../scripts/lid_contour.py) on traces you have checked by eye. This example keeps the rim fixed while flattening the crease.

```python
from scripts.lid_contour import compare_lid

x = [0, 1, 2, 3, 4]
reference = [4, 2, 1, 2, 4]
flattened = [4, 2, 2, 2, 4]
rim = [6, 4, 3, 4, 6]
report = compare_lid(x, reference, rim, flattened, rim)
assert report["crease"]["largest_rise_change"] == {"x": 2, "signed": -1}
assert report["rim"]["mean_absolute_offset"] == 0
```

Use matching horizontal coordinates with image y increasing down. A positive offset means lower on screen. Rise is relative to each curve's own endpoint chord. A tilted camera changes turning angles. A close pair of noisy samples can do the same. Inspect peaks in the render. The reported contacts are at supplied samples only. A deliberate crease ending at the rim can be correct. The helper cannot certify the gaps between samples, contact in depth or the quality of an expression. Run `python3 -B scripts/test_lid_contour.py` to check the helper.

## Separate opening from orientation

Two poses can reveal the same amount of eye while one lid is tucked under the brow and the other is turning toward the light. Before changing pigment, inspect the same surface point as the lid descends, rises, turns and rests.

1. Compare the clean render and the decoded movie at both ends of the turn and between frames. Trace the geometry and measure the brightest part of the exposed lid independently. Exclude mixed boundary pixels from the brightness sample, then review the boundary by eye. Keep frames with no exposed lid unmeasured.
2. On a copy, isolate the key light, contact shadow and material. If the shape holds but one reflection spikes, record the actual shader inputs before changing the rig. Try physical light placement or roughness first. A faster brightness change can come from a narrow range on a driver even if the underlying mesh moves smoothly.
3. If an art-directed response needs more information, read two independent measurements such as local rise and forward travel relative to a resting point. Choose stable landmarks and evaluate after deformation. Verify axis signs by moving one component at a time. Subtract the rest position before projecting onto a direction. A reversed offset can pin a clamped control at one end of its range and still give the right value in the opening pose.
4. Use continuous bounded responses and keep pigment attached to the surface. Preserve material opacity, eye aim and timing. Reopen the file and read back the actual evaluated values. Independently calculate the expected response from the moving points. Check the peak change between samples, both end values, the quiet hold and the return.
5. Verify the complete face in playback. A narrower highlight that follows the roll can still leave a stripe when the lid shuts. Retest the other eye and combined expressions. Store directions and limits on the receiving character and recalibrate after changing scale or topology.
