# When a moving edge leaves a mark

A dark line can follow the lower lip as the mouth opens. It may resemble the previous pose bleeding through. First identify which surface the camera sees at the mark. A rolled lip can expose clay that is invisible in both the neutral and fully open expressions.

## Isolate a single exposure

1. Pin the first bad frame and the two adjacent half steps. Render each from a fresh evaluation of the rig. Match seed, camera, colour transform and sample count. Inspect the lossless output, the corresponding decoded frame and normal-speed playback separately. Check shutter integration, temporal processing, the sequencer, the compositor and any editorial transitions.
2. Follow the active output through nested shader groups. Check transparency, alpha inputs and animated media. Two opaque responses mixed on a single surface may be changing its colour. They do not imply a mix of two moments. Check that a fixed exposure produces the same result whether you seek to it or play into it.
3. Identify the nearest visible surface using evaluated geometry, a matched ID pass or a camera ray. Test for a missed intersection, an unintended second surface, a flipped patch, or a distinct region of the right surface. Include lips, cavity, tongue, individual teeth and any inner returns. Keep the opening and the projected teeth fixed while you test a material.
4. Substitute one plain matte material at a time, keeping the geometry and camera identical. If the mark disappears, test pigment, bump, contact shading, specular and indirect response separately. If it stays, inspect normals, actual depth, silhouette and cast shadows. Follow the same triangles and barycentric coordinates as the lip rolls. Check adjacent points on that surface in both directions. A fixed pigment valley may be the source of an apparent moving streak.
5. Repair the smallest responsible region. Use rest coordinates and a continuous gradient over the turn. Sample neighbours on the same side of the seam. A change to a base colour can expose an opposite correction in compression, so inspect the sealed, opening and released states. Preserve a readable contact shadow. Check a hold and an angle outside the fit. Keep rigid crowns fixed in their dental space.

## Measure a visible interior

Use [visible_colour.py](../scripts/visible_colour.py) with NumPy. Supply an aligned crop of the rendered RGB and an independently derived boolean coverage map of the same shape. Use a single face of one object at a time. A tooth front and its deliberately dark underside need separate masks. Classifying a tongue by its redness would silently lose the very pixels being investigated.

```python
from visible_colour import visible_colour

sample = visible_colour(
    decoded_rgb, visible_tongue,
    ceiling=shadow_rgb, drop=minimum_local_difference, guard=1,
)
```

Calibrate both thresholds on known good and visibly bad samples in the same display space. Use 0–255 RGB units. The ceiling applies to all three channels at once. A dip compares each interior pixel's display luma with the median of eight immediate neighbours. A broad dim region can fail the first check without a dip. A single mark can do the reverse. A dip can also be an intentional crease. Inspect the reported position in context.

- `hidden` means coverage is empty. `edge` means no safe interior remains. Both return missing counts. Never substitute a zero score for either case.
- `measured` includes visible, interior and edge counts. Compare rates with their denominators. The guard excludes a square border around the object, holes and crop edges. Test the excluded border separately with a line profile across the moving seam. A tiny chip can live entirely in that ring.
- Register ownership to the same exposure, camera, crop, sample centre and colour handling. At partial coverage or with motion blur, inspect a separate sharp render first. For a deforming surface, compare homologous material points across time. Screen-space masks alone cannot verify attached grain or temporal continuity.
- Inspect both directions through contact, every sampled transition and the actual deliverable. Record the worst frame, location, rendering conditions and remaining uncertainty. A clean count only covers the measured region.

Run `python3 -B scripts/test_visible_colour.py` from the skill directory for the synthetic regressions. They check coverage, thin openings, holes, dark areas and isolated marks. They do not validate a character or renderer.

## Follow one colour sample through contact

A lip can hide the edge of a tooth while the centre stays visible. A swatch centred on that point then picks up the lip or cavity. Averaging just the visible pixels changes the size of the sample as well. To check a suspected flash, track a point on the crown in material coordinates, project it into each exposure and test the **whole footprint** before comparing colours.

