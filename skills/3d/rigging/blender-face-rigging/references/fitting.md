# Fitting a new face

The agent inspects a neutral character visually, the solver proposes 3D points from the mesh, and Blender builds an editable movement study. All geometry stays local. There is no trained landmark model or external Python dependency. Each proposal needs visual review.

## Prepare a head

- Use a trusted local neutral head in Blender, glTF, GLB or OBJ. Run from this skill folder in a fresh background Blender process. The examples were tested with Blender 5.3. Disable auto-execution and keep dependent assets together. That option alone cannot make an untrusted file safe.
- In Blender space point the face towards negative Y with Z up. L and R refer to the viewer's left and right in front view. Bring the eyes level. Use clean, visible, single-user meshes, positive scale and object parenting. Resolve instances, modifiers, constraints and animation on a copy. Keep previously rigged heads in the [existing rig workflow](controls.md).
- The helper expects one main face with a horizontal opening for the mouth, at least 20 vertices around a continuous lip boundary, and two separate round eyes. Iris pieces must lie close to the globe. It creates new lid surfaces. Isolate old eyelid shells first. Check separate brows, upper teeth, nose and tongue individually.
- Use manual fitting for fused eyes, sealed mouth topology, disconnected lip strips, lower teeth tied to an existing jaw, occluding accessories or a muzzle unlike the examples. Never cut a mouth into the original to pass a test.

## Survey and inspect

Use a fresh output folder each time. Supply your own path for the head, or create two original practice heads and try the first one.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/blank_heads.py -- ../neutral
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/fit_face.py -- survey ../neutral/cub.blend ../survey
```

Open `review.html` in that folder. Compare the numbered points and table against both clean portraits. The front view alone cannot establish depth.

1. Identify the continuous facial surface, eye centres, lip opening and chin. Verify the face axis and screen sides.
2. Review the assigned objects. Separate upper teeth from tongue or muzzle pieces. Confirm that the white, iris, pupil and highlight belong to the same eye. A stray highlight can detach on a glance.
3. Find the brow roots, bridge, cheek masses, nose wings and forehead. Check where the proposed points actually land. A hat or tooth can look plausible in the front view while sitting well in front of the skin.
4. Mark doubtful points for another pass. Inspect hidden parts from another angle. A lip seam, jaw hinge and gaze centre need different evidence.

## Guide the solver

Read `survey.json` and use identifiers from this survey. Measure on the square, uncropped front render. Supply fractions of the width and height, with the origin at top left. A ray hits the selected surface in 3D. Try the following on the cub. Place points afresh for each character.

```json
{"points":{"cheek.L":[0.329,0.555],"cheek.R":[0.671,0.555]}}
```

Save that example as `../guide.json`. Run a new survey and inspect the result.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/fit_face.py -- survey ../neutral/cub.blend ../revised --guide ../guide.json
```

- Supply `head` at the top level to choose the main mesh. Use `roles` for `eye.L`, `eye.R`, `brow.L`, `brow.R`, `nose` and `tongue`. Use a mesh ID such as `m004`. A null value disables an optional separate piece.
- Use arrays of mesh IDs for `upperTeeth`, `inlays.L` and `inlays.R`. Include every detected eye patch on that globe. If a patch is spatially detached, fix its geometry first.
- Use `lip_seed` to identify an existing lip boundary by one zero-based head vertex index. Inspect split seams after import. Weld only appropriate boundaries on the copy.
- Only existing surface points for chin, bridge, cheeks, flares, forehead, nose and brows accept coordinates. The eye centres and mouth rim follow the geometry. Review the projection after any change.

## Bind the reviewed placement and test

Read the token from the inspected survey. It identifies that geometry and placement. It cannot judge whether a placement is good. Replace the placeholder below. Read [Movement library](movements.md) for a custom performance.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/fit_face.py -- bind ../neutral/cub.blend ../study --study ../revised --reviewed REVIEWED_TOKEN --recipe curious
blender -b --factory-startup --disable-autoexec ../study/Fitted.blend --python-exit-code 1 -P scripts/check_fit.py
blender -b --factory-startup --disable-autoexec ../study/Fitted.blend -o //renders/pose-#### -F PNG -f 0,13,33,48
```

Keep `binding.json` beside `Fitted.blend`. Check the neutral pose, half frames, blink, combined expression and return. The checker tests driver evaluation, rigid eye aim, fixed teeth, mouth boundary order, local area, orientation, rest coordinates and loop closure. It reconstructs each lid from its closure and cheek controls and checks corresponding triangles against the rest pose and the preceding sample. Closed-eye rays sample the lid surface. To investigate brief pops, append `-- --substeps 8` to the checker command. It accepts 1 to 16 samples per frame. Increasing the sample rate also increases run time. The normal test assumes this library’s limited arc in head space. For a free-moving character, remove the rigid head transform first and use an expected arc for larger rotations. Inspect the actual on-camera pupil, lid edge, cheek contact and mouth cavity too. Try an oblique camera with `--angle` on a separate binding. Preserve the original lighting rig separately.

A very small combination weight can evaluate to zero. In the Blender 5.3 fixture, this occurred for a closing cheek correction below 0.0001. The checker reports these cases as `tiny_zero_weights`. It separately compares the final vertex positions to the ideal movement, so a control with a small value and a large effect still fails.

If a test fails, isolate the first failed region and pose. Adjust the placement, falloff or corrective and repeat. A fit that passes on two heads still needs visual review and a fresh calibration on the next one. Use the render and delivery checks in [Rig checks](checks.md).
