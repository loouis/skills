# Shot verification

Register each camera to the same source crop before measuring. Keep source timestamps with the sampled frames. When a 10 fps reference is compared to a 30 fps render, each original sample can be held for three frames to show both on one clock. Record the cadence in the comparison. For irregularly spaced samples, map by timestamp. Interpolating the source can hide the very warping under review.

## Make a comparison

The included helper takes three images for one timestamp and an optional set of crops in **source pixels**, with origin at the top left. It requires Python and Pillow. It resamples renders to the source dimensions before cropping so a larger render gets the same magnification. Inputs must have matching framing and aspect ratio. It writes the whole shot followed by the requested details, with one column per input.

```sh
python3 scripts/compare_pose.py reference.png previous.png revised.png pose.png \
  --crop 'centre,397,328,72,66' --crop 'fork,547,311,95,92'
```

For a one-pixel halo, repeat the command with `--native` and a PNG output. Open the resulting board at 100%. It maps the selected source box into each input’s native pixel grid and displays each crop without resizing. Different input resolutions therefore produce different crop sizes. Feed native raw, denoised and composited frames from the same timestamp into a second comparison to isolate the stage where the edge appears.

Choose new coordinates for each subject. Repeat for a fitted pose, a reserved pose, and a late pose where occlusion changes. A meaningful crop includes the branch, its immediate neighbor and enough background to see their gap.

## What to judge

- **Form and movement.** Track hub, fork neck, tip and the contour behind it. Check whether the gap opens on the intended side. A dark silhouette can conceal an inverted surface. Reopen the file and evaluate the deforming mesh through every frame. Check boundary edge incidence on closed shells and signed projected area against the rest **for patches expected to remain front-facing**. A real surface rotating through a silhouette can legitimately change its projected sign.
- **Lighting.** Compare which side is lit, the falloff into the shadow, indirect fill, the hue and width of the rim, and separation from the background. A round cap can match average RGB while carrying a continuous cream line the reference only shows in fragments.
- **Colour and halos.** At matched exposure and display transform, measure the warm crest and the cap body separately on a source-defined mask. For a suspected halo, subtract a broad blur of display luminance from a narrow blur, then measure the render’s *excess* on the same dark-tissue edge band. Keep the original mask for the revision. Record pixel scale and sample count. Colour error and edge luminance measure different defects.
- **Playback and delivery.** Inspect for sliding pigment and flashing glints between reference samples. Check approved light, camera and timing values and sample unedited body points across the turn. Decode the clean and comparison movies. Verify duration, frame count, panel order and timestamp mapping. A successful encode alone cannot establish synchronization.
- **Visual score.** When asked for a numerical target, record whole-shot and enlarged-detail ratings separately with the time and a visible reason for each. Use a fresh visual reviewer when available. Report the original measured errors alongside the rating and name the clearest surviving mismatch. If the rating stalls, revisit the layer causing the defect before another review.
