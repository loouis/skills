# Mistakes, cures, and what is still open

Find the line that looks like your picture. "Cured" means it stopped showing in our own checks, not that somebody signed it off.

## The shape

| It looks like | Because | Cure |
| --- | --- | --- |
| A hump that never breaks | no dip ahead of the swell | `A=1.2`, `S=18` |
| A flat, letterbox tube | the dip is too far ahead (`S=23`), or the reef is too steep | bring the dip closer, `slope=0.6` |
| A tall, narrow tube nobody could surf | that is what the solver gives | `open_tube.py` |
| The tube shuts right behind the rider | it flattens within a few metres of the landing | hold the round part open (`hold`) |
| Holes or a zip along the lip | the lip is one or two cells thick, and slices land at different moments | `peel.py` evens the landing and adds 1.4 cm |
| A smeared, doubled lip | two saved frames were blended where they stood | move both with the wave first (`peel.py` does) |
| The same bump every few metres | the tank repeats | `--use A B`, or a longer crest |
| A smooth hollow arch ahead of the lip | see below | `peel.py` |

| The rim of the lip looks too perfect: one white band of the same thickness with a ruler edge | the edge follows one smooth line and is white all the way | see below |

### The rim that is too perfect

A real rim changes on its way down. At the crest it is thin, clear water with a few crumbs. Lower down it tears more and more: clumps from a fist to more than half a metre stand out at uneven distances, with gaps, bent strips and loose drops between them, then mist.

- **Bites**: move the edge itself with noise at several sizes at once (about 3 m, 1 m and 25 cm along the crest), growing from nothing at the crest. Let some stretches tear hard and others hardly at all.
- **Clumps**: raise round lumps in four sizes (about 8, 16, 32 and 65 cm apart). Give every cell its own size and leave a third of the cells empty.
- **Torn pieces**: loose strips just ahead of the edge, their sizes drawn from a power law, so many crumbs and few big lumps. Bent, ragged ribbons look like water; round heaps of drops look like polystyrene.
- **White**: uneven too, clear high up and broken lower down.
- **Fix all of it to the falling water**: use the moment that bit of the lip was thrown and its place along the crest as the coordinates. Then it falls with the water and does not crawl along the edge.

### A tube opened for the inside looks wrong from the outside

Leaning the walls outward and widening the tube ahead of the landing made a better view for the rider. Seen from the water in front, the same wave got worse. A viewer who compared the two pictures drew the difference in red: a corner in the lip, water falling straight down, and a lump on the crest.

Three numbers from the picture tell the two apart. They were taken 20 to 50 cm over the water with a 24 mm lens, the wave coming from the right:

| In the picture | Plain opening | Leaned and widened | Plain, crest stretched |
| --- | --- | --- | --- |
| Slant of the falling water, from the horizontal | 54 to 65 degrees | 85 to 90 | 56 to 64 |
| Line of the lip from the landing to the right | always rising, ever flatter | drops for a third of the way | always rising |
| Bulge of the top outline over a straight line, share of the wave's height | 31 % | 59 % | 33 % |

- **Outside view:** the plain opening in `open_tube.py`, no lean. If the lip sags on the far side, stretch the crest along y ahead of the landing (1.6 times, from about 1 m before the landing to 9 m ahead, fading in and out).
- **Inside view:** the leaned shape may stay.
- **Both in one take:** change from one to the other only while something covers the whole picture, such as the spit or the sheet of water on the lens.
- Draw the bare shape from the film's camera before any water is rendered. It takes seconds and shows all three faults.

The viewer approved the last shape as a bare drawing. Rendered with water it keeps the slant of the fall and the smooth crest.

### The false second hollow

![The false hollow and what removes it](../assets/charts/false-arch.svg)

After landing, the solver throws the water forward as a smooth sheet with a hollow under it. A viewer who knows waves spots it at once. Real landings show an opaque, lumpy burst there.

- Letting landed water break into drops (`spray=1`) was the first idea. A drop is counted as landed when it fell freely for more than 0.12 s, then met a push above 1.5 g near sea level at more than 2.5 m/s; once it is airborne again within 2.2 s, it breaks up within 0.06 s. It gives useful drops, but in the test shown here the hollow still grows, from about 0.6 s after landing.
- What removes it is `peel.py`: ahead of the lip's foot the water becomes one plain surface.
- The burst of white water is then made separately and covers that place.

The papers do describe a real second jet at this spot. It is torn water, not a clean arch.

## The movement

