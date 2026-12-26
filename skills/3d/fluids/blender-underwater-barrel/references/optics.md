# Light and refraction

## Establish the underwater view

Work in metres. Inspect a section through each end of the visible barrel. Count the intersections of a vertical ray from below. A normal open patch has one exit. The curved roof can have an exit into the tube, a return into the falling sheet and another exit through the outside. Use the moving signed liquid field for that test. Validate caps on the bottom and sides, outward normals and the camera position. A point inside a bounding box can still be in the air pocket.

Use a Glass BSDF with water-to-air index ratio near 1.333, on the outside-facing shell. For a lens in the water the first ray travels out of the higher-index medium. Near normal incidence the sky is visible. Beyond about 48.6° **from the local normal**, internal reflection takes over. Surface curvature can switch those cases across a tiny screen distance. A dark crescent on the underside can be the reflection of the bed.

A useful control in a copy of the scene is to give the sky and bed different flat colours. Disable foam and bump in that control. If the bed colour shows across the whole frame, test the camera tilt and exported normals before adding light. For a subject above the wave, check that the same bent rays can reach it. The submerged part of the subject can remain sharp even when the top is refracted.

## Measure which rays can reach sky

**Use a fully immersed control for this diagnostic.** A camera in a dry housing starts in air. A camera-parented Boolean cavity presents the opposite first normal, and a cutter hidden only from the render can block a scene ray. In a disposable copy of the shot, remove the cavity and cutter, omit the wet film and check that the uncut water encloses the pupil. Restore the complete housing in the actual shot. Use Blender Waterline Camera to verify its air boundary separately. A pink first hit on a dry dome is no reason to invert your whole sea.

```sh
blender -b --factory-startup --disable-autoexec shot.blend --python-exit-code 1 -P scripts/check_window.py -- --water "Water" --width 320 --output ../sky-test
```

Use the actual name of the single evaluated liquid mesh for `--water`. The active perspective camera looks through the full film gate. The tool inspects the current scene frame. Perspective shift and pixel aspect are included. Lens distortion, panorama, render borders, depth of field, shader bump, moving shutters, volume scatter and per-ray visibility overrides are outside this test.

Read `exits.png` and `counts.json` together.

| Colour | Interpretation |
|---|---|
| Dark navy | First hit belongs to another object, misses or exceeds the depth limit |
| Pink | Surface points back towards the lens. Verify the winding and where the eye is |
| Blue | No transmitted direction at that normal, including the critical limit |
| Purple | First exit points below the geometric horizon |
| Orange | A second part of the water stops the direct sky path |
| Slate | Another mesh blocks the upward direction |
| Mint | A single upward exit with no further mesh hit |

The probe traces the first outgoing ray with Snell's law. For unit camera ray **v** from the lens and unit outward normal **n**, the air-side tangent is `u = ior * (v - dot(v,n)*n)`. When `dot(v,n) > 0` and `dot(u,u) < 1`, add `n * sqrt(1 - dot(u,u))`. Test the next hit along this direction. In folded water an orange pixel might still receive light via multiple crossings. Do not black it out. Lower `--offset` from 0.0001 scene units for very thin sheets, increase only to eliminate self-hits. Check the map at two offsets.

The compressed NumPy archive `directions.npz` holds `kind` (indices 0 to 6 in table order), `depth` (first liquid hit distance in scene units, zero for dark navy) and `direction` (outgoing XYZ, zero for non-exits). Rows go top to bottom. Temporarily hide proxy blockers in the view layer before testing. A shadow catcher, invisible mesh cap or distant side wall can skew counts. Keep the container edges out of useful view. To ignore first hits beyond 35 scene units, add `--max-depth 35`. The second hit remains unrestricted so a distant blocker still counts.

Use `--sky 110 8 12` to test a bright patch centred at azimuth 110° measured from world +X towards +Y, elevation 8° over the XY horizon and angular half-width at half maximum 12°. These are the defaults. The tool writes `sky.png` and a linear `sky` array in `directions.npz`. Each mint ray gets an angular weight `2 ** (-(angle / half_width)**2)` multiplied by the unpolarised Fresnel power transmission. Other rays get zero. A white region means this patch can be seen through a single exit. Rotate the azimuth by 20° to check whether a stripe follows the source. This is a relative direction test. It omits radiance scaling, absorption, multiple crossings and volumetric shadows. Do not add the diagnostic image to a beauty render.

The 110° test patch is independent of the sunlight in the example. For an unrotated **Blender Ocean Water** setup, convert its azimuth with `(90 - ocean_azimuth) % 360`. For example, a sun at 0° with elevation 16° becomes `--sky 90 16 12`. For a rotated rig, take the evaluated world vector **towards** the sun and use the angle `atan2(y, x)` in degrees. Share one light and view transform when comparing shots. The two standalone studies use different lighting.

## Make the light travel

1. Set the broad wave shape and refractive slopes first. Aim a bright, low-elevation strip of the **world** at a visible part of sky. Move the strip and check where the bent light travels. The study uses a simple elevation ramp as a lighting test. Narrow the azimuth as well for a directional glint.
2. For a broad streak that falls apart into sparks, render a second optical control. Use a neutral, lossless water surface with the actual normals. Encode world direction as `0.5 * (direction + 1)` in the sky and capture scene-linear, unclamped float data. Use a separate white-sky pass restricted to the desired forward transmission paths for coverage. A single colour averaged across reflection and transmission is **not** one direction. Record individual ray samples or condition on a single path, then average radiance.
3. Evaluate the broad sky band from the slower slopes. Reintroduce a fraction of the rapid slopes as detail. Use the current visibility and depth of foam, equipment and talent. A streak that paints across an opaque silhouette has lost its occlusion. If several samples stabilise the band, reproject the controls to the same moving water before averaging. Reject disoccluded samples. Preserve the current frame's sharp edge.
4. If adding a separate light pass, subtract the corresponding unlit control and add only the extra scene-linear light once. Apply the colour transform after combining. Disable the same band in the base render. Comparing a hard flare with a dimmer reference is a lighting decision, independent of the surface geometry.

## Preserve depth

For each channel, transmission over distance `d` is `exp(-absorption * d)` before scattering. Check a near and a far patch of the same material. Increase red absorption relative to green and blue to cool distant objects. Increase scattering only to raise the veil from light that actually reaches the water. The study uses Volume Coefficients in reciprocal metres. A path in air carries no water loss, even when it is between two water segments.

A sun through a thick cap and a thin shoulder should not give the same white. The study simplifies indirect lighting by letting shadow and volume-scatter rays pass transparently through the skin. This keeps the submerged air readable and omits focusing on those paths. Keep interface refraction for camera rays. For caustics on the bed, trace the actual sun through the crests and intervening air. Match the position of any shafts to the illuminated areas on the floor.

## Check the small ripples

Drive each scale from a transported coordinate. Coarse folds move an entire silhouette. Mid-sized ripples notch its contour. Fine noise can make a moving outline sparkle. For a feature travelling 8 cm between rendered samples, try muting wavelengths below 20 cm near the important silhouette. Compare the two adjacent poses before accepting the change. Fade that reduction in surface space and preserve the larger slopes. A fixed screen mask follows the camera and reveals the trick.
