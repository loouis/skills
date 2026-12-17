---
name: editorial-web-design
description: Design and review image-led web pages with a clear reading order, deliberate spacing and expressive type. Use for reference analysis, UX and section planning, original hero concepts, side-by-side font trials, responsive grids, scroll reveals, or precise spacing and interaction fixes in an editorial layout.
---

# Editorial web design

Start with the decision the visitor needs to make. Preserve the user's chosen direction and separate a requested correction from an invitation to explore alternatives.

## Choose the scope

- **A precise fix.** Reproduce the supplied frame at its aspect ratio. Identify the affected component and state. Change the narrowest rule that explains the defect. Check every size and preview using that component. Leave other decisions alone.
- **An exploration.** Keep the existing version available. Use consistent IDs, shared content, a full-size view and a shortlist. When the user wants to choose first, keep the options in a separate working preview until selected.
- **A complete page.** Map the first view, the evidence visitors need, the comparison they make, and the next action. Give each section one job and an obvious route onward. Check the whole path after individual sections look right.

## Study the relationships

1. Compare equivalent points in the journey. Note the entry state, the first useful action, how visitors get back and what happens after a choice. For a rating, give the criterion, visible evidence and consequence. Mark untested interactions as unknown.
2. Use the actual content rectangle, excluding browser chrome and review margins. Measure the edge inset, text span, gaps above and below the title, first image edge, image ratio and resting link geometry. Divide horizontal distances by frame width. Compare vertical gaps both to width and to the local line height.
3. Separate what is visible from what is inferred. A still frame cannot establish easing. A declared font stack cannot identify which face drew a glyph. If direct evidence is missing, label the approximation.
4. Extract a principle from each strong example. Recompose it with original copy, imagery and interaction. Keep private evidence and any requested source comparisons in the receiving project. Carry only general methods into this skill.

## Compose the page

- Set shared edge and column lines first. Decide which images extend to the edge and which text aligns to the inner grid. Keep the reading order useful before arranging columns.
- Give the largest type or image room to lead. If a large title, copy and two competing images meet at one junction, move one element to a later row. An empty column can protect the subject better than larger margins everywhere.
- Keep page edges, top inset, title-to-content gap, paragraph spacing and section breaks independent. A statement can sit close to a section boundary and still have generous space below it.
- For different heroes, change where the eye lands and travels. Consider type over quiet image space, a masthead above a wide crop, or an inset image beside a text column. Hold the message constant. If two directions become identical when colour is removed, reconsider the composition.
- Choose crops by the space they leave for the headline at wide and narrow sizes. For a render set, carry the same materials, light direction and viewpoint logic from wide view to detail. Use a separate crop where a smaller screen loses the focal point.
- For type, spacing, links, masks or overlays, use the relevant checks in [the review guide](references/review.md). The [interactive study](demo/index.html) compares three compositions, two line heights and a shared grid with the same illustration.

## Set a responsive scale

Read [the spacing and type scale](references/scale.md) when choosing sizes or diagnosing a crowded page. It gives two frame widths, a worked grid and separate values for the page edge, title gap, section padding and font sizes. Adapt [the scoped CSS](assets/scale.css) if the project lacks equivalent controls. Map the roles to existing tokens first.

For a split headline, check the actual clear gap between the phrases against the image subject. Keep the line breaks deliberate. If the subject disappears on a phone, stagger the phrases vertically or put the heading on its own surface. Test the longest real words before reducing their size.

## Compare and verify

Change one variable per comparison. First compare structure, then type, then motion unless the user has already isolated the issue. Use real-length words, actual controls and the same viewport. Inspect both the still frame and transitions into and out of it. State which option you favour and what improves for the reader.

Check the narrowest supported size, both sides of a wrapping breakpoint, and a wide desktop. Check keyboard navigation, reduced motion, enlarged text, delayed fonts and the longest likely label. Revisit the full path from the opening through the primary action and back. Distinguish verified behaviour from a mock interaction.

## Learn from a revision

Keep raw observations in the current project. Record the symptom, the variable held constant, the change, what was tested and what remains a preference. Treat a requested change, a measured result and explicit approval as separate facts.

When updating this skill, revise the most relevant existing instruction. Include the condition under which it works and a way to catch a regression. Keep a numerical setting scoped to its sample until it has broader evidence. Remove a superseded rule if it now gives the wrong advice. Rerun the affected comparison and validate the package. Keep identities, source addresses, assets, quotations and private project history out of the shared material. Publishing a future update requires its own authorisation.