| It looks like | Because | Cure |
| --- | --- | --- |
| Boiling white water that slides backwards | sea metres read as riding metres | [one clock, named frames of reference](motion-and-camera.md#three-sets-of-places) |
| The sea runs like a treadmill | the open sea was moved with the wave | fix it in sea metres |
| A frozen sculpture with moving light | one mesh, or a pattern fixed to the scene | a new mesh for every frame, texture on `origin` |
| Ripples that flicker | texture on the mean travel of the water (`path`) | `carry.py` |
| Creases on the lip jump by 4 cm a frame | fixed to their place on the wave | fix them to the water: 0.3 to 0.5 cm a frame |
| The tube seems to stop turning | mist too even, or turned too slowly | torn rings with gaps, turned at the wall's speed, then look for patches in two neighbouring frames |
| The foam in the hollow is there, gone and back again | it was judged in a few stills. In our sketches its white covered 8% of the hollow at most moments and under 1% at two of them | a ring of torn threads round a dark middle, the same threads from frame to frame. Measure their share at every moment; ours now stays between 7 and 9% over thirty frames |
| A new pattern in every frame | the foam's front was made new each time | renew slowly, about 0.15 |
| The rider swings like a pendulum | a regular wave was used for the body | a few decisions, each settling like a weight on a spring |

## Where things meet

| It looks like | Because | Cure |
| --- | --- | --- |
| Glass joins the lip to the sea | clear water at the foot of the lip, between two heaps of white | one unbroken band of churned white along the whole landing, inside and outside |
| An empty pipe | the solver's tube has no loose water in it | add the foam ball: from 0.1 to 0.2 s after landing, full by 0.5 s |
| The board floats, or its nose has a notch | a flat plane was fitted, the board is curved | fit the board's real underside |
| The board is the wrong way round | it points straight at a low lens | turn the nose 24 to 35 degrees off the lens |
| From below, the board points the other way than above water | the camera dived on the shore side and looks back at the wall | stay on the side where the nose points the same way as before: inside the wave, a little ahead of the rider, looking out through the face |
| From below, the rider stands beside the board | the line of sight meets the surface too flat, and the water bends the picture | keep it under 45 degrees from upright to that surface, best 25 to 40 |
| A block of ice beside the landing | thin fog cut off by the wall of its own box, or white water draped over the lip | density 0 on all six faces of every volume; lay the white on the sea under the lip, not on the highest water |
| A smooth snow heap at the landing | the cloud is too dense. At 170 per metre it hides every drop inside it and draws one smooth skin, however rough its shape is | about 60 per metre with thin, sloping sides. The drops make the white, the cloud only fills in |
| A rubber ridge or arch in the white | the drops leave a gap in front of a plume, and its smooth, sunlit skin shows | tear the outer 14 cm of the cloud with a pattern of tufts, threads and crumbs (12, 5 and 2 cm), drawn out along the flight. Fix the pattern in the sea and let it drift outwards with the spray, or it flickers |
| A slate grey hole between two plumes | the view runs metres into a shaded cave | fill every hollow where a ball of 42 cm does not fit with thin mist, about 3 per metre, more at the foot. In photos such a gap is pale blue |
| A splash that comes too late | the scenes are already built | both cures work on the density grid with numpy while the finished scene is being drawn, a few seconds each. No scene has to be built again |
| The rim of the lip is one clean line | its edge comes straight from the solver | tear it in the lip's own coordinates, so the pattern falls with the water: bites of 3 m, 1 m and 25 cm, clumps in four sizes with a third of the places left empty, thin torn strips |
| One foot is under water | a fixed riding depth | take height and tilt from the water |
| The board leaves a boat's wake | several ridges and strands spread out behind it | one band, no wider than the board near the tail, that runs on out of the picture |
| The spray behind the board stands up | drops are thrown upwards | back and to the sides, at a few degrees above the water. Nothing rises above the deck |
| The trail looks weak from inside the barrel | it begins as a point at the tail and lies flat | see below |
| A website transition | two finished shots with a wipe | one scene, one camera, one take |
| The landing looks like an explosion | the splash is thrown straight up | throw it forwards, with the wave. The heap leans ahead and slopes down to the foot of the lip, with torn low splashes on the clear water in front |

### The trail seen from behind the rider

Measured on photos taken inside the tube, behind the surfer, in lengths of the board:

- **It begins under the rail on the open side**, 0.7 to 0.85 of the way from tail to nose. That is between the feet, not at the tail.
- **A body of torn white** lies against the rail, about 0.2 deep, densest at the rail.
- **Strings and drops** fly from it back and to the side, up to about 0.6, with dark water showing between them.
- **A second, thin streak of mist** leaves the tail and runs up the wall with the flow.
- Further back everything ages into a net of foam that stays where the water is.

A closed white skin for the body looks like icing, and grey lines in it look like marble. Building it from fine drops and thin mist was in progress when this was written.

## Working method

- **Do not trust the solver over the sea.** The first waves were judged against the simulation itself. They were wrong in ways that thirty seconds of real footage showed.
- **Scores by the maker drift upwards.** A script that measured pictures passed several that a viewer turned down. Its first limits came from soft video frames, one of its colour checks was simply wrong, and it cannot judge a shape, a painted-looking lip or a sheet that is too smooth. Use it to catch things getting worse, never as approval.
- **The weakest part is the score.** An average hides a bad lip.
- **Compare at film speed, part by part, with the wave facing the same way.** Flip a copy of the reference, never your own picture.
- **One cause at a time.** Two changes at once hid the real one.
- **Switch parts off, one by one.** Three guesses about the white block at the landing were only partly right. Hiding one object at a time in the same small crop showed the cause in one round.
- **A rerun is a different splash.** Once a wave is chosen, keep its files until the film is done. Clean up fields and caches after that.
- **Small and moving beats large and still.** Most faults on this page were invisible in stills.

## Still open

- The simulated tube is too upright before opening, and rounder than lidar measures after it.
- The burst at the landing was still lower than in real waves of this size.
- The second hollow is cut away, not prevented. A second swell with its own hollow follows 1.2 to 1.5 s after landing, so keep the camera off the wave that long after the landing or cover it.
- The spit of mist out of the closing tube was in progress. In footage it fills the whole mouth, overtakes the surfer and is smooth and thin. A test with a median density of 27 per metre came out as a solid ball; the next one aims for 1 to 2 per metre, fading to nothing over the outer 1.5 m.
- Speeds, pushes and sizes come from the solver and from pictures with a surfer as a ruler. No instrument was in the water.
- One long take of the whole film on the new timing had not been finished or approved when this was written.
