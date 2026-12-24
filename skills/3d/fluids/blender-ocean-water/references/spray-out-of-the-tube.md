# The blast out of the tube

Air and spray shot out of a closing barrel, with a rider coming out of it. Two layers make it: millions of single drops, and one soft body of mist. Neither works alone.

## What footage shows

Seen in several clips, the main ones stepped through frame by frame.

1. **Birth.** A white knot low in the mouth. It grows into one round dome that fills the mouth from the lip down to the water. The outline is one line, not a crown of spikes.
2. **The front.** Bright core, thin see-through rim that takes the colour of the wave. The face ahead of it stays dark and clear.
3. **The slope.** Once the front has left the picture, the mist lies as a slope over the lip. A strip of clear, dark water runs along its foot.
4. **The rider.** First nothing, then the nose of the board, a dark smudge, a ghost, half a figure, a clear figure. In the clip slowed to our speed this takes about 40 frames. The mist still stands behind them when they are clear.

Brightness in one of the clips, 0 to 255: mist behind the rider about 180, face ahead and water in front about 75. The gap between the two is what makes it a blast. When everything is pale it is fog.

With the sun behind the wave the mist is grey and takes the colour of the water. It is white only where it rises over the lip into the sun.

## The drops

- Single points, one identity each for its whole life, carried by the same flow as the mist. In our shot four to ten million points at a time.
- Give drops ages. Young ones fly in streaks, old ones slow down, spread and fade. Drops that never fade pile up in front of the face, and the clear strip at its foot is lost.
- Cap the size of near ones, or a few turn into white coins.
- Loose drops alone read as snow or confetti, however many there are.

## The soft body

A density grid counted from the same flow, blurred, lit as a volume.

- **At the start it must be smaller and thinner than the cloud of drops**, so that torn strands stick out of it. Over the first dozen frames after the front leaves the picture it grows to full density. A full body from the first frame is a smooth white block, and that was turned down at once.
- **Draw the first front as a shape.** The cloud of flow points alone gave a fist lying on the water with a thumb above it. For the first dozen frames, blend in a nose instead: axis through the middle of the opening, farthest out at half its height, curved back towards the edges, position read from the front of the points (97th percentile). That leaves the dark gap under the nose that real ones have. Clip it to the inside of the tube, or mist pokes through the lip.
- Texture from the ratio of a fine blur to a wide one. Stretch the fine blur along the flight (about 2.6 times), so it shows streaks instead of lumps.
- Eat the rim away with the same texture.
- **Fix the reference density.** If each frame is scaled by its own densest place, the body flickers.
- **Move the large shape slowly.** After the front has gone, take it from the mean of about 13 neighbouring frames and keep the fine texture from the frame itself. Before that, a tongue of mist stood in front of the lip within three frames.
- Keep a clear strip low over the water ahead of the rider.

## Folds in the mist

A drifting spray body is never plain. Measured on phone footage of a blast at 640 pixels wide, the brightness spread by size of spot is about 1 (2 to 5 px), 1.8 (5 to 12), 3.2 (12 to 30) and 5 (30 to 70). A rendered volume had half of that, however lumpy its density was.

Two things do not work:

- **More or less density.** Along five metres of mist the lumps average out.
- **A darker scatter colour.** In Cycles a Volume Scatter colour only changes how much is scattered per channel. Thick mist turns white again whatever the colour. Test with a loud red: only the thin edges go red.

What works is a step after the render, in a few seconds and without the graphics chip:

1. Give every point of the flow a lane: smooth noise looked up by the place and the time it left the mouth, in three or four sizes (about 0.2 to 1 m).
2. Project the points through the shot camera, weighted by `exp(-2 * optical depth before the point)`, so that the first layer counts.
3. Add the same points from six pictures before to six after, with falling weight. Water rushing past a lens draws itself out into streaks. From one picture alone the folds boil: neighbours matched 0.4, with 13 pictures 0.9.
4. Bring each size to the measured strength, locally, and add it to the picture times the mist cover there. Around the rider count only the mist in front of them. Fade it out at the hard edge of the lip.

## The rider in it

