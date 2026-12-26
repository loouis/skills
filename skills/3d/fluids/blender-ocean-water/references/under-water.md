# Under water

Read this for a camera below the surface. The builder is `below_material()`; for the board's trail use `scripts/bubble_trail.py`. For sunlight patterns on a floor and sun rays, use the skill `water-pool-sunlight`. This page does not repeat it.

**Measured**, **Published** and **By eye** mean the same as in [the surface notes](surface-and-colour.md).

## The scene

- The water is one closed mesh: the wavy surface, sides and a bottom. The camera is inside it.
- Surface: clear glass, IOR 1.333, roughness 0. Body: absorption plus a little scattering.
- Shadow, diffuse and volume-scatter rays pass straight through the surface. Otherwise the sun has to find its way through bent glass, and the scene stays dark and noisy.
- Path-traced caustics are off.

## Window and mirror

![The window to the sky and the mirror round it](../assets/charts/window-and-mirror.svg)

For water at IOR 1.333 next to air, the critical angle is about 48.6° **from the local outward normal**. The diagram assumes a flat horizontal surface. In that case the sky fits into a window about 97° across. On a curved barrel the normal turns with the lip. A ray that exits the first surface may hit water again.

Check the optical path with a camera fully in water first. A camera inside a dry dome starts in air and needs a separate port test. The `blender-underwater-barrel` sky diagnostic takes its azimuth from +X toward +Y. This skill’s `ocean_water.py` uses +Y toward +X. For the same world direction use `diagnostic_azimuth = (90 - ocean_azimuth) % 360`.

What follows from it:

- Looking up steeply, you see sky. Looking along the surface, you see the reef and the blue mirrored. To show something white, such as a trail, keep the camera low so it stands against the mirror.
- **The colour of the bottom sets the colour of the mirror.** A dark surface from below is often cured by lighter sand, not by more light.
- At a grazing view an above-water rail can disappear while the immersed fins remain visible. Check the local exit path before moving the board.
- The underwater view exaggerates ripple distortion in this setup. The example uses roughly half the above-water amplitude (`ripples` .504).
- **By eye:** long ripples combed in the direction of the flow look like hair from below. Keep them rounder than on top.
- `calm` lowers the ripples a little between the lens and the subject. Lower, never to nothing: see "Someone seen through the surface".

## Colour: absorption and haze

![Light left with depth](../assets/charts/light-loss.svg)

Two numbers do the work, and they are easy to mix up.

- `absorb`: how much of each colour is swallowed per metre. It gives the colour and makes distance darker. Light left after `d` metres is `exp(-absorb * d)`.
- `haze`: how much is scattered per metre. It makes distance lighter and flatter.

What the trials showed, all by eye and with the same patches measured:

| Trial | absorb (red, green, blue) | haze | Result |
| --- | --- | --- | --- |
| Dark first version | .160 .105 .098 | .034 | heavy, green-black |
| Right colour, wrong water | .200 .035 .040 | .055 | milky |
| Chosen | .210 .065 .045 | .036 | light, clear, tropical |

- Tropical means little absorption of green and blue. It does not mean more haze. Haze turns water to milk.
- Let the darks go neutral. **Measured** in one film: the darkest parts were 29 31 36. Ours were 1 52 62, far too coloured. The demo in this package still has that fault: its far water reads 3 124 162. White water and a pale subject hide it; an empty sea does not.
- **Published:** pure water swallows red fastest, but over a few metres it is almost colourless. The look numbers are chosen, not real sea water.

## The skin of the wave seen from below

A flat sea can carry its ripples on `rest`, the place each bit of water came from. A breaking wave cannot. **Measured** on one barrel: at the back of the wave the water is drawn out to 2.7 times its length and squeezed to two thirds of its width, so a round ripple becomes a line four times as long as it is wide, and all lines run the same way. It looks ruled.

What worked: ripples with a short life.

1. For each point, go back along the water's own speed for the age of the ripple, at most .28 s, and use the place you arrive at as the coordinate.
2. Keep two sets, half a life apart, each weighted with `sin²(pi * age / life)`. One is always fading out while the other grows, so nothing pops. Give each new set a new random offset.
3. Two half-strength patterns added together are flatter than one. Divide by the root of the sum of the squared weights to keep the height even.

