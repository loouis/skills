# The same buoy through four boundaries

Use $blender-waterline-camera for a split-level view of a striped buoy, a dive below the mooring and a rise with water running off the dome. Repeat the rise with dry glass. Keep the buoy, sea, focus and camera identical in both rising views so the moving edge has a clear cause.

Open [the comparison](index.html) locally. Select **Split**, **Below**, **Wet rise** or **Dry rise**. These are diagnostic poses. The sea is sampled at the same instant across them.

## Rebuild

From the skill root, use Python 3 with NumPy and Blender 5.3 with Cycles. Pick a fresh output directory outside the skill. The generator resets the scene in its own background process. It creates four stills, four reports and, with `--save`, four independent scenes.

```sh
python3 -B scripts/test_port.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/render_demo.py -- ../port-study --width 1040 --samples 40 --save
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_port.py -- ../port-study
```

For a quick geometry check add `--build-only` and retain `--save`. For a single render add `--take split`, `under`, `rise` or `clear`. The reopen test needs all four saved scenes. With `--time 0.1` the patch advances by 0.1 seconds. Give the same value as the second argument to `check_port.py`. At a different phase the crossing may need a new camera height.

At the default phase, the split pose wets about 67% of the sampled sensor, the lower view 100% and both rising views 0%. Residual water at 0.19 s still bends the scene. At 0.80 s the port is clear. Inspect actual renders as well as the geometric test.
