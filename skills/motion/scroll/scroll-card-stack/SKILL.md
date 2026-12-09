---
name: scroll-card-stack
description: Builds a scroll-driven card stack section. A tall section's middle sticks to the window while you scroll through it; one card per item rises into place and stacks on the ones before, which move back smaller and darker, and each item's name, line, button and coloured key move and fade with the same scroll position on every frame instead of on a timer. Plain HTML, CSS and JavaScript, with a starter to drop in. Use it when the user wants a list of services, classes, products, features or steps presented one at a time while scrolling, a "sticky stack" or "stacking cards" section, a pinned carousel driven by scroll, or labels and text that follow a scroll or slider position; also when scroll-linked words lag, pop, keep fading after scrolling stops, or end up out of step with their cards.
---

# Scroll card stack

A section that holds still while you scroll through it. Inside, a stack of cards shows one item at a time: the next card rises from below and lands on top, the ones before it move back, smaller and darker. Beside the cards, the name, a line of text and a Learn more button for the item in front. A row of small coloured keys marks where you are and jumps to an item when clicked.

Everything comes from one number, `p`: how far you have scrolled through the section, from 0 (the first item in front) to `n - 1` (the last). On every frame the script works out each card's place, each word's place and fade, and each key's colour from `p`. Nothing runs on a timer.

`assets/` holds a working starter: `starter.html`, `scroll-card-stack.css` and `scroll-card-stack.js`. No dependencies. `demo/index.html` is the same page with a readout of `p` at the foot.

## When to use it, and when not

Use it for four to eight items of the same kind, each with a picture, a short name and one line: services, classes, products, rooms, steps of a process. It suits a home page where the section is a moment of its own.

Do not use it when:

- There are more than about eight items, or people need to compare them. A grid or a list is quicker to read.
- The text per item is long. Only a line or two fits beside a card.
- The page already has another pinned section close by. Two in a row feels like the page is stuck.
- The content has to be read in order by everyone, with no scroll. The plain list (below) is what keyboard, reader and reduced-motion users get, so it must stand on its own anyway.

## The words used here

- **Section**: the whole block, with its title at the top.
- **Track**: the tall part under the title that you scroll through.
- **Stage**: the part inside the track that sticks to the window (`position: sticky`) while the track scrolls past. Called `pin` in the code.
- **p**: how far through the track you are, in items. 1.5 means halfway from the second item to the third.
- **Step**: the scroll distance from one item to the next, in pixels.
- **Slot**: for one item, `k - p`, how many steps it is from the front. Positive: still to come. Negative: gone by. 0: in front.

## Layout

### The tall section and its stage

The track is one window tall plus 85% of a window for each item after the first. The stage inside it is exactly one window tall and sticky, so it stays put while the extra height scrolls past. That extra height is the whole scroll run.

```css
.stack[data-on] .stack__track { block-size: calc(100svh + (var(--n) - 1) * 85svh); }
.stack[data-on] .stack__pin   { position: sticky; top: 0; block-size: 100svh; overflow: clip; }
```

Put `overflow: clip` (not `hidden`) on the section if it needs clipping, for rounded corners say. `hidden` makes a scrolling box, and sticky then sticks to that box instead of the window.

### From scroll to p

```js
step  = (track.offsetHeight - pin.offsetHeight) / (n - 1);     // scroll run ÷ number of steps
start = track.getBoundingClientRect().top + scrollY;           // where the stage starts to stick
p     = clamp((scrollY - start) / step, 0, n - 1);
```

Measure on load, on resize, when fonts are ready, and when the section comes near the window. The section is the size of several windows, so measuring once is not enough.

### The cards from p

For card `k`, let `d = p - k`.

- `d < 0`: still to come. It waits below its place by `rise × -d`, where `rise` is about 1.1 card heights, so the top of the next card shows under the front one. On phones it waits under the window instead.
- `d >= 0`: in front (`d = 0`) or behind. It moves up a little, gets smaller and gets darker the further back it is.

