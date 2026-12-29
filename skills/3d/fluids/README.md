# 3D Fluids

Three.js and Blender skills for surf shots, clear water, pouring, product splashes and pools. Each skill has its own instructions, examples and checks.

## Underwater in Three.js

[Three.js Underwater Optics](threejs-underwater-optics/) builds the view from below a moving wave. Follow the [local demo instructions](threejs-underwater-optics/demo/PROMPT.md) to compare sky and a striped mast, then isolate the roll, bubbles, sunbeams and caustics. The [solver](threejs-underwater-optics/assets/breaker.mjs) generates a plunging section in the browser. The [renderer](threejs-underwater-optics/assets/ocean.mjs) and [shader](threejs-underwater-optics/assets/water.frag) use it for both the side view and underwater playback.

## Surf shots

Start with the part of the shot that looks wrong. The seven skills work independently. Each link opens a skill with a preview and a sample request. To try a study, open its `demo/index.html` from a local copy with the rest of that folder beside it. Run the commands in `demo/PROMPT.md` to build the example in Blender.

| What you see | Start here | First check |
| --- | --- | --- |
| The tube spins in place or the lip falls vertically | [Barrel Wave](blender-barrel-wave/) | Hold a camera still in sea coordinates. Track the crest and landing separately. Adjust the [lower sheet](blender-barrel-wave/references/field-to-material.md) without flattening the roof. |
| The sea looks glassy or changes colour at a cut | [Ocean Water](blender-ocean-water/) | Check that the material moves with the water. Compare [matching brightness bands](blender-ocean-water/references/water-continuity.md) in two clean patches. |
| The underside of the tube goes dark or solid white | [Underwater Barrel](blender-underwater-barrel/) | Switch off the plume. Trace the [first and second water crossings](blender-underwater-barrel/references/optics.md) before changing the light. |
| The dive feels like a wipe or the picture swims after the rise | [Waterline Camera](blender-waterline-camera/) | [Watch the crossing](blender-waterline-camera/demo/transition.mp4) and [track where the lens clears](blender-waterline-camera/references/transitions.md). |
| A white cloud sits on the lip | [Wave Spray](blender-wave-spray/) | Separate wind, landing and the pulse out of the tube. Follow [one packet of drops](blender-wave-spray/references/flight.md) through its rise and fall. |
| Bubbles are too big or detached from the tail | [Surfboard Wake](blender-surfboard-wake/) | Mark each [moving fin tip](blender-surfboard-wake/references/method.md). Check the air at delivery size against a clean view. |
| The feet slide or the rider shrinks away | [Surf Riding](blender-surf-riding/) | Measure [sole contact and projected travel](blender-surf-riding/references/ride.md) with the mist hidden. Then check how the cover returns. |

### Use them together

1. **Agree on time.** In the Barrel Wave example, `n = 0` is impact. At 24 fps playback and 80 frames per simulated second, 24 frames advance the water by 0.30 s. Convert every release and camera sample to the same physical time. Independent demos have different sampling rates.
2. **Agree on space.** Transfer the curved boundary, landing points, local velocities and deck pose into one coordinate system. Keep the carried material coordinates on the surface. Leave emitted foam and bubbles in the water after the board passes.
3. **Check the light path.** Use a fully immersed camera to diagnose the sky window. Use a dry camera housing for the port crossing. Preserve the world light direction, lens and display transform when comparing the actual shots.
4. **Add effects once.** Assign one source to each layer of material, trapped air, spray and wake. Disable equivalent preview layers before replacing them. Rebuild the contact history whenever the board or landing moves.
5. **Review the edit.** Start with a clear view, then restore the layers and inspect motion through the cut. Compare the last distinct frame, the first frame and their neighbours at playback speed.

The barrel package includes a small liquid solver. The other studies isolate individual techniques with original geometry, shaders, sampled motion and volumes. Their measurements describe those specific setups.

## All fluid skills

<!-- skills:start -->
| Skill | Use it for |
| --- | --- |
| [Blender Barrel Wave](blender-barrel-wave) | Shape a peeling surf barrel and tune the falling lip |
| [Blender Ocean Water](blender-ocean-water) | Shade moving seawater and compare colour across shots |
| [Blender Screen Water](blender-screen-water) | Clear FLIP water sheets, clustered bubbles and loops |
| [Blender Surf Riding](blender-surf-riding) | Plant the feet and animate a readable turn and tube exit |
| [Blender Surfboard Wake](blender-surfboard-wake) | Attach bubble trails to fins and spray to wet rails |
| [Blender Underwater Barrel](blender-underwater-barrel) | Refracted light and rolling foam below a breaking wave |
| [Blender Waterline Camera](blender-waterline-camera) | Animate water crossing the lens on a dive and rise |
| [Blender Wave Spray](blender-wave-spray) | Shape crest spray, landing splashes and barrel mist |
| [Three.js Underwater Optics](threejs-underwater-optics) | Distort the sky and light rolling foam below a wave |
| [Water Optics · Clear Studio](water-optics-clear-studio) | Clear water, curved contact and controlled reflections |
| [Water Pool · Sunlight](water-pool-sunlight) | Floor sunlight and sun rays for pool water, from one light map |
| [Water Pouring](water-pouring) | Animate a clear pour, rising bubbles and surface pops |
| [Water · Product Splash](water-product-splash) | Folded water sheets, torn rims and product splashes |
<!-- skills:end -->
