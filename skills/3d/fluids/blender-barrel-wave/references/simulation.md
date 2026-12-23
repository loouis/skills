# The simulation

## What the solver does

`scripts/breaker.cpp` is a free-surface water solver: particles carry the water, a grid keeps it from being squeezed (the APIC method). A solitary swell with a dip ahead of it runs up a smooth reef. Everything after the first frame is computed: no lip, tube or splash is drawn by hand. Air caught under the lip travels on as bubbles, landed water can break into drops.

The tank is thin along the crest and repeats there. That is enough, because the peeling wave is laid out afterwards from one crash.

Start shape, with x towards the shore and still water at `d`:

```
height = H sech²(k (x − x0)) − A sech²(kt (x − x0 − S))        k = √(3H / 4d³), swell speed √(g (d + H))
```

## Run it

```sh
python3 scripts/run_wave.py /new/folder --slice --dx 0.12          # one thin slice, to choose settings
python3 scripts/run_wave.py /new/folder --dx 0.12 --crest 1.92     # a rough full wave
python3 scripts/run_wave.py /new/folder                            # 6 cm cells, 3.84 m of crest
python3 scripts/run_wave.py /new/folder --set H=3.0 slope=0.4      # another wave
```

A full run has two stages. The run-up is the same everywhere along the crest, so it is computed on a thin slice up to 1.4 s. Then the part where the wave breaks is cut out, repeated along the crest and made slightly uneven (`seedv=0.6`), which gives the lip its torn edge. Only this second stage is slow.

## What each setting does

![What each setting does to the tube](../assets/charts/settings-and-results.svg)

Thirteen thin runs, 12 cm cells, one setting changed at a time. "Closes" is the moment the lip shuts the tube. Sizes are width × height of the largest closed tube. "Open" is how long it stays larger than 2.5 m².

| Run | Closes | Largest tube | Open | Water ahead sinks | Read as |
| --- | --- | --- | --- | --- | --- |
| **H 3.4, A 1.2, S 18, slope 0.6, shelf 1.8** | 2.85 s | 2.9 × 2.5 m | 0.90 s | 1.2 m | the wave used here |
| A 0 (no dip) | never in 4.8 s | | | 0 | a hump that runs on |
| A 0.6 | 3.75 s | 2.3 × 1.9 m | 0.85 s | 0.3 m | small and high up |
| A 1.8 | 2.40 s | 3.0 × 2.2 m | 0.95 s | 2.0 m | strong, sits below sea level, the lip drips early |
| S 14 (dip close) | 2.50 s | 2.9 × 2.8 m | 0.75 s | 0.6 m | a slit at landing, opens a second later |
| S 23 (dip far) | 2.70 s | 2.0 × 2.0 m | 0.35 s | 1.7 m | flat, closes at once |
| H 2.6 | 2.90 s | 2.4 × 1.9 m | 0.80 s | 1.1 m | the same wave, smaller |
| H 3.0 | 2.85 s | 2.6 × 2.4 m | 0.85 s | 1.1 m | |
| H 3.8 | 2.80 s | 3.5 × 2.4 m | 0.95 s | 1.2 m | the same wave, bigger |
| slope 0.3 | 2.75 s | 2.9 × 2.4 m | 0.90 s | 0.9 m | thin and slanted at landing |
| slope 1.0 | 2.85 s | 3.0 × 2.0 m | 0.60 s | 1.3 m | wide and low |
| shelf 1.4 | 2.80 s | 3.1 × 2.5 m | 0.85 s | 1.2 m | little change |
| shelf 2.4 | 2.85 s | 2.8 × 2.2 m | 0.95 s | 1.1 m | little change |

In short: **the dip makes the barrel**, `H` sizes it, `slope` shapes it, `shelf` hardly matters between 1.4 and 2.4 m. At 12 cm a size can be off by a cell, so do not read more into small differences. With 8 cm cells the chosen wave closed at 2.80 s.

Other settings worth knowing (all are `key=value` for the solver, or `--set` for `run_wave.py`):

| Key | Meaning | Used |
| --- | --- | --- |
| `dx` | cell size. The lip is only one or two cells thick when it lands | 0.06 |
| `Ly` | metres along the crest | 3.84 |
| `x0`, `reef0`, `kt` | start of the swell, foot of the reef, sharpness of the dip | 18, 41, 0.16 |
| `cfl` | longer steps when higher. 1 was kept | 1 |
| `fps`, `tout`, `T` | frames written a second, first and last moment | 30, 1.8, 4.4 |
| `spray` | landed water that is thrown up breaks into drops | 1 |
| `shed` | how fast the falling lip loses drops, per second | 0.5 |
| `vel` | also save the water's speed in every cell. Needed for everything that follows the water, and to drive finer white water later | 1 |
| `path` | mean travel of the water since the start. Not good enough for texture | 0 |
| `flow` | a tagged share of the water, for studying the flow | 0, or 0.05 to 0.12 in studies |
| `tdump`, `load` | save and restart | by `run_wave.py` |

