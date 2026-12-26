# Motion and camera

## One clock

![The film on one clock](../assets/charts/film-clock.svg)

- Film frame `n`; n = 0 is the moment the lip lands at y = 0.
- The chart starts at frame −60. Playback time from the first picture is `(n + 60) / 24` seconds.
- Solver time relative to impact is `n / 80` seconds. Each second on screen advances the simulation by 0.30 seconds. This is a playback choice. For exact 3× slow motion at 24 fps choose 72 frames per simulated second everywhere, then regenerate every dependent pass.
- Every file carries its frame number. A missing frame is reported by name and never filled with its neighbour.

The numbers are choices. The rule is that wave, white water, rider and camera all read the same `n`. `scripts/film_clock.py` is the only place where they are converted.

The timing in the chart came out of a review: the camera has to be under water before the rider reaches it, so that the ride and the barrel are seen from below. It is a plan, not a finished and approved film.

## Three sets of places

![Sea metres and riding metres](../assets/charts/coordinates.svg)

| Frame of reference | Stands still in it | Use it for |
| --- | --- | --- |
| **Riding metres**: x from the wall, y along the crest from the landing, z up | tube, lip, landing | rider, camera path, white water of the landing, foam ball |
| **Sea metres** | the water that is not caught by the wave, the reef | ripples, foam lace, bubbles left behind, a boat |
| **Scene metres**: riding in x, sea in y | | Blender, because the wave then moves along one axis only |

They agree at n = 0. In film frame n the wave has run 0.121 n metres to the shore and 0.1225 n along the crest. Something that floats therefore slides through the riding frame by that much, backwards.

How it goes wrong, all of it from this project:

- One script saved white water in sea metres and another read it as riding metres. The white water covered the tube and slid back 12 cm a frame. It looked like boiling, and a day went into the wrong cure.
- The open sea was dragged along by 4 cm a frame. It looked like a treadmill.
- A test used the wave's speed from before the tube was opened (6.45 instead of 9.68) and passed a wrong picture.

So: work things out in riding metres, write the frame of reference into the file, and run the check on a small clip:

```sh
python3 scripts/slide_check.py FRAMES --zone sea=0.06,0.70,0.47,0.97 --zone lip=0.39,0.11,0.75,0.39 --zone landing=0.30,0.40,0.60,0.62
```

In this 640 px floating view the near surface barely moved and the lip and landing moved about 6–9 px per frame. A tracking camera or wind can give different numbers. Compare a second view held still in sea coordinates before changing the clock. If the crest advances there and stays centred in the shot, let the tracking camera lag. If it stalls in both views, check the timed mesh and the water coordinates first.

Use zero-padded frame numbers. Positive shifts go right and down. Track textured crops at least 40 px across and high for the default search radius of 16 px. The largest accepted shift on either axis is 15 px. For larger movements, increase `--radius` and use at least `2 × radius + 8` pixels per side. Flat crops, uncertain peaks, weak matches (default correlation below 0.35) and out-of-range peaks are unmeasured. Change the crop or sampling interval. Periodic patterns and changing foam can fool a correlation peak. Verify the same feature by eye.

## The speeds

![Speeds in the scene](../assets/charts/speeds.svg)

## Every frame from its own moment

A wave that is bent, scaled or slid between two shapes is noticed. So is a still with a camera move over it. For each n:

1. Lay out the wave (`peel.py --t`), finer near the camera. These fields are large and slow, so make them ahead of time.
2. Make the white water, mist and spray from that field.
3. Build one scene: surface, white water, rider, camera, light. One scene per process; a second scene in the same Blender crashed more than once.
4. Render, look, and only then delete the field.

In the riding frame the wave hardly changes shape. What moves is the water that streams through it and the uneven crest, so all life comes from texture and white water that travel at the right speed. Inside the tube, compare two neighbouring frames: small patches must be found again, moved up the wall, over the roof and down the lip. When a veil of mist was too even, no patch could be found and the tube seemed to stop turning.

For motion blur, average 3 to 10 moments within the exposure. Blender's own motion blur blocked the graphics chip in this scene.

## The rider's line

