# Skill Demos

Browse the [screenshots](SCREENSHOTS.md) or find a skill below. Each example includes its source files and the prompt that made it.

## Folder contract

```text
skills/<group>/<category>/<skill-name>/
  demo/
    index.html     # standalone page: inline CSS, relative paths, no build step
    PROMPT.md      # minimal, recreation and remix prompts
    preview.jpg    # 1280 x 720 browser render
```

A demo may load the skill's own files from `../assets/`, so the skill folder stays the unit you copy.

## Run a demo

Open `demo/index.html` straight in a browser, or serve the skill folder:

```bash
python3 -m http.server 4173 -d skills/<group>/<category>/<skill-name>
```

Then visit http://localhost:4173/demo/.

## Rebuild

```bash
node scripts/build-previews.cjs      # render demo/preview.jpg (needs puppeteer)
node scripts/site/render-covers.cjs  # gallery and social images (playwright-core and Chrome)
node scripts/build-gallery.cjs       # this file, SCREENSHOTS.md/.html, README lists
node scripts/validate-skills.cjs     # check every skill against the folder contract
node scripts/build-site.cjs          # build the site and check links and metadata
```

## Library coverage

- Total: 35
- With demos: 33
- 3d/fluids: 5
- 3d/interiors: 1
- 3d/materials: 1
- 3d/organic-forms: 1
- 3d/rigging: 1
- 3d/threejs: 1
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

