# Controls and correctives

## Contents

- [Find the spaces](#find-the-spaces)
- [Block the action](#block-the-action)
- [Build a clean delta](#build-a-clean-delta)
- [Make the blink round](#make-the-blink-round)
- [Protect the material](#protect-the-material)
- [Test the curve](#test-the-curve)

## Find the spaces

Start from a copy. Save the neutral, the strongest expression, its halfway pose and a three-quarter view under the same lens and lights. Record scale, rest pose, unit convention, FPS, shutter, skin modifiers, parenting and the camera crop. Mark the cut where the expression has to read.

| Part | Owner | Fast test |
| --- | --- | --- |
| Skull and upper teeth | Head space | Pitch the head. Skull-to-incisor distances should hold. |
| Jaw and lower teeth | Hinge under head | Rotate the jaw. Lower teeth should follow the hinge. |
| Tongue | Jaw plus optional local bends | Open the mouth and check the lip occludes the root. |
| Eyeball and iris | Aim pivot in the head | Aim left and right while the lids hold. Check the iris follows the sphere. |
| Lids and cheek | Head plus lid and cheek deformations | Blink in a grin. Keep the eye covered on the last two closing poses. |
| Lip corners | Facial controls, with jaw follow | Smile with the jaw shut and open. The corners must stay attached. |

Choose one transform path per rigid part. To preserve an existing world transform when parenting, cache its evaluated matrix, set the parent or bone, restore its world matrix and compare after a dependency graph update. Check for a second deform modifier or constraint. On animated assets that operation preserves a single pose. Inspect the rest of the sequence before keeping it. A bone's evaluated world transform is the armature world matrix multiplied by the evaluated pose-bone matrix.

## Block the action

Work from big reads to small contacts. Establish the head attitude and eye focus first. Add jaw and cheek volume, then lids, lips and brows. Close the lips over the dental row before adding a tongue. Keep a restrained pose between extremes. A snapped look may lead the head, while the lower lids often rise with a cheek lift. Read the timing from the performance when motion exists. Label the timing as authored if the references are stills.

Use independent left and right controls when the performance calls for asymmetry. Test one control at a time at zero, half and full weight. Then test paired extremes, including smile plus blink, smile plus open jaw, sneer plus pucker and gaze at both lid corners. Let the desired performance pick the combinations. A convenient namespaced property on a dedicated object keeps animatable inputs easy to find.

## Build a clean delta

Run Blender in Object Mode with the skill's scripts directory on the Python import path. The examples assume the named objects already exist and are single-user.

```python
import bpy
from face_controls import slider, bind, relative_delta, basis_coords
from face_controls import rest_vectors, existing_driver

control = bpy.data.objects["Face controls"]
jaw = bpy.data.objects["Jaw hinge"]
slider(control, "Jaw")
slider(control, "Smile")
bind(jaw, "rotation_euler", control, "Jaw", index=0, scale=.22)
```

Use the rig's actual hinge axis and neutral offset. Blender rotation components are in radians. The helper accepts an optional bias. It only binds unused scalar channels or a specified vector component. Check constraints and rotation mode as well. Action checks are conservative across action slots.

1. Evaluate the already posed surface **without the new correction**. Preserve a copy of the vertex positions in the same order.
2. Sculpt the desired pose with the same topology. Derive the displacement from the actual posed surface. Adding a complete pose to an active expression doubles the original motion.
3. Express that displacement in the pre-modifier, Basis-local coordinates. For a rigid transform, invert the linear 3×3 transform on displacement vectors. For skinned, smoothed or otherwise nonlinearly deformed geometry, use the rig's posed-sculpt transfer or solve against the actual deformation. A single inverse object matrix cannot undo a weighted armature. Disable topology-changing modifiers for correspondence and re-enable them for the render check.
4. Add the correction to the Basis. Key it only over the region needing support. Validate the sign with a small displacement before applying the full sculpt.

```python
# All three arrays refer to the same ordered, pre-modifier mesh.
face = bpy.data.objects["Face"]
base = basis_coords(face)
assert corrected.shape == existing.shape == base.shape
key = relative_delta(face, "Smile with open jaw", corrected - existing,
                     control, ("Smile", "Jaw"))
fc = existing_driver(key, "value")
assert fc is not None
```

A two-control product returns zero when either input is zero. For a corrective at another joint angle, choose an explicit response centered on the failure. Keep a release zone on each side and test both entrances. Verify indexing and topology before using a sculpt from another file. Equal vertex counts alone do not prove correspondence.

## Make the blink round

A vertex moving linearly between two points on a ball cuts through the ball. Evaluate the desired contact on the eyelid surface at halfway. Form the correction from that arc point minus the endpoint average. With a linear closure control `t`, the helper's `middle` response is `4*t*(1-t)`. It is zero at each end and one halfway.

```python
slider(control, "Blink")
lid = bpy.data.objects["Upper lid"]
start = basis_coords(lid)
relative_delta(lid, "Shut", closed - start, control, "Blink")
relative_delta(lid, "Round travel", half_arc - .5*(closed + start),
               control, "Blink", "middle")
```

Use the same progress variable for the chord and the correction. Check quarters, fast subframes, upper/lower overlap and extreme gaze. A quadratic midpoint fit approximates an arc. Add more samples or use a rotating guide for long travel. Give the leading edge thickness and return it toward the sphere. Keep cheek lift from forcing the lower lid through the upper one. In the demo a paired negative lift cancels the lower-lid smile delta at full closure.

## Protect the material

Capture neutral positions once with `rest_vectors(face)`. Feed a Shader Attribute node named `Model rest` through its Vector output to procedural textures. A stable UV set also works. Confirm the shader reads that attribute and inspect a small feature as it crosses a crease. The audit checks the attribute values only.

Use wide lights and a neutral test material to distinguish form from pigment. Keep broad pressure marks, a smaller sculpted grain and roughness variation on separate controls. Enamel needs far less grain than the cheeks. Sample the rim of a lit surface as well as its center. Match the reflected environment before increasing specular level. Keep any camera-specific colour compensation on named controls, test the release and disclose the angle limitation.

## Test the curve

Inspect an existing FCurve through `existing_driver` or `animation_data.drivers.find`. Repeatedly calling `driver_add` to inspect an already driven property can overwrite its expression. A constant value may still be valid. Preserve the original expression and targets, then read actual evaluated responses at three known inputs.

Use a fresh file, save, reopen with automatic scripts disabled and test once more. Never depend on handlers or temporary Python namespaces for the delivered controls. If an existing production file requires a trusted add-on, document that dependency. See [Rig checks](checks.md) for regression tests and [Diagnosis](diagnosis.md) for what to inspect in the render.
