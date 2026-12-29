# Underwater optics study

> Use $threejs-underwater-optics to build a submerged camera looking up through a moving wave. Let me compare an empty sky with a striped mast above the surface, switch off each layer and drag to inspect the underside.

From the skill folder run `python3 -m http.server 4173 --bind 127.0.0.1`. Open [the local study](http://127.0.0.1:4173/demo/) with WebGL 2 enabled. The demo imports Three.js 0.180.0 from jsDelivr. For offline use change the import in `study.mjs` to a local Three.js ES module, keeping its companion core file alongside it.

1. Reset for the still view. The preview is the 1280 × 720 canvas at time zero. Play runs at 0.30 simulated seconds per second with a cut at the end. The browser solves the water on load. Motion starts automatically in a visible tab unless reduced motion is enabled. Pause and drag to check parallax. Keyboard users can focus the canvas and use arrows.
2. Switch to **Side view** and scrub. At −0.18 s the lip should hang over air. At +0.25 s look for an enclosed pocket and a downward plume. At +0.55 s the pocket should have moved and the foam should wrap back up. Switch off Foam and verify the shape continues moving. Reset to return to the underwater camera.
3. Select **Striped mast**. Play and toggle Ripples. The stripes should bend on the water side, especially close to the bright boundary. The mast is modelled in a separate Three.js scene. It should disappear in the mirrored part of the underside.
4. Reset and switch off Bubbles. Inspect the shape of the lighter roll. Switch off Foam for an unobstructed view. Drag down to look up, or up to see the seabed. Toggle Caustics and Sunbeams separately.
5. Run `node --test scripts/test.mjs`. To include the renderer wiring test, set `THREE_MODULE` to the path of a local Three.js ES module. The tests check the overturn, closure, transport and optical reference. They cannot detect a broken shader, missing controls or poor frame rate. Check those in the browser.
