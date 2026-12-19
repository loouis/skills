# Diagnosis by feature

## Contents

- [Isolate the failure](#isolate-the-failure)
- [Eyes and brows](#eyes-and-brows)
- [Lips, tongue and teeth](#lips-tongue-and-teeth)
- [Skin and light](#skin-and-light)
- [Motion and export](#motion-and-export)
- [Record a lesson](#record-a-lesson)

## Isolate the failure

Freeze the camera and pose. Keep a clean lossless crop, a full portrait and the two frames on either side. Change one variable at a time in a copy. For a claimed fix, preserve the failing test and run it again.

| Observation | Test | Follow-up |
| --- | --- | --- |
| Bright line under a brow or nostril | Replace only its base and emission colours with uniform clay. | A line that disappears can be an old highlight repeated in the pigment. Inspect the material masks at the pose where the surface emerges. |
| Pale fleck near the eye | Identify the first visible mesh along the camera ray. Check at higher sample density. | If the eyeball is exposed above the lid, repair depth. If skin is visible, check the exposed wall's pigment and lighting. |
| A dark double contour above a mobile brow | Lower the brow while watching its former position. Bypass one correction layer at a time. | Remove the fixed shadow from the underlying skin. Leave continuous skin beneath the entire path. Restore ambient contact through geometry and lighting. |
| The rig has a flat spot despite valid drivers | Record the evaluated property at both ends and the middle, then check the variable targets. | Rebuild only the broken binding. Inspect with a non-mutating lookup. Reopen and repeat. |
| The shader suddenly renders black | Inspect the full renderer log and a small known skin patch. | Resolve compilation and shader stack errors before judging the light. A saved frame alone is insufficient evidence. |

## Eyes and brows

1. Inspect the eye white, iris, pupil, glint, upper lid, lower lid, socket and eyebrow as separate surfaces. Trace the upper and lower silhouettes against the reference. An aim change should follow the ball. Keep the pupil and iris on the same surface through rotations.
2. For a visible white island, check a mask of all the eye surfaces as a single target. Include both lids and the face as occluders. The catchlight is part of the eye. A bright corneal reflection alone does not establish a hole. The [camera check](checks.md#camera-windows) tests opaque first hits.
3. Ease the outer corners into the socket. Sweep the leading edge back toward the eye and give the hidden part enough overlap. If only the middle cuts through, add a transit correction with zero weight at the extremes. Check closure during both up-gaze and cheek lift.

   Bracket the smallest correction. Try a short sweep of corner depth, including a failing value. Recheck the thinnest slit with a tighter crop, higher sample density and the poses on either side. Excess clearance can close the hole while stealing eye width or revealing a bright strip of the hidden inner lid. Choose a small margin beyond closure, then check the silhouette, colour and reflection under the shot light.
4. Sample the shadow across the lid in a narrow strip, from skin to edge to eye white. Separate the local value change from its hue. In a warm portrait, try reflected skin colour and soft occlusion before reaching for a neutral dark line. Keep the iris readable in shadow.
5. Flip between the hold and the next two frames. A glint that pops out of the iris, slides over the lid or appears twice may be a painted highlight plus a lamp reflection. Turn each source off separately. Retain a consistent light direction.
6. Inspect the brow attachment from below. A pointed end can show a different material, an open back or a detached shadow. The forehead should reveal one uninterrupted surface as the brow lifts.

## Lips, tongue and teeth

- Lock the upper enamel in head space. Give the lower row a jaw parent. If a gap appears above the upper row, inspect a side section and the silhouette of each root. Extend the *hidden* root or correct the upper lip overlap. Check the existing incisor edge and central spacing before changing scale.
- If dark corners appear between teeth, isolate the mouth cavity, root occlusion, contact shadow and the enamel shader. Test the root join in the widest smile and the first frame where teeth reappear. A visible notch at the bottom and a black slit above the tooth need different corrections.
- Check the tongue in a profile section. A rigid tongue can pass every parenting check and protrude below the chin. Shape its root, seat it behind the lip and test with the jaw nearly shut, fully open and releasing. Keep a separate tongue curl for performance if useful.
- Inspect both sides of a pursed seam. Sample the visible surface and the hidden lip roll. Spread compression across several edge loops and keep the mouth sealed. A sharp highlight on a wide flat fold can hide a volume loss.
- For strain, compare each evaluated triangle with the **same three vertex indices** in the reference pose. Measure the norm of the cross product of two edges in both poses and take their ratio. Skip zero-area reference triangles. A quad can switch its triangulation as it bends. Exclude occluded surfaces from the screen review and run a separate collision check for the hidden surfaces. A small ratio indicates compression. It cannot by itself prove inversion or collision.

## Skin and light

Use the same view transform and sampling for A/B tests. Check highlights on both cheeks, under each brow, beside each nostril and on the tongue. Preserve intentional dark features such as the pupil and mouth interior. A count of near-black pixels on chosen cheek patches cannot rule out subtle stains elsewhere.

Track a few vertices in material space. For sliding noise, check coordinate mapping, actual shader connections and modifier order. If denoising removes desirable detail, compare higher-sample crops, an albedo pass and the original procedural relief. Random path-tracing noise can look like convincing pores on one still and shimmer in motion. Review contiguous frames.

If a shader exceeds the renderer's stack limit, simplify it. Reuse a shared rest field or combine disjoint masks. Even two multipliers with identical controller names can respond differently. Check expressions, variable targets, blend types and ordering. For animated weight `w`, two interpolated multipliers produce `(1+w(a-1))*(1+w(b-1))`. A single `1+w(ab-1)` generally agrees only at the endpoints. Check the middle, texture interpolation and the full rendered path after consolidation.

## Motion and export

Test the authored extremes, the fastest change, contact onset, contact release, the halfway pose and a quiet hold. Compare forward, backward and at speed. Check head-relative travel to distinguish facial movement from camera animation. A seam test checks positional closure. Compare incoming and outgoing velocities too, especially on a moving loop. Exclude a duplicate endpoint from the encoded loop.

Decode the exported file. Compare matching frames at native scale under the same colour transform. Text, grids and highlights can expose resampling or chroma bleed. Check the exact frame count, frame rate and timing. A contact sheet cannot show cadence. A side-by-side edit must label any still references and any slow motion.

## Record a lesson

Keep a small record in the working project. Include the failing frame and region, evidence, isolated cause, change tried, counterexample, regression check, measured result and scope. Promote only the transferable procedure into this skill. A useful regression case should fail before the change and pass after it. If the issue is still subjective, keep a named visual check instead of inventing a threshold. Publish only original examples and generic findings.
