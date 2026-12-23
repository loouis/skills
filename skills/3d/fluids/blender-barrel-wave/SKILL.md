---
name: blender-barrel-wave
description: Make a barrelling (plunging, tubing) ocean wave that really breaks and keeps moving - a small water solver for the lip, landing and trapped tube, one crash laid out along the crest so it peels, a tube opened wide enough to ride in, points carried by the water, a rider's line, one film clock, and a camera at the waterline that goes under and comes up. Use for surf barrels, reef breaks, tube rides and any shot of a wave curling over, as a still or a film, and whenever a wave looks like a frozen sculpture, slides, boils, throws a second hollow arch, or closes too soon to surf; use blender-ocean-water for the look of the water, foam, spray, underwater light and drops on the lens, and evaluate the shape, the motion and the look separately.
---

# Barrel Wave

A barrel is not a shape that is modelled. It is water that is drawn off a reef, sucked up a wall, thrown over and dropped. So let a solver throw it, then lay that one crash out along the crest and film it from its own frame of reference.

The solver is one C++ file with no dependencies. The helpers need Python with numpy and scipy (Pillow for pictures). Blender comes last. This skill ends at a moving water surface, the places of things in it and the camera; colour, foam, spray, mist and wet glass are in [blender-ocean-water](../blender-ocean-water/SKILL.md).

## Pick the relevant workflow

- **Understanding or judging a barrel**: read [how a barrel works](references/how-a-barrel-works.md) for the stages, the flow round the tube, the landing, the foam ball and the spit, and real sizes to compare with.
- **Making or changing the wave**: read [the simulation](references/simulation.md) for the settings and what each does, the two-stage run, laying the crash out, opening the tube, following the water, checks, file formats and running costs.
- **Filming it**: read [motion and camera](references/motion-and-camera.md) for the clock, sea metres against riding metres, the rider's line, the camera at the waterline and building every frame from its own moment.
- **Something looks wrong**: read [mistakes](references/mistakes.md) first. It lists what failed, how it looked and what cured it, and what is still not solved.

## Try it

From the skill folder:

```sh
python3 scripts/test_package.py                                   # compiles, runs a tiny wave, tries every helper; half a minute, longer on a busy machine
python3 scripts/run_wave.py /tmp/barrel/run --dx 0.12 --crest 1.92 --end 4.2
python3 scripts/wave_frames.py stats /tmp/barrel/run              # when does the tube close, how big is it
python3 scripts/peel.py /tmp/barrel/run /tmp/barrel/field.npz --opened --from -16 --to 16
python3 scripts/quick_look.py /tmp/barrel/field.npz /tmp/barrel/look.jpg
```

That took three to five minutes on a ten-core laptop that was busy with renders. The wave for a finished film was made with 6 cm cells and 3.84 m of crest (the defaults of `run_wave.py`): about 27 minutes and several gigabytes.

## Make a shot

1. **Watch real waves first**, at the speed the film will have. Write down what the lip, landing, tube and sea do. Where the solver and the footage differ, the footage wins.
2. **Choose the wave on thin slices** (`run_wave.py --slice`, two minutes each). Start from the defaults and change one setting at a time: [what each setting does](assets/charts/settings-and-results.svg). The dip ahead of the swell (`A`, `S`) matters most.
3. **Run it once in full**, then keep it. A rerun is never the same drop for drop after the lip breaks.
4. **Lay it out** with `peel.py`: a place y metres along the crest shows the crash y / V seconds younger. This also takes away the solver's false second hollow. Add `--opened` when somebody rides in it.
5. **Fix the clock** before anything else is placed: n = 0 is the landing at y = 0. Put every conversion through `film_clock.py`.
6. **Build each film frame from its own moment**: `peel.py --t` with `t = n / 80`, then white water, rider and camera for the same n, then one scene. Never bend or slide one mesh.
7. **Fix the texture to the water.** `wave_to_blender.py --run` stores for every point where its water came from (`origin`). Drive ripples, streaks and foam from that.
8. **Check motion before beauty.** Play a small, rough clip. Run `slide_check.py` on it: near sea stays put, lip and landing water move alike.

## Defaults

| What | Value | Where from |
| --- | --- | --- |
| Wave | swell 3.4 m, dip 1.2 m deep 18 m ahead, reef rising 0.6 to 1.8 m of water | chosen from the runs |
| Lands | 2.8 s after the start; tube then 2.2 m wide, 2.7 m high | measured in the runs |
| Speed | 6.5 m/s to the shore; 7 m/s along the crest | first measured, second chosen |
| Opened tube | 1.5 to the shore, 1.15 up, 1.4 along the crest, open to 8.5 m behind the landing: 3.2 × 2.9 m, wave 9.7 and 9.8 m/s | chosen, against real barrels |
| Film | 24 pictures a second, 80 a simulated second: about three times slower than life | chosen |
| Camera | 20 to 40 cm above the water, about 24 mm | read from real takes |

## Guardrails

- Riding metres travel with the wave, sea metres stay in the water. Name the frame of reference in every file. Mixing them is the most expensive mistake here, and it looks like bad foam, not like a wrong number.
- White water is made separately and buries the whole line where the lip meets the sea. A clear, glassy join there is wrong.
- On Apple chips, do not set `light_linking.blocker_collection` with Cycles on Metal: renders hung forever. `receiver_collection` was fine.
- On a shared computer start heavy jobs through `guarded_run.py`: one at a time, and a job that does nothing for 70 seconds is stopped.
- Real footage is for looking and measuring. Never put its pixels in the scene or in anything you publish.
- Say who judged a result. Scores by the maker or by a script are not approval.

## Checks

- **Shape**: `wave_frames.py stats` and `sheet`; compare with [the stages](assets/charts/wave-stages.svg). The lip lands as one curtain, the tube is round enough to ride in, nothing hollow stands ahead of the lip.
- **Motion**: `slide_check.py`; in the tube, small patches of one frame must be found again in the next, moved up the wall, over the roof and down the lip.
- **Water carried along**: `carry.py RUN` prints how far an address slips between two frames.
- **Against real waves**: compare part by part (wall, roof, lip, landing, tube, sea, movement) at film speed. The weakest part is the score.

## Honest limits

- The simulated tube stands too upright: its long axis leans about 65 degrees at landing where lidar of real waves gives about 40. Opening it brings that to about 40, but it stays rounder than the real ones. It is also empty: the foam ball has to be added. A second hollow grows about half a second after landing and is cut away, not cured.
- The speeds and pushes in the charts are this solver's. They were not compared with a measured wave.
- The film timing in the charts is a plan made after a review. The whole film had not been rendered and approved when this was written.
- Tested on one Apple laptop: Python 3.9, Apple clang, Blender 5.3. The solver uses only standard C++, but other compilers and systems were not tried.