```js
const lift = d => (1 - 0.55 ** d) / 0.45;   // each step back moves up less than the one before
y     = -26 * lift(d) * lean;               // lean: 1 on desktop, about 0.55 on phones
scale = 1 - 0.07 * d;
veil  = Math.min(0.6, 0.2 * d);             // opacity of a dark layer over the card
```

With `transform-origin: 50% 0` the cards shrink towards their tops, so the tops of the cards behind stay in a neat stepped row above the front card. `z-index: k + 1` puts later cards on top. The cards themselves do not tilt; if you want a hand-placed look, give the keys a small fixed `rotate` each (the starter's `--tilt`).

A mask on the cards' wrapper fades the waiting card out near the foot of the window, so it doesn't end in a hard edge. The wrapper fills the stage and never moves, so the fade stays put while the card rises through it.

### The title that scrolls away

The title sits at the top of the section, in normal flow, above the track. The track is pulled up under it with a negative margin, so as the section arrives the first card sits a small gap under the title, and as you keep scrolling the title scrolls away above the card just as the stage sticks:

```css
--top: calc((100svh - var(--h)) / 2);        /* where the card sits while stuck: the middle of the window */
.stack__track { margin-top: calc(var(--gap) - var(--top)); }
```

At the other end, a matching negative bottom margin (`--end - --top`) ends the track early, so the next section starts to rise while the last card is still landing. Without it there is a stretch where you scroll and nothing moves. Skip it on phones if the words sit under the card, since the next section would cover them.

## The key idea: work the words out from the scroll, every frame

The first version of this layout moved the cards from `p` but faded the words on a timer: when a card was 65% of the way up, its item became "current" and CSS transitions faded the old words out and the new ones in. Scroll fast and the words lagged behind the cards. Stop halfway and the words had already finished, while the cards sat between two items.

The fix, from Eduard Bodak's post on slider labels (see REFERENCES.md): never animate the words on a timer. Work out each one's place and fade from the scroll position on every frame, exactly as the cards are.

```js
const smoothstep = t => t * t * (3 - 2 * t);
const slot = k - p;                                               // steps from the front
const y = slot * travel * share;                                  // place
const opacity = 1 - smoothstep(Math.min(1, Math.abs(slot) / fade));   // fade
el.style.translate = `0 ${y}px`;
el.style.opacity = opacity;
```

- `travel` is how far a part moves per step. A quarter of the card's rise works well: the words move slower than the cards, which gives a little depth.
- `fade` is how many steps from the front a part is fully gone. 0.5 means it is gone halfway to the next item.
- `share` scales the travel for one part.

Give each part its own `share` and `fade`:

| Part | share | fade |
| --- | --- | --- |
| Name | 1 | 0.5 |
| Line | 1.3 | 0.46 |
| Button | 1.7 | 0.4 |

The line and button travel further and fade sooner, so as you scroll they arrive just after the name and leave just before it. That is a stagger made of distance, not delay: it holds at any scroll speed, backwards too, and stops dead when you stop.

Use the `translate` property, not `transform`, for the words. The CSS already uses `transform` to centre them (`translateY(-50%)`), and the two add together instead of one replacing the other.

### The keys' colour

Each key is the outline of its shape in its own colour; the one in front is filled in, with a white rim and dark lines. The amount of "in front" is worked out from `p` too, and crosses from one key to the next over a whole step:

```js
key.style.setProperty('--on', Math.max(0, 1 - Math.abs(k - p)));
```

```css
.key-fill { fill: var(--c); opacity: var(--on, 0); }
.key-line { stroke: color-mix(in srgb, #1c1b1a calc(var(--on, 0) * 100%), var(--c)); }
```

Still set `aria-current` on the nearest key (`Math.round(p)`) for screen readers, and mark that item as the front one so only its button can be clicked.

## Practical details

- **Only touch the page when a value changes.** Keep the last string written for each element and property and skip the write if it is the same. Round first (`toFixed(1)` for pixels, `toFixed(3)` for opacity and scale) so tiny changes don't count. Most frames then write only the few things that actually moved. Clear the record after measuring.
- **Turn off CSS transitions on everything the script moves.** A transition on a value the script writes every frame eases each write, so the words lag again. Watch for older rules: in the original build, the timed-fade rules were more specific (they named the current item) and quietly kept their transitions after the switch. It took `transition: none !important` on the linked parts to fix it. Check the computed `transition` in the browser, not just your new rule.
- **Phones get a shorter travel, as a fixed number of pixels.** On a phone the name sits just under the keys and the words just under the card, so there is little room to move. A quarter of the card's rise would push them into the card. 28px works.
- **Only run while the section is near.** An IntersectionObserver with a generous `rootMargin` sets a flag; the scroll handler asks for one animation frame per scroll only while it is set.
- **Keyboard.** Words that have faded out are still in the page. When focus lands on a hidden item's button, scroll straight to that item (`start + k × step`) so it is what you see.
- **Less motion.** Set `[data-on]` on the section before the first paint (a one-line inline script), and only when `prefers-reduced-motion` is not `reduce`. Without it the CSS shows a plain list, one row per item, all words visible. If the setting changes while the page is open, remove `[data-on]` and clear every inline style the script wrote.
- **Lenis or other smooth scrolling.** Lenis scrolls the window, so the scroll handler still fires. Send the keys' jumps through `lenis.scrollTo(y)`, because Lenis ignores the browser's own smooth `scrollTo`.
- **Exactly halfway, nothing shows.** With the name's `fade` at 0.5, at `p = 1.5` both names are at zero. It reads as a crossing point and is gone as soon as you move, and the keys still show both colours at half. If it bothers you, raise the name's `fade` a little above 0.5; the two names then briefly show together, so move them far enough apart (`travel`) that they don't overlap.

## Testing it

Judge from values and stills at chosen positions, not from scrolling by hand.

- Step the scroll to an exact `p`, wait two frames, then read the inline styles: `scrollTo({ top: start + p * step, behavior: 'instant' })`. With Lenis use `lenis.scrollTo(y, { immediate: true })`.
- Hidden or background tabs (a preview pane, a headless browser that isn't in front) slow down or stop `requestAnimationFrame`, and Lenis animates on it. A smooth scroll there may never arrive. Always step with an immediate scroll and wait two frames before reading.
- Check `p` = 0, 1, 1.25, 1.5 and `n - 1`: at whole numbers one item's name, line and button read opacity 1 and the rest 0; in between, the line and button are lower than the name; at 1.5, both names are 0 and two keys read 0.5.
- Check a phone width (375 wide): no sideways scroll, and the name clear of the cards behind, which lean up into the space above the front card.
- Check the plain list by turning on reduced motion, or by removing `[data-on]` and the inline styles.

## Using the starter

1. Copy `assets/scroll-card-stack.css` and `assets/scroll-card-stack.js` into the site, and the `<section class="stack">` from `assets/starter.html` into the page. Keep the inline script at the top of the section.
2. Set `--n` on the section to the number of items, and give each item `--k` (0, 1, 2…) and its colour `--c`.
3. Replace the cards' contents with pictures, the shapes with your own keys, and the colours and fonts at the top of the CSS.
4. Tune the motion with the constants at the top of the JS (`RISE`, `BACK`, `TRAVEL`, `TRAVEL_PHONE`, `PARTS`) and the sizes in the CSS (`--h`, `--top`, `--gap`, `--end`).
5. Check it as above, on desktop and a phone width, with and without reduced motion.

In a framework (Astro, React, Webflow), keep the same split: markup with the data attributes, the CSS as it is, and the script run once per section after it is in the page. The script reads `[data-stack]`, `[data-track]`, `[data-pin]`, `[data-item]`, `[data-card]`, `[data-veil]`, `[data-part="name|line|more"]` and `[data-key]`, so class names can change freely.