The first frame is always written, whatever `tout` says. The readers here skip it.

## Lay it out along the crest

`peel.py` fills a block of space: at y metres from the landing it shows the crash y / V seconds younger. y = 0 is always the landing, + is unbroken, − is broken. It also does five things that a plain copy misses:

- Slices of an uneven crest land at slightly different moments. Each is shifted by its own delay, so the lip comes down as one curtain.
- Between two saved frames it moves both with the wave before blending. Blending them where they stand smears a wave that moved several cells.
- The tank repeats every few metres, which the eye finds at once. The layout wanders back and forth inside one good stretch instead (`--use A B` chooses it).
- The lip is one or two cells thick when it lands. 1.4 cm is added to the water so that smoothing does not open holes in it.
- The solver's false second hollow ahead of the lip is taken away.

`--t` is film time. The wave keeps its shape in its own frame; what changes is which piece of the uneven crest stands where, because that is fixed to the sea.

## Open the tube

`open_tube.py` moves points and simulates nothing: 1.5 times wider towards the shore, 1.15 times taller, 1.4 times longer along the crest with the round part held open three times longer. A step along the crest is a step in time, so stretching y only slows down what the water does there. Nothing tears.

Everything that belongs to the wave must go through the same function: spray, bubbles, rider, the speeds. The opened wave runs 6.45 × 1.5 = 9.68 m/s to the shore and 7.0 × 1.4 = 9.8 m/s along the crest. `back()` finds the simulated water for a place in the scene.

Try a bigger swell first when you need a bigger tube; opening is for proportions the solver does not give.

## Follow the water

`carry.py` answers "where did this water come from?" by walking back through the saved speeds. That address is the right texture coordinate: ripples and foam are laid on the calm sea and the water drags them up the face and round the tube.

- The solver's own mean travel (`path=1`) jumped 1.6 cm from one frame to the next, in the worst tenth 6 cm. Fine texture flickers with that.
- Walking back through the speeds slipped 0.02 cm across the streaks and 0.14 cm along them on the wall. On the roof, the lip and the churned sea the worst tenth still slips 10 to 18 cm along the streaks.
- All frames must take their steps at the same moments. `carry.py` does.

## Into Blender

```sh
blender -b --factory-startup --python-exit-code 1 -P scripts/wave_to_blender.py -- field.npz wave.blend --run RUN --n 24
```

This makes the surface as one mesh with the vector attribute `origin`, in riding metres. Material, light and white water: [blender-ocean-water](../../blender-ocean-water/SKILL.md).

## Files

- `f####.bin`: 5 int32 (`nx ny nz bubbles drops`), 3 float32 (cell, time, 0), then half-floats `phi[nx][ny][nz]` (distance to the surface in cells, negative in water) and `air[nx][ny][nz]`, then the bubbles and drops.
- `v####.bin`: the same 32-byte head, then three half-floats per cell.
- `params.txt`: every setting, defaults included. `log.txt`: one line per frame.
- `wave_frames.py` reads all of it.

## Checks

```sh
python3 scripts/wave_frames.py stats RUN      # crest, dip, pull, rise, tube, air
python3 scripts/wave_frames.py sheet RUN OUT.png --every 4
python3 scripts/carry.py RUN
```

1. The water ahead sinks and moves seaward before the lip is thrown.
2. The tube closes once and stays larger than 2.5 m² for most of a second.
3. The lip lands as one curtain along the crest.
4. Compare runs from the landing on, and compare shapes. After the lip breaks, two runs differ drop by drop when anything at all changes, even the number of threads.
5. When testing causes, change one thing. Two changes at once twice led to the wrong culprit here.

## What it costs

Measured on a ten-core laptop that was busy with renders, so expect better.

| Run | Time | Disk |
| --- | --- | --- |
| Thin slice, 12 cm, 4.8 s | about 2 min with 4 threads | 0.2 GB |
| Thin slice, 8 cm, 5.4 s | 5 min | 0.7 GB |
| Full wave, 12 cm, 1.92 m of crest | 1 to 3 min | 0.4 GB |
| Full wave, 6 cm, 3.84 m of crest | 27 min | about 6 GB |
| One laid-out film frame at 2.2 cm near the camera | about 35 s | 0.34 GB |

Halving the cell size costs about 16 times the time. Below 6 cm was not needed: finer detail came from the texture that travels with the water and from separate white water.

## The charts

`scripts/collect_chart_data.py --runs FOLDER` repeats all fifteen thin runs and the rough full one and writes `assets/data`. `scripts/make_charts.py` draws `assets/charts` from that.