Use `fixed_swatch` in [visible_colour.py](../scripts/visible_colour.py). Choose odd dimensions in output pixels. Pass the nearest integer pixel centre as (x, y), with (0, 0) in the top left. Supply a boolean mask of the intended surface after occlusion. The margin checks surrounding pixels for contamination. Only the inner patch contributes to the reported RGB mean.

```python
import numpy as np
from visible_colour import fixed_swatch

pixels = np.full((9, 9, 3), [156, 123, 96], dtype=np.uint8)
front = np.ones((9, 9), dtype=bool)
def read():
    return fixed_swatch(pixels, front, (4, 4), width=5, height=3)

assert read()["mean_rgb"] == [156, 123, 96]
front[3, 2] = False
assert read()["state"] == "partial" and read()["mean_rgb"] is None
```

- Keep a gap in the chart for every missing value. `partial` and `covered` describe visibility, `margin` means the requested surround failed and `outside` means the patch left the crop. Preserve the original centre and exposure.
- Compare the same material point only where the sample passes in both takes. If the point disappears, leave it hidden. Sliding to a nearby highlight can manufacture a flicker.
- This measures display colour near a point. The footprint can span different material as the skin stretches. Check the unrounded projection and the visible edge separately, especially with motion blur or a tiny feature. Run `python3 -B scripts/test_visible_colour.py` from the skill folder.

## Check for a second shadow

A closing lid or lip can show a second dark line even with a single opaque material. Check the contact itself and the material that has rolled into view. Start at the primary seam. Trace a short strip perpendicular to it, sampling display luma outwards on the same visible surface. Stop at the first evenly lit plane, a change of material or a missing sample. Repeat on both sides of the contact and retain the coordinates. A strip that starts on a tooth or crosses a nostril cannot answer this question.

```python
from visible_colour import contact_profile

# Synthetic seam, ridge, trough and recovery in display values.
result = contact_profile([18, 72, 32, 61], threshold=10)
assert result["flagged"] and result["contrast"] == 29
```

Use the scripts folder on the Python path. Run `python3 -B scripts/test_contact_profile.py` from the skill directory. The helper searches for an ordered rise, fall and recovery. It reports the strongest candidate by its weakest step. Indices count from zero at the seam. A short strip is unmeasured. Calibrate the contrast threshold on the actual shot. Report missing strips separately, keep each exposure independent and inspect the marked troughs at delivery size. Check a held pose, the approach to contact and the release in both the native frames and the decoded movie.

1. Compare the suspect pose in neutral clay under the same lights. Trace which triangles are visible from the camera. A line that persists may be a turned-in rim, a second fold or a gap. Check contact from an oblique view before changing the rig.
2. If the line clears in plain clay, inspect pigment, roughness, normals and any occlusion baked into the inner surface. Compare neighbouring samples in the same patch of the rest mesh. Preserve the natural seam.
3. For a late seal, move the inner roll towards contact with a corrective driven by the compression control. Test with the corrective muted and enabled at subframes. Check for triangle inversion, stretching, unintended interior exposure and movement of rigid teeth. Inspect the lit result even after the geometric gap has closed.
4. If a strip remains dark without a recovery, the double-line check alone is insufficient. Inspect the original colour and coverage separately.

## Measure a pinched crease

A single connected eyelid can still look pinched when the thin line of shade narrows abruptly. Compare the **visible opening**, the **cast shadow** and the **reflection** separately.

