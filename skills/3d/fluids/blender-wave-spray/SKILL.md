---
name: blender-wave-spray
description: Build or repair ocean spray in Blender Cycles. Use for spindrift torn off a crest, splash where a plunging lip lands, or a pulse of mist and droplets blown out of a closing barrel. Includes persistent spray trajectories, moving-surface re-entry and a soft OpenVDB veil. Use a board wake workflow for fins and rails, and a liquid simulation or barrel model for the breaking water itself.
---

# Blender Wave Spray

Decide where each white shape came from. At the crest, wind strips fine drops from the moving edge. At the landing, a heavier fan leaps forward, curls and falls back. The burst out of a tube travels along the opening. Those three motions need different launch histories.

Use three separate layers. A moving foam mask clings to the lip. Droplets separate from the surface and show parallax against the wave. A volume scatters light and softens objects behind it. If the spray seems painted on, disable the mask and look for a visible air gap under the flying heads.

## Start with the moving wave

1. Start with the [surf references](REFERENCES.md) or find a short clip with the same wind, camera position and type of break. Identify the rim, the place the lip first touches water and the maximum reach of the first burst. Track one bright head through its rise and fall.
2. Locate those sources on the water in **world metres and seconds**. Record positions and local fluid velocities over time. [contact.py](scripts/contact.py) finds the first crossing between samples and suggests an outgoing fan. A peeling contact runs down the crest much faster than individual drops move along it.
3. Emit a repeatable packet at each sampled release. Use a stable integer key per source and birth tick. Give neighbouring drops a shared direction, then spread the strands and loosen their ends. Start with [the flight model and three recipes](references/flight.md).
4. Draw large drops as Cycles points. Scatter light through a second, softer population carried by the same paths. Keep a recognisable dark strip of water ahead of the impact. See [density, light and occlusion](references/mist.md).
5. Compare moving silhouettes and sizes at delivery resolution. Inspect one layer at a time if the surface looks frozen, cleanly shaved or full of glitter. The [checks](#check-motion) separate physical motion from camera and lighting errors.

## First run

From this skill folder, use Python with NumPy for the numerical tools. The render uses Blender with Cycles and its bundled Python modules `numpy` and `openvdb`. The fixture was tested in Blender 5.3.

```sh
python3 -B scripts/test_spray.py
python3 -B scripts/audit.py --layer impact
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/test_blender.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/render_demo.py -- --out ../spray-check --view impact --width 640 --samples 8 --save
```

Choose a new output folder each time. The render writes a JPEG and a volume cache. Keep the VDB with the optional editable scene. [Rebuild the three examples](demo/PROMPT.md) to examine the ridge, contact and opening from different angles.

## Use a different source

Load the helpers from the `scripts` directory. [spray_example.py](scripts/spray_example.py) shows the three emission patterns and a moving clearance function. Replace those with geometry and launch events from the receiving shot.

```python
from spray import emit, join, sample, density

# Each event represents a small section of the landing at its own time.
events = [
    emit(key, t, origin, launch, wind=(-1.4, 0., .2))
    for key, t, origin, launch in [
        (51, .100, (0.,   .00, .01), (2.8, 1.5, 3.4)),
        (52, .115, (.02, .08, .01), (3.1, 1.2, 3.2)),
    ]
]
history = join(events)
# This example has a level sea at z = 0.
live = sample(history, .35, clearance=lambda xyz, t: xyz[:, 2])
mist = density(live, (-1., -1., -.5), (100, 100, 80), .04, gain=.3)
```

In a Blender script, pass `live` to `blender_spray.points("Landing", live)`. Supply a **new** output path to `blender_spray.fog("Mist", mist, (-1., -1., -.5), .04, vdb_path)`. For another frame, rebuild the spray objects from the same history and an updated time. The saved fixture is a snapshot. It has no frame handler.

## Check motion

- Inspect at least one turnover. A crest plume trails the crest. An impact head leans, breaks and falls while the next rises. A pulse expands from within the mouth and loses its near edge first.
- Use [audit.py](scripts/audit.py) to compare adjacent samples. Use `--layer spit --study` to compare how far the centre of the blast travels against its edges. A sudden drop in retained IDs suggests a changed seed, source window or clipping plane. Large position errors relative to velocity can reveal a held frame or switched coordinate system.
- Plot disc area by height above the **local water** with `height_profile`. When a narrow peak follows a fixed offset above the trough across several views, inspect the collision or clamping rule. A dark ripple at a nearer depth may be correct.
- Compare clear water, points only, volume only and the combined render. Keep foreground contrast, transparency at the edges and sunlight consistent between passes. Recheck nearby frames under the real lens treatment.

The portable study uses an analytic curl and prescribed releases. It demonstrates droplet motion, rendering and visibility. It does not predict pressure, conserve the outgoing liquid mass or generate a production fluid cache.
