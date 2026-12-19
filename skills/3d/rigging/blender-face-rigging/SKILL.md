---
name: blender-face-rigging
description: Build, animate and repair expressive character faces in Blender. Use for shape keys, jaw and eye controls, lip seals, cheek and brow correctives, eyelid contact, rigid teeth, surface-bound materials and frame-by-frame checks of a saved rig.
---

# Blender face rigging

Start with the performance. Pick one facial action the viewer has to read, its most vulnerable transition and a quiet hold. Test them together before adding controls.

## Establish the shot

1. Keep the source intact. Work from a versioned scene with the same camera, timing, view transform, lights and scale. Record which targets are stills and which have motion. With stills, identify the timing and hidden surfaces you are authoring. Reserve other poses or an oblique view to catch overfitting.
2. Read the actual hierarchy, modifier order, relative keys, drivers, constraints and shader inputs. Sample an evaluated pose before changing anything. Identify the head and jaw spaces and the owner of each moving part. A skin modifier on a parented piece can apply the same motion twice.
3. Register the face using stable landmarks such as the skull, ear roots and bridge. Mark the lids, gaze, lip seam, teeth and cheek silhouette separately. Compare at native sampling and at the intended viewing size. A camera mismatch often moves every landmark together.

## Build and refine

- For a new rig or an existing shape library, read [Controls and correctives](references/controls.md). Put head motion, jaw opening and eye aim in explicit local spaces. Give lips, lids and cheeks enough surface to roll. Start with a few readable controls. Sculpt paired correctives only after testing combinations. The [Blender helpers](scripts/face_controls.py) add relative deltas and simple drivers without replacing an existing binding.
- For holes over an eye, a sliding tooth, a flat blink or a bright arc under a brow, follow [Diagnosis by feature](references/diagnosis.md). Separate motion, visibility, material and delivery defects with one-variable tests. A warm shadow cannot close a physical hole.
- For motion, key the intention, the action and its release. Break artificial synchrony with motivated leads and settles. Scrub the full path forward and backward. Check the quickest lid closure, cheek release and lip contact at subframes. Keep only the changes that improve those moments without spoiling the holds.

## Verify the result

Reopen the saved scene and use [Rig checks](references/checks.md) to test the evaluated geometry, driver response, dental spaces, eye visibility and texture coordinates. Inspect actual renders too. A passing script cannot judge the performance.

Deliver a clean render and a synchronized reference, previous and revised comparison when those sources exist. Keep still references visibly labelled. Draw numbered callouts on separate proof images, including the feature perimeter and the worst transition. Give each note a frame, observed difference, change and remaining uncertainty. Report measured errors with units. Keep the artist's approval separate.

For an original, self-contained example see the [Blender study](demo/PROMPT.md). For background see the [Blender Studio reading list](REFERENCES.md).

## Carry the lesson forward

When a test changes how you would rig the next face, record the symptom, isolated cause, smallest correction, regression test and limits in the matching reference. Add a repeatable failure case to the checks when possible. Keep personal artwork, private paths and scene-specific labels in the production project. A single successful camera angle supports a shot correction. Teach a general rule only to the extent the evidence supports it.
