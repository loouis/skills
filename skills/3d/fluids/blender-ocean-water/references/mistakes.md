# What looked fake, and what cured it

Start here when a picture is wrong and you cannot say why. Find the word that fits, then go to the page named at the end.

## Water from above

| It looks like | Because | Cure |
| --- | --- | --- |
| Glass | you can see through it | an opaque body with light soaking in ([surface](surface-and-colour.md)) |
| Plastic | one ripple size, grey mirror on the wall | several sizes, calm and rough patches, take the mirror off the wall |
| Ink | no red at all, half the light | raise the light and the red before the hue |
| Hammered metal | even ripples everywhere | strength that changes over metres |
| Wet cloth | long folds that are too deep and too many | fewer, lower, only a quarter sharpened |
| Combed hair | thin lines all in one direction | mix in round ripples, keep lines in patches |
| A printed sheet over a moving shape | the pattern is fixed to the scene | draw everything from `rest` |
| A toy | ripples too large for the wave | halve their size and look at a person or a board for scale |

## White water, spray and mist

| It looks like | Because | Cure |
| --- | --- | --- |
| Smoke | air moves without the weight of water | one fluid of water and air ([under water](under-water.md#white-water-seen-from-below)) |
| Fog | much thin white, no dense places | gather the same air into fewer places |
| Whipped cream, plaster | a thick cloud with an edge | thin mist without an edge, drops on top ([foam](foam-spray-mist.md)) |
| Frosted glass | too much haze in front of sharp water | halve the haze, add drops |
| Chimney smoke | separate plumes along the crest | one band that clings and leans back |
| Snow | even, loose dots | clumps and threads |
| Glass balls | drops close to the lens | `clear_lens()` |
| Flicker | drops or patterns made new in each frame | numbers a drop keeps for ever |
| A block of ice | thin fog cut off by the wall of its own box | fade it out first; density must be 0 on all six faces of every volume |
| Polystyrene | torn-off lumps made as round heaps of drops | bent, ragged ribbons, many small and few big |
| Too perfect | one white band of even thickness along the lip | tear edge and white in several sizes at once ([recipe](../../blender-barrel-wave/references/mistakes.md#the-rim-that-is-too-perfect)) |
| Paint | new foam ignores the old | grow it out of the threads that are there |

## Under water

| It looks like | Because | Cure |
| --- | --- | --- |
| Milk | too much haze | less haze; get the colour from absorption |
| Night | dark sand mirrored in the surface | lighter sand before more light |
| A swimming pool | bright net of light everywhere | leave it out, or use it where the picture needs it |
| Glow | bloom, biased volumes, fake light in the water | none of these. Brightness comes from bounces |
| A scarf behind the board | the trail follows the board | leave it where the water is |
| A brush held behind the board | all strands begin on one straight line, with a gap | start on the tail edge and at the fins, each strand at its own place and strength |
| Combed bubbles | strands side by side all the way | let each go its own way after half a board |
| A ribbon laid on top | a flat band of bubbles | strands at different depths, and folds in the water itself |
| Ruled lines in the roof of the wave | ripples drawn from `rest`, where the water has been drawn out three or four times | give ripples a short life ([the wave's skin](under-water.md#the-skin-of-the-wave-seen-from-below)) |
| White brush strokes on the glassy curve | old foam painted on the skin and stretched with it | no old foam on the skin seen from below |
| A smooth sheet of plastic | the mirror has no fine ripples to break it | more height in the ripples of 2 to 15 cm |
| Hanging curtains | hard-edged colour bands along the flow | soft edges, half the strength, fine ripples inside them |
| Combed hair in the white water | every size of clump drawn out along the flow | only shapes of 30 to 60 cm follow the pull; smaller ones lie at random |
| A plastic character among white water | the denoiser is run without its guides to save the foam, and wipes the fur | clean the same render twice: guides on the character, colour only elsewhere |
| A character above the surface looks pasted in | the water in front of them was calmed to keep the outline clean | put ripples back, mostly 40 cm ones; compare the outline with footage |
| They look furry instead of bent | the ripples in front of them are too fine | almost none under 6 cm, few of 15 cm, most of 40 cm |
| A character behind the surface flickers in the film, though every still is fine | the ripples in front of them are about as long as the way the water runs per frame, so each frame shows a different one | ripples at least two and a half times that long; check three neighbouring frames, cropped to the character |
| A character cut off at the feet | the water between lens and feet is not calm where the bent ray really passes | find the calm window on the finished surface, move the surface, then find it again |

## The lens

| It looks like | Because | Cure |
| --- | --- | --- |
| A website transition | the picture is pushed about in two dimensions | bend real rays through a film of water ([lens](lens-water.md)) |
| Stickers | drops with a rim, or drops that move with the view | edges that run out to nothing, drops that run down the glass |
| A cut with an effect | no change in light, no swing | light falls by a third and comes back, the view is pushed |

## Working mistakes

- **Tuning a still for hours.** Half of what makes water believable is how the pattern moves. Look at a few frames in a row early on.
- **Trusting the simulation over the footage.** A solver can be right in its own terms and still not do what a real wave does. The clip decides.
- **Copying numbers to another light.** Every colour here belongs to one sun and one exposure.
- **Changing three things at once.** You will not know which one helped.
- **Marking your own work.** We gave ourselves high marks for water that looked like glass to the next person.
- **Adding instead of removing.** Haze, glow and extra ripples were each added to hide something. Taking them out was usually the step forward.
