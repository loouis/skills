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

- Average 3 to 10 moments within each frame's shutter during the crossing. Use a short shutter, about .15 of a frame, and .5 while the water hits.
- The water on the glass moves by itself. If it moves with the picture, it becomes a sticker.
- Move the camera like a camera in somebody's hands. A crossing with a perfectly smooth path looks like a website transition, however good the water is.

## What was tried and dropped

- A flat, two-dimensional water simulation used to push the picture about. It looked like a transition between two slides.
- A tank and dome with finished pictures behind them. The light never matched on both sides of the line.
- Drops with a rim. Every one had a hard ring round it; the thickness has to run out to nothing.
- Noise straight from a grid in the film of water. The square pattern shows through the blur, so it is turned and bent first.

Our critic gave going in 9.2 and coming out 9 out of 10, against the clips. Not approved. `lens_water.py` is a shorter version of the step used there, with its thicknesses and timing; it has no moments and no moving camera.
