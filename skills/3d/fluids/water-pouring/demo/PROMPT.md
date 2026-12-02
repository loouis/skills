# Water Pouring demo

> Use $water-pouring to show a clear jet filling a generic rounded-square tumbler, then show the last few bubbles from the side at the waterline. Keep one normal-speed shot and one slow shot, with a drop falling back into its own ripple.

The playback controls start at the beginning of each clip. The posters show two moments chosen for inspection. With the slider focused, use the left and right arrows to step one exposure. The timer shows playback seconds. The pour starts dry, runs for 5.25 seconds and leaves 9 mm of bulk headroom. The second camera begins at last arrival inside the front wall. It shows the underside of the bubbles and their thin roofs. At ¼×, the larger final cap opens around 7.00 s on that player's clock.

Both examples are original procedural Blender renders. The second view bypasses the near glass. The films, recoil and waits are art-directed. These clips illustrate motion at modest preview resolution. The slow clip keeps 408 exposures through the landing and the fading ring. Omit `--frames 408` to preserve the longer quiet ending.

## Rebuild

Run serially from the skill folder. Use a new external destination for every job. See [Run the portable example](../references/run.md) for dependencies and limits.

```sh
blender -b --factory-startup -t 6 --python-exit-code 1 -P scripts/render.py -- --out ../demo-pour --movie --fps 24 --width 356 --samples 16
python3 -B scripts/encode.py ../demo-pour
blender -b --factory-startup -t 6 --python-exit-code 1 -P scripts/render.py -- --out ../demo-surface --view surface --movie --fps 192 --width 480 --samples 16
python3 -B scripts/encode.py ../demo-surface --playback 48 --frames 408
blender -b --factory-startup -t 6 --python-exit-code 1 -P scripts/render.py -- --out ../poster-pour --width 704 --samples 64 --times 3.29
blender -b --factory-startup -t 6 --python-exit-code 1 -P scripts/render.py -- --out ../poster-surface --view surface --width 800 --samples 64 --times 6.38
```

Keep raw output and manifests outside the skill. For the demo use only the two generic MP4 files, named `pour.mp4` and `surface.mp4`, and clean JPEGs of the two posters, `pour.jpg` and `surface.jpg`. Test both clips and inspect the first and last frames after encoding. Capture the page at 1280 × 720 for `preview.jpg`.
