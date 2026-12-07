# Surface and light

## Find the source of a defect

| What you see | Isolating check | Edit to try |
| --- | --- | --- |
| A ring of beads or an overly tidy fringe | Compare the spaces between terminals in silhouette | Vary fork depth, interval and angle by family. Add a second tier of fine rear forks behind selected openings. |
| A straight line, twist or pile of lumps at the hub | Disable colour and examine the centre in clay at three poses | Trace the same shoulder through the turn. Form a shallow narrowing groove and a separate front lip. Reduce union radius at that junction. |
| A hole closes or becomes a black bridge during the turn | Hide the foreground arm and inspect the surfaces behind it from the shot camera | Open the rear layer where the background really shows. Give visible tissue its own closed undercut where it overlaps. Split shells that touch only at a corner. |
| A front tip stretches or swims sideways | Watch the rounded end and its neck against a fixed crop. Check the projected orientation of adjacent faces | Give the exposed lip or finger its own depth and attachment. Spread displacement across neighboring vertices while preserving signed projected area in the original visible chart. |
| All the tips glow as one pale strip | Compare the trough, neck, amber body and narrow crest separately under the key light alone | Open the finger gaps, narrow the necks, and vary the crest width around each cap. Keep the warm body visible below the highlight. |
| A white outline follows both sides of the lower dark arms | Compare the native raw render, the denoised render, and the composite on the same background. Toggle rim lights independently | A line visible in raw may come from an exposed back surface, grazing specular or wrong local pigment. A line introduced in compositing calls for checking alpha convention, sharpening and bloom. |
| Plausible average colour but a plastic or peppered cap at high magnification | Compare the pattern at native size, zoom, and again late in the turn | Keep broad warm colour, soften the dark speckles, then break up only the narrow crest. Tiny flecks should travel with the surface. |

## Reuse the lighting decisions

Work from the thickest arm, the front lip and a rear tip together. Those three witness areas distinguish light direction, fill level and specular width. For a warm rosette, begin with a rough, lightly scattering skin. Adjust the key until the shadow runs down the correct side of the arm. Set source size from the transition into shadow. Lift the rear silhouette with a broad cool light that skims selected branches. Compare key only, rim only and fill only against the combined render before grading.

The warm glow can come from transmitted or subsurface light in a thin cap beside a darker neck. Check thickness and model scale before raising scattering. Compare an unfiltered Cycles frame with its denoised version at delivery resolution. Add a lens effect only when its footprint is visible in the source. A change in global exposure reaches the background, hub and every tip at once.

## Optional finish for a fixed camera turn

Use this when the geometry and studio already work and high-magnification highlights still miss their target. Choose a relaxed rest pose and store a persistent surface coordinate for each visible patch. Sample several known angles and reject contributions from hidden faces. Keep stable fine pigment in one rest-space texture. Fit the remaining smooth shift of the warm crest across a few neighboring viewing angles and interpolate the response on the moving surface. Regularize adjacent values in both space and angle to suppress isolated pink or blue pixels.

Check the result at intermediate poses that were excluded from the fit. If a new orbit or relight is part of the brief, test the physical material under that new view and light. A calibrated camera-facing scattering term describes only the angle and light range used for the fit. Keep it separately switchable from the diffuse skin where further art direction is expected.
