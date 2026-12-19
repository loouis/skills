---
name: fabric-hover
description: Make a whole row of images and videos ripple like one piece of cloth as the pointer moves. Use for a fabric hover effect, linked gallery distortion, directional card tilt, a cloth pull into a project and back, or diagnosing blurry or slow WebGL portfolio interactions. Includes five materials, a dependency-free WebGL 2 renderer, a live demo and performance checks.
---

# Fabric Hover

Move across a print, cross the gutter and reverse direction. A fold should travel into the next image with its own momentum. Stop moving and the original sharp images should take over. Keep the links, captions and focus rings in the page throughout.

## Choose the behavior

- Start with **Original** and **Follow off**. This combination pins all four edges of every print. Use it when columns and small type matter.
- Try **Silk** for a fine, bright trailing fold, **Canvas** for a broad, taut response, **Pleats** for hanging vertical folds or **Flag** for a sideways gust. These have different edge constraints.
- Turn on **Follow** only when the art direction allows the silhouettes to tilt. Each print faces the same pointer around its own centre. The links stay still.
- Use **Pull** only where the source grid and the destination can coexist. Navigation, native scrolling, focus restoration and the gallery belong to the host.

Try [the demo](demo/index.html) over HTTP. From this skill folder run `python3 -m http.server 4173 --bind 127.0.0.1` and open [the local study](http://127.0.0.1:4173/demo/). Sweep replays one stroke. Play film adds live motion to the orange print. Click a print mid-fold and close with Escape.

## Fit it to the host

1. Inspect the current links, grid tracks, breakpoints, crops, video lifecycle and route transition. Save a resting screenshot and record a cold interaction. Keep the host design and media.
2. Copy only [the renderer](assets/fabric-hover.js) and [its CSS](assets/fabric-hover.css) into the receiving project. Load the CSS once. Load the script before attaching. No runtime package, build plugin or external shader is required.
3. Give one stable root a row per project. Include the title in that row if moving over the title should stir the cloth. Inside each real link or button mark a dedicated media wrapper with a stable, nonempty key. Put captions and controls outside that wrapper. The wrapper ignores pointer events and goes transparent only while its pixels are being drawn.
4. Reserve the intrinsic aspect ratio with real dimensions or CSS. Give each image the wrapper's full box. Keep transforms, masks and changing opacity off measured ancestors. Use same-origin or CORS-enabled images and films. Keep real fallback content visible before the renderer starts.

```html
<link rel="stylesheet" href="/effects/fabric-hover.css">
<div id="projects">
  <section data-fabric-row aria-label="Editions">
    <a href="/work/orbit">
      <span data-fabric-tile="cover">
        <img src="/media/cover.jpg" width="900" height="1100" alt="Orbit cover">
      </span>
    </a>
    <a href="/work/field">
      <span data-fabric-tile="inside">
        <img src="/media/spread.jpg" width="1200" height="800" alt="Field spread">
      </span>
    </a>
  </section>
</div>
<script src="/effects/fabric-hover.js"></script>
<script>
  const projects = document.getElementById("projects");
  const cloth = FabricHover.attach(projects);
</script>
```

For a bare page, add `[data-fabric-row] { display:grid; grid-template-columns:minmax(0,3fr) minmax(0,2fr); gap:16px; align-items:start }` and `[data-fabric-tile] img { display:block; width:100%; height:auto }`. Replace the example paths with your own files. Retain the site's grid if one exists.

## Drive one instance

| Operation | Contract |
| --- | --- |
| `FabricHover.attach(root, options)` | One controller per stable grid. Options default to `{fabric:"original", follow:false}`. An optional `onSample({hz, ms})` receives callback cadence during hover. |
| `cloth.configure({fabric:"silk", follow:true})` | Changes only supplied options and ends the current motion. Valid names are `original`, `silk`, `canvas`, `pleats` and `flag`. |
| `cloth.sweep(row)` | Explicit 1.8 s test stroke. Defaults to the first row. Returns false if there is no eligible visible media, motion is disabled or a pull is running. |
| `cloth.pull(tile, container, returning)` | Call with the inner media wrapper and a mounted gallery containing matching `data-fabric-frame` keys. Returns `{stop, finished}` or `null`. On return, pass `true` and await `finished` before unmounting. Requires hover and at least 768 CSS px. Always complete ordinary navigation on `null`. |
| `cloth.invalidate()` | Drop snapshots after a tab change, layout shift, crop change or media replacement. A window resize already does this. |
| `cloth.destroy()` | On unmount, cancel callbacks, clear poses, release textures and remove listeners. |

For a component framework, attach after mount inside a client effect, retain the controller in a ref and return its cleanup. Keep pointer state outside component renders. Reuse the same instance across rows. Mounting it per tile breaks the shared wave and multiplies contexts.

## Recreate or tune

- Read [Construction](references/construction.md) for the two clocks, force equations, all five presets, GPU buffers, normals, shading, clipping and tilt. Follow the included implementation for exact constants.
- Read [Gallery and video](references/gallery.md) before integrating movies, router overlays, keyboard activation, interruption or reverse travel. [The demo controller](demo/demo.js) shows a native dialog with one live player.
- Read [Performance](references/performance.md) for measured tradeoffs, budgets, cold and warm tests, trace interpretation and failure diagnosis. Distinguish physics steps, callbacks, draw submissions and displayed frames.

## Verify the result

1. Run `node --test scripts/fabric.test.mjs` and the [browser checks](demo/PROMPT.md). Repeat on the receiving page with real media.
2. Sweep both directions across titles, gaps, different aspect ratios and a small wordmark. Check the resting crop, card edges and hit targets. Stop with the pointer still inside. The renderer must stop submitting frames even if a film keeps playing.
3. Open during motion, open directly by keyboard, close from a scrolled gallery, then interrupt both ways. Check playback position, focus, scroll restoration, missing images and residual canvases.
4. Test narrow touch screens, reduced motion, disabled WebGL and context loss. Preserve static links and scrolling. Never intercept a swipe to simulate hover.
5. Report the chosen settings, host changes, tested browsers and conditions, cold and warm results and remaining gaps. Call a 120 Hz solver a simulation setting. Claim a display rate only with presentation evidence.
