# How to reconstruct the cloth

This is a height field. Each cell stores one depth and one velocity perpendicular to the page. It gives convincing tension and shared motion on a flat grid. It does not model gravity, tears, collisions or self-occlusion. The gallery's apparent tug is a separate travelling ridge. See [the implementation](../assets/fabric-hover.js) for executable JavaScript and GLSL.

## 1. Measure one continuous sheet

Read all rectangles before changing any styles. Work in viewport CSS pixels until projection. Measure the row and each media wrapper, ignoring zero-size wrappers. Build a rectangle from the row's full width and the topmost and bottommost media, with 18 px above and below. Follow adds `ceil(.05 × largest card dimension)` on all four sides. Subtract the sheet's top left from both the input and every card rectangle. Subtract the row's client border when absolutely positioning the canvas.

The field continues through the gutters. Only the cards contain triangles. This is what lets the next card react before the pointer reaches it while leaving a gap transparent. Paint a single transparent canvas inside the row. Put it above the media and below any interactive overlays. Avoid a scrolling container wider than its content when allowing tilt. Clip overflow at an outer boundary with room for the bleed.

## 2. Move the brush

Pointer events only update a target. On pickup start at that target, zero the pressure and submit one 1/120 s step immediately. Subsequent updates come from a single requestAnimationFrame loop. Keep the latest position even if several pointer events arrive in one frame. Cap elapsed time at 50 ms so returning from a stall never causes a long integration loop.

For each update, use seconds for `dt` and milliseconds for the time constants.

```text
difference = target - brushPosition
velocity   = clamp(difference / (82 × 36 / 65), -1, 1)   per component
alpha      = 1 - exp(-1000 × dt / 36)
position  += alpha × difference
pressure  += alpha × (held - pressure)
turn      += (1 - exp(-1000 × dt / 110)) × (inside - turn)
```

Here `held` is 1 while the pointer is in the row and has moved within 100 ms. `inside` stays 1 while it is over the row, even at rest. Motion creates wind, position alone can hold a tilt. Keep the velocity calculation before smoothing. A pointer reversal changes the sign of the force before the previous fold has flattened.

For a repeatable stroke, set `t = clamp(elapsedMs / 1800, 0, 1)`. Travel between the first left edge and last right edge at fraction `.5 − .45 cos(πt)`. Choose the first card whose right edge reaches that x and use `.44 + .16 sin(2πt)` of its visible height. Release at 1. Test manual diagonals too, especially on wrapped grids.

## 3. Advance the field

Allocate two zeroed Float32Arrays of `(ceil(width / 15) + 3) × (ceil(height / 15) + 3)` cells. Index `(1,1)` is the sheet origin. The outermost ring remains fixed at zero. Start the accumulator at half a step. Add elapsed seconds. For each full `1 / 120`, subtract that step and run two passes.

```text
lapX = left + right - 2h
lapY = above + below - 2h
v = retain × v + across × lapX + down × lapY - spring × h + pressure × wind
h = h + v
```

Update **all interior velocities first**, then all heights. Updating a height immediately biases neighbours toward scan order. Coefficients already include the fixed step. Applying another `dt` here damps the wave almost completely. Half-step initialization rounds accumulated time to the nearest tick and avoids a repeated frame followed by a double step at rounded 8.3/8.4 ms intervals.

| Material | Across | Down | Retain | Spring | Primary visible cue |
| --- | ---: | ---: | ---: | ---: | --- |
| Original | .19 | .19 | .938 | .011 | Soft crest, restrained silhouette |
| Silk | .22 | .17 | .953 | .016 | Narrow highlight and trailing fold |
| Canvas | .30 | .30 | .872 | .009 | Broad pressure, quick settling |
| Pleats | .06 | .32 | .935 | .009 | Lateral bunching beneath a rail |
| Flag | .41 | .15 | .959 | .004 | Long horizontal travelling wave |

### Force functions

Divide the cell-to-brush vector (cell minus brush) by `min(100, .055 × sheetWidth)`. Call its components `x,y`. Set `q=x²+y²`, `s=hypot(vx,vy)` and `d=x vx + y vy`. The following expressions return zero outside their stated region. Use radians and the natural exponential.

