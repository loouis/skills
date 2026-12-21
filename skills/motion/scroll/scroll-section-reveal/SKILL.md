---
name: scroll-section-reveal
description: Use when the next web section should emerge from underneath the preceding section as you scroll, with a straight clipping edge that travels faster than its contents. Builds reversible, scroll-linked parallax for text, images or whole layouts. Includes dependency-free CSS and JavaScript. For an unpinned reveal within a page, distinct from a route transition, sticky card stack or individual word animation.
---

# Scroll Section Reveal

The top edge of the incoming section moves with normal scrolling. Its text is already partly above that edge, tucked underneath the previous section. Scrolling reveals the middle of a line, then its top. The inner layout gradually returns to its natural position. Stopping or reversing the scroll stops or reverses the reveal immediately.

## Apply it to the existing design

1. Find the boundary between two blocks in normal document flow. Let the first block scroll away unchanged. Apply the effect to the incoming block. Use the receiving project's own typography, colours, spacing and content. The posters in [the demo](demo/index.html) only illustrate the movement.
2. Copy [the CSS](assets/scroll-section-reveal.css) and [the script](assets/scroll-section-reveal.js) into the project, or port the calculation below into its existing scroll renderer. Keep one controller per group.
3. Move the incoming section's background to the outer box. Wrap its layout, including the top padding, in one transparent inner layer. Its entire contents should move as one piece. Keep the layout's existing grid or flex element inside that layer.
4. Load the stylesheet and mount after the markup exists. Pass the containing element to scope the effect. The outer box clips the layer and uses its `::after` for the optional shade.

```html
<link rel="stylesheet" href="scroll-section-reveal.css">
<main id="story">
  <header>…</header>
  <section data-scroll-reveal data-depth="0.35" data-veil="0.06">
    <div data-reveal-layer>
      <div class="existing-layout">…</div>
    </div>
  </section>
</main>
<script src="scroll-section-reveal.js"></script>
<script>
  const reveal = ScrollSectionReveal.mount(document.querySelector('#story'));
</script>
```

Use `reveal.refresh()` after a layout change, or immediately after an existing smooth-scroll engine updates its transforms. For sections added or removed later, call `reveal.destroy()` before mounting again. Destroy on route teardown. The supplied helper reads the document viewport. For a nested scroller, use its inner height, measure each box from its inner top and listen to that scroller.

## Preserve the motion

Measure the **outer box**. Reading the translated child creates a feedback loop. Read all bounds before writing styles. For each section, use viewport height `h`, outer top `y` in viewport coordinates, and `u = min(h, section height)`. The smaller unit keeps short sections from losing all their content behind the edge.

```js
const t = (h - y) / u;
const remaining = t <= 0 ? 1
  : t < 7/15 ? 1 - t / 0.6
  : t < 13/15 ? (2/9) * ((13/15 - t) / 0.4) ** 3
  : 0;
const offsetY = -0.35 * u * remaining;
const shadeOpacity = 0.06 * remaining;
```

Translate the inner layer by `offsetY` pixels on the Y axis. The negative sign hides the tops of letters. The initial linear travel makes the content rise at about 42% of the edge speed. The cubic tail joins at the same speed, then smoothly brings the layout back to ordinary scrolling. Both values reach zero after 86⅔% of one unit.

- **Depth.** Start at 0.35. Lower `data-depth` to 0.18–0.25 for small type or tight mobile layouts. The helper caps depth at 0.55 to keep the contents moving upwards.
- **Shade.** The incoming surface starts slightly darker and clears as it settles. Set `data-veil="0"` for flat colour. Leave text opaque.
- **White on white.** When the user wants two white sections, give both outer boxes a pure white background and keep the text black. Leave the incoming veil at 0.06 for a pale grey entry that clears to white. A thin edge helps separate the sheets. Use `box-shadow: inset 0 1px rgb(0 0 0 / calc(2 * var(--reveal-shade)))` on the incoming box so the line also clears at rest. Compare [the white demo](demo/index.html#white) with [the colour demo](demo/index.html#colour) at the same scroll position.
- **Framing.** Put a substantial line or image near the entering edge. If all the content is vertically centred, the edge can pass through empty space. Keep this a natural section boundary. Avoid pinning, extra scroll distance, CSS transitions on the offset, scroll snapping and wheel interception.
- **Interaction.** Keep fixed controls outside the clipped box. Preserve native scrolling and readable content with scripts disabled. The CSS removes displacement for keyboard focus, and reduced motion removes both displacement and shade.

## Check the result

At a viewport height of 900 px and a section at least that tall, expect the following with default settings.

| Outer top | Inner offset | Shade |
| ---: | ---: | ---: |
| 900 px | −315 px | 6% |
| 630 px | −157.5 px | 3% |
| 480 px | −70 px | 1.33% |
| 300 px | −8.75 px | 0.17% |
| 120 px or higher on screen | 0 px | 0% |

Stop midway through a line. Reverse through the same position and compare both frames. Check for escaping text, a gap at the seam, labels hidden at rest or a jump when fonts load. Also test a phone, a short section, a keyboard link inside the layer and reduced motion. Any scroll buttons or demonstration playback belong to the preview only.
