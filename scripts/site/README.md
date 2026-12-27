# Skills gallery

The microsite is offline. Preview it locally in a separate checkout. GitHub links point to the repository, skill READMEs, source files and prompts. Keep the Pages workflow disabled until the site is approved for publication.

The gallery, GitHub skill pages and shared links use the same cover and the same short explanation. Run the commands from the repository root.

## Add a skill

1. Add a record to [skill-pages.json](../skill-pages.json). Its position sets the default browsing order. Keep the exact installable name as the key. Write a short display name, a search title under 80 characters, and a summary describing the result and tool. Give the reader a specific detail to inspect in `lesson`, a short action in `tip` and an `adapt` example for their existing project. Name what to preserve and a concrete check. Both the GitHub page and the Codex and Claude Code prompt choices use that example.
2. Describe what is visible in `alt`. Supply accurate tags, everyday terms in `search` and two distinct `related` skill IDs. Check a broad search and an exact name. The current format is illustrated by `ice-shard-menu`.
3. When a skill has an original public example, add the verified X status ID as a string in [posts.json](posts.json). One post can credit several skills. Use `breakdown` for the follow-up. Check both links while signed out.
4. Choose a 16:9 composition in [render-covers.cjs](render-covers.cjs). Use an existing render, an isolated view of the demo or an illustration in [artwork.cjs](artwork.cjs). Keep the subject readable on a phone. Preserve the real demo screenshot for the **Demo frame** control.
5. Add a motion clip or labelled still comparison for each demo. Keep a static cover for text guides. Check both the gallery card and the full demo.
6. Rebuild and inspect the results. Keep active skill content, covers and their generated pages together when adding a skill.

## Rebuild

The site and checks use Node built-ins. Image capture needs local Chrome and `playwright-core` for covers or Puppeteer for demo screenshots. An existing installation on `NODE_PATH` works. Set `CHROME_PATH` to select a Chrome executable for the cover renderer.

```sh
# Only when the original demo changes
node scripts/build-previews.cjs ice-shard-menu

# When the artwork or render changes
node scripts/site/render-covers.cjs ice-shard-menu
node scripts/site/render-readme-gifs.cjs
node scripts/site/render-small-assets.cjs install

# After any skill or page change
node scripts/build-gallery.cjs
node scripts/validate-skills.cjs
node scripts/site/test-site.cjs
node scripts/build-site.cjs
node scripts/serve-site.cjs
```

The GitHub README and the individual skill guides use GIFs from `assets/featured/`. Featured previews open their GitHub skill guides. Each guide includes a preview, prompts and local demo instructions where available. The `picture` source selects a still for reduced motion. The menu and poster demos play in turn. Scroll Card Stack uses the live scroll position, with larger titles and the key colours from the cover. Run the GIF command before regenerating the guides. The gallery keeps its MP4 previews and still comparisons.

### Pool Sunlight GIF

This preview animates the existing Blender pool. The shafts and the tile highlights use the same 66 light maps. The camera and tile geometry stay fixed. Use a fresh scratch directory outside the repository, Python with NumPy, Blender and FFmpeg.

```sh
python3 scripts/site/render-pool-loop.py "$WORK" --jobs 4
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/site/render-pool-loop.py -- "$WORK" --range 1 67
python3 scripts/site/render-pool-loop.py "$WORK" --encode
```

Add `--cpu` after the frame numbers for CPU rendering. Compare frame 67 with frame 1 before accepting the loop. The GIF uses frames 1–66 at 20 fps, so the join has no extra hold. Review it at phone and desktop widths. Copy only `water-pool-sunlight.gif` from the work folder to `assets/featured/`, then run `node scripts/build-gallery.cjs`. Keep the original demo’s three views for comparing the lighting passes.

### Static covers

The cover renderer writes one 1280 × 720 JPEG for GitHub and shared links and one 768 × 432 WebP for the grid. Omitting the name rebuilds all project covers. Link previews have a separate renderer. The gallery generator also quotes ambiguous YAML descriptions on import, including those from generated families.