`scripts/ride_path.py` needs two choices: how far from the wall, and how fast along the crest. The rest follows from the water.

```sh
python3 scripts/ride_path.py field.npz ride.json --run RUN --view-yaw 14
```

- **The nose points along the track over the moving water**, not along the path in the picture. The water comes at the board at 13 to 19 m/s here.
- Height and slope come from a plane fitted to the water under the whole board. A fixed depth put one foot under water in the tube.
- The real board is curved. A flat plane left its nose 13 cm in the air. Fit the measured underside to the water, touching from the back foot to a few centimetres behind the tip.
- The body leads. The rider turns about two frames early, leans against their own acceleration, and the board answers three to seven frames after the shoulders.
- Move like a person, not like a pendulum: a few decisions (rise, sink, stand up), each settling like a weight on a spring. A regular swing every 10 to 13 frames looked mechanical.
- Limits that looked calm: turn below 1.1 degrees a frame, height below 1 cm a frame.
- On leaving the tube the rider is ahead of the landing point; inside it they are behind.

**Which way is the board pointing?** Seen from the front, a board that comes straight at a low camera shows only its raised tip, and people read it as pointing backwards. Turn the nose 24 to 35 degrees off the lens, away from the wall. That showed 46 to 66 percent of the board's length instead of 35 to 44, and the direction read at once. More turn looks like sliding sideways.

## The camera at the waterline

Read from uncut real takes by surf photographers (30 pictures a second; links and times in [REFERENCES.md](../REFERENCES.md)):

- The lens floats 20 to 40 cm above the water, wide (about 24 mm).
- The hands never rest: a slow drift of about half a degree a picture, and a tremble a third as large.
- From there the sea in front hides the foot of the wave, and nearby lumps of water stand up in the foreground, out of focus.

### Going under

1. A lump of dark water rises in front of the lens and swallows it. The camera does not dive.
2. A quarter of a second before, a beaded edge of foam is near the glass.
3. The light drops by a third within one picture, and comes back over about 0.8 s.
4. No white flash, no milk, few bubbles. The view opens again underneath.
5. The view then swings by up to 4 degrees a picture, like a head in the water.

### Coming up

1. The surface tears open at the top of the picture, and the last of the sheet runs down in ropes.
2. Then strong bending for about three pictures, blur for three or four, soft for two or three, clear after a quarter of a second.
3. The picture is a third too bright at first and settles in half a second.
4. The view sinks about 10 degrees and comes back by one.

Real crossings take 0.1 to 0.15 s. At this film's speed, stretched a little, that is 12 to 14 frames.

What does not work: two finished pictures with a wipe of water between them. It reads as a website transition. Use one scene, one camera and one take, and let the water in the scene do the covering.

**Lens opening.** Going in wants a wide opening (about f/2.8) for a soft foreground. Drops on the glass only show at a small one (f/16 to f/22). Change it while the camera is under water.

The water on the glass itself (sheet, ropes, drops, bending) is in [blender-ocean-water](../../blender-ocean-water/SKILL.md).

### Following the rider

- Aim a little late, with a limited turning speed. A camera that is always exactly on the subject feels computed.
- Under water, aim at where the rider appears through the surface, not at where they are. Bending at the surface moves them.
- Let them pass close: overhead, about half a metre away, within a few frames.

## Rendering without losing the machine

- One render at a time. `guarded_run.py --lock FILE -- COMMAND` queues jobs and stops one that does nothing for 70 seconds (exit code 124). Look at what is in such a scene before starting it again.
- **Do not set `light_linking.blocker_collection` with Cycles on Metal.** Renders waited forever. It probably also froze the whole display once; that link is likely, not proven. `receiver_collection` was fine.
- Build at most four scenes at once on a ten-core laptop. With six writers the load reached 105 and everything got slower.
- A `.blend` with relative paths breaks silently when it is moved. Write files beside their target and move them into place only when nothing in them is relative.
- Sample limits: a cap of 25 on direct light stopped glints from blinking. Biased volumes are for previews only.
- Costs here: a scene 30 to 40 s to build, about 12 s to render at 960 × 540, 17 to 44 s at full size.
