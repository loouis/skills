# Skill Demos

Every visual skill has a portable demo, a rendered preview and the exact prompt to recreate or remix it.

## Folder contract

```text
skills/<category>/<skill-name>/
  demo/
    index.html     # standalone page: inline CSS, relative paths, no build step
    PROMPT.md      # minimal, recreation and remix prompts
    preview.jpg    # 1280 x 720 browser render
```

A demo may load the skill's own files from `../assets/`, so the skill folder stays the unit you copy.

## Run a demo

Open `demo/index.html` straight in a browser, or serve the skill folder:

```bash
python3 -m http.server 4173 -d skills/<category>/<skill-name>
```

Then visit http://localhost:4173/demo/.

## Rebuild

```bash
node scripts/build-previews.cjs      # render demo/preview.jpg (needs puppeteer)
node scripts/build-gallery.cjs       # this file, SCREENSHOTS.md/.html, README lists
node scripts/validate-skills.cjs     # check every skill against the folder contract
```

## Library coverage

- Total: 42
- With demos: 40
- 3d/fluids: 13
- 3d/interiors: 1
- 3d/materials: 1
- 3d/organic-forms: 1
- 3d/rigging: 1
- motion/film: 1
- motion/logo: 1
- motion/scroll: 2
- motion/sports: 1
- ui/interactions: 1
- ui/layout: 1
- ui/masking: 1
- ui/navigation: 2
- ui/page-transitions: 6
- ui/sections: 9

## Demo index

