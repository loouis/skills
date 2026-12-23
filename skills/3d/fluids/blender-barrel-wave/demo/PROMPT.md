# Recreate the public study

## Minimal prompt

Use $blender-barrel-wave to make a barrelling reef wave that peels, with the tube open enough to surf. Show it from the front, from inside the tube, and as slices along the crest.

## Reproduction

From the skill directory:

```sh
python3 scripts/render_demo.py --output /tmp/barrel-demo
```

The folder must be new and outside the skill. The script compiles the solver, runs the wave with 12 cm cells and 1.92 m of crest, lays it out along the crest, opens the tube and draws two pictures with `quick_look.py`. It takes a few minutes and about 0.4 GB. Copy `front.jpg` and `inside.jpg` beside `index.html` without retouching them.

The splash differs a little from run to run once the lip has landed. The shape before that does not.

The charts below the pictures are the files in `assets/charts`:

```sh
python3 scripts/make_charts.py
```

To make their data again as well, about 20 minutes and 5 GB:

```sh
python3 scripts/collect_chart_data.py --runs /tmp/barrel-runs
```

Open the page and try both buttons before capturing the 1280×720 preview.

## Remix prompt

Use $blender-barrel-wave to make a barrel for my scene. My wave should be [height] high and break to the [left or right] as seen from the camera. Try the settings on thin slices first and show me the outlines. Then run it once, lay it out along the crest, open the tube only as far as a rider needs, and give me a rough moving clip from my camera before any final render. Tell me which numbers you measured, which you chose, and what does not look like the real waves in the references yet.