Visit [the local build](http://localhost:4317/skills/). Check a phone width and a desktop width, keyboard navigation, reduced motion, the prompt for each agent and opening and closing a demo. The catalog and ordinary links work with JavaScript disabled. Full GSAP playback needs the pinned CDN. Frame inspection works offline.

## Loouis identity

The site follows the device colour scheme until a visitor chooses light or dark. Keep the page background warm white or near black, with #ff0090 on large letters and indicators. Use the higher-contrast link token for small text. Matter Medium 500 sets titles, Matter Regular 400 carries descriptions and Matter Mono Medium 500 marks IDs and keyboard shortcuts. Use the `ss01` alternate and keep the optical space after the k in Skills. The normal public build uses installed typefaces and a system fallback.

On a wide screen, lay out the work in groups of three across 14 columns with 14 px gaps. Give the first project six columns and the others four each. Reverse that rhythm on the next row. Keep all 16:9 compositions uncropped. At 1000 px use two projects per row, then one at 620 px. Index and gallery share links, filters and order. A project code marks the catalogue position before filtering. Keep `S` for main and `B` for review studies. A link such as `#area=motion&layout=index` opens the index with a filter. Motion also shows GSAP wipes, liquid dividers and browser interactions from UI/UX. Source folders and installer groups stay unique. The separate surf guide on GitHub is linked from Blender water and relevant searches. Keep branch files and URLs out of the main sitemap. Use `#use` or `#existing` on a skill page to jump to the corresponding prompt. The comparison tool copies the two selected skill IDs in the URL.

The gallery opens with the Skills title and count beside the description and search field. Stack these on phones. Keep the header and the Loouis footer text-only. Do not restore the pink rings as artwork, a logo or a favicon. The approved cursor artwork stays on the GitHub profile and sharing cards.

### Private proofs and artwork

Keep licensed fonts outside the repository. To preview Matter, set `SKILLS_FONT_DIR` for the build command to an external directory containing `matter-400.woff2`, `matter-500.woff2` and `matter-mono-500.woff2`. Use the webfonts for a host only when the font licence covers it. The Pages workflow has no font directory configured.

```sh
# Private web proof. Serve this build locally over HTTP.
SKILLS_FONT_DIR="$FONT_DIR" node scripts/build-site.cjs "$PROOF"

# Review with explicit filenames and embedded fonts for offline use.
SKILLS_FONT_DIR="$FONT_DIR" node scripts/build-site.cjs "$REVIEW" --review "$SAMPLES"

# Use the black profile artwork for the gallery link preview only.
SKILLS_PROFILE_ART="$PROFILE_PNG" node scripts/site/render-identity.cjs

# Inspect that image and a 1280 × 640 GitHub sharing card outside Git.
SKILLS_PROFILE_ART="$PROFILE_PNG" node scripts/site/render-identity.cjs "$ARTWORK"
```

Use fresh output folders. Keep both proof directories private. The HTML proof embeds its fonts in `assets/type.css`. The HTTP build places WOFF2 in its output. The root README starts with the description, navigation and four examples. Use a separate row for Demo, Code and Prompt across the full table width. Check the 320 px and 390 px layouts. Keep it free of a header image. The black “View my skills” artwork belongs to the profile. Link previews fit the same 1800 × 600 profile PNG on black. If the artwork is unavailable, omit `SKILLS_PROFILE_ART` and set `SKILLS_FONT_DIR` to draw the cursor with WebGL 2 and local Matter. The renderer needs Chrome and `playwright-core`. Only the 1280 × 720 link image belongs in the gallery build. Apply the separate 1280 × 640 sharing card only after approval.

Check the first and last filtered index rows, opening the mobile menu, resetting search, keyboard playback, still labels, a direct index link, navigation without JavaScript and the fallback fonts. Verify both themes at phone, tablet and desktop widths.

## Gallery cards

Use only media that is already public or original demonstration material. Every demo gets one type of card preview. A visitor can hover, focus or use the button. Save Data and reduced motion require a deliberate press. Keep the full demo link and static cover functional without JavaScript.

For motion, register an actual source or capture in [render-motion.cjs](render-motion.cjs). Use Chrome, `playwright-core` and FFmpeg with libx264. Set `CAPTURE` to a fresh folder outside the repository. For example, to regenerate one clip, run the following command.

```sh
node scripts/site/render-motion.cjs "$CAPTURE" scroll-card-stack
```

Check the silent excerpt against its source, including the first and final frames, the aspect ratio and playback speed. Put only the approved MP4 in `assets/motion/<skill-id>.mp4`. The normal build copies it. No video encoding runs on Pages.

For paired stills, list the views in [stills.cjs](stills.cjs). Each view has a short label, a local demo file and an accessible description. Omit the file and description to reuse the cover. Check small screens for cropped subjects and overlapping labels. The build validates these paths.

## Small screens

The installer uses one WebP sheet with a 320 × 180 cell for each main cover. Its ID map keeps the correct cell beside each skill after filtering. After adding a skill or changing a cover, run `node scripts/site/render-small-assets.cjs install` with Chrome and `playwright-core`. Commit the sheet and its JSON map together.

After changing the chapter menu labels or source textures, run `node scripts/site/render-small-assets.cjs ice` with `cwebp` and `hb-subset` on the path. It takes the exact characters used in the article from the original font and resizes the three textures for that view. Check the font licence in [the menu assets](../../assets/chapters/README.md). Compare the article and original demo on a phone and a desktop. Open Chapters with the keyboard and follow all three links.

## Navigation and installations

- [library.cjs](library.cjs) generates the root README groups and `skills.sh.json` together. Every main skill belongs to exactly one group. The package paths and identifiers stay stable.
- [guides.cjs](guides.cjs) describes project collections. [stories.cjs](stories.cjs) pairs original work with demonstrations. Check links, measurements, captions and image descriptions against the underlying study. Keep the distinction between an original project and an illustrative example clear.
- [compare.cjs](compare.cjs) and [compare.js](compare.js) use the actual divider and SVG engines with the same clock for each side. Test `compare/#liquid` and `compare/#gsap`, first play, seeking, replay and the two-skill command.
- [installer.js](installer.js) limits selection to current main skill identifiers. Test project and global scope for each agent and both. Both install links on a skill honour the active prompt format. The installer accepts `&agent=claude-code` and `&agent=both` after the skill IDs in the fragment. The default is Codex. Check that copying only places text on the clipboard. A local `npx skills add . --list` check can confirm package discovery without installing the skills.

## Search and sharing

The generator writes a static title, description, canonical URL, social image and structured data for each published page. Demos link back to their skill. The build checks the HTML, internal links, cover sizes, breadcrumbs and the URL and image entries in `sitemap.xml`. To check an existing build again, run `node scripts/check-site.cjs _site`. Use a new output folder or one previously built by this generator.

Keep task language and spelling variants in [search.js](search.js). Add representative phrases to [test-site.cjs](test-site.cjs), then try a real skill ID, a display name and a verified post URL in the gallery. Check that a matching collection is helpful and that no matches can be reset.

Public links use the URLs in [lib.cjs](../lib.cjs). The optional portfolio address in [collection.cjs](collection.cjs) is blank. Keep portfolio links out of the profile and library while it is paused. Share a skill’s GitHub folder. Local previews can also carry search state, such as `#q=pool+caustics` and `#posts=1`.

The GitHub menu still and the two-effect comparison image are generated from the menu demo and transition curves. To refresh them, run `node scripts/site/render-covers.cjs ice-shard-menu gooey-section-taffy`. Inspect the two skill covers it also renders before committing.

The comparison starts on a still. **Copy pair link** shares the chosen effects. Play or scrub to switch to **Copy frame link**. That button pauses playback and includes the 60 Hz frame number and playback speed in the fragment, for example `#gsap-transition-figure-eight,gsap-transition-signature-loop&frame=26&speed=0.25`.

## Review separate branches locally

[branch-notes.json](branch-notes.json) lists extra examples from public branches. With the matching remote-tracking refs available, set `SAMPLES`, `CAPTURE` and `REVIEW` to fresh directory paths outside the checkout.

```sh
node scripts/site/branch-samples.cjs "$SAMPLES"
node scripts/site/render-covers.cjs --review "$SAMPLES"
node scripts/site/render-motion.cjs "$CAPTURE" --review "$SAMPLES" blender-surf-riding blender-wave-spray blender-waterline-camera
# Inspect the three clips first
mkdir -p "$SAMPLES/assets/motion"
mv "$CAPTURE/extra/assets/motion/"*.mp4 "$SAMPLES/assets/motion/"
node scripts/site/test-site.cjs --review "$SAMPLES"
node scripts/build-site.cjs "$REVIEW" --review "$SAMPLES"
```

Open `index.html` in that review folder. The review uses explicit filenames and links back to each example’s GitHub branch. Branch-only examples carry `noindex` and stay out of the sitemap. Never deploy the review folder. When a skill lands on main, move its copy to `skill-pages.json`, retain its tags, remove `branch` and `folder`, check local links and render its covers in the main checkout.
