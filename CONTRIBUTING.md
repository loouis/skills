# Working on the skill library

Read the [gallery guide](scripts/site/README.md) before editing a landing page, cover, preview or public link. The [main README](README.md) is the index for people looking for a skill.

## How these skills work

Each skill is a folder containing a `SKILL.md` playbook and the files it needs. Reuse the original code and tuned values when a skill ships a working engine. For studies adapted from a lab, check the timing and shape against the original frame by frame. Each visual skill includes a standalone demo, a browser preview and the prompt that recreates the demo.

Codex reads `agents/openai.yaml` for the display name, short description and starting prompt. Ask it to use `$gooey-section-taffy`. In Claude Code try `/gooey-section-taffy` or ask for a divider that stretches like taffy. In Cursor and other agents, open the skill’s `SKILL.md` and follow the references.

## Repo structure

```txt
skills/
  ui/
    README.md
    navigation/         # menus and links
    layout/             # editorial web design
    interactions/       # fabric hover
    sections/           # gooey section edges
    page-transitions/   # hand-drawn GSAP page transitions
    masking/            # vector masking
  motion/
    README.md
    sports/             # BMX trick analysis
    logo/               # logo mask motion
    film/               # short films made in code
    scroll/             # section reveal and scroll card stack
  3d/
    README.md
    fluids/             # Blender water: screen water, clear studio, splash, pool sunlight
    interiors/          # coastal interior render
    materials/          # polished chrome
    organic-forms/      # branching rosette
    rigging/            # facial controls, expression shapes and rig tests
scripts/                # landing pages, previews, gallery, validation
install.py              # link skills into Claude Code
```

### Skill folders

```txt
skills/<group>/<category>/<skill-name>/
  SKILL.md            # required: frontmatter (name, description) + workflow
  README.md           # generated landing page, edited via scripts/skill-pages.json
  REFERENCES.md       # optional: links only
  agents/openai.yaml  # interface metadata: display name, short description, default prompt
  assets/             # optional: code and files the skill hands to the agent
  references/         # optional: longer docs the skill points to
  scripts/            # optional: helper scripts
  demo/               # optional: visual proof
    index.html        # standalone HTML, CSS and JavaScript
    PROMPT.md         # minimal, recreation and remix prompts
    preview.jpg       # 1280 x 720 browser render
```

### Conventions

- `SKILL.md` is what the agent loads and follows. Keep it under about 500 lines and include steps, defaults and guardrails.
- The `description` says what the skill does and when to use it. That is what an agent reads to decide.
- `REFERENCES.md` is links only.
- Each skill folder has a generated `README.md`, the page GitHub shows when you open the folder. The gallery and GitHub page share the copy in `scripts/skill-pages.json` and the images in `assets/covers/`. Run `node scripts/build-gallery.cjs` after changing a skill.
- Skill names are unique across categories, because Claude Code installs them side by side.

## Local installation

To link the whole collection into Claude Code, clone the repository and preview the links first.

```sh
git clone https://github.com/loouis/skills.git
cd skills
python3 install.py --dry-run
python3 install.py
```

The links in `~/.claude/skills/` follow changes to your clone. Rerun the script when a new skill is added. It replaces broken links and links into this repo. To link a single folder from the repository instead, use the following command with an existing Claude skills directory.

```sh
ln -s "$PWD/skills/ui/sections/gooey-section-taffy" ~/.claude/skills/
```

## Adding a skill

1. Pick a group and category under `skills/`, such as `skills/ui/sections/`, or create one with a `README.md` (copy `skills/ui/sections/README.md`).
2. Create `skills/<group>/<category>/<skill-name>/SKILL.md`, then add `agents/openai.yaml` and, if it has sources, `REFERENCES.md`.
3. Give the skill a name, search title, summary, lesson, image description, demo tip, tags, search terms and two related skills in `scripts/skill-pages.json`. For an original X post, add its status ID to `scripts/site/posts.json`.
4. For a visual skill, add `demo/index.html` and `demo/PROMPT.md`. Capture the demo with `node scripts/build-previews.cjs <skill-name>` using Puppeteer. A demo may define `window.__demoPose()` to set the frame.
5. Compose a cover in `scripts/site/render-covers.cjs`. Render it with `playwright-core` and Chrome, then rebuild the library.
   ```bash
   node scripts/site/render-covers.cjs <skill-name>
   node scripts/build-gallery.cjs
   node scripts/validate-skills.cjs
   node scripts/build-site.cjs
   ```
6. Review the gallery with `node scripts/serve-site.cjs`. Keep each skill in its own commit, named `Add <skill-name> skill` or `Update <skill-name> skill`. Run `python3 install.py` only for a local Claude Code installation.

Run `find skills -name SKILL.md | sort` to see the source files. Add each new skill to the appropriate group in [library.cjs](scripts/site/library.cjs) if the existing rules do not cover it. The gallery generator writes the root index and `skills.sh.json` together.

## Licence

The [MIT licence](LICENSE) lets you adapt and ship these skills. Keep the copyright notice.
