# A short turn on an open face

Use $blender-surf-riding to make a wooden artist's mannequin load its back leg on a shortboard, carve out and carry speed across the face. Keep the feet on the deck. Let the camera fall a little behind as the board straightens. Show the wake remaining on the water.

Open [the motion study](index.html). The three stills show phases of the movement. They are not intended to locate the exact deepest crouch or the peak heading. Use the slider for the intervening poses.

## Rebuild the editable study

Run from the skill root with Python 3, NumPy and a fresh Blender 5.3 background process. Each output folder must be new and outside the skill. With `--save` there is one animated scene. Scrub frames 1–37 at 24 fps. The board, links, camera and material controls are keyed. No external assets are needed.

```sh
python3 -B scripts/test_ride.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/render_demo.py -- ../ride-study --width 1280 --samples 40 --save
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_rig.py -- ../ride-study/ride.blend
blender -b --factory-startup --disable-autoexec ../ride-study/ride.blend --python-exit-code 1 -P scripts/inspect_ride.py -- ../ride-study/travel.json --probes demo/contacts.json --substeps 2
```

For a faster test use `--build-only --save` or `--take turn --width 480 --samples 8`. Use `--dry` to hide the short contact streaks. They illustrate the age of previously wet patches on a stationary bank. The example omits the force solver, submerged fin bubbles and heavy spray to make the contacts easy to inspect.

| Frame | Board origin at 1280 × 720 | Hull width | Look for |
| --- | --- | --- | --- |
| 5 | 613, 588 | 615 px | Bent legs and pressure towards the rear foot |
| 18 | 636, 570 | 528 px | Changing direction and a low shoulder |
| 33 | 780, 614 | 619 px | Weight forward, more extension and space behind |

The reopen check tests eight sole vertices at 73 times, verifies hull support and link lengths, then introduces a 4 mm gap and 7 mm slide in memory as positive controls. It leaves the saved scene alone.

## Build the small playback sheet

These 37 original frames occupy the first 37 cells in row order. The browser plays the sheet at 24 fps. Use the full-size stills for details.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/render_demo.py -- ../ride-motion --width 448 --samples 12 --motion
ffmpeg -n -start_number 1 -framerate 24 -i ../ride-motion/pose-%03d.jpg -vf "tile=7x6:color=0xe8eff0" -frames:v 1 -q:v 3 -update 1 ../ride-motion/ride.jpg
```
