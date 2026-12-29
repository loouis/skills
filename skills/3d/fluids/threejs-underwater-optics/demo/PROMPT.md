# Underwater optics study

> Use $threejs-underwater-optics to build a submerged camera looking up through a moving wave. Let me compare an empty sky with a striped mast above the surface, switch off each layer and drag to inspect the underside.

From the skill folder run `python3 -m http.server 4173 --bind 127.0.0.1`. Open [the local study](http://127.0.0.1:4173/demo/) with WebGL 2 enabled. The demo imports Three.js 0.180.0 from jsDelivr. For offline use change the import in `study.mjs` to a local Three.js ES module, keeping its companion core file alongside it.

1. Reset for the still view. The preview is the 1280 × 720 canvas at time zero. Play runs at 0.32 simulated seconds per second. Pause and drag to check parallax. Keyboard users can focus the canvas and use arrows.
2. Select **Striped mast**. Play and toggle Ripples. The stripes should bend on the water side, especially close to the bright boundary. The mast is modelled in a separate Three.js scene. It should disappear in the mirrored part of the underside.
3. Reset and switch off Bubbles. Inspect the shape of the lighter roll. Switch off Foam for an unobstructed view. Drag down to look up, or up to see the seabed. Toggle Caustics and Sunbeams separately.
4. Run `node --test scripts/test.mjs`. To include the renderer wiring test, set `THREE_MODULE` to the path of a local Three.js ES module. The scalar tests check the optical reference. They cannot detect a broken shader, missing controls or poor frame rate. Check those in the browser.