| Material | Region | Wind |
| --- | --- | --- |
| Original | `q ≤ 9` | `(.18 + .32s + .95d) exp(−q)` |
| Silk | `q ≤ 9`, `a=d/max(.1,s)` | `(.28 + s(1.1 cos(4a) + .95 sin(4a))) exp(−1.7q)` |
| Canvas | `q ≤ 25` | `(.23 + .22s + .27d) exp(−.42q)` |
| Pleats | `f=x+.23y vx`, `e=.16f²+.055y² ≤ 6` | `(.5 + .8s) sin(3.15f) exp(−e)` |
| Flag | `g=x²+.21y² ≤ 9` | `(.14 + .32s + .74x vx + .36y vy) exp(−g)` |

Tune one family at a time. More retention lets waves travel, more spring pulls them flat, and the across/down ratio changes the grain. Altering cell pitch or step duration changes the apparent speed and may destabilise the system. Check long strokes and sudden reversals for finite, decaying values after each change.

## 4. Draw the field

1. Allocate one WebGL 2 context with alpha and antialiasing, depth off. Build one static Uint16 index buffer for 64 × 48 quads, 3,185 shared vertices and 18,432 indices. For each cell use `a,a+1,b` and `a+1,b+1,b` with `b=a+65`. Derive `uv=(id%65,id/65)/(64,48)` using integer division on `gl_VertexID` before converting to floats.
2. Unit 0 holds a linear, clamp-to-edge `R16F` texture. Allocate once per pickup, then use `texSubImage2D(…, RED, FLOAT, depth)` once per draw cycle. Unit 1 contains the current artwork. Batch changing media before drawing cards. Reset shared uniforms, viewport, canvas dimensions and texture units on every mount.
3. Let `p = panel.xy + uv × panel.zw`. Sample height `H` at `(p/15 + 1.5) / textureSize`. The extra 1.5 covers the guard cell and the texel centre. Compute gradient `G` by central differences at ±10 px on each axis divided by 20. The same five samples drive both geometry and light.
4. Given the weight `w` below, set `slope = w G`. The table specifies displacement in CSS pixels. UVs stay attached to the print. For the table, `u,v` are the two coordinates of `uv` and `S(a,b,x)` means smoothstep.

| Material | Weight | Offset |
| --- | --- | --- |
| Original | `.17 + .83 sin(1.57v)` | `(.19,−.39) w H − 3 slope` |
| Silk | `.48 + .52 sin(1.57v)` | `(.14,−.43) w 30 tanh(H/30) − 2.2 slope` |
| Canvas | `16u(1−u)v(1−v)` | `(.3(uv−.5)+(.19,−.39)) w H` |
| Pleats | `S(0,.9,v)` | `(.14,−.38) w 33 tanh(H/33) − 1.3 slope` |
| Flag | `sin(1.57u)` | `(−.12,−.51) w 30 tanh(H/30) − 2 slope` |

**Original with Follow off** needs one more constraint. Let `edge=min(uv,1−uv) × panelSize`. Multiply slope and offset by `S(0,min(24,.14 × shortSide),min(edge.x,edge.y))`. Clamp each offset component to ±its corresponding edge distance. Fading the light as well as the displacement removes the false seam at the border. For a rigid grid in another fabric, apply this same final constraint to that preset and disable Follow.

## 5. Add perspective and light

Bend first, then rotate the displaced print around its own centre. For pointer delta `dx,dy` from the card centre and radius `r`, set `amount=turn × r/hypot(r,.16 × rowWidth)`. Start with a DOMMatrix, set `m34=−1/max(660,2.8 × longSide)`, rotate about `(−dy,dx,0)` by `18 × amount` degrees and scale by `1−.026 amount²`. Preserve homogeneous w in clip space. It keeps perspective-correct texture interpolation. At rest use the same matrix as a CSS transform about the centre.

For each fragment, normalize `(−slope.x,−slope.y,1)` and take its dot product with normalized `(−.86,−.46,.5)`, subtracting .456 to keep a flat print neutral. Multiply the base RGB by `1+.51 min(0,light)` and mix toward white by `.34 max(0,light)`. Silk adds a power-36 glint from normalized `(−.46,−.13,1)`, gated by `.24 S(.05,.32,length(slope))`. Pleats reduce sheen by .72. Leave alpha intact. The reflection follows the derivative of the actual fold.

## 6. Compare to rest

Use the same real media before and after every animation. Compare tiny type, a bright rectangle on dark, a dark rectangle on cream, an off-centre crop and a live film. Inspect seams with Follow off. Test the diagonal and every corner with Follow on. Check that a pointer in a gap can still influence two adjacent prints. [Performance](performance.md) covers the pixel budget and when to stop drawing.
