---
name: button-underline
description: Add an eased left-to-right underline to text links and buttons. Use for a resting line that sweeps away and redraws, or a line that appears on hover and keyboard focus, with or without an icon.
---

# Button Underline

Use [the stylesheet](assets/button-underline.css) for the timing and geometry. Open the [four examples](demo/index.html) to compare them. Keep the host type, colour, label, destination and action. Scope changes to the requested links or buttons.

## Choose the treatment

| Request | Underline | Icon |
| --- | --- | --- |
| Original arrow link | `sweep` | Up-right arrow |
| Underlined text only | `sweep` | None |
| Arrow with no line until hover | `reveal` | Up-right arrow |
| Text with no line until hover | `reveal` | None |

Treat the icon and the line as independent choices. Removing the icon also removes its gap. For an existing control, preserve its icon unless asked to change it.

## Integrate

Copy the CSS once. Use the existing anchor or router link for navigation and a native button for an action. Wrap the text and optional decorative icon together so the stroke spans their combined width. Keep the 44px target and the focus outline around the visible label.

```html
<a class="button-underline" href="/work"><span>View work</span></a>

<button type="button" class="button-underline" data-underline="reveal">
  <span>Show details<svg data-icon aria-hidden="true" viewBox="0 0 24 24"
    fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"
    stroke-linejoin="round"><path d="M7 17 17 7M7 7h10v10"/></svg></span>
</button>
```

For React projects, copy [ButtonUnderline.tsx](assets/ButtonUnderline.tsx) beside the CSS or adapt its label to the project's existing component. An `href` renders a link. Omit it for an action. The default includes the arrow. Pass `icon={null}` for text only or a decorative SVG for a custom icon.

```tsx
<ButtonUnderline href="/work">View work</ButtonUnderline>
<ButtonUnderline href="/work" icon={null}>View work</ButtonUnderline>
<ButtonUnderline href="/work" underline="reveal">View work</ButtonUnderline>
<ButtonUnderline onClick={openDetails} underline="reveal" icon={null}>Show details</ButtonUnderline>
```

## Preserve the motion

- Sweep clears a 1px stroke towards the right over 280ms. A second stroke draws from the left over 500ms and slows into place. On exit they overlap so there is no extra wipe.
- Reveal skips the first stroke and its delay. It draws immediately on entry and retracts on exit.
- The arrow lifts diagonally by 0.09em. Set `--bu-hover` for a hover colour, such as `#aaa` on black. The default inherits the surrounding colour. Set `--bu-weight` to adjust the line thickness.
- Remove any inherited competing text decoration on this control. Keep both strokes absolutely positioned so the label and its neighbours stay still.

## Check the result

Hover, leave halfway through, hover again and tab through each control. Check that only the intended label reacts, no text jumps and the resting line returns. On touch, activation should work on the first tap. With reduced motion the line changes instantly and the arrow stays still.
