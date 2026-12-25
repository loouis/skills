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
| Pins and needles above the crest | every drop has its own speed, so clumps are pulled into spikes | neighbours leave with nearly the same speed; the spread grows with height |
| A cloud floating over the crest | the veil is as dense above as at the crest | densest where it leaves the water, thinner upwards |
| Snow that melts when you render small | drops smaller than a pixel are cleaned away | judge spray at full size only |
| A dark window through a ring or an arch, while pale mist lies all round it | the mist round the body is lit from the front; behind the hole nothing reaches it. Turning off the body's shadow changed nothing, and neither did a light-linked sun on a separate mist volume | hang a small cloud BEHIND the hole (never in front: it covers the shape like cotton wool) and give it a weak emission in the colour of the mist beside it, multiplied by its density. Measure both patches and stop a little darker than the neighbour |
| A coloured spot in the white before the character arrives | the tip of the board comes out first | broken water in front of the tip until the body shows |
| Flicker | drops or patterns made new in each frame | numbers a drop keeps for ever |
| A block of ice | thin fog cut off by the wall of its own box | fade it out first; density must be 0 on all six faces of every volume |
| Polystyrene | torn-off lumps made as round heaps of drops | bent, ragged ribbons, many small and few big |
| Too perfect | one white band of even thickness along the lip | tear edge and white in several sizes at once ([recipe](../../blender-barrel-wave/references/mistakes.md#the-rim-that-is-too-perfect)) |
| Grey specks on white mist | drops in front of a mist body lie in its shadow. A real drop there shows the white behind it | leave out about 85% of the drops with dense mist behind them, and all that are deep inside it |
| Paint | new foam ignores the old | grow it out of the threads that are there |
| A fishing net | the holes in the foam are smooth ovals | bend the edge of every hole with noise in the hole's own coordinates, so that it is torn and still travels with the foam |
| White water that vanishes under its own drops | a layer of fine drops lies over the foam and hides it; in one sheet of ours up to 99% was gone | over thick white let the drops cover at most about 65%. Rims and drops in front of dark water stay as they are |
| A cross-fade | a white screen thins out evenly | let it part into a few large torn veils. Open sea and the mouth of the tube come free first |
| Paper cut-outs on the water | flat patches of foam, all equally bright, with sharp edges | soft edges, thin places, uneven brightness, holes of very different sizes |
| Dry brush strokes on the water | a foam net seen at a flat angle: its holes shrink to lines | make the holes four to six times longer in depth than across |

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
| Rock or cauliflower close to the lens | light and dark differ as much in the smallest shapes as in the large ones | real white water close up is soft: contrast at 1/200 of the width is less than half of that at 1/12 |
| Flat white at the character's height | foam near them only gets the light of the sea | small lamps of its own, linked to that foam only |
| Whipped cream, melted wax | hard rims, smooth areas and creases that run sideways. Its tone can match the footage and it still looks like this | torn edges that melt into the water, folds that run down with the flow |
| Milk in the white water itself | haze and light from behind lift the darkest places | keep the dark gaps. In footage the darkest twentieth of the white sits near 45 to 55 of 255 and the middle near 120 to 130 |
| Confetti in the sun's path | choppy ripples break the reflection into hundreds of hard flecks | one connected band: longer, calmer ripples inside it, a soft halo about as wide as the core, a thin second line below, almost nothing elsewhere |
| Sand out of focus | grain halved and a veil added in the same step | keep about three quarters of the small shapes, start the veil further away, and check that the net of light still shows in the whole picture |
| A character above the surface looks torn | steps of 20 to 40 cm in the surface between lens and character | smooth only those steps, only there, and keep larger and smaller waves |
| Coral | round heads of foam in every size, tuned on a close view and then used for the whole wave | round heads only at the bottom and in front, where the foam meets still water; torn streaks along the flow higher up and inside. Judge the shape in the view it is made for |
| Foam that boils instead of rolling | the front of the foam runs ahead of the sea, but its pattern stays with the sea | move the pattern with the front. Patches found again in the next frame went from 0 to 43% up to 90 to 100% |
| A black pole behind the board, seen from below | the darker stripe between the two pale edges is a solid band of bubbles in its own shade. A lighter colour helps little: .12 of the brightness beside it became .35 | leave most of those bubbles out, so the bright water shows through: 35% stay for a view from the side, 12% from below. Footage has .65 to .83 |
| A character cut off at the feet | the water between lens and feet is not calm where the bent ray really passes | find the calm window on the finished surface, move the surface, then find it again |

## The lens

| It looks like | Because | Cure |
| --- | --- | --- |
| A website transition | the picture is pushed about in two dimensions | bend real rays through a film of water ([lens](lens-water.md)) |
| Popcorn | foam and bubbles of one size, drawn sharp right in front of the glass | none within a metre; large folds smeared along the flow. [Measure by size](lens-water.md#measure-it-by-size) |
| Stickers | drops with a rim, or drops that move with the view | edges that run out to nothing, drops that run down the glass |
| Thin lines drawn three times | a moving frame averaged from only three moments | six moments, or fewer in frames where nothing thin and bright crosses |
| Fur or cloth that turns to plastic | behind mist and a film of water the noise is stronger than the hairs, and the cleaning takes both. More samples or another lamp do not help: four moments of the same coat had 0 to 4 % of their finest shapes in common | [a pass of its own](render-and-measure.md#fur-seen-through-water-and-mist): the character alone, no water, no volumes, multiplied onto the finished picture |
| Broken glass in front of the picture | a few large ripples with hard edges | many small, soft ones. Checked in single test frames only |
| A character who pops in | they come through the broken surface in scraps, one frame here and one there | leave them out until the surface is calm enough to show them whole, then let them come soft first |
| A cut with an effect | no change in light, no swing | light falls by a third and comes back, the view is pushed |

## Working mistakes

- **Tuning a still for hours.** Half of what makes water believable is how the pattern moves. Look at a few frames in a row early on.
- **Trusting the simulation over the footage.** A solver can be right in its own terms and still not do what a real wave does. The clip decides.
- **Copying numbers to another light.** Every colour here belongs to one sun and one exposure.
- **Changing three things at once.** You will not know which one helped.
- **Marking your own work.** We gave ourselves high marks for water that looked like glass to the next person.
- **Adding instead of removing.** Haze, glow and extra ripples were each added to hide something. Taking them out was usually the step forward.
- **Leaving the picture the viewer liked.** One still had a good mark. We moved on to a new shape that measured closer to the footage, and it looked worse. Keep the liked picture as the base and change one thing at a time.
- **Letting the numbers decide.** Brightness and fold contrast tell you what is off. They do not tell you that it looks like water.
- **Scoring without a photo from the same place.** A trail got 9.4 from us and 8 from the viewer. Nothing goes above 9 until a real photo from the same camera position lies beside it at the same size.
- **Mistaking noise for detail.** A raw picture full of grain looks like it holds fine texture. Render the same thing twice with another seed: what is not alike in both was never there.
- **Mending the recipe when a later step did it.** Foam near one join was combed into even strokes. We planned to mix in the foam of the next shot, but the strokes came from a small streak effect of our own that ran after the render. List every step after the render and switch those off first.
- **Passing a join on a small test.** A frame was fine at 640 pixels and combed at 1280. Judge joins at the size of the film.
- **Checking only the light at a join.** Light and colour were even, and still three things came too suddenly: the underside of the board, its coloured edge and the character. Go through the frames and write down what is there in one and gone in the next.
- **Judging a crop.** Light on sand and haze were right in an enlarged strip and gone in the whole picture. Decide in the framing the film will have.
- **Copying a scene to another folder depth.** Relative library links break. Blender only writes "Cannot find lib" in its log and renders on, and our character was simply missing. Search the log for that line and refuse the picture.
- **Moving pixels before cleaning them.** We shifted the water beside the character sideways and ran the denoiser afterwards: 44% of that area stayed raw grain, because the filter took shifted noise for a pattern. Cleaned first and shifted afterwards: .3%.
- **A check that knows only one case.** A test for "the character is in the picture" also threw out the frames in which a swell is meant to hide them. Write down for which frames each check counts.
