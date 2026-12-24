# How a barrel works

Three kinds of facts are kept apart here:

- **Published**: from a paper or a named source. What was read of each paper is said at the end.
- **Measured here**: from the solver in this package. Right for this wave, not proof about the sea.
- **Seen**: judged by eye in real footage (links in [REFERENCES.md](../REFERENCES.md)).

![The wave in eight moments](../assets/charts/wave-stages.svg)

## The stages

1. **The dip comes first.** In front of the swell runs a trough, lower than the calm sea. Seen: from a camera at the waterline the sea in front hides the foot of the wave. Measured here: the water ahead sinks 1.3 m at its lowest and still stands 0.6 m low when the lip lands.
2. **The reef trips the swell.** The bed rises under the wave. The foot slows down in shallow water and the top catches up, so the face stands up.
3. **Water is pulled in.** The dip draws water off the reef towards the wave. Seen: foam lines on the flat water stretch, speed up, bend and climb the face. Measured here: up to 1.7 m/s seaward early on, 0.3 to 0.8 m/s in the last second before landing. Without the dip (`A=0`) nothing is drawn off, and this wave does not close at all.
4. **Up the wall.** The water on the face rises faster and faster: 3 m/s early, 6 m/s at landing (measured here).
5. **The lip is thrown.** The crest now runs faster than the wave below it. It shoots forward and falls freely. Seen: a thick curtain with a torn edge and long vertical folds, in one piece until it lands. Published: in a tank the tip landed at about 2.0 m/s while the crest moved at about 1.3 m/s [1].
6. **It lands and closes a tube of air.** Measured here: 2.2 m wide and 2.7 m high, then 3.3 × 2.3 m after 0.4 s, and nearly gone after 1.2 s.
7. **It rolls under.** The falling lip drives tube and bubbles below sea level (1.3 m deep here) while new water still comes up the wall. Seen from below: a clear tube, bright on the sky side, with a white roll of small round puffs growing from the landing side until it covers the sky.
8. **The wave carries on.** Behind it stays a flat field of thick white foam. From below it softens into long hanging veils.

## The flow round the tube

![Flow and push round the tube](../assets/charts/flow-round-the-tube.svg)

Ride along with the wave and the picture gets simple. Water comes in from the reef at the wave's own speed, turns up the wall, runs over the roof into the lip and falls. Some of it goes under the tube and stays behind. It is a stream bent round a hollow, not a wheel that turns on the spot.

The push on the water (acceleration plus gravity, in g) tells where that bend happens. Measured here, 0.1 s after landing:

- **Lip and roof: 0 to 0.3 g.** Free fall. That is why the lip keeps its shape: nothing presses on it.
- **Foot of the wall: 2 to 5 g.** Here the incoming water is bent upwards. A board on this part of the face is pressed on hard, so a rider crouches.
- **The rest of the wave: a little under 1 g.**

Along the wall the water moves at 4 to 4.5 m/s round a tube of this size: one turn in about 1.7 s. Streaks and foam inside must move at that speed. Inside a tube that is moving on screen, water that stands still is noticed at once.

## The landing

What the papers add to what can be seen:

- A second jet is forced up and forward from the landing point. It can rise above the crest, then breaks up or falls back [2].
- Splash, dent, next splash: the cycle repeats [3], weaker each time [4].
- Drops come in three waves, measured in a tank [1]: about a third when the dent behind the falling jet closes, nearly straight up; nearly half from the churning front and large bursting bubbles, about 34 degrees forward of vertical; about a fifth one wave period later, from small bubbles in the wake.
- Sheets of water break into strands, and strands into drops [5].
- Foam patches last 0.2 to 10 s, on average 1.4 to 4.8 s [6].

The tank waves were about 1.2 m long. Order and directions carry over to surf; counts and drop sizes do not.

Seen in real barrels:

- The burst starts at the foot of the lip and goes up at once, up to the crest or higher. It is opaque and lumpy like a cloud, with mist on top and a bright, torn front that leans forward. A dip separates it from the lip.
- **There is no smooth arch and no hollow ahead of the lip.** The solver makes one; see [mistakes](mistakes.md#the-false-second-hollow).
- The end of the lip is buried in white. White outside and white inside are one mass. Clear water never touches the foot.

## Peeling

A reef wave breaks bit by bit along its crest. Every place goes through the same stages, a little later than its neighbour. So a view along the crest is also a view through time, and one simulated crash is enough for the whole wave:

![One crash laid out along the crest](../assets/charts/peeling-wave.svg)

The speed along the crest decides if it can be ridden. Too fast and it closes in one go, too slow and there is no tube. Here it is a choice (7 m/s, 9.8 after opening), not a measurement.

## The foam ball and the spit

The foam ball is the churning white water at the deep end of the tube. Seen:

1. It starts where the lip lands. Within moments white mist fills the tube behind that point, wall to wall.
2. Its front is a soft round dome that faces the open end and follows the tube's outline where it touches the wall.
3. It turns with the tube: up the back wall, over the roof, down the inside of the lip.
4. It travels with the landing point, so it chases the rider. First they are a dark shape in the mist, then they come out with the ball filling the tube behind them.
5. Thick and lumpy low down and against the lip, soft mist above. Dim blue-grey deep inside, close to white near the mouth.

**The spit**: as the tube closes behind, air and spray are blown out of the open end. The source for this is a surf glossary, so treat the reason as likely, not proven.

Measured here: this wave's tube is sealed for about 1.1 s and has almost no loose water in it for the first 0.95 s. **The solver does not make the foam ball or the spit.** They have to be added: start 0.1 to 0.2 s after landing, full by about 0.5 s, turned at the speed of the wall. How to build and light them is in [blender-ocean-water](../../blender-ocean-water/SKILL.md). How the spit moves, frame by frame, and how to build it: [the blast out of the tube](../../blender-ocean-water/references/spray-out-of-the-tube.md).

## How big a real barrel is

Ruler: the crouched surfer in each picture, taken as 1.2 m. Give all of it plus or minus 20 percent.

| What | Real | Simulated | Opened |
| --- | --- | --- | --- |
| Opening at the rider, height | 2.6 to 3.1 m | 2.7 m at landing | 2.9 m |
| Width | 3.3 to 3.8 m or more | 2.2 m at landing | 3.2 m |
| Lip lands | 3 to 7 m behind the rider, along the crest | | chosen in the ride |
| Length / width at landing | 2.0 to 2.9 [7] | about 1.6 | 1.4 to 1.6 |
| Lean of the long axis | about 40 degrees [7] | about 65 degrees | about 40 degrees |

So the opened tube leans like a real one but is rounder and shorter than the lidar says. A rider in the clear is ahead of the landing point. Only while hidden are they behind it.

![Before and after opening](../assets/charts/open-tube.svg)

## Sources

1. Erinin and others 2023, *Plunging breakers. Part 2. Droplet generation*. [Core reader](https://www.cambridge.org/core/product/81DF5A0E35A738127B5F4FB7413F126C/core-reader). Introduction and conclusions read, results partly through a summary.
2. *Three-dimensional simulations of deep-water breaking waves*. [arXiv 1410.1746](https://arxiv.org/pdf/1410.1746). Search extract only.
3. Erinin and others 2023, *Plunging breakers. Part 1*. [arXiv 2210.01925](https://arxiv.org/abs/2210.01925). Abstract and extract.
4. *A numerical simulation of a plunging breaking wave*. [arXiv 0910.2580](https://arxiv.org/pdf/0910.2580). Search extract only.
5. *Spray formation: a numerical closeup*, a liquid sheet in a gas stream, not a wave. [arXiv 1511.04234](https://arxiv.org/pdf/1511.04234). Search extract only.
6. Callaghan and others 2012, on how long whitecap foam lasts. [Paper](https://data-ww3.ifremer.fr/BIB/Callaghan_etal_JGR2012.pdf). Search extract only.
7. Lidar of field-scale breaking waves, J. Fluid Mech. 2023. [doi 10.1017/jfm.2023.40](https://doi.org/10.1017/jfm.2023.40). Only these two numbers were noted; open the paper before relying on them.