| Skill | Category | Live demo | Source | Preview | Prompt |
| --- | --- | --- | --- | --- | --- |
| blender-barrel-wave | 3d/fluids | Run locally | [HTML](skills/3d/fluids/blender-barrel-wave/demo/index.html) | [Preview](skills/3d/fluids/blender-barrel-wave/demo/preview.jpg) | [Prompt](skills/3d/fluids/blender-barrel-wave/demo/PROMPT.md) |
| blender-ocean-water | 3d/fluids | Run locally | [HTML](skills/3d/fluids/blender-ocean-water/demo/index.html) | [Preview](skills/3d/fluids/blender-ocean-water/demo/preview.jpg) | [Prompt](skills/3d/fluids/blender-ocean-water/demo/PROMPT.md) |
| blender-screen-water | 3d/fluids | [Open](https://loouis.github.io/skills/blender-screen-water/demo/) | [HTML](skills/3d/fluids/blender-screen-water/demo/index.html) | [Preview](skills/3d/fluids/blender-screen-water/demo/preview.jpg) | [Prompt](skills/3d/fluids/blender-screen-water/demo/PROMPT.md) |
| blender-surf-riding | 3d/fluids | Run locally | [HTML](skills/3d/fluids/blender-surf-riding/demo/index.html) | [Preview](skills/3d/fluids/blender-surf-riding/demo/preview.jpg) | [Prompt](skills/3d/fluids/blender-surf-riding/demo/PROMPT.md) |
| blender-surfboard-wake | 3d/fluids | Run locally | [HTML](skills/3d/fluids/blender-surfboard-wake/demo/index.html) | [Preview](skills/3d/fluids/blender-surfboard-wake/demo/preview.jpg) | [Prompt](skills/3d/fluids/blender-surfboard-wake/demo/PROMPT.md) |
| blender-underwater-barrel | 3d/fluids | Run locally | [HTML](skills/3d/fluids/blender-underwater-barrel/demo/index.html) | [Preview](skills/3d/fluids/blender-underwater-barrel/demo/preview.jpg) | [Prompt](skills/3d/fluids/blender-underwater-barrel/demo/PROMPT.md) |
| blender-waterline-camera | 3d/fluids | Run locally | [HTML](skills/3d/fluids/blender-waterline-camera/demo/index.html) | [Preview](skills/3d/fluids/blender-waterline-camera/demo/preview.jpg) | [Prompt](skills/3d/fluids/blender-waterline-camera/demo/PROMPT.md) |
| blender-wave-spray | 3d/fluids | Run locally | [HTML](skills/3d/fluids/blender-wave-spray/demo/index.html) | [Preview](skills/3d/fluids/blender-wave-spray/demo/preview.jpg) | [Prompt](skills/3d/fluids/blender-wave-spray/demo/PROMPT.md) |
| threejs-underwater-optics | 3d/fluids | Run locally | [HTML](skills/3d/fluids/threejs-underwater-optics/demo/index.html) | [Preview](skills/3d/fluids/threejs-underwater-optics/demo/preview.jpg) | [Prompt](skills/3d/fluids/threejs-underwater-optics/demo/PROMPT.md) |
| water-optics-clear-studio | 3d/fluids | [Open](https://loouis.github.io/skills/water-optics-clear-studio/demo/) | [HTML](skills/3d/fluids/water-optics-clear-studio/demo/index.html) | [Preview](skills/3d/fluids/water-optics-clear-studio/demo/preview.jpg) | [Prompt](skills/3d/fluids/water-optics-clear-studio/demo/PROMPT.md) |
| water-pool-sunlight | 3d/fluids | [Open](https://loouis.github.io/skills/water-pool-sunlight/demo/) | [HTML](skills/3d/fluids/water-pool-sunlight/demo/index.html) | [Preview](skills/3d/fluids/water-pool-sunlight/demo/preview.jpg) | [Prompt](skills/3d/fluids/water-pool-sunlight/demo/PROMPT.md) |
| water-pouring | 3d/fluids | [Open](https://loouis.github.io/skills/water-pouring/demo/) | [HTML](skills/3d/fluids/water-pouring/demo/index.html) | [Preview](skills/3d/fluids/water-pouring/demo/preview.jpg) | [Prompt](skills/3d/fluids/water-pouring/demo/PROMPT.md) |
| water-product-splash | 3d/fluids | [Open](https://loouis.github.io/skills/water-product-splash/demo/) | [HTML](skills/3d/fluids/water-product-splash/demo/index.html) | [Preview](skills/3d/fluids/water-product-splash/demo/preview.jpg) | [Prompt](skills/3d/fluids/water-product-splash/demo/PROMPT.md) |
| coastal-interior-render | 3d/interiors | [Open](https://loouis.github.io/skills/coastal-interior-render/demo/) | [HTML](skills/3d/interiors/coastal-interior-render/demo/index.html) | [Preview](skills/3d/interiors/coastal-interior-render/demo/preview.jpg) | [Prompt](skills/3d/interiors/coastal-interior-render/demo/PROMPT.md) |
| blender-polished-chrome | 3d/materials | [Open](https://loouis.github.io/skills/blender-polished-chrome/demo/) | [HTML](skills/3d/materials/blender-polished-chrome/demo/index.html) | [Preview](skills/3d/materials/blender-polished-chrome/demo/preview.jpg) | [Prompt](skills/3d/materials/blender-polished-chrome/demo/PROMPT.md) |
| branching-rosette | 3d/organic-forms | [Open](https://loouis.github.io/skills/branching-rosette/demo/) | [HTML](skills/3d/organic-forms/branching-rosette/demo/index.html) | [Preview](skills/3d/organic-forms/branching-rosette/demo/preview.jpg) | [Prompt](skills/3d/organic-forms/branching-rosette/demo/PROMPT.md) |
| blender-face-rigging | 3d/rigging | [Open](https://loouis.github.io/skills/blender-face-rigging/demo/) | [HTML](skills/3d/rigging/blender-face-rigging/demo/index.html) | [Preview](skills/3d/rigging/blender-face-rigging/demo/preview.jpg) | [Prompt](skills/3d/rigging/blender-face-rigging/demo/PROMPT.md) |
| logo-mask-motion | motion/logo | [Open](https://loouis.github.io/skills/logo-mask-motion/demo/) | [HTML](skills/motion/logo/logo-mask-motion/demo/index.html) | [Preview](skills/motion/logo/logo-mask-motion/demo/preview.jpg) | [Prompt](skills/motion/logo/logo-mask-motion/demo/PROMPT.md) |
| scroll-card-stack | motion/scroll | [Open](https://loouis.github.io/skills/scroll-card-stack/demo/) | [HTML](skills/motion/scroll/scroll-card-stack/demo/index.html) | [Preview](skills/motion/scroll/scroll-card-stack/demo/preview.jpg) | [Prompt](skills/motion/scroll/scroll-card-stack/demo/PROMPT.md) |
| scroll-section-reveal | motion/scroll | [Open](https://loouis.github.io/skills/scroll-section-reveal/demo/) | [HTML](skills/motion/scroll/scroll-section-reveal/demo/index.html) | [Preview](skills/motion/scroll/scroll-section-reveal/demo/preview.jpg) | [Prompt](skills/motion/scroll/scroll-section-reveal/demo/PROMPT.md) |
| fabric-hover | ui/interactions | [Open](https://loouis.github.io/skills/fabric-hover/demo/) | [HTML](skills/ui/interactions/fabric-hover/demo/index.html) | [Preview](skills/ui/interactions/fabric-hover/demo/preview.jpg) | [Prompt](skills/ui/interactions/fabric-hover/demo/PROMPT.md) |
| editorial-web-design | ui/layout | Run locally | [HTML](skills/ui/layout/editorial-web-design/demo/index.html) | [Preview](skills/ui/layout/editorial-web-design/demo/preview.jpg) | [Prompt](skills/ui/layout/editorial-web-design/demo/PROMPT.md) |
| vector-masking | ui/masking | [Open](https://loouis.github.io/skills/vector-masking/demo/) | [HTML](skills/ui/masking/vector-masking/demo/index.html) | [Preview](skills/ui/masking/vector-masking/demo/preview.jpg) | [Prompt](skills/ui/masking/vector-masking/demo/PROMPT.md) |
| button-underline | ui/navigation | [Open](https://loouis.github.io/skills/button-underline/demo/) | [HTML](skills/ui/navigation/button-underline/demo/index.html) | [Preview](skills/ui/navigation/button-underline/demo/preview.jpg) | [Prompt](skills/ui/navigation/button-underline/demo/PROMPT.md) |
| ice-shard-menu | ui/navigation | [Open](https://loouis.github.io/skills/ice-shard-menu/demo/) | [HTML](skills/ui/navigation/ice-shard-menu/demo/index.html) | [Preview](skills/ui/navigation/ice-shard-menu/demo/preview.jpg) | [Prompt](skills/ui/navigation/ice-shard-menu/demo/PROMPT.md) |
| gsap-transition-diagonal-tide | ui/page-transitions | [Open](https://loouis.github.io/skills/gsap-transition-diagonal-tide/demo/) | [HTML](skills/ui/page-transitions/gsap-transition-diagonal-tide/demo/index.html) | [Preview](skills/ui/page-transitions/gsap-transition-diagonal-tide/demo/preview.jpg) | [Prompt](skills/ui/page-transitions/gsap-transition-diagonal-tide/demo/PROMPT.md) |
| gsap-transition-double-swell | ui/page-transitions | [Open](https://loouis.github.io/skills/gsap-transition-double-swell/demo/) | [HTML](skills/ui/page-transitions/gsap-transition-double-swell/demo/index.html) | [Preview](skills/ui/page-transitions/gsap-transition-double-swell/demo/preview.jpg) | [Prompt](skills/ui/page-transitions/gsap-transition-double-swell/demo/PROMPT.md) |
| gsap-transition-figure-eight | ui/page-transitions | [Open](https://loouis.github.io/skills/gsap-transition-figure-eight/demo/) | [HTML](skills/ui/page-transitions/gsap-transition-figure-eight/demo/index.html) | [Preview](skills/ui/page-transitions/gsap-transition-figure-eight/demo/preview.jpg) | [Prompt](skills/ui/page-transitions/gsap-transition-figure-eight/demo/PROMPT.md) |
| gsap-transition-signature-loop | ui/page-transitions | [Open](https://loouis.github.io/skills/gsap-transition-signature-loop/demo/) | [HTML](skills/ui/page-transitions/gsap-transition-signature-loop/demo/index.html) | [Preview](skills/ui/page-transitions/gsap-transition-signature-loop/demo/preview.jpg) | [Prompt](skills/ui/page-transitions/gsap-transition-signature-loop/demo/PROMPT.md) |
| gsap-transition-suite | ui/page-transitions | [Open](https://loouis.github.io/skills/gsap-transition-suite/demo/) | [HTML](skills/ui/page-transitions/gsap-transition-suite/demo/index.html) | [Preview](skills/ui/page-transitions/gsap-transition-suite/demo/preview.jpg) | [Prompt](skills/ui/page-transitions/gsap-transition-suite/demo/PROMPT.md) |
| gsap-transition-wide-tide | ui/page-transitions | [Open](https://loouis.github.io/skills/gsap-transition-wide-tide/demo/) | [HTML](skills/ui/page-transitions/gsap-transition-wide-tide/demo/index.html) | [Preview](skills/ui/page-transitions/gsap-transition-wide-tide/demo/preview.jpg) | [Prompt](skills/ui/page-transitions/gsap-transition-wide-tide/demo/PROMPT.md) |
| gooey-section-drift | ui/sections | [Open](https://loouis.github.io/skills/gooey-section-drift/demo/) | [HTML](skills/ui/sections/gooey-section-drift/demo/index.html) | [Preview](skills/ui/sections/gooey-section-drift/demo/preview.jpg) | [Prompt](skills/ui/sections/gooey-section-drift/demo/PROMPT.md) |
| gooey-section-elastic | ui/sections | [Open](https://loouis.github.io/skills/gooey-section-elastic/demo/) | [HTML](skills/ui/sections/gooey-section-elastic/demo/index.html) | [Preview](skills/ui/sections/gooey-section-elastic/demo/preview.jpg) | [Prompt](skills/ui/sections/gooey-section-elastic/demo/PROMPT.md) |
| gooey-section-goo | ui/sections | [Open](https://loouis.github.io/skills/gooey-section-goo/demo/) | [HTML](skills/ui/sections/gooey-section-goo/demo/index.html) | [Preview](skills/ui/sections/gooey-section-goo/demo/preview.jpg) | [Prompt](skills/ui/sections/gooey-section-goo/demo/PROMPT.md) |
| gooey-section-honey | ui/sections | [Open](https://loouis.github.io/skills/gooey-section-honey/demo/) | [HTML](skills/ui/sections/gooey-section-honey/demo/index.html) | [Preview](skills/ui/sections/gooey-section-honey/demo/preview.jpg) | [Prompt](skills/ui/sections/gooey-section-honey/demo/PROMPT.md) |
| gooey-section-peel | ui/sections | [Open](https://loouis.github.io/skills/gooey-section-peel/demo/) | [HTML](skills/ui/sections/gooey-section-peel/demo/index.html) | [Preview](skills/ui/sections/gooey-section-peel/demo/preview.jpg) | [Prompt](skills/ui/sections/gooey-section-peel/demo/PROMPT.md) |
| gooey-section-slosh | ui/sections | [Open](https://loouis.github.io/skills/gooey-section-slosh/demo/) | [HTML](skills/ui/sections/gooey-section-slosh/demo/index.html) | [Preview](skills/ui/sections/gooey-section-slosh/demo/preview.jpg) | [Prompt](skills/ui/sections/gooey-section-slosh/demo/PROMPT.md) |
| gooey-section-taffy | ui/sections | [Open](https://loouis.github.io/skills/gooey-section-taffy/demo/) | [HTML](skills/ui/sections/gooey-section-taffy/demo/index.html) | [Preview](skills/ui/sections/gooey-section-taffy/demo/preview.jpg) | [Prompt](skills/ui/sections/gooey-section-taffy/demo/PROMPT.md) |
| gooey-section-twin | ui/sections | [Open](https://loouis.github.io/skills/gooey-section-twin/demo/) | [HTML](skills/ui/sections/gooey-section-twin/demo/index.html) | [Preview](skills/ui/sections/gooey-section-twin/demo/preview.jpg) | [Prompt](skills/ui/sections/gooey-section-twin/demo/PROMPT.md) |
| gooey-section-wave | ui/sections | [Open](https://loouis.github.io/skills/gooey-section-wave/demo/) | [HTML](skills/ui/sections/gooey-section-wave/demo/index.html) | [Preview](skills/ui/sections/gooey-section-wave/demo/preview.jpg) | [Prompt](skills/ui/sections/gooey-section-wave/demo/PROMPT.md) |
