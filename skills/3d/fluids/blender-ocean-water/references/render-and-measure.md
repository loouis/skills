# Render settings, speed and measuring

## Settings

`render_settings(scene, look, view)` sets these. **Measured** in a full breaking-wave scene at 1920 x 1080 on one laptop graphics chip; trust the ratios more than the seconds.

![Three settings and what they changed](../assets/charts/render-settings.svg)

| Setting | Value | Why |
| --- | --- | --- |
| Samples, film from above | 12 to 32, threshold .1 | 44 s a frame instead of 69 at an even 32, and 32 looked like 96 after denoising |
| Samples, one still | 64 or more, threshold .02 | foam is the last thing to come clean |
| Samples, below | 36 to 48, threshold .02 | the haze needs them. With white water, 10 flickered after denoising |
| Limit on direct light | 25 | stops sun glints from blinking (29 down to 6) and costs nothing. At 6 the horizon goes dark |
| Limit on indirect light | 8 above, 6 below | |
| Volume bounces | 14 above, 36 below with white water; 6 above when the mist is thin | brightness of white water is bounced light. In our ride 6 looked the same as 14. Compare one frame before you lower it |
| Transmission, glossy | 16 and 8 above, 12 and 6 below | fewer saved only 4 to 5% |
| Path-traced caustics | off | noise; see `water-pool-sunlight` |
| Light tree | on above, off below | below, it can upset light linking. No clear gain in time either way |
| Motion blur | off | see below |
| View | AgX High Contrast, exposure -.9 | the look files are tuned to it |

**Motion blur.** Off for all of this. The first render with it made Cycles compile new graphics code for minutes, which looks like a crash and blocks everything else on the machine. It also hides exactly what you need to judge. If a crossing needs blur, average a few moments yourself.

**Never use a shadow-blocker set on a light** (`light_linking.blocker_collection`) with Metal. On the machine this was made on the render never came back. Receiver sets are fine.

**The closure warning.** Clear water with a body prints `Maximum number of closures exceeded: 67 > 64`. It does so for a bare cube with a glass surface and absorption plus scattering, so it is not a fault in the material. We saw nothing wrong in the pictures.

## Fur, hair and other detail finer than a pixel

A furry character that is small in the frame comes out like smooth plastic: at 24 to 32 samples the denoiser takes the strands for noise and wipes them away. The guides do not save them, and a larger frame only half.

Render the whole frame as usual. Then render only the box round the character again, with many more samples, and lay it in with a soft edge of about 1% of the width. Scene, camera and denoiser stay the same, so nothing shifts.

**Measured** on one frame, character about 230 pixels high at 1920 wide. Strength of the finest detail on the coat, middle value:

| Frame width, samples in the box | Fine detail | Time for the box |
| --- | --- | --- |
| 1280, 24 | .9, plastic | 13 s |
| 1920, 32 | 1.9 | 18 s |
| 1920, 128 | 3.0, clearly fur | 38 s |
| 1920, 256, threshold .01 | 3.6 | 59 s |
| 1920, 512, threshold .005 | 4.1, single strands | 115 s |

Laying 20% of the unclean render over the clean one gives the same number, but that part is noise and changes in every frame.

### Fur seen through water and mist

Behind a mist volume, or through the film of water when the lens dips, the box above stops working. The noise of the volume is stronger than the light and shade between the hairs. In our dive the coat was smooth plastic at 192 samples and double size. Four renders with different seeds had 0 to 4 % of their finest shapes in common, so there was no fur in them to save.

Give the hairs a pass of their own:

1. Same scene, camera and moment, but only the character and what they stand on. Hide the water, the volumes and the bubbles. Add one lamp that skims the coat. Draw it at two to three times the size.
2. Take the fine structure only: the pass divided by the same pass blurred by about 6 points at 1280 wide, limited to .5 to 1.6, inside the character's outline.
3. Multiply it onto the finished picture. Do this before the water on the lens is laid over it, so drops and streaks still pass in front.
4. The main picture now only has to deliver smooth light on the character and gets by with few samples.

Check that two seeds of the pass agree (over 60 %). Fade the edge of the box over about 12 points, or its corners show as straight cuts beside the feet. Measured at 1280 wide, finest shapes on the coat: 1.2 before, 5 to 10 after, 15 in a clear view through air. Seen in one still so far, not yet in motion.

## Speed

