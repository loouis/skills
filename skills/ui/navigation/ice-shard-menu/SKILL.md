---
name: ice-shard-menu
description: Build a photographic, blue-lit ice shard as a native button, link or navigation dropdown. Use when a site needs the chipped glass tablet, a transparent stepped-ice menu, or the blue rising-seam close.
---

# Ice Shard Menu

Copy the complete [ice-shard asset folder](assets/ice-shard/) into the receiving site's served static assets. The two registered photographs, translucent pane, cut geometry and bundled Fell italic give the component its appearance. Reuse them together. The canvas lights the button under the pointer and the SVG clips the menu into growing ice. Neither requires a custom backdrop.

Load the stylesheet and **classic deferred script** once. Keep the photos and font beside them. The runtime resolves images relative to its script and the CSS resolves the font relative to itself. In a framework, serve these two files directly from the public assets directory. The custom element enhances its native child on connection and releases its observers and listeners on removal.

```html
<link rel="stylesheet" href="/assets/ice-shard/ice-shard.css">
<script defer src="/assets/ice-shard/ice-shard.js"></script>

<ice-shard>
  <details>
    <summary>Field guide</summary>
    <ul>
      <li><a href="#shelf">The shelf</a></li>
      <li><a href="#basin">The basin</a></li>
    </ul>
  </details>
</ice-shard>
```

Use the site's own label, link list and destinations. For a standalone navigation button, wrap a native anchor, such as `<ice-shard><a href="#notes">Field notes</a></ice-shard>`. For an action, wrap a native `<button type="button">` and bind the site's handler to the button. Use a short inscription that fits on the tablet.

## Fit the host site

- Place the wrapper in the site's header or content. It sizes the trigger independently of the dropdown. Ancestors with clipped overflow may cut the ice off.
- Set CSS custom properties on the wrapper when needed. `--ice-width` controls the button, `--ice-panel-width` the panel (default 120% of the button), `--ice-type-size` the shared label size, and `--ice-font` the shared family. For longer menus, `--ice-list-height` caps the scrollable list. Keep enough space for the longest destination at phone width.
- The inscription is centered in the tablet. Menu text inherits its measured left edge. The dark translucent face preserves contrast while the actual page shows through. Compare the open panel over the host's lightest and darkest areas.
- Preserve the faint blue bottom bevel at rest and the stronger active blue while open. The menu forms downward in 900 ms. Closing retraces the connected terraces in 310 ms, carrying the pool-blue light only along the exposed moving edge. Reduced motion makes disclosure immediate.
- Keep native navigation working. Check tab order, Enter or Space on the disclosure, Escape back to the trigger, outside click, touch, and a quick reversal mid-close. Check multiple menus on a page if the design uses them.

The [working demo](demo/index.html) includes both a dropdown and a standalone link.
