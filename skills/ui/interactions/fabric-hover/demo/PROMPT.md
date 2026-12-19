# Fabric Hover demo

## Rebuild prompt

> Use $fabric-hover to make a small interactive print exhibition. Put a large black Fabric Hover title on warm paper with short instructions opposite it, one fine rule, the five fabric choices, a Follow switch and a Sweep button. Use four original graphic prints in uneven columns, aligned along the top. Make a blue elliptical record sleeve, a square vermilion motion print, a silver threaded ribbon on black and a chartreuse radial poster. Label each beneath its image. Keep captions and links sharp and steady.
>
> Start in Original with Follow off. Brush through the gutters so the motion travels across prints. Keep the edges pinned in this mode. Add a four-second muted film to the orange print, requested only by Play film. Show callbacks per second and mean interval while the cloth moves. Let a clicked print lead the row into a right-hand gallery. Close from the current scroll position with the inverse fold, retaining the video playhead. Support keyboard, touch, interruption, reduced motion and unavailable WebGL. On phones use two columns and let Sweep demonstrate the cloth without intercepting a swipe.

## Run it

From the skill directory, serve the entire folder so `demo/` can load `../assets/`.

```sh
python3 -m http.server 4173 --bind 127.0.0.1
```

Open [the study](http://127.0.0.1:4173/demo/). Try the space between the first two prints, a fast reversal and a stationary pointer with Follow enabled. Play the orange film, open it during the sweep and close with Escape. Try the same actions after scrolling down the gallery. With reduced motion enabled the gallery opens directly. A file URL can display the stills while blocking uploads of the local movie to WebGL.

## Verify

Run in a second shell from the same folder. The numerical suite uses only Node. The browser check uses Puppeteer and a recent Chrome with WebGL 2, H.264 and software rendering support. Point `NODE_PATH` and `PUPPETEER_EXECUTABLE_PATH` to an existing installation if necessary. No browser automation library is shipped to the site.

```sh
node --test scripts/fabric.test.mjs
node scripts/verify-demo.cjs "$(mktemp -d)/frames"
```

To check a served copy elsewhere, pass its full demo URL after the fresh output directory. Only test a trusted copy. The check starts a separate headless browser, instruments uploads and draws in the test page and captures desktop and touch layouts. Inspect each material, parked tilt, opening and return screenshots. The test samples opacity in a print and a gutter, checks that the moving textures are reused and requires a quiet renderer at rest. Timing screenshots vary by machine. For a separate Chrome trace run `node scripts/measure.cjs` with the local server still running. The optional first argument is the demo URL. See [Performance](../references/performance.md) for interpreting the first use, five warm passes and presentation estimates.

## Regenerate the artwork

[prints.js](prints.js) generates all four SVGs in memory. [render_film.py](../scripts/render_film.py) draws the orange print at 2×, downsamples to 640 × 640 and pipes 96 frames at 24 fps to FFmpeg as a silent H.264 loop. The first pose uses the geometry of the poster. Use Python with Pillow and FFmpeg with libx264. The generator refuses to overwrite existing footage. To render a comparison outside the package, run the following from the skill directory.

```sh
fixture="$(mktemp -d)"
mkdir -p "$fixture/scripts" "$fixture/demo"
cp scripts/render_film.py "$fixture/scripts/"
python3 -B "$fixture/scripts/render_film.py"
echo "$fixture/demo/axis.mp4"
```

To refresh the library image, run `node scripts/build-previews.cjs fabric-hover` from the skills repository root. The preview hook decodes the stills and starts a sweep. Keep the stored preview at 1280 × 720. Do not include the movie, demo art, test probes or controls in a host that only needs the two runtime assets.
