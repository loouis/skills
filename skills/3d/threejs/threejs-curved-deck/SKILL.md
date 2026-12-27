---
name: threejs-curved-deck
description: "Use when building a Three.js poster carousel or a horizontally draggable portfolio gallery with a curved ribbon, velocity-driven paper bends, touch input, keyboard navigation and snap-to-card motion."
---

# Curved Deck

Use this for a gallery that bows towards the viewer as the reader swipes. Keep the artwork on opaque meshes. Separate the distance between cards from the amount they bend.

## Start with a working deck

Open [the demo](demo/index.html). Drag across the posters and reverse direction before releasing. Then try a small move and a short flick. The bend changes direction first. The cards settle without bouncing past their target.

For a standalone page, load the local scripts in this order from `assets/` — `three.min.js`, `motion.js`, `surface.js`, `deck.js`. The demo also loads [five original prints](demo/prints.js) and [the controls](demo/controls.js). On a site with Three.js already installed, omit `three.min.js` and pass your existing Three.js namespace as `three` to `mount`.

1. Keep the existing headings, captions, destination links and page scroll. Give the canvas a labelled, focusable region with an explicit width and height. Use `touch-action: pan-y pinch-zoom`. Put the previous and next buttons outside the canvas.
2. Decode the ordered images before mounting. Use same-origin images or CORS-enabled sources. Supply 4:5 canvases or pictures, leaving a margin around the essential artwork. For a different ratio, change both geometry and fallback dimensions in [surface.js](assets/surface.js) and recheck the vertical fit.
3. Mount once per canvas. Use the same array to update the visible caption, counter and current link. Keep the artwork meaningful in HTML when the canvas is unavailable.

```js
// Inside an async setup function. Keep the slide links in the DOM.
const posters = [...root.querySelectorAll('img')]
await Promise.all(posters.map(image => image.decode()))
const deck = CurvedDeck.mount(root.querySelector('canvas'), {
  posters,
  onSettle(i) {
    root.querySelector('output').textContent = posters[i].alt
  }
})
root.querySelector('[data-prev]').onclick = () => deck.go(-1)
root.querySelector('[data-next]').onclick = () => deck.go(1)
// When removing the gallery, call deck.dispose().
```

If the host already owns the renderer or render loop, reuse the shader exports from `DeckSurface` and motion functions from `DeckMotion`. Avoid mounting a second renderer on the same canvas.

## Build the curve

- Set the camera at z = 4.1. Make a 1 × 1.25 plane with 64 columns and 20 rows. Use a shared geometry, one material per visible slot and one colour texture per poster.
- Set the central width to the smaller of 68.6% of the canvas width and 65% of its height. Derive vertical field of view from the viewport height, width of one poster and camera distance. Keep a spare slot beyond both edges so no card pops into view during a loop.
- In the vertex shader, move each vertex along x by its slot number times 1.083. Use x on this shared ribbon to calculate depth. Round the centre with a cosine crest and recede the outer panels. Use local UVs for the individual page curl and the outward bow on its top and bottom edges.
- Use sRGB colour textures for printed art. Apply the display transform once. The fragment shader estimates the changing normal from the displaced surface. Keep the highlight soft so black type stays legible.

## Make gestures feel direct

Measure position in card pitches. In [motion.js](assets/motion.js) the signed speed drives a bend clamped to one unit. Increase bend quickly and let it decay more slowly. Use elapsed seconds for damping. When the pointer lifts, project the last velocity a short distance, limit the extra travel, then round to the nearest pitch. Wrap only the artwork index. Keep the position continuous across the last card.

For embedded pages leave vertical wheel input alone. Release capture cleanly on cancellation. Respect reduced motion by showing a flat, stationary bend state during each direct move and snapping immediately on release. The demo sleeps at rest and has a Canvas 2D fallback if WebGL 2 is unavailable.

## Check the result

- At 320 px and 390 px, confirm both buttons and the next poster are visible. Swipe and scroll the surrounding page separately.
- Reverse a flick, hold still before releasing, then cross the last-to-first boundary both ways. The counter must follow the nearest poster.
- Resize in motion. Test left and right keys, reduced motion, no WebGL 2 and removing the component. Inspect `deck.inspect()` for the settled position and bounded texture count.
- Run `node --test scripts/motion.test.cjs`. To rebuild the optional bundled renderer, install `three@0.187.0` and `esbuild@0.28.2` in a separate folder and run `node scripts/build-engine.cjs /path/to/that/folder`. Keep the embedded Three.js MIT notice.
