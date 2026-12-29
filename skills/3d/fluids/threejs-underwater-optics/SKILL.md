---
name: threejs-underwater-optics
description: Use for real-time underwater views in Three.js and WebGL 2. Bend a scene above a moving wave, tune the reflective underside and bright sky window, build a rolling foam volume and rising bubbles, or light shallow sand with shafts and caustics. Includes a procedural water renderer and an interactive study for a submerged perspective camera.
---

# Three.js underwater optics

Start by isolating the part of the view the user wants to change. Open [the study](demo/PROMPT.md) to inspect each effect with the camera still. The engine generates the water in code. Keep reference images outside the live render path.

## Start with the break

1. Open **Side view** in the study, pause and scrub through zero. The lower surface, underside of the falling lip and top of the lip can all cross one vertical line. A height map loses two of these intersections. Use [the section probe](scripts/probe.mjs) to count them at different positions and times.
2. Keep the eye still in the underwater view. Follow the crest, the arrival of bubbles at the contact point, the downward jet and its return around the cavity. Disable Foam to check that the surface itself keeps changing. Use camera movement only after this works.
3. Match the scale of the break, direction of travel and speed at which the lip lands along the crest. Change the position and timing of the actual section before tuning detail. When proportions change, check the eye remains in the water and above the bed throughout.
4. Track a cluster in the returning roll with Bubbles on and off. Preserve visible gaps between its strands. Then tune the upper light, sky opening, surface ripples and caustics separately.

## Integrate

Keep [breaker.mjs](assets/breaker.mjs), [ocean.mjs](assets/ocean.mjs) and [water.frag](assets/water.frag) together on the same origin. Serve modules over HTTP. The host supplies Three.js, a WebGL 2 renderer and a perspective camera. Run the solver once in its module worker. The progress callback receives a fraction from 0 to 1. Allow a few seconds on desktop.

```js
import { buildBreaker, makeWater } from './assets/ocean.mjs';
const [simulation, response] = await Promise.all([
  buildBreaker(), fetch('./assets/water.frag')
]);
if (!response.ok) throw Error('Missing water shader');
const water = makeWater(THREE, renderer, await response.text(), { simulation });
const camera = new THREE.PerspectiveCamera(58.72, 16/9, .04, 50);
camera.up.set(0, 0, 1);
camera.position.set(.978, -3.451, -1.219);
camera.lookAt(.978, -2.451, -.894);
const start = performance.now();
renderer.setAnimationLoop(now => {
  const seconds = -.65 + ((now - start) * .0003) % 1.43;
  water.draw(camera, seconds);
});
```

Use metres and Z up. Match the viewport and camera aspect. Stop the animation loop and call `water.dispose()` at teardown. Omitting `simulation` runs the same solve synchronously, which can block the UI.

- `seconds` measures physical time relative to the first impact at the reference station. The demo spans −0.65 to +0.78 seconds at 0.30×. For 24 fps playback with 80 pictures per simulated second, use `(frame - contactFrame) / 80`. The shot has a deliberate cut on replay. Outside the simulated region the shader fades to open water.
- `water.draw(camera, seconds, { section: true })` shows a vertical cut at that station. Disable this option for the perspective view. Use the optional `follow` fraction from 0 for an anchored observer to 1 for a frame translating with the landing point. Retain a fixed-camera test for motion checks.
- `water.uniforms.shore.value` is a unit vector in the XY plane. The crest direction is its clockwise quarter turn. The four components of `wave.value` set the impact offsets on those axes, uniform scale and peel speed in metres per second. `breakerSpeed.value` is the estimated shoreward speed in solver metres per second.
- The switches `ripples`, `foam`, `grains`, `shafts` and `caustics` use a uniform `.value` of 0 or 1. Grains controls individual bubble points. Foam gates both the roll and those particles. Pass `seed` and `steps` alongside `simulation` to set detail variation and the ray budget. Start with 88 steps. Check playback and edge stability when lowering the budget.
- The optional `foreground` texture expects display RGB with premultiplied alpha. The example estimates foreground range from the world origin. For a subject spanning multiple depths, integrate to a depth texture and depth-test the points too. Convert all colours consistently before compositing in an HDR host.

## How the water moves

The JavaScript solver launches a swell at a rising reef. It transfers velocity and local velocity gradients from particles to a staggered grid, applies gravity, solves pressure and moves the particles. A mix of PIC and FLIP carries the projected velocity back. The sheet can overturn and reconnect. A collision at the lip injects air, then velocity, buoyancy and dispersion transport it. Keep the air source off before contact.

The worker reconstructs a signed liquid boundary, carried material coordinates and entrained air at 40 Hz. A flood fill excludes sky-connected air and measures the enclosed cavity. Two overlapping sets of departure coordinates renew out of phase to limit stretching. Three.js uploads these results to half-float textures. The shader marches through the moving volume, refines the first interface and traces a second ray through the hollow. Fine folds follow the pocket and material coordinates. Point sprites use persistent particle IDs.

This is a vertical fluid solve extended in 3D using a time delay along the crest. It assumes neighbouring sections share a profile. A crossing swell, a local obstacle or exchange of momentum along the crest needs a coupled 3D solve. The foam density, fine filaments, caustics and light scattering are artistic approximations. No external simulation files are needed.

## Connect an aerial scene

Capture near the surface. Pass the texture on each draw. Omitting `outside` restores the procedural sky. For Y-up hosts, rotate the entire aerial scene and the camera rig into the wave basis together.

```js
const sky = new THREE.WebGLCubeRenderTarget(512);
const capture = new THREE.CubeCamera(.05, 100, sky);
capture.update(renderer, airScene);
water.draw(camera, seconds, { outside: sky.texture });
```

Aim upward with `foam` and `ripples` set to zero to check an obscured landmark. Verify that the cube contains it. Restore the effects individually. Update the camera aspect and projection after resizing. Dispose of `sky` when finished.

## Check the optics

Trace from water to air. Point the incident normal into the water and use an index ratio of 1.333. At a flat interface the critical incidence is about 48.6 degrees from the local normal. Beyond it, reflected light takes over. A zero transmitted vector must never supply visible sky. Use a moving reflection direction on the underside and anchor the refraction to the hit point. A single full-screen distortion of the finished picture would also bend objects on the camera side.

Match large shapes and exposure with specks disabled. Then restore the shorter ripples, bubbles, floor and beams one at a time. Check a fixed time, motion, camera movement and the first and last frames. For an air crossing, supply a separate surface intersection and lens treatment. This submerged study does not simulate a dry housing or a wet lens.

Run `node --test scripts/test.mjs` for the reference checks and follow [the browser checks](demo/PROMPT.md) to validate the actual shader.
