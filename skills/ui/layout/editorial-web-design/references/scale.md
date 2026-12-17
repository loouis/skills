# Spacing and type scale

Start with the page's own design system. Where a scale is missing, use these two example widths to establish proportions. Recheck the actual copy and font before carrying any value into production. Measurements are CSS pixels inside the content frame, at a 16 px root.

## Spacing

| Relationship | 390 px phone | 1440 px desktop | CSS property |
| --- | ---: | ---: | --- |
| Page inset per side | 14 | 22 | `--ed-edge` |
| Headline inset over an image | 14 | 24 | `--ed-hero-edge` |
| Column gutter | 14 | 19 | `--ed-gutter` |
| Section padding at each end | 60 | 110 | `--ed-section` |
| Top inset for an opening statement | 18 | 26 | `--ed-intro-top` |
| Statement to supporting row | 46 | 153 | `--ed-intro-gap` |
| Section title to content | 46 | 76 | `--ed-heading-gap` |
| Title to filters | 28 | 58 | `--ed-filter-gap` |
| Supporting copy to action | 14 | 27 | `--ed-action-gap` |

Choose one relationship at each boundary. When two ordinary sections meet, measure the sum of the outgoing and incoming padding. If the intended separation is 110 px, give it to one side or split it. At the start of a statement the 26 px inset replaces the regular section padding. Reserve the longer 153 px pause for an opening statement that needs to stand alone.

Use a 12-column row for a caption in columns 1–2, copy in 4–6 and media in 7–12. Widen the copy into column 3 if words begin to stack. Below the point where that stops helping, let the row follow its reading order in a single column. Try 22–32 px between related blocks on a phone.

## Typography

| Role | 390 px phone | 1440 px desktop | Unitless line height |
| --- | ---: | ---: | ---: |
| Short image headline | 57 | 121 | 1.00 or 0.87 for a compact trial |
| Section title | 30 | 58 | 1.10 |
| Opening statement | 27 | 48 | 1.12–1.14 |
| Supporting heading | 22 | 33 | 1.10 |
| Body copy | 16 | 17.6 | 1.42–1.47 |
| Text link | 16 | 17 | 1.20 |
| Navigation and small labels | 14 | 15.7 | 1.22–1.27 |

A 121 px heading in the compact trial has a baseline distance of about 105 px. At the same font size a line height of 1.00 gives 121 px. Keep the two lines centred together so a reviewer sees the change in spacing without a change in placement. Check outlines at full size. A different face, longer words or accents may need more clearance.

Size an introduction against the width of its column. Start near 90% of the inner width on a wide page. On a phone use the available measure. Keep a short supporting column near 36 characters until the copy itself suggests a different measure. Compare natural wrapping, including the final two words. Adjust width before tightening tracking.

## Use the CSS

[The scale](../assets/scale.css) is a scoped starting point. Use a frame with a direct scale child so units follow the actual available width, including in side-by-side previews. Keep the reference frame free of horizontal padding. Put padding on its descendants.

```html
<div class="ed-frame">
  <main class="ed-scale">
    <section class="ed-section">
      <h2 class="ed-heading">Inside the courtyard</h2>
      <div class="ed-row">
        <div class="ed-caption">Materials</div>
        <div class="ed-copy">The walls hold the warmth of the afternoon.</div>
        <figure class="ed-media"><!-- Insert the chosen media here. --></figure>
      </div>
    </section>
  </main>
</div>
```

The two endpoints are connected by a straight line and bounded with `clamp()`. For example the statement increases by 21 px across 1050 px of width. At a 16 px root its middle value is `1.2rem + 2cqi`. To adapt another role, divide its size change by the width change, multiply the result by 100 for the container percentage, and subtract the proportional part from the smaller size to find the fixed intercept. Use relative units for that intercept and both bounds.

Use `--ed-leading` only on the short display block under review. Keep normal tracking by default. For a text link give its inner span a 1 px rule and its outer control a usable target. The example uses a 44 px minimum height at the default root size. Verify focus, wrapping and text enlargement at the actual breakpoint.
