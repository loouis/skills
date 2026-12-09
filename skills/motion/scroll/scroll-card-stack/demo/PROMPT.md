# Scroll Card Stack Demo Prompts

## Minimal prompt

Use $scroll-card-stack to build a section where the cards stack up as you scroll and each item's name, line and button move with the scroll position.

## Recreate the demo

Use $scroll-card-stack to build a standalone demo of the section with five generic items:

> A dark rounded section titled "Workshops" with five items: Painting, Pottery, Weaving, Printmaking and Woodwork. Each card is a gradient in the item's colour with a large simple shape and a number. A row of five outlined shape keys sits under the name. As you scroll, the stage sticks, the next card rises and lands on top, the cards behind move back smaller and darker, and the name, line, Learn more and key colour all follow the scroll position.

### Direction

Make the scroll position the demonstration: a small bar at the foot of the window shows `p`, the item in front, its slot and the opacity of its name, line and button as you scroll.

### Deliverable

- Create demo/index.html as a standalone page that loads the skill's own `../assets/scroll-card-stack.css` and `../assets/scroll-card-stack.js`, with no other dependencies and no build step.
- Define `window.__demoPose()` to jump to `p = 1.2` (part way from the second item to the third) for the preview render.

## Remix

Use $scroll-card-stack with our six services from the attached list, our photos on the cards and our brand colours and fonts. Keep the plain list for reduced motion, and put the Learn more links to each service page.
