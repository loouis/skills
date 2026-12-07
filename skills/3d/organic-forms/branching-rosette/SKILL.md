---
name: branching-rosette
description: Reconstruct and animate coral-like rosettes and other branching organic forms in Blender Cycles from a reference. Use for centre-line scaffolds, fused forks, distinct glowing tips, clean openings and shot-matched lighting.
---

# Branching rosette

Start with the shape you could recognize in silhouette. A single trunk forks into families of smaller branches. Their overlaps, openings and terminal pads carry more of the likeness than surface grain. Keep the branch guides editable so a bad junction can be repaired at its source.

## Build from a reference

1. **Register the shot.** Record the source interval, native dimensions, crop, orientation and timestamps. Mark the hub, major forks, visible tips and two or three gaps with recognizable shapes. In a clip, save early, middle and late poses. Reserve interleaved poses for comparison before fitting anything. A single still supports a proposed turn or hidden side. Label those as authored.
2. **Draw lines first.** Trace the large centre lines and annotate radii at the hub, taper, fork saddle, narrow neck and tip. Put foreground arms, inner lip, rear forks and basal lobes at distinct depths where the overlaps support them. Check the guides over the image and in an oblique viewport. Add irregular daughter forks to the rear until its silhouette has the observed density. Preserve the clear spaces between the front tips.
3. **Build the surface.** Sweep the measured radii along each path. A local smooth union makes a fork look grown from its parent. Keep the blend smaller than the narrowest opening that must survive. Give the tip a pinched neck, a rounded pad and a slightly asymmetric face. At the hub, taper the groove between adjacent shoulders and let the front lip overlap it. Inspect the silhouette, depth and a matte clay render before fine shading.
4. **Light the volumes.** Match the direction and width of shadows on the thick arms first. A broad grazing key can describe their curvature, a cooler rear light can separate the outer forks, and a small warm reflection can pick out the lip. Add them one at a time and save their isolated passes. Compare the lit face, shadow, lip and background at the same exposure. Read [Surface and light](references/surface-and-light.md) when tips merge, a rim turns white, or the tissue looks plastic.
5. **Make the turn.** Track stable forks to estimate camera or body motion. Solve the common turn and apparent scale change before adding local bending or parallax. Anchor the large arms and allow different depths to reveal each other. Drive fine pigment in rest or UV coordinates. Keep an accepted camera, motion or light rig fixed when the user requests a local edit.
6. **Review at two scales.** At matched timestamps, compare reference, previous and revised frames in that order. Look at the whole silhouette, then the marked crops at native sampling and enlarged. Change the cause of the largest visible mismatch, render another pass, and include the poses reserved earlier. Use [Shot verification](references/shot-verification.md) for the comparison command, halo and motion checks, and how to report a requested score.

The artist described the source film as a ComfyUI creature-machine experiment. This workflow reconstructs its visible form in Blender. See the [source and Blender references](REFERENCES.md).

## Starting a fresh study

For an original example, run the bundled generator in background Blender. It saves editable radius guides and a fused skin, then renders the guide and surface views from one camera. Use the demo as a starting point for building branches. Derive the dimensions, fork pattern, materials and movement of a new subject from its own reference.

```sh
blender -b --factory-startup --python-exit-code 1 -P scripts/render_study.py -- ./rosette-study
```

For a delivery, save the editable scene with its textures, a clean render or film, and the synchronized comparison. Record which geometry and lighting were inferred and which features were checked through motion. A requested score belongs to the inspected shot and crops.
