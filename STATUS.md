# STATUS

_Updated 2026-12-27._

## Completed

- The 27 December gallery is [live](https://loouis.github.io/skills/). All 82 pages matched the tested build. The [Editorial Web Design demo](https://loouis.github.io/skills/editorial-web-design/demo/) is available online alongside its local source.

- All four featured README images link to the demos and have reduced motion stills. Ice Shard Menu uses the blue cave. Curved Deck and Scroll Card Stack show live demo interactions. The Pool Sunlight GIF uses 66 new Cycles frames from the existing demo, with shared maps for the rays and floor light. See the [render commands](scripts/site/README.md#pool-sunlight-gif).

- Added [Curved Deck](skills/3d/threejs/threejs-curved-deck/) and the Three.js filter. The demo uses five original posters, an offline Three.js build, touch, keyboard, reduced motion and a 2D fallback. Fabric Hover remains native WebGL 2. Featured README examples give Demo, Code and Prompt their own row. The mobile filters keep a single row of labels.
- Verified 35 skills, 82 release pages and 99 private review pages. Checked 172 prompt choices across 43 examples, all 51 comparison pairs, agent selection and all four featured routes. Tested Curved Deck at 14 viewport sizes, including touch, quick reversals, wraparound, keyboard and fallback paths. The gallery and installer now include the Three.js example.
- [The gallery](scripts/site/README.md) now uses the Loouis colours and type scale. There are two views of the same 35 skills. The 14-column layout alternates the wide image between sides and the compact index shows a thumbnail beside each name. The header pairs the title and count with the description and search. The ring animation, stills, footer badge and favicon have been removed. The README opens with the description, navigation and four featured skills. There is no banner above them. The black “View my skills” cursor is for the profile and link previews.
- The [identity notes](scripts/site/README.md#loouis-identity) cover type, artwork and private previews. The normal build uses installed fonts with a system fallback. Keep licensed Matter files outside Git. Confirm the intended host is covered before enabling them in a deployment.
- The release contains 33 demos, 25 clips, eight still comparisons, five collections and four project breakdowns. Eight additional branch studies stay separate. Keep social links tied to verified posts.
- Earlier baseline covering 80 release URLs and 34 sitemap images, before Curved Deck. Local Lighthouse scored 100 for SEO and accessibility on every URL. Mobile performance for the gallery, installer, comparison and ice article was 96, 100, 100 and 96 on the standard build. With all three webfonts the scores were 84, 100, 100 and 88. A separate Chrome test with direct network and CPU throttling scored 99 on the gallery and 95 on the article. Live performance and rankings need measurement after publication.
- The prior build listed 34 packages in the Skills CLI after quoting 12 YAML descriptions. The text and lesson bodies are unchanged. Keep the packaging step after regenerating skill families.

- [Scroll Section Reveal](skills/motion/scroll/scroll-section-reveal/) now offers Colour, White (fading divider) and Border (constant 1 px divider) in the same Matter demo. Open `demo/index.html#border`. CSS view timelines drive translation and opacity where supported. The JavaScript fallback matches the original curve. Checked both paths, reversal, keyboard, reduced motion, controls, short sections and 320–1711 px layouts. Two headless Chrome wheel traces per white variant at 1280 × 900 (720 px down and back) recorded no paint events or script callbacks during the gesture. Profile again in the receiving project. All 34 library checks and the local site build passed.

- Added a [continuous visibility check](skills/3d/rigging/blender-face-rigging/scripts/sight_line.py) and [guidance for eyelid highlights](skills/3d/rigging/blender-face-rigging/references/motion.md). All 50 Python tests, the reopened Blender rig test and the library validator passed. A visible segment confirms a connection for that pose. Check obstructions, ambiguous depths and the final rendered edges separately.

- Added [paired eyelid traces](skills/3d/rigging/blender-face-rigging/references/motion.md#trace-both-edges-of-the-upper-lid) and [a numerical check](skills/3d/rigging/blender-face-rigging/scripts/lid_contour.py) for curves that flatten while the pupil stays seated. All 39 Python tests, the Blender rig test and repository validation passed. The helper compares supplied traces and leaves occluded sections to the reviewer.

- Added a [second-shadow check](skills/3d/rigging/blender-face-rigging/references/visible-colour.md#check-for-a-second-shadow) and thin-corner checks to Blender Face Rigging. The profile test requires ordered contrast on one visible surface. All 30 Python checks, the saved Blender fixture and the library validator passed. Inspect the original contact and calibrate the threshold for each shot.

- Added [visible colour checks](skills/3d/rigging/blender-face-rigging/references/visible-colour.md) to Blender Face Rigging. The helper distinguishes hidden and edge-only views from a dark interior or an isolated mark. Seven synthetic checks, sixteen existing Python tests, the reopened Blender rig and the library validator passed. Inspect the excluded border separately and calibrate thresholds on the receiving shot.

- Added [Fabric Hover](skills/ui/interactions/fabric-hover/) with five materials, optional tilt, a reversible gallery pull and a four-print demo. Sixteen numerical tests and 29 independent portfolio checks passed. Tested Chrome, macOS WebKit and iPhone and iPad simulators. See the [performance guide](skills/ui/interactions/fabric-hover/references/performance.md) for the benchmark and the limits of short traces. Confirm sustained frame rates on target hardware.

- Added [live proximity checks](skills/3d/rigging/blender-face-rigging/references/motion.md#check-the-surface-that-receives-the-shadow) to Blender Face Rigging. Verify distance and signed height on the mesh that receives the shadow. The fixture catches stale contact, a reversed sign and invalid fields. Both choices of equidistant surface passed under nonuniform scale. All sixteen Python tests and the Blender rig test passed. Check the rendered transition when the nearest point changes.

- Added [contact and material checks](skills/3d/rigging/blender-face-rigging/references/motion.md) to Blender Face Rigging. Compare detached regions at multiple sampling densities and separate output exposures from intermediate poses. Verify a shader probe against its expected range after reopening a rig. Sixteen Python tests and the Blender rig test passed. Review the rendered motion for visibility and timing.

- Added two [motion tests for Blender Face Rigging](skills/3d/rigging/blender-face-rigging/references/motion.md). Compare exposed eye white with visible iris and pupil area. Check a corrective against its own muted surface at the same pose, including partial weights. Six surface tests including protected landmarks and seven motion tests passed. Keep vertex correspondence fixed and check renders for contact shadows and distant collisions.

- Added [blink timing and skin checks](skills/3d/rigging/blender-face-rigging/references/motion.md) to Blender Face Rigging. Measure how quickly a connected eye opens, compare exposed skin across takes and inspect highlight channels separately. The checker caught a deliberately abrupt reveal. Blender rig and fitting tests, five motion regressions, the sample skin report and a reopened 97-pose study passed. Thresholds are shot-specific. Review the rendered motion too.

- Extended [Blender Face Rigging](skills/3d/rigging/blender-face-rigging/) with 24 suggested landmarks, visual corrections, a reviewed binding step and 26 regional controls plus an optional tongue. Tested three performances and a custom sequence on two original practice heads, including OBJ and GLB round trips for one head. Ten saved studies passed 4,618 samples at eight steps per frame. The fit requires separate round eyeballs and a suitable mouth opening. Recheck each new model. Blender 5.3 regression tests, the skill validator, gallery and site build passed.

- Added [Blender Face Rigging](skills/3d/rigging/blender-face-rigging/) under 3D / Rigging. The original Cycles dragon study has 48 frames, paired control curves and an editable scene generator. Blender 5.3 tests cover driver conflicts, a constant expression, rigid drift, changing rest coordinates, eyelid contact and a duplicate loop endpoint. Checked 97 poses and 98 whole-frame eye windows in the saved example. Verified all 48 demo tiles and four browser widths. Artist review remains necessary for other rigs and cameras.

- Added [Button Underline](skills/ui/navigation/button-underline/) with a CSS sweep or hover reveal, optional arrow, React component and four live examples. Verified motion timing, keyboard focus, reduced motion, touch, both themes, the markup dialogs and 320–1280px layouts. React strict type checks and all 31 skill checks passed.

- Added [Editorial Web Design](skills/ui/layout/editorial-web-design/) with a responsive type and spacing scale, scoped CSS and review guidance. The original offline study compares three layouts and two line heights. The package uses relative links only. All 30 skills validate. The demo passed 72 layout checks, keyboard navigation and enlarged text checks at five widths.

- Added [Ice Shard Menu](skills/ui/navigation/ice-shard-menu/) under UI / Navigation. The dependency-free component enhances native buttons, links and disclosures with local ice artwork, a transparent panel, a pointer glint and a 310 ms blue rising seam. The ocean atlas demo passed desktop and touch navigation, keyboard, reduced motion, native links with JavaScript disabled, two SVG instances, and disconnect/reconnect checks. All 29 skills validate.

- Added [Scroll Card Stack](skills/motion/scroll/scroll-card-stack/) under the new Motion / Scroll category: a pinned section of stacking cards where each card's place, size and shade and each item's name, line, button and key colour are worked out from the scroll position every frame (after Eduard Bodak's slider-label post, credited in `REFERENCES.md`). Generic framework-free starter in `assets/` (HTML, CSS, JS) and a demo with a live readout of `p`. Checked in a browser at desktop and 375px widths: values at p = 0, 1, 1.5, 2.25 and 4, the plain list without `[data-on]`, no console errors, no sideways scroll on phones. A real reduced-motion setting change and Lenis were not exercised in the starter. All library skills validate.

- Added [BMX Trick Analysis](skills/motion/sports/bmx-trick-analysis/) under Motion / Sports. The method follows the body, frame and steering across a shared timeline. Checked the local sampler against variable frame timestamps and compared an earlier and revised 360 X-up. Added an ordinary-air example and checks for independent wheel alignment, turn timing through contact, rear-axle motion and elbow recovery across jump strengths. Compared full-speed and slow playback, with identical game scores and landings with the style on and off. All 26 skills validate. Future rider-specific notes stay in the receiving project.

- Added [Water Pouring](skills/3d/fluids/water-pouring/). Its original generic Cycles example follows a dry glass through a controlled fill, gas return and film rupture. Five model tests passed. Inspected CPU renders in Blender 5.3, a cylindrical adaptation, all 613 decoded demo frames and desktop/mobile playback. All 25 skills validate. Flow, film timing and drop motion are illustrative. GPU rendering remains unverified for the portable example.

- Added `motion-director-film` under the new `skills/motion/film/` category, adapted from @minchoi's public motion director prompt (credited in `REFERENCES.md`). It turns the prompt into a procedural skill: brief template with defaults for blank lines, four modes, asset and craft rules, audio-first `timing.json`, frame-based build, gated workflow, independent critic loop and a measured quality bar with ffprobe/ffmpeg checks. Text-only skill with no `demo/`; no film has been rendered with it yet. All 22 library skills validate. Committed locally; no push requested.

- Splash branch studies now distinguish camera-plane displacement from rigid cross-section rotation and document rejected triangular webs, post-cache scallops and folded lips. These refine construction/diagnosis guidance without promoting an unfinished upper-plume result or changing the generic demo.

- Water Product Splash now records stage-by-stage cached-region checks, rejected exact-checkpoint claims, and the tested planar temporary cap/direct-bisect/exact-splice repair. Closure does not establish natural appearance; the production crop review is still pending. Portable and installed guidance match, and all21 library skills validate.

- Added `water-product-splash` (Water · Product Splash) under `skills/3d/fluids/`. It records broad-fold/edge-breakup hierarchy, ray-guided reflections, exact native/filter settings, retained failures, product adaptation and an explicit learn-as-you-work process. New portable Blender helpers configure sources, freeze a baked frame and refine a bounded membrane; the separate original demo demonstrates optics only.
- Splash package validation: 12 native helper checks including a tiny three-frame liquid bake and frozen reopening, 7 saved-demo checks, and 7 desktop/mobile browser checks pass. Generic full/native raw/denoised evidence inspected. No private source assets were copied; source-study 8.1 remains an assistant still assessment and does not transfer to the demo or motion. A matching Codex skill is installed. This addition is committed locally; no push was requested.

- Added `water-optics-clear-studio` under `skills/3d/fluids/`, adapting the established clear-water skill for public use. Includes portable droplet/cavity/fold generators, exact curved-contact field/settings, reflection and contact diagnostics, separate still/motion review, scoring helper and generic interactive demo. Positive source feedback selects the small-ripple water direction; its 9.0 remains a scoped assistant score.
- Validation: three fresh 640×640 CPU Blender 5.2.1 renders with saved-scene reopen checks and same-render raw evidence; six field tests; 2,033,070 original/portable field values agree exactly. Desktop/mobile demo, image/box toggles and clean console inspected. New demo images have no production beauty score; complete contact motion and equilibrium physics remain unvalidated.
- Source-project scenes, client identifiers, reference images, private paths and historical asset manifests remain outside the public package. Original project/installed skill retain their private evidence; the portable library copy is maintained here. Publishing this one skill was explicitly requested.
- Added `blender-screen-water` under the new `skills/3d/fluids/` category. The portable recipe preserves a top-fed FLIP sheet, clear-water optics, charcoal backing, feathered reflection cards, deterministic Cold/Hot bubble geometry, six-second encoding with a 3–6 second repeat, and downward clearing/fade timing.
- Public adaptation uses explicit input/output paths and tool discovery, prepares jobs without executing renders, pins recipe/cache/settings hashes, protects existing outputs and writes render frames atomically. Kept private source packages intact; excluded project identifiers, workstation paths, reference/provenance manifests, caches, scenes, movies and fonts.
- Created two original generic Blender material-study stills on a mathematical folded slab, plus a portable generator, native JPEG downloads, detail toggle and playback-mapping demo. These are not a FLIP bake or production-motion proof. The skill package is about 600 KB including its images.
- Water validation: six Python preparation/cache/encoding tests; three Node playback/timing tests; Blender 5.2.1 configure/save/reopen checks without baking; two 480 × 1800 CPU Cycles renders at a 64-sample ceiling; desktop/mobile browser checks including a real synthetic clip, repeat-to-three-seconds, reduced-motion poster and cleanup. Native stills/detail views inspected. Full fluid simulation, production loop appearance, GPU backends and physical display hardware remain unverified in this adaptation.
- All 21 skills in 6 categories pass repository validation. New-skill validation, relative links, Python syntax, public-content checks and generated indexes/galleries pass. Added fluid workflow and verification conventions to `AGENTS.md`; `CLAUDE.md` still imports it.
- Existing library: nine generated gooey-section skills, six GSAP transitions, two masking skills and the polished-metal skill. Previous source-parity, masking browser and material-preservation checks remain recorded in their packages/history.

## Current

- The 27 December release covers 35 skills. The preflight verified 82 pages, 2,035 internal references, 35 sitemap images and all 15 comparison engines. Preserve the separate branch samples and keep personal launch materials outside the deployment.

- Active `water-product-splash` refinement now records one-time evaluated-mesh reuse versus repeated subdivision memory, manifold-versus-optical-boundary checks, bounded trail reconstruction, preservation of accidentally removed closed pieces, and a depth twist for a stiff root fold. Two local visual gates hold in full-quality checks, while the receiving project's upper plume remains below its target. New branch-field lessons distinguish smooth boundary weights from a natural silhouette and preserve detached droplet shapes. All21 library skills validate; matching Codex references are synchronized. Generic demo/helpers and private source assets remain unchanged; no whole-image, user or motion approval.

- This public repository is `loouis/skills`; verify the active checkout and remote before changes. Everything committed by 11 November 2026 is pushed, including the splash, film, coastal-interior and pool skills. No production scene, film, app-wide installation or website deployment is included.
- `vector-masking` and `logo-mask-motion` teach the same method with different entrypoints. Both contain the open-line/ring construction update; keep them in step until Louis decides whether to consolidate them.
- Gooey skills remain generated from the private labs source; see `AGENTS.md` before rebuilding. Page-transition shared cores remain identical except for defaults; “Suite” provisionally aliases Tidal sweep.
- The expanding scroll panel remains a prototype, excluded from installation/generated skill lists; background and content remain siblings.

## Decisions

- Add groups/categories with their first skill. Vector masking is classified by construction technique; fluid generation belongs under 3D.
- Public visual examples use original generic geometry. Distinguish recipe/setup tests and material proxies from validated production simulations. A higher pixel count does not add simulation detail, and a movie under glass remains flat internal imagery.
- Keep one skill per commit and publish when requested. Preserve existing outputs and use fresh working directories outside the skill for render jobs.

## Next

- After a Pages deployment, check the gallery, the four featured demos and the installer using the published URLs. Keep the About description aligned with the first README sentence.
- Review native probes and at least two repeated cycles whenever the water recipe is used for a new production bake, resolution or display integration.
- Continue masking/transition validation in receiving projects and material testing on other Blender versions. Package the expanding panel controller when requested.

## Blockers

- None for the portable skill/library integration.

-14October: suspended-splash review lesson now records the demonstrated distinction between three passed local gates and a newly exposed whole-frame exit defect. Scores remain scoped; no generic10/10 preset or motion claim.

-14October: splash diagnosis now distinguishes unchanged exterior coordinates from unchanged topology after Boolean cuts; exact face restoration repaired a closedness failure, but its eye-like opening was rejected visually. Construction notes cover checking both ends of a bounded twist and restoring first-drop separation.

## Coastal interior render — 19 October 2026

- Added `coastal-interior-render` under `skills/3d/interiors/` in the active SSD working copy. The complete package includes 12 reference chapters, portable render/review helpers, generic demo assets and source attribution. Existing motion and fluid skills are preserved.
- The relocated files are byte-verified against the original package. No production apartment scenes or licensed reference pixels are bundled. The original checkout remains a recovery copy; current work uses this repository.
- Location correction only: existing native-demo validation remains historical evidence, not a new scene render or quality claim. Validation from this checkout passes: all 23 library skills, three helper tests, the skill validator and 42 local reference/demo links. GitHub publication remains unperformed.

## Water pool sunlight — 10 November 2026

- Added `water-pool-sunlight` (Water Pool · Sunlight) under `skills/3d/fluids/`: sunlight on a pool floor and sun rays through the water, both read from one ray-density map. The package was written and first tested outside this repository; it arrived as 20 files and was copied in unchanged apart from the two fixes below.
- Committed and pushed on 11 November 2026 at Louis's request, with a README intro line. Before publishing, the package, repository and unpushed history were searched for other people's repository names (none) and for private paths and emails (none in what was published). The name stays; no credit was added, and the demo pool's look has no separate approval.
- Fixes made here: the three demo renders carried the path of the `.blend` they were rendered from in a JPEG comment, which the validator does not read. That one comment was removed from each file without re-encoding (picture data identical), and `scripts/render_demo.py` now turns off Blender's file-name metadata so a rebuild does not write it again. `demo/preview.jpg` was rebuilt with `build-previews.cjs`.
- Checked here, Blender 5.2.1 LTS on the CPU with 8 threads: all 24 skills pass the validator; a `--draft` demo render into a fresh outside folder (map 42 s, render 120 s) gave the expected pool and its images carry no path; the full demo render (1280 × 720, 320 samples; map 152 s, render 921 s on a busy machine) matched `demo/both.jpg` pixel for pixel; a second run into the same folder was refused; the demo page's three buttons change the picture, label, note and alternative text at 1280 × 720 and 375 × 812 with an empty console; 12 local links resolve. DEMOS.md, SCREENSHOTS.md/.html and the generated README lists were rebuilt; the README hero picture was not.
- Not checked here: the GPU path, a full loop of maps, `--subject`, `--metres`, the two helper scripts on their own, any other Blender version.

## GitHub title — 11 November 2026

- The GitHub About description, which GitHub uses for the page title and search results show as `loouis/skills: …`, was the outdated "Claude Code skills that rebuild effects from my motion labs, exactly". It is now the README's opening line: "Agent skills for web designers and 3D builders using Claude Code, Codex and other AI coding agents" (set live with `gh repo edit`; Louis chose the audience wording over a first version that listed web motion, interfaces and 3D rendering). The README line was changed to match, and `AGENTS.md` records that the two change together.
- Search results update when Google next crawls the page. The repo name stays lowercase `skills`.

## Search pages — 11 November 2026

- Every skill folder now has a generated `README.md` landing page, the page GitHub shows for the folder: a search title (name first, then a plain phrase such as "pool caustics and underwater sun rays in Blender"), the short description, the preview with descriptive alternative text, demo/prompt/skill links, the full description, install steps for Claude Code, Codex and other agents, tags and links to the other skills in the category. Titles and tags live in `scripts/skill-pages.json`; `build-gallery.cjs` writes the pages and the validator fails when an entry is missing or a page is stale.
- The README and category lists now link to those pages instead of `SKILL.md`; gallery images have descriptive alternative text. The README intro gained lines for page transitions, logo motion, film and interiors, and the 3D and water category intros name what they cover (FLIP water, splashes, caustics, underwater sun rays). The README folder layout was brought up to date.
- Added 20 repository topics on GitHub (agent-skills, claude-code, claude-skills, codex, ai-agents, blender, blender-cycles, 3d-rendering, fluid-simulation, caustics, god-rays, gsap, page-transitions, scroll-animation, web-animation, motion-design, svg-animation, logo-animation, remotion, webflow).
- Checked: validator passes all 24 skills and fails when a landing page is removed; 452 local links in the changed Markdown resolve. Not done: GitHub's social preview image can only be set in the repository's web settings. Search engines pick up the changes when they next crawl.

## Live site — 11 November 2026

- GitHub Pages is on (built by GitHub Actions) at https://loouis.github.io/skills/, which is now the repository's homepage. `.github/workflows/pages.yml` runs the validator and `scripts/build-site.cjs` on every push to `main` and deploys the result; `_site/` is not committed. The site has a home page grouped by category, a page per skill with its search title, description, canonical address, Open Graph image, tags, install steps and structured data, every demo running live at `/<skill-name>/demo/` (with a description added to the copy), a sitemap and a 404 page.
- The README, each skill's landing page, DEMOS.md and the screenshot gallery now link to the live demos. `scripts/serve-site.cjs` previews the built site locally; the Skills project's `.claude/launch.json` runs it as `skills-site`.
- Checked: all 23 demos load in a browser from the local build with no console errors, the pool skill page fits a 375 px screen, 523 links in the built pages resolve, and the first deploy succeeded. On the live site the home page, skill and demo pages, preview images, demo JavaScript modules (served as JavaScript), sitemap, styles and 404 all answer correctly. Not done: submitting the sitemap to Google Search Console (needs Louis's Google account) and the social preview image.

## Branching rosette

Added a Blender skill for reconstructing coral-like radial forms from a still or short turn. It covers the editable scaffold, fused junctions, depth at openings, amber tip highlights, surface-bound pigment and held-out visual checks. The original procedural example renders 145 guide splines and their fused surface from the same camera. The saved scene reopened in Blender 5.3. The public example uses original geometry and the reference artist is credited in the skill.
