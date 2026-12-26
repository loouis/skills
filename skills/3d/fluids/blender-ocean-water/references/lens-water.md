# Water on the lens

A camera that goes under and comes up again has to get wet. It is not a wipe, a blur or a ripple effect laid over a cut. It is water in front of glass, and it takes well under a second.

![The order of things on the lens](../assets/charts/lens-water.svg)

## What happens, read off real takes

One picture is 1/30 s in the take with the best view, so nothing here is finer than .03 s.

**Going in**

1. About a quarter of a second before, foam and a lump of water rise up the glass.
2. The light falls by a third within one picture. There is no flash.
3. The view swings, up to 4 degrees between two pictures, because the camera is pushed.
4. The light comes back over about .8 s, as the exposure catches up and the bubbles leave the glass.

**Coming out**, a quarter of a second in all for the worst of it:

1. Two pictures of streaks and folds.
2. Three of strong bending, in which you can hardly tell what you see.
3. Three or four of soft blur.
4. Two or three with a last dark rope of water sliding off.
5. Then clear, with some tall soft drops for up to half a second.

The picture starts a third too bright and settles in half a second. The view sinks about 10 degrees.

**The drops** are about 3% of the picture wide and 10 to 13% tall, pale at the top and dark below, because each one shows the scene upside down. Their edges are soft. They run down, faster and faster, and thin out. There is no sparkle and no hard ring.

Being hit by white water is a different event: milky, uneven, slower to clear. Do not mix the two.

**Single drops from a burst of spray**, on a lens that is otherwise dry, need less. A drop of 6 mm on the glass came out 85 points wide in a 1280 picture, grey, with a hard rim: a pebble. At 3 to 4 mm, seen through 0.3 of the real lens opening instead of 0.2, it is a small soft smear, and a ring of picture round it goes soft with it. That passed for water. Checked in one still.

## Measure it by size

A single frame of the crossing is hard to judge by eye, because the real one is nearly unreadable too. This helps: scale the picture to 480 points wide, take grey values 0 to 255, split them with blurs of 2, 5, 12, 30 and 90 points, and note the spread of each band.

| | 2 | 5 | 12 | 30 | 90 | Large to small | Stretched |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Edge climbs, half covered | 3 to 5 | 4 to 6 | 5 to 10 | 6 to 13 | 10 to 17 | 1.7 to 1.8 | 1.0 to 1.2 |
| Covered and smeared, milky | 2 to 3 | 2 to 5 | 3 to 9 | 4 to 10 | 8 to 16 | 1.8 to 2.3 | 1.2 to 1.5 |
| A clear window opens | 3 to 4 | 3 to 6 | 4 to 10 | 7 to 11 | 14 to 15 | 1.7 to 2.9 | 1.2 to 1.4 |
| Ours when it looked like popcorn | 9.6 | 11.1 | 7.7 | 6.0 | 10.3 | .86 | 1.07 |

Measured on seven frames of two takes. "Large to small" is the last two bands over bands 5 and 12. "Stretched" is the pull along the flow, 1 meaning none.

- **Real water at the lens is mostly large shapes**: one side bright, one side dark, smeared along the flow. If small and middle shapes win, there are bubbles or foam drawn sharp within about a metre of the glass. Leave them out, or blur them as far as that lens would.
- Small sharp bubbles belong only inside the clear window, once it opens.
- Drops that fly at the camera earlier in the shot can stay on the glass and be the first water the sheet joins. Eight in a two-second shot were enough, 3 to 8 mm before they spread.

## Two ways to make it, for two moments

**While the sea still crosses the glass: render it.** Put a glass dome of about 12 cm radius round the camera, with the lens 5 to 7 cm behind its front. For each point of the dome, know whether it is wet. Only the wet part bends light. While fully under, move the lens to the middle of the dome, where it bends nothing. The waterline is then the real surface of the real sea, and the lump in front of the lens is the sea too.

**Once the whole glass is above the sea: `scripts/lens_water.py`.** It works on finished pictures, so it is quick to tune:

```sh
python3 scripts/lens_water.py in.png out.png --age .10 --margin .12
```

It lays a film of water on the glass, takes its slope, bends each ray by the law of refraction, and looks up where that ray lands in the picture. It does this for many points of the lens opening. That is why it is soft in the right way and why drops are upside down without anybody drawing them so.

- `--age` is seconds since the lens came free. Give each frame its own.
- `--margin .12`: render the picture 12% wider on each side. Thick water at the edge looks outside the frame, and without a margin the edge is smeared.
- `--fstop`: a small opening (f/16 to f/22) shows the water on the glass, a wide one (f/2.8) melts it. **By eye:** about f/2.8 going in and f/16 to f/22 coming out worked best. Change it while the camera is under.
- `--focus`: metres to the subject.

It changes only what the water does. The settling light, the swing of the view and the shake are yours to key.

## Movement and blur

- First inspect individual moments without motion blur. If the creative brief calls for shutter integration, sample the moving water at real subframes and compare against the sharp test.
- The water on the glass moves by itself. If it moves with the picture, it becomes a sticker.
- Move the camera like a camera in somebody's hands. A crossing with a perfectly smooth path looks like a website transition, however good the water is.

## What was tried and dropped

- A flat, two-dimensional water simulation used to push the picture about. It looked like a transition between two slides.
- A tank and dome with finished pictures behind them. The light never matched on both sides of the line.
- Drops with a rim. Every one had a hard ring round it; the thickness has to run out to nothing.
- Noise straight from a grid in the film of water. The square pattern shows through the blur, so it is turned and bent first.

For a real split shot, see the optional `blender-waterline-camera` skill. This local `lens_water.py` is a post-emergence approximation. It assumes a single input plate with overscan and cannot reveal surfaces hidden in that plate.
