# Keep the falling sheet, foam and material together

Start with a vertical slice at the travelling contact. Mark the roof, the point where the lip turns down and the first contact with the sea. Watch those three features from one camera, then check from the side. A lens travelling with the crest can make a fast wave look as if it is turning on the spot.

## Send one field to Cycles

Run these from this skill folder. Pick a new scratch directory for each test.

```sh
python3 -B scripts/test_package.py --keep /tmp/surf-check
python3 -B scripts/test_lip_foot.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/wave_to_blender.py -- /tmp/surf-check/field.npz /tmp/surf-check/test.blend --run /tmp/surf-check/run
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_surface.py -- /tmp/surf-check/test.blend
```

The small run checks the plumbing. To exercise the actual material, append the path to the trusted `blender-ocean-water/scripts` directory to the last command. This builds the shader in memory. The saved scene still contains only the surface. Blender needs its OpenVDB Python module.

The exporter pads the field, extracts the zero contour as quads and converts grid coordinates to metres on each axis. An unevenly sampled grid needs that last step. The mesh may change topology every frame. Interpolating vertex numbers between meshes would connect unrelated drops.

| On the exported wave | Meaning | How to use it |
|---|---|---|
| `rest`, `origin` | Same 3D point address in metres, before the optional lean | Use `rest` for textures. `origin` preserves older files’ interface. |
| `open`, `up`, `pull` | Grading masks estimated from height and slope | Inspect the masks in a flat pass and refine around the face. They do not measure strain. |
| `wave_seconds` on the object | Time of this water field | Use it for each attached emitter and the camera sample. |

With `--run`, the exporter traces velocity back near the break using a central slice. It assumes the far sea is still. This is an approximation on a broad, irregular crest. Without `--run`, the address is a still-sea estimate everywhere. Test the curl with a sparse dot texture before adding foam. For a sharp handoff at the edge of that region, widen the backtrace or fade its displacement only where the flow is already negligible.

For the thrown edge, tag the actual launch strip from your section. Supply `lip` as a point weight from 0 to 1. Set `sheet` to (distance since launch along the sheet, launch position along the crest, 0), in metres. Preserve these material labels as the shape changes. An isolated ridge high on the wall is a poor substitute for a launch strip. Leave those two attributes absent until you have distinguished the falling branch of the section from the wall.

## Take the vertical drop out of the foot

If the top already curls well, leave it alone. For a fall of 2.5 m, an extra 8° of shoreward lean means about 0.35 m of horizontal reach. Inspect a ribbon of sections before choosing the bounds. This is an art-directed mapping of the output. It changes neither pressure nor the original fluid solution.

```sh
# Add these options to the export command, with a fresh output path.
--foot 3.0 5.5 2.5 2.25 4.0 8.0 --weight 1
```

The six arguments are contact x and z, fall height, half width of the affected x band, fade distance into the unbroken crest (+y), then extra lean in degrees. The values above are a worked example. The deformation peaks at contact and returns to zero at the top and below the disturbed surface. The maximum across-band slope of the offset is bounded below one by the constructor. Check the new landing against the foreground, fins and camera. No such bound protects against a separate object.

On the broken side (all y ≤ 0) the default keeps full strength along the crest, including any receiving water inside the x and z masks. If the adjustment should stay near touchdown, add `--trail 6` to fade to zero over 6 m behind the landing. Pass `trail=6` to `Foot` for attached effects too. Measure both widths on your own section.

- Apply `Foot.move(points, weight)` to the mesh and attached foam **once**, in the same riding frame. Use a smooth envelope for a partial shot. Preserve movement through the middle of the adjustment.
- Re-evaluate the lowest falling edge against the sea. Seed secondary spray there. An airborne drop keeps its birth position and launch velocity, including the velocity of the moving source. Retesting the current frame's deform on every old drop makes a moving wall of spray.
- Inspect a slice before, through and after touchdown. The downward slope should keep changing while the upper curl stays put. Compare the camera view against a fixed-camera control. If the crest travels in the control only, reduce tracking before increasing the peel speed.

## Check the seam in motion

Follow the top white edge, the low impact edge and one crest reflection across several adjacent frames. Fix a gap in a common space before changing materials. When mist first hides the sun, fade only the glints about to lose the sky path. A global dissolve dims unaffected water and reads as an exposure jump. Retest at the actual display cadence, including any fractional source times.