1. Trace the open globe, the mobile roll of the lid and the cheek in the evaluated camera. Derive the projection from that camera and render size, including pixel aspect and pixel centres. Check it against known points before interpreting a fraction of a pixel. Look at both sides of the instant of contact. Repeat at finer spatial and temporal sampling near a tangency.
2. Inspect the rendered lid at the same times. Trace short strips perpendicular to the crease, equally spaced along it. Use a consistent direction, tap pitch and width. Include the whole line and a little clean skin on both sides. Exclude lash crossings, other folds and changes of material unless they are the feature under test. Keep partial strips separate.
3. Choose fixed dark and light anchors in the same display transform. In [contact_light.py](../scripts/contact_light.py), `crease_weight` assigns one to the dark anchor, zero to the light anchor and proportional weight in between. It clips outside the range, sums across the line and multiplies by the tap spacing. A broad faint line can weigh as much as a narrow dark one. Check its centre, both edges and the original strip. Review a strip with a dark endpoint before trusting the result.

```python
from contact_light import crease_weight

# Three stations along a lid. The centre stays still while the line pinches.
wide = [180, 100, 20, 100, 180]
thin = [180, 180, 20, 180, 180]
p = crease_weight([wide, thin, wide], dark=20, light=180, pitch=1)
assert p["width_px"] == [2, 1, 2]
assert p["centre_px"] == [0, 0, 0]
```

Trace the same stations during approach and release. `largest_step` is between neighbouring strips **within one pose**. For motion, compare the same station across successive poses at their actual times. A missing line has zero weight and no estimated centre. An occluded station is unavailable. Split the run there instead of treating it as a thin line. These values locate a change. Inspect the render to decide whether it looks natural.

If contact holds, isolate the pin of light, diffuse eye white, broad reflection and lid shadow. A catchlight can survive after the iris has slipped behind the lid. Check coverage first. For a custom highlight, use the measured lid position relative to the globe to control how much of the light source it can see. Calibrate the diffuse return independently. Keep eye aim and surface opacity intact. Check the last narrow opening in both directions, then an off-axis glance. Verify the encoded result, including the outer corner.

## Check the light on rigid teeth

A tooth can have the correct average colour while the area near the lip is too dark and the cutting edge too bright. Verify upper teeth in head space and lower teeth in jaw space first. Check the crown silhouette, lip edge and visibility of the intended underside independently.

Register samples on each tooth using stable surface locations. Divide the visible face into bands from lip to cutting edge on the rest mesh. Keep those labels when the mouth moves. Use only the shared visible interior at each matched pose. For a still without geometry, trace the visible limits by hand and leave ambiguous edge pixels out. Mark an unavailable region as unmeasured.

```python
from contact_light import band_errors

visible = [True, True, True]
r = band_errors([[160] * 3] * 3, [[145] * 3, [160] * 3, [175] * 3],
                [1, 2, 3], reference_visible=visible, candidate_visible=visible)
assert r["total"]["bias_rgb"] == [0, 0, 0]
assert r["total"]["mae_rgb"] == [10, 10, 10]
assert r["bands"][1]["bias_rgb"] == [-15, -15, -15]
```

Use the same RGB encoding in both inputs. Labels are positive integers with zero for excluded locations. The total weights each shared location equally. Check coverage counts before comparing errors. A band with no shared samples reports `None` for both colour measures.

If the sign reverses between bands, inspect the lighting gradient before adjusting the whole material. If it reverses between poses, isolate the contribution of cheek and lip contact. For a stylized rig, a useful control can be the distance between a stable point on the evaluated cheek and a stable point on the crown in one common space. Verify the distance changes consistently with the light you want across multiple expressions. Drive a bounded variation in reflected light over fixed surface coordinates. Avoid changing the tooth transform, alpha or exposure.

Measure that distance independently after reopening the saved file. Compare the response at fractional poses, on release and after the loop returns. Check for pops where the driver saturates. Refit landmarks and ranges when proportions or topology change. For a brow or several overlapping locks, look for a baked shadow that duplicates the moving one. Check each occluder alone, then check where their shadows meet on the moving skin.

Run `python3 -B scripts/test_contact_light.py` from the skill folder. For the examples above, put the scripts folder on the Python import path. The tests use synthetic samples and supply no universal pass score.
