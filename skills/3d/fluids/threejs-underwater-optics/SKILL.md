---
name: threejs-underwater-optics
description: Use for real-time underwater views in Three.js and WebGL 2. Bend a scene above a moving wave, tune the reflective underside and bright sky window, build a rolling foam volume and rising bubbles, or light shallow sand with shafts and caustics. Includes a procedural water renderer and an interactive study for a submerged perspective camera.
---

# Three.js underwater optics

Start by isolating the part of the view the user wants to change. Open [the study](demo/PROMPT.md) to inspect each effect with the camera still. The engine generates the water in code. Keep reference images outside the live render path.

## Choose a layer

| Symptom | Work here | Test |
| --- | --- | --- |
| Objects above water look pasted on | `trough`, `surfaceNormal`, `interfaceLight` | Select Striped mast. Toggle Ripples and change view. Stripes should bend near the edge of the window, then disappear into reflection. |
| The entire ceiling turns white | `airLight`, `interfaceLight` | Turn off Foam. Preserve a blue opening, a narrow bright boundary and a darker mirrored underside. |
| Water looks like a flat pane | `surfaceNormal` | Carry long and short ripples at different scales. Move the eye sideways. The pattern should stay on the water. |
| Foam reads as a solid wall | `barrel` | Inspect the profile with Bubbles disabled. Separate the turbulent core from the lower, returning roll. Preserve pockets of clear water. |
| Air looks like dust on the lens | `bubbleField` in the JS module | Scrub one physical second and move the camera. Check clustered releases, drift, rise and quiet retirement. |
| The bottom floats with the viewer | `openWater`, `causticNet` | Use a downward view. Toggle Caustics and Sunbeams separately. The sand pattern should stay in world space. |

## Integrate

Keep [ocean.mjs](assets/ocean.mjs) and [water.frag](assets/water.frag) together. Use the host's Three.js and a WebGL 2 renderer. Pass the shader text as a string. Fetch it over HTTP or import it as text through the host bundler.

```js
import { makeWater } from './assets/ocean.mjs';
const response = await fetch('./assets/water.frag');
if (!response.ok) throw Error('Missing water shader');
const water = makeWater(THREE, renderer, await response.text());
const camera = new THREE.PerspectiveCamera(58.72, 16/9, .04, 50);
camera.up.set(0, 0, 1);
camera.position.set(.978, -3.451, -1.219);
camera.lookAt(.978, -2.451, -.894);
water.draw(camera, 0);
```

- Use metres and Z up. The breaker grows along positive X. The optical surface is a trough across Y, with height `0.055 * (y - 2)² - 0.22`. Keep the camera below it. For another coordinate system, transform camera, lights and scene in the same basis.
- Call `water.draw(camera, seconds, { outside, foreground })` each frame. Use elapsed seconds or an explicit simulation clock. Keep renderer viewport and camera aspect matched to the full output. For a slow shot at 24 fps with 80 samples per simulated second, pass `frame / 80`. Call `water.dispose()` at teardown.
- Use an optional cube texture for `outside`. Capture the aerial scene with a Three.js CubeCamera while the water is excluded. The [demo](demo/study.mjs) shows the setup. Refresh the cube for moving scenery. A cube gives angular distortion and assumes distant scenery. For nearby objects, intersect the transmitted ray with the actual object or a depth representation so parallax survives.
- Use an optional transparent render target texture for `foreground`. This simple display-RGB pass takes premultiplied colour. It places a subject in front of the volume and lets bubble points cross it. For a submerged subject inside the foam, integrate to the subject depth first and depth-test particles. The supplied grade is tuned for direct display. In a linear HDR host, convert the palette and inputs consistently and apply the output transform once.
- Adjust `water.uniforms` through the `.value` property of `ripples`, `foam`, `grains`, `shafts` and `caustics` from 0 to 1. The demo calls grains “Bubbles”. Foam controls the roll and its bubbles together. The extra long-wave slope is controlled by `swell` (default 0.185). Use the same value with and without the cube. Keep the seed fixed for comparisons. Pass `{ seed, steps }` as the fourth argument to `makeWater` to change the noise seed or the 12–128 sample integration budget. Start at 56. Check playback before increasing resolution.

## Connect an aerial scene

Capture near the surface. Pass the texture on each draw. Omitting `outside` restores the procedural sky. For Y-up hosts, rotate the entire aerial scene and the camera rig into the wave basis together.

```js
const sky = new THREE.WebGLCubeRenderTarget(512);
const capture = new THREE.CubeCamera(.05, 100, sky);
capture.update(renderer, airScene);
water.draw(camera, elapsedSeconds, { outside: sky.texture });
```

Aim upward with `foam` and `ripples` set to zero to check an obscured landmark. Verify that the cube contains it. Restore the effects individually. Update the camera aspect and projection after resizing. Dispose of `sky` when finished.

## Check the optics

Trace from water to air. Point the incident normal into the water and use an index ratio of 1.333. At a flat interface the critical incidence is about 48.6 degrees from the local normal. Beyond it, reflected light takes over. A zero transmitted vector must never supply visible sky. Use a moving reflection direction on the underside and anchor the refraction to the hit point. A single full-screen distortion of the finished picture would also bend objects on the camera side.

Match large shapes and exposure with specks disabled. Then restore the shorter ripples, bubbles, floor and beams one at a time. Check a fixed time, motion, camera movement and the first and last frames. The included trough, turbulence, scattered light and seabed are procedural approximations. For an air crossing, supply a separate surface intersection and lens treatment. This submerged study does not simulate a dry housing, a full breaker fluid solve or a wet lens.

Run `node --test scripts/test.mjs` for the reference checks and follow [the browser checks](demo/PROMPT.md) to validate the actual shader.