- Give the mist between lens and rider its own clock, apart from the rest. Ours falls from 1.0 to .85 in 8 frames, to .48 in 7 more, to .18 in 6 more, then to nearly nothing.
- **Lamps on the rider have to follow the mist.** It swallows their light on the way in as well, so fur turns into a dark blue shape. We raised the lamps up to 2.8 times where the mist is densest and brought them back to 1 as it clears.
- Remove old drops before the rider is clear, or their face stays dotted. Ours keep half the drops in front of them at the ghost and a sixth when clear.
- Judge the coat only after its own fine pass is laid in. Without it fur in mist looks like felt.
- **Fur in mist wants a pass of its own.** Render the rider alone, without water or mist, and multiply only its fine structure onto the picture. That replaced a crop with many samples (135 s) by about 50 s, and it shows no grain from the mist. Make it weaker where the mist is thick: ours goes from 0 at the first ghost to .2, .45 and .66 as the rider clears. Limit it to the strands, or shoes and board get light spots.
- **A crop laid back into the picture must not bring its own brightness.** Ours was rendered with other sample settings, its mist came out thinner, and a straight upright seam stood beside the rider. Take only the fine part from the crop: `out = crop + blur(picture - crop, 16 px)`. Everything wider than 16 pixels then comes from the main picture. Check with stretched contrast.

## Seen from inside, with the rider leaving into it

The same blast from behind the rider looks different. In the footage we matched it is milky and calm for almost a second and covers the picture from the lip side with one slanting edge. Single drops show only at the very end, a few of them large and soft on the lens.

- **Fold the body, leave out the snow.** We first added torn strands and thousands of short streaks. It looked like driving through snow at night. What worked: soft round folds, a torn front edge, about one fifth of the drops, round, mostly low above the water and in front of the rider, and a handful of large soft ones over the last ten frames.
- **Thin mist has no colour of its own.** Over water it stays between white and the blue-green behind it. A warm tint spread evenly over the whole body turned brown at the thin edge, and pink and violet showed beside the rider. Let the tint grow with the cover and leave it out where the water still shows.
- **Fade the rider in every layer at once.** When only the colour faded, the fur's relief stayed and the body looked like plaster. The strands, the shading, the shoes and the board have to go together. What should be left last is a pale shape in the body's own colour with the hole still readable.
- **Soften the outline as the mist thickens**: at 1280 pixels wide about 1 pixel to begin with, 3 four frames later, 6 two frames after that. A constant sharp outline looks cut out with scissors. Let the folds of the mist run across the body with the same light and dark as beside it.
- **Drops in a bright body may only lighten.** Test every layer that adds grain or drops for points darker than their surroundings.

All of this can be laid on the finished picture without rendering again, if the depth of the mist, the outline of the rider and the camera are kept for each frame.

## Traps

| It looks like | Because | Cure |
| --- | --- | --- |
| A white block | smooth, dense body | thinner and smaller at the start, drops in front of it |
| Fog | mist everywhere, face and sea as pale as the core | give it a border, clear strip along the water |
| Snow | loose dots only | add the soft body |
| An even field of flakes on the dark wave beside the body | the loose spray is spread evenly | keep it in strands: noise by birth place and birth time, drop about four fifths of the points between them. Footage has clear dark water there. The closed body keeps all its drops |
| A zoom effect | seen from behind, the folds are stretched along the flight, so every line runs to the vanishing point | round, soft folds and one slanting edge; real mist from behind is milky and calm |
| Mist that looks brown or dirty | neutral grey next to turquoise water | in the shade give it the colour of the wave: red 14 to 18 levels below green, blue a little above. Neutral white only where the sun hits it |
| A plain sheet of white behind the rider | the volume averages its own lumps away | folds laid over the finished picture, see above |
| Blender crashes at the first sample | a Mix node in front of a volume shader (5.3) | Color Ramp or Math nodes instead |
| An explosion | drops fly ahead of the front all round | one round front; the body covers most of the spikes |
| A solid white patch at the shoe that no lamp or cloud explains | thousands of fine drops of the board's own trail bunched in one place | hide one group of objects at a time until it goes. A ray cast misses it, because rays pass through point clouds |
| Grey specks on the white | a drop with dense mist behind it stands in its shadow | leave out nearly all drops with an optical depth of about 1 or more behind them, small and large ones alike |
| A fist with a thumb | the first front is only the raw cloud of points | a drawn nose, blended out once it leaves the picture |
| One frame jumps | an old file was reused | compare file age with the script, and measure |

## Check it in motion

Two numbers find most faults before anything is rendered:

- **Step to the next frame**: mean difference between neighbouring sketches. Compare it with the mean of the steps before and after. Ours stayed under 1.3 times; the one reused file showed as 1.7.
- **Cover in a fixed window**, for example in front of the lip or low on the far side, frame by frame. Anything that goes from nothing to half in three frames will pop.

Then look at real renders at the birth, at the full slope, at the ghost and at the clear figure, each beside a frame of footage from the same moment.

## Where this stands

The person who asked for this called the drops better than all earlier tries, no more than that. The soft body had good marks from our own critic in stills (8.7 to 9.2 of 10) and has not been seen by them in motion yet.
