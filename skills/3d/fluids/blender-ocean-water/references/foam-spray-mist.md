# Foam, spray and mist

White water is not one thing. Seen from above it comes in six kinds, and each needs its own method.

| Kind | What it is | How it is made |
| --- | --- | --- |
| Lace | old foam lying on the sea | in the surface shader, `lace()` |
| Torn rim | the lip coming apart | in the lip shader, `thrown_sheet()` |
| Threads and drops | water thrown off the lip | point cloud |
| White water at the foot | churned water piling up | point cloud, or a dense volume |
| Spray | fast drops, metres wide | point cloud |
| Mist | drops too small to see | thin volume |

## Lace on the sea

- Broken threads round clear holes, from four sizes of cells pushed about by noise. Straight cell edges look like a net or cracked mud.
- Old foam lies in patches some metres long with clear water between them. `lace_old` sets how much.
- New foam (`fresh`) grows out of the threads that are already there. A new white area that ignores them looks like paint.
- None on the steep, smooth wall. `open` keeps it off.
- It has a height of its own (a bump of 2 cm), so the sun gives it a shadow side.

## Threads and drops of the lip

**The rule that decides whether it looks alive: a drop may only read numbers it keeps for ever.** Give each drop a whole number, hash it, and take everything random from that: size, place in the sheet, moment of leaving. If anything is drawn from the frame or from a changing list, drops blink.

- **Measured:** in one version 31% of the drops vanished from one frame to the next. With numbers that stay, 8.6%.
- Each drop belongs to a fixed spot of water in the lip. It leaves with the water's own speed and then falls.
- Drops leave in clumps of about 14, and most of a clump is drawn as a short, bent thread. Loose, even dots look like snow.
- Fingers grow out of the edge and stay rooted to it, with a few thinner strands beside them.
- Radii from .7 to 4.2 mm. Many small ones and very few large ones.
- A drop shrinks over three or four frames before it goes.

`points()` makes the point cloud. Hundreds of thousands cost little. `drop_material()` is half white, half letting light through. Clear glass drops only belong within reach of the lens.

**Published** (an open-source ocean renderer, linked): spray falls into stages, from sheets to strands to drops to mist, and each stage slows down in the air at its own pace. Large drops take about 3 s to take on the speed of the air, mist about a third of a second.

## White water at the foot

- It rests on the real surface under each spot. White water floating a hand above the sea is visible at once.
- Its outline is lumpy in several sizes at once, like a cauliflower. One size looks like cotton wool.
- **By eye:** about seven tenths of its drops as fine grain on the lumps, three tenths thrown into the air above it.
- As a volume it needs a density that is high enough to throw a shadow on itself, and many bounces. See [the white water notes](under-water.md#white-water-seen-from-below).

## Spray

- It has a direction. It comes off an edge, all at the speed of that edge, and then bends back in the wind.
- Off the crest it is one band clinging to the edge and leaning back. As separate plumes it looked like a row of chimneys.
- Out of the tube it is one round front, then a slope of mist. It needs drops and a soft body together: [the blast out of the tube](spray-out-of-the-tube.md).
- The drops carry the look, not the haze round them. About 750,000 drops in strings did what no amount of haze could.

## Mist

Mist has no surface. Everything that gives it one makes it look like something else.

- It thins out over about 3 m. A cloud with an edge looks like whipped cream or plaster.
- Keep it thin close to the camera: at most about 1.3 a metre. **Measured:** an even 1.5 to 3 a metre hid 82% of what lay 5 m away, and the picture went flat.
- Leave long gaps in it, along the way the air moves.
- Light it from behind. **Measured** against three real pictures: mist had .34, .57 and .67 of the brightness of a sunlit lip. Ours had .56.
- Too much of it over sharp water looks like frosted glass. If the haze is what you notice, halve it.

## Clear air round the lens

A 1 cm drop half a metre from a virtual lens is drawn as a perfect glass ball. A cloud there is a pale wall. A real lens turns both into almost nothing.

`clear_lens()` shrinks close drops so that none is drawn with a radius over about 2.3 points of a picture 640 wide, and removes those nearer than 25 cm. `clear_cloud()` empties a density grid within .8 m of the lens and leaves it whole from 2.4 m. Both depend on distance only, so nothing pops.

## Where this stands

Our critic gave lace, lip, mist and spray off the board 9 or more out of 10 next to footage. The weak spot is white water at the foot when the camera comes close: good in a still, but in motion the sheet still boils (movement 7.5). All of this was judged by us and not approved by a client.
