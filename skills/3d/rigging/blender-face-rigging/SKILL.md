---
name: blender-face-rigging
description: Build, animate and repair expressive character faces in Blender. Use for AI-assisted landmark placement on a new character, transferring a movement library between faces, shape keys, jaw and eye controls, lip seals, cheek and brow correctives, eyelid contact, rigid teeth, surface-bound materials and frame-by-frame checks of a saved rig.
---

# Blender face rigging

Start with the performance. Pick one facial action the viewer has to read, its most vulnerable transition and a quiet hold. Test them together before adding controls.

## Establish the shot

1. Keep the source intact. Work from a versioned scene with the same camera, timing, view transform, lights and scale. Record which targets are stills and which have motion. With stills, identify the timing and hidden surfaces you are authoring. Reserve other poses or an oblique view to catch overfitting.
2. Read the actual hierarchy, modifier order, relative keys, drivers, constraints and shader inputs. Sample an evaluated pose before changing anything. Identify the head and jaw spaces and the owner of each moving part. A skin modifier on a parented piece can apply the same motion twice.
3. Register the face using stable landmarks such as the skull, ear roots and bridge. Mark the lids, gaze, lip seam, teeth and cheek silhouette separately. Compare at native sampling and at the intended viewing size. A camera mismatch often moves every landmark together.

## Fit a neutral character

For an unrigged head, read [Fitting a new face](references/fitting.md). Run the survey in an isolated Blender process and inspect the front and oblique views yourself. Identify which parts actually move. Check the proposed points against the geometry in both views. Use the vision guide for uncertain features, then inspect the new projection. Keep a missing hinge or occluded surface visibly uncertain.

Fit and animate a fresh copy only after reviewing the placement. Use [the movement library](references/movements.md) to combine independent left and right actions with timing offsets and intensity limits. Test the same recipe on different proportions. Preserve the input file and any pre-existing rig. The survey applies geometric tests. The agent supplies visual interpretation and corrections.

## Build and refine

- For a new rig or an existing shape library, read [Controls and correctives](references/controls.md). Put head motion, jaw opening and eye aim in explicit local spaces. Give lips, lids and cheeks enough surface to roll. Start with a few readable controls. Sculpt paired correctives only after testing combinations. The [Blender helpers](scripts/face_controls.py) add relative deltas and simple drivers without replacing an existing binding.
- For holes over an eye, a sliding tooth, a flat blink or a bright arc under a brow, follow [Diagnosis by feature](references/diagnosis.md). Separate motion, visibility, material and delivery defects with one-variable tests. A warm shadow cannot close a physical hole.
- For motion, key the intention, the action and its release. Break artificial synchrony with motivated leads and settles. Scrub the full path forward and backward. Check the quickest lid closure, cheek release and lip contact at subframes. If the eye opens too quickly even with smooth keys, [measure and retime the visible opening](references/motion.md#retime-a-blink-from-the-visible-opening). Keep only the changes that improve those moments without spoiling the holds.

## Verify the result

Reopen the saved scene and use [Rig checks](references/checks.md) to test the evaluated geometry, driver response, dental spaces, eye visibility and texture coordinates. Inspect actual renders too. A passing script cannot judge the performance.

Check the amount of pupil revealed between poses, even when every eye ray hits the right surface. On a moving cheek or brow, compare the same visible skin points across versions. Keep the changing silhouette and the highlights in separate checks. For a local corrective, inspect the smallest triangles at partial weights. If a thin triangle turns over at a split in the lid edge, [check the middle vertex’s offset](references/motion.md#preserve-a-split-in-the-lid-edge). If the kink spreads, [share the offset across the fold](references/motion.md#share-a-correction-across-a-thin-fold). Measure narrow contacts at several grid densities. If a speck appears on one grid, [test the path to the main opening](references/motion.md#check-whether-a-speck-is-separate) before altering the lid. When a fold changes tone, check a raw shader probe against the evaluated surface. See [Measuring motion](references/motion.md) for the tests and worked examples.

If a glance loses its shape, [trace the fold and the rim separately](references/motion.md#trace-both-edges-of-the-upper-lid). Check the corner against the cheek through the blink. For a white speck, [check a continuous path](references/motion.md#verify-a-thin-corner) through the projected triangles. If a highlight changes suddenly, [check the measurement that drives it](references/motion.md#separate-opening-from-orientation).

If a highlight flashes at a seam, isolate geometry and reflected colour separately. A smooth bend can still carry a jump in pigment. For contact shading, [check the live distance field](references/motion.md#check-the-surface-that-receives-the-shadow) against the evaluated neighbour in the measuring mesh's space. For stacked shape keys, [check both the last edit and the full stack](references/motion.md#check-the-combined-turn). At partial weights, compare the driven surface with the sum of its isolated changes when the stack is linear. Verify actual values at both ends of a hold.

When a tongue goes dark, a tooth has specks or a lip appears to leave a second edge, [identify the visible surface](references/visible-colour.md) before grading the colour. Test the inner rim, the exposed surface and the complete cycle, including subframes. For a colour sample at a moving edge, [check the full patch](references/visible-colour.md#follow-one-colour-sample-through-contact) and report when the lip covers it. Preserve the original motion during a material test. For a lingering line, [trace the contact profile](references/visible-colour.md#check-for-a-second-shadow) on both sides of the seam.

If a blink pinches despite clean contact, [measure the width of the shadow](references/visible-colour.md#measure-a-pinched-crease). For a rigid tooth that looks too bright in one pose and dull in another, [compare the light across the crown](references/visible-colour.md#check-the-light-on-rigid-teeth) before reshaping it.

Deliver a clean render and a synchronized reference, previous and revised comparison when those sources exist. Keep still references visibly labelled. Draw numbered callouts on separate proof images, including the feature perimeter and the worst transition. Give each note a frame, observed difference, change and remaining uncertainty. Report measured errors with units. Keep the artist's approval separate.

For an original, self-contained example see the [Blender study](demo/PROMPT.md). For background see the [Blender Studio reading list](REFERENCES.md).

## Carry the lesson forward

When a test changes how you would rig the next face, record the symptom, isolated cause, smallest correction, regression test and limits in the matching reference. Add a repeatable failure case to the checks when possible. Keep personal artwork, private paths and scene-specific labels in the production project. A single successful camera angle supports a shot correction. Teach a general rule only to the extent the evidence supports it.
