# Recreate this study

Build an original, open rosette with unequal radial arms, short side forks, jade tissue and honey-coloured terminal pads. Keep the radius guides editable. Show the centre lines and the fused skin from the same oblique camera. Use a broad warm key and cool rear light so the gaps stay legible.

From the skill directory run the command below with Blender on your path. Choose a fresh output folder. The script produces a native scene and two PNG renders. The web demo displays JPEG copies of the two renders. Select either image to inspect it at native size.

```sh
blender -b --factory-startup --python-exit-code 1 -P scripts/render_study.py -- ./rosette-study
```

This procedural construction example supplies its own shapes. The shot-matching workflow takes a separate reference supplied for the job.