A ripple is then born round, travels with the water, and is drawn out only as far as the water stretches in a quarter of a second. **Measured:** long to wide 1.5 to 2.6 instead of 4 and more.

What the footage shows, and the first versions did not:

- **The roof is milky, not a window.** The back of a breaking wave is full of fine bubbles. From below it is a pale, softly lit skin with fine grain. A clear surface there shows hard streaks of sky.
- **The curve low on the wave is glassy.** No old foam. A dark mirrored band, a frayed edge between window and mirror, and fine ripples that break the mirror into grain.
- **Dark slivers in the roof can be right.** Where the surface is steep enough it mirrors. Trace the ray before removing them.

## Someone seen through the surface

Anything in the air above, seen from under water, is bent by every ripple on the way. A clean outline looks pasted in. Anything that is in the water itself, such as the underside of a board, stays sharp.

What the footage shows, from a camera a few metres below a surfer:

- The top of the figure is whole with a wavy edge. Arms are notched. Legs and feet break into pieces, with slivers of sky running through them.
- A foot right at the surface stays clear, because there is no distance over which the bent ray could drift.
- Close to the wall the figure is also paler and lower in contrast.

**Measure it** instead of guessing. Cut out the figure by colour and compare with the footage:

| What | Footage | Clean figure | What we kept |
|---|---|---|---|
| outline length, divided by the root of the area, body | 11 to 18 | 4 | 4 to 5 |
| the same, legs | up to 25 | 11 | 13 to 14 |
| part of the outline that changes from frame to frame | 20 to 22 %, more when he is close | 10 % | 13 to 26 % over 24 frames |
| small patches of him found again in the next frame | 54 to 61 %, 23 % far away | | 58 to 79 % |

The outline is a little calmer than in the footage so that the character can still be read.

What decides the look is the **size** of the ripples in front of him, not only their strength:

- About 40 cm: moves whole pieces of him. This is most of the effect.
- About 15 cm: cuts notches and slivers. Keep it low, see the next point.
- Under 6 cm: only frays him, like fur. Almost none.

**A ripple has to be longer than about two and a half times the way the water runs past him per frame.** Ours ran 14 cm per frame. A 15 cm ripple is then replaced by its neighbour in every frame, so it does not travel, it flickers. A still does not show this. Render three neighbouring frames, cropped to the figure.

Let the ripples be up to half again as strong at the feet as at the head. Smooth the shape of the water in front of him first, or one hump cuts off his head, and then put travelling ripples on top.

## White water seen from below

The hardest part. When a wave breaks, a curtain of white is dragged down and then pulled **up and round** the tube, past the camera.

It is not smoke. White water is water with air in it, and the two move together. A smoke simulation has no weight of water in it: the white rises, curls and hangs. What worked was one fluid, in cells of 4.5 to 5 cm, in which some cells hold more air and weigh less. Air is carried by the water. That solver is not part of this package.

**Measured** in real footage by following small patches over 20 frames, as a share of the speed at which the lip lands:

| Where on the curtain | Speed upwards |
| --- | --- |
| Top, going over the tube | .40 to .55 |
| Middle | .25 |
| Lower third | .15 to .20 |
| Lowest tips | 0 |

It starts as a thin wedge and is a full curtain after about 1.2 s of that film. The film's slow motion was not stated; three times was assumed.

What made it look right:

- **Gather the air.** At first 88% of the white the camera saw was a thin smear of under 10% air, which is fog. The cure was to gather the same air into fewer, denser places. It kept 98% of the air and only 16% stayed as smear.
- **Dense enough to shade itself.** Scatter around 5,000 to 8,000 a metre at full air, limited to 600 to 800. At a limit of 60 it rendered twice as fast and was pale and shapeless.
- **Fine detail rides on the water.** Detail smaller than a cell comes from a pattern placed on the water's own coordinates, in two sets that take turns every .8 s before they stretch. **Measured:** the pattern on the same bit of water is .78 alike after 1/24 s. Before, .60. By chance, .01.
- **Nothing finer than the cells.** Details of 3 to 6 cm in cells of 2.5 cm shimmer. Leave finer grain to the shader.
- Streaks lie along the path of the water as seen from the wave, not from the sea bed.
- The white fades between 1.5 m and .45 m from the lens, or it fills the frame with grey.
- An end to every sheet. One without a top filled the air above and went black.
- **Close to the lens, single bubbles.** Within a few metres a cloud alone looks like ice or meringue, however fine its shapes. What cured it: the cloud made thinner, and separate points .8 to 3.2 mm in radius over it, dense in the bright tufts, thin in the gaps, some loose outside the edge. Each bubble is fixed in the water's own coordinates, and its size, never its presence, follows the share of white at its place, so nothing pops.
- **An outline that runs out.** A white that is full to its last cell reads as a closed shell. Let the density rise over at least 25 cm behind the outline, tear that edge, and let the far side of the roll dissolve into the haze over about 2 m.
- **Fade every grid before its box ends.** White that reaches the side of its grid is cut off dead straight. It looks like a pane of glass in the water.

`white_water_material()` takes a `density` grid from any solver. It needs about 36 volume bounces, because white water swallows almost nothing and all its brightness is bounced light.

## The trail behind a board

![Parts of a bubble trail](../assets/charts/bubble-trail.svg)

What a real one looks like, watched in the clips in REFERENCES.md:

- It starts on the tail edge, and at the trailing edge and tip of each fin, with no gap. Each strand has its own place and strength there: some are clear at once, some come in a little later. They are thin at first and widen behind.
- It lies in the skin of the water, and it stays where the water is. The board leaves; the trail does not follow.
- As a whole it is nearly straight, slightly arched, and longer than three boards. Its strands are not: after about half a board they wander, cross and part.
- Two pale edges, one brighter. Between them a darker stripe with a few thin, wavy, dark threads.
- Fine grain, not separate balls. It gets wider, softer and thinner with age.

How it is built:

1. For each age, find where the water that touched the tail then is **now**. `follow()` goes along the water's own speed, evened out over about 20 cm. On a sea made of labels, look the labels up, as `render_demo.py` does.
2. Smooth that line. A dent in the water right behind the board would put a kink in every strand. Its first point lies **on** the tail edge, at the depth of the hull's lower edge, and it leaves level.
3. `trail()` numbers the bubbles from the start of the film and puts each in a strand with its own depth. A flat band disappears when it is seen edge on.
4. The brightest part is the air each fin tip pulls down. It hangs at the depth of the tip, with a gap up to the surface. A fin stands ahead of the tail, so give `trail()` how far: `(side, depth, tip, root)`. Its bubbles then start at the fin and not behind the board.
5. Each strand gets its own start (`begin`) and, from about half a board on, its own way (`free`, `loose`).
6. `folds()` moves the water mesh itself: a thin fold for each fin, 7 to 23 mm wide and about 11 mm deep, and a broad furrow of 12 mm. Without these the trail is laid on the water and not in it. The mesh needs cells of about 5 mm there.

Bubbles have a middle radius of .62 mm and are drawn four fifths translucent, one fifth white. Several million are alive at once before thinning.

**A fault to look for: the trail hangs behind the board with a straight, upright edge.** It had three causes at once. All strands faded in together over the first 7 cm. The line began a few centimetres behind the tail, because a bit of water does not lie at its label in a moving sea. The bubbles of the fins were started at the tail. `test_numbers.py` checks the first and the last, `test_water.py` the start in the demo scene. In a scene of your own, measure where the first bubbles are against the real edges of the board.

`--bubbles .05` on the demo draws a twentieth of them, larger, for a quick look.

**Scope of the included test.** The simplified board example shows a bubble trail. For a turn, sample evaluated trailing edges at each birth time, advect the released air independently and test each tip for occlusion. Measure the sizes of bright specks in the decoded frames. The largest fraction of bright specks can dominate a subtle wake even when the median is small.

## Sand and sun rays

Sand here is two mixed colours and a bump, kept simple because the haze takes most of it. For sunlight on the sand and for rays, use one light map for both, as in `water-pool-sunlight`. In the wave scene it was tried and left out: it laid a veil over the white water and took 27 to 32 s a frame instead of 10 to 18.