| Skill | Category | Source | Preview | Prompt |
| --- | --- | --- | --- | --- |
| [blender-screen-water](skills/3d/fluids/blender-screen-water/) | 3d/fluids | [HTML](skills/3d/fluids/blender-screen-water/demo/index.html) | [Preview](skills/3d/fluids/blender-screen-water/demo/preview.jpg) | [Prompt](skills/3d/fluids/blender-screen-water/demo/PROMPT.md) |
| [water-optics-clear-studio](skills/3d/fluids/water-optics-clear-studio/) | 3d/fluids | [HTML](skills/3d/fluids/water-optics-clear-studio/demo/index.html) | [Preview](skills/3d/fluids/water-optics-clear-studio/demo/preview.jpg) | [Prompt](skills/3d/fluids/water-optics-clear-studio/demo/PROMPT.md) |
| [water-pool-sunlight](skills/3d/fluids/water-pool-sunlight/) | 3d/fluids | [HTML](skills/3d/fluids/water-pool-sunlight/demo/index.html) | [Preview](skills/3d/fluids/water-pool-sunlight/demo/preview.jpg) | [Prompt](skills/3d/fluids/water-pool-sunlight/demo/PROMPT.md) |
| [water-pouring](skills/3d/fluids/water-pouring/) | 3d/fluids | [HTML](skills/3d/fluids/water-pouring/demo/index.html) | [Preview](skills/3d/fluids/water-pouring/demo/preview.jpg) | [Prompt](skills/3d/fluids/water-pouring/demo/PROMPT.md) |
| [water-product-splash](skills/3d/fluids/water-product-splash/) | 3d/fluids | [HTML](skills/3d/fluids/water-product-splash/demo/index.html) | [Preview](skills/3d/fluids/water-product-splash/demo/preview.jpg) | [Prompt](skills/3d/fluids/water-product-splash/demo/PROMPT.md) |
| [coastal-interior-render](skills/3d/interiors/coastal-interior-render/) | 3d/interiors | [HTML](skills/3d/interiors/coastal-interior-render/demo/index.html) | [Preview](skills/3d/interiors/coastal-interior-render/demo/preview.jpg) | [Prompt](skills/3d/interiors/coastal-interior-render/demo/PROMPT.md) |
| [blender-polished-chrome](skills/3d/materials/blender-polished-chrome/) | 3d/materials | [HTML](skills/3d/materials/blender-polished-chrome/demo/index.html) | [Preview](skills/3d/materials/blender-polished-chrome/demo/preview.jpg) | [Prompt](skills/3d/materials/blender-polished-chrome/demo/PROMPT.md) |
| [branching-rosette](skills/3d/organic-forms/branching-rosette/) | 3d/organic-forms | [HTML](skills/3d/organic-forms/branching-rosette/demo/index.html) | [Preview](skills/3d/organic-forms/branching-rosette/demo/preview.jpg) | [Prompt](skills/3d/organic-forms/branching-rosette/demo/PROMPT.md) |
| [blender-face-rigging](skills/3d/rigging/blender-face-rigging/) | 3d/rigging | [HTML](skills/3d/rigging/blender-face-rigging/demo/index.html) | [Preview](skills/3d/rigging/blender-face-rigging/demo/preview.jpg) | [Prompt](skills/3d/rigging/blender-face-rigging/demo/PROMPT.md) |
| [threejs-curved-deck](skills/3d/threejs/threejs-curved-deck/) | 3d/threejs | [HTML](skills/3d/threejs/threejs-curved-deck/demo/index.html) | [Preview](skills/3d/threejs/threejs-curved-deck/demo/preview.jpg) | [Prompt](skills/3d/threejs/threejs-curved-deck/demo/PROMPT.md) |
| [logo-mask-motion](skills/motion/logo/logo-mask-motion/) | motion/logo | [HTML](skills/motion/logo/logo-mask-motion/demo/index.html) | [Preview](skills/motion/logo/logo-mask-motion/demo/preview.jpg) | [Prompt](skills/motion/logo/logo-mask-motion/demo/PROMPT.md) |
| [scroll-card-stack](skills/motion/scroll/scroll-card-stack/) | motion/scroll | [HTML](skills/motion/scroll/scroll-card-stack/demo/index.html) | [Preview](skills/motion/scroll/scroll-card-stack/demo/preview.jpg) | [Prompt](skills/motion/scroll/scroll-card-stack/demo/PROMPT.md) |
| [scroll-section-reveal](skills/motion/scroll/scroll-section-reveal/) | motion/scroll | [HTML](skills/motion/scroll/scroll-section-reveal/demo/index.html) | [Preview](skills/motion/scroll/scroll-section-reveal/demo/preview.jpg) | [Prompt](skills/motion/scroll/scroll-section-reveal/demo/PROMPT.md) |
| [fabric-hover](skills/ui/interactions/fabric-hover/) | ui/interactions | [HTML](skills/ui/interactions/fabric-hover/demo/index.html) | [Preview](skills/ui/interactions/fabric-hover/demo/preview.jpg) | [Prompt](skills/ui/interactions/fabric-hover/demo/PROMPT.md) |
| [editorial-web-design](skills/ui/layout/editorial-web-design/) | ui/layout | [HTML](skills/ui/layout/editorial-web-design/demo/index.html) | [Preview](skills/ui/layout/editorial-web-design/demo/preview.jpg) | [Prompt](skills/ui/layout/editorial-web-design/demo/PROMPT.md) |
| [vector-masking](skills/ui/masking/vector-masking/) | ui/masking | [HTML](skills/ui/masking/vector-masking/demo/index.html) | [Preview](skills/ui/masking/vector-masking/demo/preview.jpg) | [Prompt](skills/ui/masking/vector-masking/demo/PROMPT.md) |
| [button-underline](skills/ui/navigation/button-underline/) | ui/navigation | [HTML](skills/ui/navigation/button-underline/demo/index.html) | [Preview](skills/ui/navigation/button-underline/demo/preview.jpg) | [Prompt](skills/ui/navigation/button-underline/demo/PROMPT.md) |
| [ice-shard-menu](skills/ui/navigation/ice-shard-menu/) | ui/navigation | [HTML](skills/ui/navigation/ice-shard-menu/demo/index.html) | [Preview](skills/ui/navigation/ice-shard-menu/demo/preview.jpg) | [Prompt](skills/ui/navigation/ice-shard-menu/demo/PROMPT.md) |
| [gsap-transition-diagonal-tide](skills/ui/page-transitions/gsap-transition-diagonal-tide/) | ui/page-transitions | [HTML](skills/ui/page-transitions/gsap-transition-diagonal-tide/demo/index.html) | [Preview](skills/ui/page-transitions/gsap-transition-diagonal-tide/demo/preview.jpg) | [Prompt](skills/ui/page-transitions/gsap-transition-diagonal-tide/demo/PROMPT.md) |
| [gsap-transition-double-swell](skills/ui/page-transitions/gsap-transition-double-swell/) | ui/page-transitions | [HTML](skills/ui/page-transitions/gsap-transition-double-swell/demo/index.html) | [Preview](skills/ui/page-transitions/gsap-transition-double-swell/demo/preview.jpg) | [Prompt](skills/ui/page-transitions/gsap-transition-double-swell/demo/PROMPT.md) |
| [gsap-transition-figure-eight](skills/ui/page-transitions/gsap-transition-figure-eight/) | ui/page-transitions | [HTML](skills/ui/page-transitions/gsap-transition-figure-eight/demo/index.html) | [Preview](skills/ui/page-transitions/gsap-transition-figure-eight/demo/preview.jpg) | [Prompt](skills/ui/page-transitions/gsap-transition-figure-eight/demo/PROMPT.md) |
| [gsap-transition-signature-loop](skills/ui/page-transitions/gsap-transition-signature-loop/) | ui/page-transitions | [HTML](skills/ui/page-transitions/gsap-transition-signature-loop/demo/index.html) | [Preview](skills/ui/page-transitions/gsap-transition-signature-loop/demo/preview.jpg) | [Prompt](skills/ui/page-transitions/gsap-transition-signature-loop/demo/PROMPT.md) |
| [gsap-transition-suite](skills/ui/page-transitions/gsap-transition-suite/) | ui/page-transitions | [HTML](skills/ui/page-transitions/gsap-transition-suite/demo/index.html) | [Preview](skills/ui/page-transitions/gsap-transition-suite/demo/preview.jpg) | [Prompt](skills/ui/page-transitions/gsap-transition-suite/demo/PROMPT.md) |
| [gsap-transition-wide-tide](skills/ui/page-transitions/gsap-transition-wide-tide/) | ui/page-transitions | [HTML](skills/ui/page-transitions/gsap-transition-wide-tide/demo/index.html) | [Preview](skills/ui/page-transitions/gsap-transition-wide-tide/demo/preview.jpg) | [Prompt](skills/ui/page-transitions/gsap-transition-wide-tide/demo/PROMPT.md) |
| [gooey-section-drift](skills/ui/sections/gooey-section-drift/) | ui/sections | [HTML](skills/ui/sections/gooey-section-drift/demo/index.html) | [Preview](skills/ui/sections/gooey-section-drift/demo/preview.jpg) | [Prompt](skills/ui/sections/gooey-section-drift/demo/PROMPT.md) |
| [gooey-section-elastic](skills/ui/sections/gooey-section-elastic/) | ui/sections | [HTML](skills/ui/sections/gooey-section-elastic/demo/index.html) | [Preview](skills/ui/sections/gooey-section-elastic/demo/preview.jpg) | [Prompt](skills/ui/sections/gooey-section-elastic/demo/PROMPT.md) |
| [gooey-section-goo](skills/ui/sections/gooey-section-goo/) | ui/sections | [HTML](skills/ui/sections/gooey-section-goo/demo/index.html) | [Preview](skills/ui/sections/gooey-section-goo/demo/preview.jpg) | [Prompt](skills/ui/sections/gooey-section-goo/demo/PROMPT.md) |
| [gooey-section-honey](skills/ui/sections/gooey-section-honey/) | ui/sections | [HTML](skills/ui/sections/gooey-section-honey/demo/index.html) | [Preview](skills/ui/sections/gooey-section-honey/demo/preview.jpg) | [Prompt](skills/ui/sections/gooey-section-honey/demo/PROMPT.md) |
| [gooey-section-peel](skills/ui/sections/gooey-section-peel/) | ui/sections | [HTML](skills/ui/sections/gooey-section-peel/demo/index.html) | [Preview](skills/ui/sections/gooey-section-peel/demo/preview.jpg) | [Prompt](skills/ui/sections/gooey-section-peel/demo/PROMPT.md) |
| [gooey-section-slosh](skills/ui/sections/gooey-section-slosh/) | ui/sections | [HTML](skills/ui/sections/gooey-section-slosh/demo/index.html) | [Preview](skills/ui/sections/gooey-section-slosh/demo/preview.jpg) | [Prompt](skills/ui/sections/gooey-section-slosh/demo/PROMPT.md) |
| [gooey-section-taffy](skills/ui/sections/gooey-section-taffy/) | ui/sections | [HTML](skills/ui/sections/gooey-section-taffy/demo/index.html) | [Preview](skills/ui/sections/gooey-section-taffy/demo/preview.jpg) | [Prompt](skills/ui/sections/gooey-section-taffy/demo/PROMPT.md) |
| [gooey-section-twin](skills/ui/sections/gooey-section-twin/) | ui/sections | [HTML](skills/ui/sections/gooey-section-twin/demo/index.html) | [Preview](skills/ui/sections/gooey-section-twin/demo/preview.jpg) | [Prompt](skills/ui/sections/gooey-section-twin/demo/PROMPT.md) |
| [gooey-section-wave](skills/ui/sections/gooey-section-wave/) | ui/sections | [HTML](skills/ui/sections/gooey-section-wave/demo/index.html) | [Preview](skills/ui/sections/gooey-section-wave/demo/preview.jpg) | [Prompt](skills/ui/sections/gooey-section-wave/demo/PROMPT.md) |
