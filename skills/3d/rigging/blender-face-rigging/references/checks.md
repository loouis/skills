# Test a saved facial rig

## Contents

- [Run the checks](#run-the-checks)
- [Write a plan](#write-a-plan)
- [Check a moving eye](#check-a-moving-eye)
- [Read the evidence](#read-the-evidence)
- [Inspect a suspect corner](#inspect-a-suspect-corner)

## Run the checks

Use a trusted working copy. Run these commands from the skill directory with a fresh report path. The helpers use Blender's bundled Python and NumPy. They have been exercised with Blender 5.3. Disable auto-execution and avoid custom driver namespaces for portable scenes.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/test_rig.py
blender -b --factory-startup --disable-autoexec /path/to/face.blend \
  --python-exit-code 1 -P scripts/audit_face.py -- plan.json report.json
```

The first command creates a temporary scene with intentional failures to test the checker. The second samples your file without saving it. A violated expectation writes a failing report and returns a nonzero exit code. A setup error may prevent any report. Inspect the console as well as the JSON. Choose a fresh filename on every run. See [the example](../demo/PROMPT.md) for a complete working plan generated alongside its scene.

## Write a plan

Use literal object, property, material node and key names from the loaded scene. Change all the examples below to match the rig. A minimal test needs an ordered `frames` list and one mesh via `meshes`, `rest` or `rigid`. Each check is optional. Omit irrelevant fields.

```json
{
  "frames": [1, 3.5, 4, 5, 9],
  "meshes": ["Face", "Lid"],
  "loop": true,
  "tolerance": 0.00001,
  "rest": {"Face": "Model rest"},
  "rigid": [
    {"space": "Armature", "bone": "Head", "objects": ["Upper teeth"]},
    {"space": "Jaw hinge", "objects": ["Lower teeth"]}
  ],
  "probes": [
    {"name": "control", "object": "Controls", "property": "Blink", "expected": {"1": 0, "3.5": 0.5, "4": 1}},
    {"name": "deformation", "object": "Lid", "key": "Close", "expected": {"1": 0, "3.5": 0.5, "4": 1}},
    {"name": "hinge", "object": "Jaw hinge", "transform": "rotation_euler", "index": 0, "expected": {"1": 0, "5": 0.2}},
    {"name": "pigment", "object": "Face", "node": "Lid tint", "input": 0, "expected": {"1": 0, "4": 1}}
  ],
  "windows": [
    {"name": "left", "targets": ["Eye", "Iris", "Pupil", "Glint"], "cover": ["Lid", "Face"],
     "box": [0.18, 0.24, 0.46, 0.60], "grid": [200, 160], "frames": [1, 3.5, 4, 5, 9], "closed": [4]}
  ]
}
```

- Include fractional frames where a fast transition might miss. Use strictly increasing times. Use a duplicate closing pose for `loop`. It compares world positions of every monitored vertex at the first and last times. It does not check the camera, colour, velocities or intermediate timing. Encode only the unique frames.
- A rigid group measures all evaluated points relative to its named object or pose bone. Use the head space for upper teeth. Use the jaw space for lower teeth if the jaw is meant to move. Check the parent motion separately. A rigid assembly can still be in the wrong place.
- `rest` fingerprints an evaluated point-domain float vector attribute and requires it to stay identical to the first sample. A stable attribute can be unconnected. Trace its links to the material and verify the result under motion. Topology checks compare ordered edges, face loops, polygon sizes and vertex count. Changing tessellation alone need not change a mesh.
- Each named probe reads exactly one evaluated scalar. Choose a relative key, numeric custom property, unlinked input on the active material, or local transform channel. For transforms use a zero-based index in `location`, `scale`, `rotation_euler` or `rotation_quaternion`. Euler values are radians. A transform probe reads the channel, so test final constrained positions with geometry too. Pick independent expected values at a quiet pose, a middle value and an extreme. A driver can be valid and still be stuck.
- The same absolute tolerance applies to the scalar comparisons and maximum vertex drift in the stated coordinates. Choose a value from the model scale, numeric precision and visible tolerance. Run different plans for different tolerances. A geometry hash is exact.

## Check a moving eye

Use a perspective or orthographic camera. For each eye, give its own normalized full-frame rectangle in left, top, right, bottom order, with the origin at the top left. Include the whole aperture over the entire move. Set a grid width and height in samples. Split a large head turn into several windows if necessary. Include every visible eye part in `targets` and every relevant occluder in `cover`. Also list the meshes under `meshes` for topology and loop checks.

The checker traces nearest intersections against those opaque meshes only. It counts 8-connected regions of visible target samples. Coordinates in component boxes use grid cells with exclusive right and bottom bounds. `detached` counts all visible cells outside the largest region. An exposed strip above an otherwise convincing lid can be a second opening. With the default settings, each open sample must have at least one visible cell and no detached cells. A frame in `closed` must have none visible. The optional fields `min_visible`, `max_detached` and `closed_allowance` are integer counts, defined per window.

Check the aperture with a native render first. Include the first and last frames of real contact in `closed`. The slider may reach its maximum after the lids meet. If a single cell fails, repeat with a tighter rectangle and progressively denser grids. Compare area in camera units by multiplying each count by the box area divided by the cell count. A persistent island at the same location deserves a mesh inspection. A sample that disappears or changes with grid placement is inconclusive. Keep both results. Do not simply raise the limit.

The test assumes the evaluated viewport mesh matches the rendered geometry. It ignores transparency, texture displacement, motion blur, instances, excluded or omitted occluders, depth of field and compositor effects. It cannot establish a watertight mesh, detect every intersection or validate a hidden side. A glint separated by design can be its own island. Test it independently when that is intentional.

To measure how fast a visible area changes, add `"motion": {}` to a window with at least three times. See [Measuring motion](motion.md) for units, optional limits, painted pupils and a separate check for skin and highlight changes. Run `python3 -B scripts/test_motion.py` from the skill directory after modifying the measurements.

## Read the evidence

1. Verify the report belongs to this scene revision and plan. Save both hashes with the private review.
2. Read `failures`, `max_errors`, `rest_hashes` and `topology_hashes`. Check `samples` for actual probe values, opening areas and component boxes. Find the earliest fault. Inspect the frames just before and after it.
3. Compare a neutral material, a direct material pass and the beauty render when geometry is clean but a dark line persists. Inspect native crops and the whole portrait at playback speed.
4. Change one cause and repeat the identical plan. Check the sharpest transition, both holds and a second angle. Include any unresolved visual concern even when `passed` is true.

## Inspect a suspect corner

For a close look at a flagged aperture, run the [silhouette inspector](../scripts/inspect_eye.py) on a window from the plan. This example works with the study in this skill. The tool samples geometry without rendering, so the output contains no portrait textures.

```sh
blender -b --factory-startup --disable-autoexec /path/to/study.blend \
  --python-exit-code 1 -P scripts/inspect_eye.py -- /path/to/plan.json L \
  /path/to/fresh-folder --frames 18 19 24 --scales 1 2
```

Open the SVGs alongside `measurements.json`. Cream marks visible target cells. Coral boxes locate detached islands. The dark background includes covering meshes and empty space. `detached_frame_fraction` expresses the combined detached area as a fraction of the full camera frame. A mask with no cream is expected at full closure. The inspector measures and draws the window. Use the audit for pass/fail expectations.

Pass `--box left top right bottom` and `--grid width height` for a local test. Keep both the main aperture and the suspected island in the box. Shrink the box before increasing density. Doubling both dimensions quadruples the number of rays. Avoid drawing conclusions from a single grid phase.

If a tiny strip persists, test the smallest change in depth or rim shape that closes it. Measure open area on the same grid as well as the disconnected count. A large change can narrow the opening or reveal a patch of previously hidden pigment. Check the lit render at both ends of the move and in the fastest transition. A clean silhouette and a believable shadow require separate evidence.
