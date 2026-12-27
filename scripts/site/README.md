# Skills gallery

The gallery, GitHub skill pages and shared links use the same cover and the same short explanation. Run the commands from the repository root.

## Add a skill

1. Add a record to [skill-pages.json](../skill-pages.json). Its position sets the default browsing order. Keep the exact installable name as the key. Write a short display name, a search title under 80 characters, and a summary describing the result and tool. Give the reader a specific detail to inspect in `lesson` and a short action in `tip`.
2. Describe what is visible in `alt`. Supply accurate tags, everyday terms in `search` and two distinct `related` skill IDs. Check a broad search and an exact name. The current format is illustrated by `ice-shard-menu`.
3. When a skill has an original public example, add the verified X status ID as a string in [posts.json](posts.json). One post can credit several skills. Use `breakdown` for the follow-up. Check both links while signed out.
4. Choose a 16:9 composition in [render-covers.cjs](render-covers.cjs). Use an existing render, an isolated view of the demo or an illustration in [artwork.cjs](artwork.cjs). Keep the subject readable on a phone. Preserve the real demo screenshot for the **Demo frame** control.
5. Rebuild and inspect the results. Keep active skill content, covers and their generated pages together when adding a skill.

## Rebuild

The site and checks use Node built-ins. Image capture needs local Chrome and `playwright-core` for covers or Puppeteer for demo screenshots. An existing installation on `NODE_PATH` works. Set `CHROME_PATH` to select a Chrome executable for the cover renderer.

```sh
# Only when the original demo changes
node scripts/build-previews.cjs ice-shard-menu

# When the artwork or render changes
node scripts/site/render-covers.cjs ice-shard-menu

# After any skill or page change
node scripts/build-gallery.cjs
node scripts/validate-skills.cjs
node scripts/build-site.cjs
node scripts/serve-site.cjs
```

The cover renderer writes one 1280 × 720 JPEG for GitHub and shared links and one 768 × 432 WebP for the grid. It refreshes `assets/skills-preview.jpg` from nine featured covers. Omitting the name rebuilds all covers. The gallery generator also quotes ambiguous YAML descriptions on import, including those from generated families.

Visit [the local build](http://localhost:4317/skills/). Check a phone width and a desktop width, keyboard navigation, reduced motion, the prompt for each agent and opening and closing a demo. The catalog and ordinary links work with JavaScript disabled. Full GSAP playback needs the pinned CDN. Frame inspection works offline.

## Search and sharing

The generator writes a static title, description, canonical URL, social image and structured data for each published page. Demos link back to their skill. The build checks the HTML, internal links, cover sizes, breadcrumbs and the URL and image entries in `sitemap.xml`. To check an existing build again, run `node scripts/check-site.cjs _site`. Use a new output folder or one previously built by this generator.

Public links use the URLs in [lib.cjs](../lib.cjs). Change the portfolio address in [collection.cjs](collection.cjs) and the root README if it moves. Share a skill’s Pages URL for its dedicated artwork. Example URLs can also carry search state, such as `#q=pool+caustics` and `#posts=1`.

## Review separate branches locally

[branch-notes.json](branch-notes.json) lists extra examples from public branches. With the matching remote-tracking refs available, set `SAMPLES` and `REVIEW` to fresh directory paths outside the checkout.

```sh
node scripts/site/branch-samples.cjs "$SAMPLES"
node scripts/site/render-covers.cjs --review "$SAMPLES"
node scripts/build-site.cjs "$REVIEW" --review "$SAMPLES"
```

Open `index.html` in that review folder. The review uses explicit filenames and links back to each example’s GitHub branch. Branch-only examples carry `noindex` and stay out of the sitemap. Never deploy the review folder. When a skill lands on main, move its copy to `skill-pages.json`, retain its tags, remove `branch` and `folder`, check local links and render its covers in the main checkout.
