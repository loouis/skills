# Recreate the public study

## Minimal prompt

Use $blender-ocean-water to render a steep open-sea swell with the sun behind it, and a plain surfboard seen from under the water with its trail of bubbles.

## Reproduction

From the skill directory:

```sh
blender -b --factory-startup --python-exit-code 1 -P scripts/render_demo.py -- --output /tmp/sea-01 --view above --samples 96
blender -b --factory-startup --python-exit-code 1 -P scripts/render_demo.py -- --output /tmp/sea-02 --view below --samples 96
python3 scripts/make_charts.py
```

Each output directory must be new and outside the skill. Add `--device gpu` to use a graphics device. The sea and the board are generated; nothing is loaded.

Each run writes `sea.png`. Do not retouch them. Save them beside `index.html` as `above.jpg` and `below.jpg`. Pictures of 480 or 640 wide are drafts: foam and bubbles are only fair to judge at 1280 or more. The page loads the charts from `assets/charts`. Open the page, press both buttons, and look at every chart before capturing the 1280×720 preview.

## Remix prompt

Use $blender-ocean-water on my existing sea scene. Keep its geometry, camera and movement. Give the water mesh a carried `rest` attribute, set the sun to match my reference, and match the colour of the wall, the foot and the flat sea by measuring the same patches in both pictures. Then add foam lace, and mist only where my reference has it. Show my reference next to the result at the same size, render three neighbouring frames to prove that the ripples stay on the water, and list what still looks wrong.
