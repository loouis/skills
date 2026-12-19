# Movement library

Use [Fitting a new face](fitting.md) first. Look for the selected empty named `Face controls` and open Object Properties → Custom Properties. The binding receipt gives its exact name. Each property is a 0–1 influence on the fitted geometry. Reuse the timing and intent across characters. Recompute pivots, surface points and displacements for each head.

## Regional controls

Each paired control has a `.L` and `.R` version in screen space. For example, `Blink.L` closes the eye on the left of the front image.

| Region | Properties | What to watch |
| --- | --- | --- |
| Eyes | Blink on each side, LookLeft, LookRight, LookUp, LookDown | Use the aim channels together for a diagonal glance. Look for a single catchlight travelling with each eye. |
| Brows and forehead | BrowUp, BrowIn, Forehead on each side, Bridge | Leave time between an eye dart and the brow following. Look for a soft compression between the brows. |
| Cheeks and nose | Cheek, Flare on each side, NoseUp | A cheek lift carries the lower lid. Test it under a full blink and a wide smile. |
| Lip corners | Smile, Drop on each side | Offset the two corners slightly. Look at the near and far cheek in three-quarter view. |
| Mouth and jaw | Jaw, Purse, LipRaise, LipPress | Preserve upper tooth position. Check that both corners and the lip rim stay continuous. |
| Tongue | Tongue when a separate tongue was fitted | Check jaw travel before adding any curl. Inspect intersections at both ends of the motion. |

There are 26 base channels and one optional tongue channel. The binder computes extra shapes for the arc of each eyelid, closure under cheek lift, jaw opening with pursed lips and jaw release under a smile. Test the combinations separately before reusing them. The jaw uses a soft approximation. Characters with a rigid lower dental arch need a separate jaw transform.

## Compose a performance

Choose one built-in recipe using `--recipe` when binding. These are 60 frames at 24 fps.

- **curious** leads with a glance, gathers a lip corner, opens into a smile and looks back.
- **delight** raises the eyes and brows before a broad smile and blink.
- **doubt** draws in the brows, glances across and lifts one corner.

For a two-second custom study, save this as `../peek.json` and use `--motion ../peek.json` in place of the recipe option.

```json
{
  "fps": 24,
  "frames": 48,
  "actions": [
    [1, 4, 10, 15, {"LookLeft": 0.60}],
    [3, 8, 11, 16, {"BrowUp.R": 0.55, "Forehead.R": 0.35}],
    [9, 13, 14, 18, {"Blink.L": 1.0}],
    [10, 13, 14, 19, {"Blink.R": 1.0}],
    [13, 19, 24, 34, {"Cheek.L": 0.64, "Smile.L": 0.80, "Flare.L": 0.35}],
    [15, 21, 26, 36, {"Smile.R": 0.65, "Cheek.R": 0.50, "Jaw": 0.40}],
    [32, 37, 39, 44, {"LipPress": 0.35}]
  ]
}
```

Each action gives the first neutral frame, peak, last held frame, neutral release and property weights in that order. Use integer frames with start < peak ≤ hold < release ≤ loop length. Set positive weights up to 1. The compiler accepts 4–2400 frames and 1–120 fps. It checks for overlapping intervals on the same channel. Different channels can overlap. Avoid contradictory actions such as simultaneous left and right aim. Return to rest on the seam frame and exclude that duplicate from playback.

## Test a transfer

1. Survey the other head and correct its projections independently. Use a fresh binding folder for each study.
2. Apply the same recipe. Reopen the saved file and run `scripts/check_fit.py`. Compare both performances on matching frames at the same speed.
3. Isolate any failed action by reducing the recipe to one pulse. Check the placement, deformation weights and motion in that order. Add a local corrective if two acceptable actions collide. Check both endpoints and the worst intermediate pose again.
4. For a production performance, detach the action on a copy before trying the manual sliders. Restore the original action afterward. The supplied timing starts and ends at rest. A shot that enters or leaves in motion needs new lead-in and follow-through keys.

For a regression pass in a clean process run `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/test_fit.py`. Review the native render as well as the geometry report.
