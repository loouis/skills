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
