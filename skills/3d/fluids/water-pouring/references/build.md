# Build the pour

## Calibrate a shot

Use front and side references with a common ruler. Locate the last aperture, its tangent, the glass floor, inner fillet, both walls and the lip. Project the launch direction into the product camera. Check where the jet intersects the rim opening and where it lands at both the initial and final levels. Hold the camera and lighting fixed for width comparisons. Measure the jet at the lip and halfway down in pixels relative to the outlet. An aerator can have a much smaller effective opening than its housing.

Work in seconds and a single length unit. For a freely falling coherent jet in SI units, with initial downward velocity component w, horizontal velocity u and fall distance d:

```
tau = 2d / (w + sqrt(w² + 2gd))
impact_xy = nozzle_xy + u*tau
speed = sqrt(v0² + 2gd)
radius = sqrt(Q(emit_time) / (pi * speed))
```

The last expression gives the section normal to travel. Rotate the rings for large tilts. The example approximates it with horizontal rings at small angles. To make a jet 25% narrower at equal speed, multiply diameter by 0.75 and flow by 0.5625. To keep volume and duration instead, increase launch speed and recompute trajectory and containment. Width alone does not specify a pressure.

Integrate interior cross-sectional area A(h) over height to get V(h). Include curved feet and tapers for a real glass. Integrate the eased valve fraction over emission time. Scale the plateau rate so the integral equals the volume between requested start and finish. Add initial volume before inverting V. For each cumulative sample, add flight time to its corresponding height. Interpolate level on this monotonic **arrival** clock. Evaluate jet perturbations at local time minus flight time so reflections travel down. After closing, move the last exposed end along its ballistic trajectory until it joins the water. Keep the valve off and the pool moving.

## Procedural surfaces

Choose this method when framing, headroom and timing must be predictable. The level is volume-driven. The local dip, return wave and bubble plume approximate the dynamics. Measure mesh volume separately if exact accounting matters.

- On dry glass, fan a shallow footprint out from the landing point. Lift a low transient lip. Move the wet/dry split across the floor before it climbs the wall. Limit the dip by depth and delay gas entrainment until the film can contain it.
- Connect one surface from the wall to the outside of a depressed air sleeve and turn it back up the falling jet. The immersed water has the same index as the pool. A continuing glass tube below the surface is usually an extra interface. The visible shape underneath belongs to air and surface curvature.
- Drive a broad asymmetric shoulder and smaller oblique ripples from the same continuous clock. Let the crest travel toward the wall, lose height and return. Avoid equally spaced sine rings. Make the near and far slopes different. Taper motion as freeboard decreases. Check peak local height separately from average level.
- Carry the exact same contact vertices on the free surface, dry glass and wetted glass. Keep the meniscus narrow. For a receding wave, let a thin irregular wall film trail the retreat and drain. Move its registered boundary on all three interfaces. Check for an exposed unshaded sliver at grazing angles.
- Preserve low-frequency slosh through shutoff. Ease fine disturbance, surface bump and roughness down together. In a settled close-up, rebuild a height field with the correct boundary if a flattened folded mesh leaves doubled streaks.

## When real overturning or collisions matter

Use a liquid solve or a verified cache. In Blender, set a liquid domain just around the trajectory and vessel. Use a liquid inflow with initial velocity and keyframe its enable state. For standing water add an initial liquid geometry volume. Use a closed collision proxy thick enough to resolve on the grid, with an open mouth and a valid interior. Keep optical glass separate. Inspect world transforms, time scale, cell width across the jet, proxy thickness and moving tip displacement per substep. Test for leaks at the foot, skipped frames and a blocked outlet before spending on resolution.

Bake data and mesh to a new cache, then reopen in a fresh process. Inspect consecutive liquid surfaces and velocities. Keep a stable shape or velocity field for shading tests. If a deep intrusion flashes out, track the connected air sleeve, identify pinch-off positions and transfer the motion to gas parcels. A fluid mesh alone may lose subgrid gas. Extend a short cache only from its actual last surface, gas locations and velocities. Show a handoff test before relying on the continuation. Use a new fill or solve if the old one starts in standing water.

## Other water

For chilled still water the plume should dissipate after shutoff. For carbonation study persistent nucleation on the wet wall and rising trails separately from the impact plume. For hot dispensing compare actual footage of the intended outlet for aeration, breakup and external condensation against the background. Avoid mist inside an otherwise clear jet as a temperature cue. Neither effect is simulated in this package.
