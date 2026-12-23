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

**Published:** light coming from the water at more than 48.6 degrees from straight up cannot leave. So you see the whole sky squeezed into a window about 97 degrees wide, and round it a perfect mirror of the deep.

What follows from it:

- Looking up steeply, you see sky. Looking along the surface, you see the reef and the blue mirrored. To show something white, such as a trail, keep the camera low so it stands against the mirror.
- **The colour of the bottom sets the colour of the mirror.** A dark surface from below is often cured by lighter sand, not by more light.
- Anything above the water disappears at flat angles. The part of a board that is not touching the water is gone. That is right, not a fault.
- Ripples count double from below, because the light bends twice as visibly. They are half as high here (`ripples` .504).
- **By eye:** long ripples combed in the direction of the flow look like hair from below. Keep them rounder than on top.
- `calm` lowers the ripples a little between the lens and the subject. Lower, never to nothing.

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

**Not finished.** Our critic gave the three versions of this trail in the film 5, 7 and 8.5 out of 10. What was wrong with the third: the dark stripe is too short, and from some angles the strands look like blunt, parallel hairs that do not touch the fin. The start and the wandering were rebuilt here after that, for exactly this reason. The new version was checked on one still, has no mark yet, was not seen in motion, and has not been approved.

## Sand and sun rays

Sand here is two mixed colours and a bump, kept simple because the haze takes most of it. For sunlight on the sand and for rays, use one light map for both, as in `water-pool-sunlight`. In the wave scene it was tried and left out: it laid a veil over the white water and took 27 to 32 s a frame instead of 10 to 18.
