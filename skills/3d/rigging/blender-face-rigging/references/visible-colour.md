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
