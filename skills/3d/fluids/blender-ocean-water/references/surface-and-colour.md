# The surface from above, and its colour

Read this before you make or change water seen from the air. The builder is `sea_material()` in `scripts/ocean_water.py`; every number sits in `assets/looks/tropical.json` or `deep.json`.

Each fact below is marked. **Measured** = read off our own renders or off footage with a script. **Published** = from a source in [REFERENCES.md](../REFERENCES.md). **By eye** = judged by looking, with no number behind it.

## What the material is

An opaque body with light soaking in, not glass. You never see through sea water from above; you see light that went in, was scattered and came out soft. Glass shows whatever is behind the wave, and that one thing makes a wave look like a bottle.

- `Principled BSDF`, full subsurface weight, random walk, IOR 1.333.
- `reach` is how far each colour travels inside, in metres. Tropical: .45 red, 1.05 green, 1.08 blue. A thin crest is thinner than that, so the sun comes through it and it lights up. No extra glow is added anywhere.
- Roughness .02. The ripples do the rest.

## Colour comes from three things

![Three patches of water against the target, before and now](../assets/charts/colour-targets.svg)

1. **Where you look through the water.** The view ray is bent into the water by the ripples and compared with the sun's direction. Towards the sun gives `sunlit`, away from it gives `shade`. So every ripple has a light and a dark side, and the wall is never one flat colour.
2. **How high in the wave.** `up` (0 trough, 1 crest) blends in `foot`. **Measured** in the target: the hue is greener where the sun comes through (184 degrees) and bluer at the foot (197).
3. **How flat the sea lies.** The open sea takes `sea`, much darker than the wall. Seen at a low angle it is mostly mirrored sky, so its own colour hardly counts.

**Measured:** when the water looked like ink, its hue was already right. It had half the light of the target and no red at all. Raise the red a little before you touch the hue: water with zero red reads as dye.

`deep.json` is the dark ocean version. **Measured:** in 31 frames of real, dark barrels the brightness ran from 17 to 83 out of 255.

## Ripples

![Ripple sizes and heights](../assets/charts/ripple-layers.svg)

- Three sizes on the open sea, two sets of long folds and three sizes on the wall. A single size looks like hammered metal or orange peel.
- The wall's folds are stretched along the pull of the wave. Only a quarter of each is sharpened into lines; more than that looks like wet cloth or combed hair.
- Ripples are strong in some places and weak in others, in patches metres wide. Even ripples are what gives a render away.
- **Measured:** real dark barrels have a fine light and dark of at most 8 out of 255. An early version of ours had 22.

## Ripples have to travel with the water

This matters more than any colour. Every pattern is drawn from `rest`: the place where that bit of water was before the wave took it. The mesh carries it as a vector attribute.

**Measured** on a moving wave: a ripple drawn from `rest` slips 1.6 cm over the water while the water moves 38 cm. Drawn from its place in the scene, it slips 25 cm, and the wave looks like a shape sliding under a printed sheet.

How to give a mesh its `rest`:

- A swell made of moving points (`Swell` in `scripts/carried.py`): `rest` is the label of each point. Nothing to work out.
- A simulated wave: carry the starting place with the water as one more quantity in the simulation. The skill `blender-barrel-wave` does this.
- Never fill `rest` from the position in the scene, and never use Generated or Object coordinates.

With `rest` on the mesh, `water_speed()` gives the speed of the water anywhere on it, which spray and bubble trails need. The test checks it against a wave whose true speed is known.

## Take the grey mirror off the steep wall

A steep wall mirrors pale sky and turns to grey plastic. On `pull` = 1 the material keeps 8% of the mirror (`wall_mirror`) and tints what is left blue-green. Leave the full mirror on the open sea; that is where the sky belongs.

If grey or white patches show under an overhang, look for a rule that uses the slope of the surface. Slope cannot tell a wall from a ceiling. Use where the water is within the wave.

## The lip

`sea_material(look, thrown=True)` adds the thin sheet a breaking wave throws. It needs two attributes, `lip` and `sheet` (see the header of the script).

- Seven tenths of its light goes through (translucent), three tenths comes back. Its thickness is measured inside the mesh, and thicker parts are darker and bluer.
- It is crumpled: broken creases in three sizes, with the light and dark side of each small face drawn a little stronger so they survive the soft light.
- It is white only where it is torn: solid at the rim, then holes, then lace, then clear water.
- Shadow rays pass through it tinted, so the sun behind the lip lights the wall inside the tube.

In a long film, measure the sheet's thickness once on the mesh and store it, instead of asking the shader for every ray. **Measured:** 35 s down to 28 s for a frame.

## Sky and sun

`sky()` is Blender's physical sky with thin clouds painted in. `add_sun()` is a separate sun lamp of strength 13 and .6 degrees wide.

- The camera sees the sky at .14, the water sees it at .23. The sky keeps its blue and the water stays bright.
- The clouds matter most for what the water mirrors. A clear blue sky makes a clear blue, empty mirror.
- Put the sun behind or to the side of the wave if you want light through the crest. From behind the camera the water goes flat.
- The sun has to agree with the shadows, the glints and the light through the lip. Set it once, in the look file.

## Changing the look

Copy a look file, pass its path to `load_look()`, and change one group at a time in this order: exposure and sun, `shade` and `sunlit`, `foot` and `sea`, `reach`, ripples. Measure the same patches after each change (`scripts/measure.py colour`). The colours are linear scene values for this sun and this exposure; with another light they mean something else.