- Keep Blender open and render many frames in one session with persistent data: 36 s a frame down to 21.
- Two Blenders side by side finished small pictures 18% sooner than one after the other. They need twice the memory, and with large pictures the gain goes, because one already keeps the chip busy.
- White water under the surface is what costs. Without it a frame takes seconds; with it filling the picture, minutes.
- Biased volumes were quick and turned the white into one glowing lump.
- Do not average neighbouring frames to hide noise: a third of the fine detail goes with it.
- Test looks at 480 or 640 wide. Judge foam and drops only at full size.
- Queue by memory, not only by number of jobs. Ours peaked at 9 to 13 GB for building a scene and 17 to 20 GB for rendering one. Let a job start only when its peak still fits, count what running jobs have not taken yet, and keep room for the next render, or a row of builds blocks it.
- Give every long run its own copy of the scripts, so an edit does not change a clip halfway. Copy the compiled files too: a frozen script that loaded a shared, older library gave us random foam in three frames.
- For frames with water on the lens, bake the white water to a grid first: 26 s down to 13, 23 down to 10.
- A fault in one part of a finished scene (too many points, a wrong colour) can often be put right when the scene is opened, before rendering. It saved us minutes of building per frame.
- **Look for the fixed price before you cut samples.** Water moving over the lens was averaged from 16 moments with one sample each. Every moment cost about 30 s to prepare and next to nothing to sample, so the frame took 17 minutes. In a test at half size, four moments with two samples each looked right and took about two minutes.
- Order the frames by what can be judged first: every eighth, then every fourth, then every second, then the rest. A fault shows after a few frames, and a rough film exists early.
- Measure the light of the whole picture and of six regions frame by frame, and compare each with the mean of its two neighbours. A frame made with older files stood out at once (8 levels darker, all others within 3).
- For a long film, save each frame as it is finished, make the run able to start again where it stopped, and watch for a render that does no work.
- Check each finished frame for raw noise by machine before it goes into the film. In our case a share of 3% separated a spoiled frame (11.6%) from 59 good ones (.9% at most). Real spray is close to noise, so set the limit on your own good frames.
- Building scenes may not take the memory the next render needs. With several finished scenes waiting, build one at a time or none.

## Measuring colour

```sh
python3 scripts/measure.py colour frame.png --patch wall=.30,.25,.45,.45 --patch sea=.05,.80,.30,.95 --target targets.json --side tropical
```

`targets.json` is yours: `{"tropical": {"wall": [70, 158, 168]}}`.

- Choose patches of plain water in the target and the same places in yours. No foam, no glints.
- Read the middle colour, the darkest tenth and the brightest tenth. The darkest tenth shows ink and milk before the middle does.
- `fine` is the strongest small light and dark: the picture minus its own blur. It tells you if ripples are too strong.
- Numbers show the direction to go in. Stop when the eye agrees, not when the numbers match.

## Measuring movement

```sh
python3 scripts/measure.py motion frame_0101.png frame_0102.png
```

It cuts small pieces out of one frame and looks for them in the next. Water that carries its pattern keeps most pieces. A pattern made new in each frame keeps hardly any.

- Only compare neighbouring frames at film speed. Over a larger step even perfect water fails.
- Compare two versions with the same patches and size. There is no pass mark that works for every shot.
- **Measured** in our film from one frame to the next, as likeness of the pattern: drops thrown from the tube .80 to .90, off the board .83 to .96, off the crest .81 to .93.

## Then look

Put your frame next to the reference at the same size and look for the first thing that is wrong. Watch the clip at full speed, then frame by frame. Have somebody else mark it who did not make it. Marks in this package are from such a critic working for us; they are not a client's approval.

## Validation and limits

- `scripts/test_numbers.py`: plain Python. Checks the water's speed against a wave with a known answer, that bubbles last from frame to frame, ride with the water and start on the tail edge and at the fins without a gap or an upright edge, that the lens clears, and that the measuring tools find what was put there.
- `scripts/test_water.py`: background Blender, no graphics chip. Builds every material, a sea in both looks, a lip and a trail, and renders four stamps.
- Made and tested with Blender 5.3 on one Mac with Apple silicon. Other versions and other graphics chips are not tested.
- The scripts are a cleaned, shorter version of what made our film. They were checked on the demo, not by rendering the film again.
- The deep look comes from our earlier, dark version of the film. In this package it was only checked with a stamp of 96 x 54.
- Not included: the solver for the breaking wave (see `blender-barrel-wave`), the solver for white water under the wave, spray generators, and the dome for a lens that is half under.
