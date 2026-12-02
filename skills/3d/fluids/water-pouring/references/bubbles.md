# From entrainment to the last drop

## Air below the surface

The bright fragments under the impact are air-water boundaries. At first the jet wraps a connected air sleeve into the receiving liquid. Pinch-off produces uneven pockets and satellites. The downward wake can carry a parcel deep even as it gains buoyancy. Compare the sequence with the [plunging-jet experiments](https://staff.civil.uq.edu.au/h.chanson/reprints/Bertola_et_al_jfe_2018.pdf). Their apparatus and conditions differ from a drinking glass.

Use a fixed seed and stable identities. Spawn near shear or pinch-off, in short groups. Vary size over an asymmetric distribution. Give a few large pockets satellites and leave some clear water. Advect through the local flow with a midpoint step. Turn outward before the foot, retain momentum, then transition to size-dependent rise. Flatten large bubbles slightly and wobble their axes. Limit them against the actual free surface, glass and floor, including the cavity. Keep walls sparse for still water. A plume with a sharp bottom edge or a uniform curtain of specks hides the process.

When a cache ends, inventory gas in the reservoir mesh as well as separate objects. Copy terminal shape, center and velocity once for each id. Fade the residual velocity field while buoyancy and drag build up. Keep cells alive through the bottom turn, followed by smaller, slower releases. Check a few trajectories in world coordinates. Never switch to a new random population or dissolve the whole plume.

The example uses analytical descending and rising trajectories, size easing for small cells and five separately routed surface arrivals. It approximates containment and does not calculate collisions, coalescence or gas conservation. Close-ups may require individual carrier tracking and a signed-distance clearance test.

## Optical boundaries

| Boundary | Winding and Glass BSDF index |
| --- | --- |
| Glass in air | Normal points out of glass, 1.50 |
| Wetted inner glass | Normal out of glass into water, 1.50 / 1.333 |
| Free surface or airborne drop | Normal out of water, 1.333 |
| Gas cavity immersed in water | Normal into the gas, 1.333 |

Use the wet-wall ratio only for a single glass-water interface. Avoid stacking an extra liquid wall exactly over the same polygons. Compare a single gas cavity against a known checkerboard through the glass. Inverted rays, doubled contours and black edges can come from bad normals, duplicate surfaces or exhausted transmission bounces. Sample an isolated bubble before adding thousands.

Place a broad graduated field behind the vessel, a narrow bright return beside or above it and a soft low reflection for the gas at the base. Keep the liquid color neutral. If submerged bubbles look like chrome buttons, soften repeated rectangular light reflections and introduce mild depth of field. Vary shape and path before increasing roughness. A different ray through a curved wall can show a completely different card.

## Crossing the waterline

A visible half-bubble is a thin cap of water above an air pocket. Its apparent height depends on size and view. At small sizes most of the bubble may stay submerged. See [surface-bubble shapes](https://www.mdpi.com/1420-3049/26/5/1317).

1. Track the arriving parcel. Fit a local water plane and tangent or evaluate the height field there. Ease its upper half into that plane while keeping a rounded underside. Transfer the lower shape to a hollow in the surface at the same time, location and scale. Remove the old closed parcel at contact.
2. Subdivide shared edges around the footprint. Carve the hollow directly into the free surface. Lift a narrow collar into a spherical roof. Drift the pocket, roof and collar together. Keep the neighboring films apart in depth. A sphere intersecting an unchanged horizontal water plane leaves an obvious stripe.
3. For a very thin colorless film in air, approximate reflection with 2F/(1+F), where F is the single-face Fresnel reflectance. Transmit the rest straight through. This omits interference and avoids two nearly coincident glass shells. Shade the lower hollow as ordinary water. Inspect above and below the waterline.
4. Stagger arrivals. The example mixes short holds of 0.13 and 0.24 s with 0.60, 0.79 and 1.31 s. Aim for one recognizable lingering cap. If the end drags, shorten its hold without speeding up the submerged return or the whole film. [Experiments on bubble ageing](https://bpb-us-e1.wpmucdn.com/sites.mit.edu/dist/a/1194/files/2014/10/2018-JFM-ageing_and_burst_of_surface_bubbles.pdf) illustrate variability. The example times are artistic choices.

## Rupture, rebound and landing

Open the film slightly off-center, run the opening toward the collar, expose the hollow, then contract it into a dimple and a rounded recoil. Let most bursts settle quietly. On a few, detach a **water** drop with outward normals. Follow a ballistic arc from the tip with lateral velocity. Center the return dent and fading ripple on the actual landing point. The jet-drop mechanism is visible in [Ghabache and colleagues’ experiments](https://arxiv.org/abs/1407.0560).

The example uses 0.24 and 0.27 mm diameter beads. They may be subpixel in a product shot. Render a separate optical close-up across the waterline. Sample at 96–192 Hz to resolve short flights, then play at the stated speed. At 24 fps the same event can fall between exposures. Compare the crest, apex and landing in the **encoded** movie. If a drop vanishes, check its projected diameter, glint, codec and cadence before enlarging it. The example stretches recoil for readability and approximates landing against a slowly moving surface.
