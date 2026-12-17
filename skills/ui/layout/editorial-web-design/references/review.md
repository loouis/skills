# Review guide

Use the section that matches the reported problem. Preserve an aligned before view so a small improvement can be judged at actual size.

## Diagnose spacing before editing

| Visible symptom | Inspect first | Keep stable |
| --- | --- | --- |
| Text starts too far down | Previous section padding, new section inset, first line box and any resting transform | Gap after the statement |
| A paragraph crowds its title | Bottom of the final visible glyph to top of the next element | Outer page edges |
| One line looks pinched | Tracking, actual font, optical size and kerning | Line spacing and column width |
| Two lines look disconnected | Baseline distance and visible ink between the lines | Tracking, font size, line breaks and crop |
| The page feels cramped after widening the grid | Number of competing elements, text measure and column spans | The new outer alignment |
| A link has a long rule and a detached icon | Width of the link wrapper, alignment and where the rule is painted | The usable touch area |

Measure gaps between visible edges as well as boxes. A tall font can have very little space above its capitals and a large invisible descent. Include a second frame after any introductory motion settles.

For a two-line display block, reducing line height by 0.10 em removes about 0.20 em from its total height. With the top edge otherwise fixed, move the block down 0.10 em to retain its centre. If the parent centres the block already, let layout do this. Judge the final optical centre against the image.

In the included study, one short two-line heading compares 1.00 and 0.87. These are trial values for that copy. Check a tall accent above a descender, the real line breaks, and the smallest supported size. Relax the leading if outlines touch. Keep paragraph leading separate.

## Run a type trial

1. Record the face actually rendered for the headline, emphasis, paragraph and small controls. Distinguish a verified family, a similar alternative and an unidentified face. Check the permitted use of the files before embedding them.
2. Match crop, copy, measure, line height, tracking, nominal size and available weight. Start with normal tracking. Keep automatic fitting off during the comparison. Show natural wrapping. Fit the shortlist in a second pass.
3. Load the fonts before measuring. Inspect rendered glyphs for fallback, synthetic italics or bold, and missing punctuation. Use native emphasis only when supplied. For variable files, inspect actual axes, ranges and named instances. An axis may change shape without changing weight.
4. Put a meaningful word, punctuation and a distinguishing letter at large scale beneath subtle variants. Keep the sample controls in a neutral face. Offer a comparison with a fixed reading face for navigation and paragraphs.
5. Let the reader enlarge a sample and move between candidates without losing the current section. Retain a baseline and stable short IDs. Check the chosen type on the full page, including overlay text, numbers, filter labels and the smallest caption.

## Check links and forms

- For a restrained text link, let the outer element supply the hit area and the inner text set the width of the rule. Test a fine rule immediately below the label. Include an icon only when it adds useful meaning. Keep focus visible without moving adjacent text.
- If a custom choice control is needed, match its trigger and list edges. Test selected, active, disabled and long options. Support arrow keys, typeahead where appropriate, confirmation, dismissal and focus return. Preserve the submitted value and accessible label.
- Open and close the enquiry panel through the same visual path. Keep focus in a modal, allow dismissal, restore the trigger and preserve draft values as appropriate. Test a quick reversal during entry, a second opening, small-screen keyboard space, validation errors and a tall panel.

## Place a film preview

Mock up the poster first when the placement is still undecided. Choose a second view whose subject is legible at thumbnail size. Align the frame to the same grid as the surrounding controls. Compare its visual weight with the title at the shortest screen height, then check the narrowest width. If the frame collides with either caption, move it to a separate row and preserve clear space on both sides.

In a layout study, label a still as a still and explain what selecting it does. Before release, reserve the play symbol for playable media. Check the transition from poster to first frame for a jump in crop or brightness. Test pause, keyboard access, captions where needed and a return to the same page position.

## Check masks and image movement

- Inspect the start, midpoint and settled state. For text, keep a stationary clipping area and move the line inside it. Leave clearance for overhangs. Preserve one accessible reading order and rebuild line splits after a font or width change.
- For parallax, move an oversize image inside a stable crop. If the image can travel 18 pixels either side of centre, supply at least 36 pixels of extra height. Check both extremes, the focal point and reversed scroll. Reduce travel where the subject becomes cropped.
- Trigger by visibility and allow direct entry halfway down the page. Ensure the settled state is legible with motion disabled. Let people reach controls before and after an animation.
- When comparing motion, align viewport, scroll distance and timing. Label a recording, a still and a proposed implementation accurately. Compare the point where text becomes readable as well as the final pose.
