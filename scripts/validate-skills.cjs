// node scripts/validate-skills.cjs
// Checks every skill against the folder contract in CONTRIBUTING.md. Exits 1 on any failure.
const fs = require('node:fs'), path = require('node:path'), crypto = require('node:crypto');
const { ROOT, SKILLS, SITE, listSkills, categories, skillPages, needsQuotes } = require('./lib.cjs');
const skills = listSkills(), pages = skillPages(), failures = [];
const fail = (where, msg) => failures.push(`${where}: ${msg}`);

const { jpegSize, webpSize } = require('./site/image-size.cjs');

const seen = new Map();
for (const s of skills) {
  const at = s.rel;
  if (seen.has(s.name)) fail(at, `name also used by ${seen.get(s.name)} (names must be unique across categories)`);
  seen.set(s.name, at);
  if (s.fm.name !== s.name) fail(at, `frontmatter name "${s.fm.name}" must match the folder name`);
  if (!s.fm.description) fail(at, 'frontmatter needs a description');
  else {
    if (s.fm.description.length > 1024) fail(at, `description is ${s.fm.description.length} chars (max 1024)`);
    if (!/\buse\b/i.test(s.fm.description)) fail(at, 'description should say when to use the skill');
  }
  const source = fs.readFileSync(path.join(s.dir, 'SKILL.md'), 'utf8');
  const description = source.split('\n---')[0].match(/^description: +(.+)$/m);
  if (description && needsQuotes(description[1])) fail(at, 'ambiguous YAML description, run node scripts/build-gallery.cjs before distributing');
  const lines = source.split('\n').length;
  if (lines > 500) fail(at, `SKILL.md is ${lines} lines; move detail into references/`);
  // agents/openai.yaml
  if (!fs.existsSync(path.join(s.dir, 'agents/openai.yaml'))) fail(at, 'missing agents/openai.yaml');
  else for (const k of ['display_name', 'short_description', 'default_prompt']) if (!s.ui[k]) fail(at, `agents/openai.yaml needs interface.${k}`);
  if (s.ui.default_prompt && !s.ui.default_prompt.includes('$' + s.name)) fail(at, `default_prompt should invoke $${s.name}`);
  // REFERENCES.md: links only
  const refs = path.join(s.dir, 'REFERENCES.md');
  if (fs.existsSync(refs)) fs.readFileSync(refs, 'utf8').split('\n').forEach((l, i) => {
    if (l.trim() && !/^- \[[^\]]+\]\([^)]+\)\s*$/.test(l)) fail(`${at}/REFERENCES.md:${i + 1}`, 'should be links only ("- [text](url)")');
  });
  // demo
  if (fs.existsSync(path.join(s.dir, 'demo'))) {
    for (const f of ['index.html', 'PROMPT.md', 'preview.jpg']) if (!fs.existsSync(path.join(s.dir, 'demo', f))) fail(at, `demo/ is missing ${f}`);
    const p = path.join(s.dir, 'demo/preview.jpg');
    if (fs.existsSync(p)) { const z = jpegSize(p); if (!z || z.w !== 1280 || z.h !== 720) fail(at, `demo/preview.jpg is ${z ? z.w + 'x' + z.h : 'not a JPEG'}, expected 1280x720`); }
  }
  // Editorial fields and the generated GitHub preview must stay in sync.
  const page = pages[s.name];
  if (!page || !page.title || !Array.isArray(page.tags) || !page.tags.length) fail(at, 'needs a title and tags in scripts/skill-pages.json');
  else if (page.title.length > 80) fail(at, `skill-pages.json title is ${page.title.length} chars (keep it under 80 so search results show it)`);
  if (page) {
    for (const field of ['name','summary','lesson','alt','tip','adapt','search']) {
      if (typeof page[field] !== 'string' || !page[field].trim()) fail(at, 'needs '+field+' in scripts/skill-pages.json');
    }
    if (!Array.isArray(page.related) || new Set(page.related).size !== 2 ||
        page.related.length !== 2 || page.related.some(id => id === s.name || !skills.some(s => s.name === id))) {
      fail(at, 'choose two different related skills in the current checkout');
    }
    const jpg = path.join(ROOT, 'assets', 'covers', s.name + '.jpg');
    const webp = jpg.replace(/\.jpg$/, '.webp');
    const size = fs.existsSync(jpg) && jpegSize(jpg);
    const thumb = fs.existsSync(webp) && webpSize(webp);
    if (!size || size.w !== 1280 || size.h !== 720 || !thumb || thumb.w !== 768 || thumb.h !== 432) fail(at,'missing or invalid cover pair (run node scripts/site/render-covers.cjs)');
  }
  const landing = path.join(s.dir, 'README.md');
  const md = fs.existsSync(landing) ? fs.readFileSync(landing, 'utf8') : '';
  const animated = fs.existsSync(path.join(ROOT,'assets/featured',s.name+'.gif'));
  if (animated && (!md.includes('/assets/featured/'+s.name+'.gif') || !md.includes('(prefers-reduced-motion: reduce)'))) fail(at,'missing animated preview or still fallback');
  if (!page || [`# ${page.title}\n`, page.summary, page.lesson, page.adapt, animated ? `alt="${page.alt}"` : `![${page.alt}]`,
      `/assets/covers/${s.name}.jpg`, `npx skills add loouis/skills --skill ${s.name}`, s.ui.default_prompt].some(part => !md.includes(part))) {
    fail(at, 'README.md landing page is missing or out of date (run node scripts/build-gallery.cjs)');
  }
  // public hygiene
  for (const f of fs.readdirSync(s.dir, { recursive: true })) {
    const full = path.join(s.dir, f);
    if (fs.statSync(full).isFile() && /\.(jpe?g|png|webp|gif|mp4)$/i.test(f)) {
      const bytes=fs.readFileSync(full);
      if (['/Users/','/Volumes/','/private/tmp/','\\Users\\'].some(m=>bytes.includes(m)) || (bytes.includes('Blender:File:') && /Blender:File:(?!<untitled>)[^\0\r\n\xff]+/.test(bytes.toString('latin1')))) fail(at+'/'+f,'remove local source paths from exported media');
    }
    if (fs.statSync(full).isFile() && /\.(md|[cm]?js|[cm]?ts|py|css|astro|html|yaml|json)$/.test(f) && /\/Users\/|[A-Z]:\\\\Users\\\\/.test(fs.readFileSync(full, 'utf8'))) fail(`${at}/${f}`, 'contains a private file path');
  }
}
for (const c of categories(skills)) if (!c.text) fail(`skills/${c.id}`, 'missing category README.md');
for (const g of new Set(skills.map(s => s.category.split('/')[0]))) if (skills.some(s => s.category.includes('/') && s.category.startsWith(g + '/')) && !fs.existsSync(path.join(SKILLS, g, 'README.md'))) fail(`skills/${g}`, 'missing group README.md');

// generated families: every skill in a family ships an identical copy of its shared engine
const gooey = skills.filter(s => s.name.startsWith('gooey-section-')).map(s => [s, path.join(s.dir, 'assets/gooey-section.js')]);
if (gooey.length) {
  const hash = f => fs.existsSync(f) ? crypto.createHash('sha1').update(fs.readFileSync(f)).digest('hex') : null;
  const want = hash(gooey[0][1]);
  for (const [s, f] of gooey) if (!want || hash(f) !== want) fail(s.rel, 'engine copy differs from the other gooey-section skills (rebuild them together)');
}

// Portable page-transition packages share code, with one per-package default.
const drawn = skills.filter(s => s.name.startsWith('gsap-transition-'));
if (drawn.length) {
  const core = s => path.join(s.dir, 'assets/core');
  const files = fs.readdirSync(core(drawn[0])).filter(f => f !== 'config.mjs');
  for (const s of drawn) for (const file of files) {
    const expected = fs.readFileSync(path.join(core(drawn[0]), file));
    const target = path.join(core(s), file);
    if (!fs.existsSync(target) || !fs.readFileSync(target).equals(expected)) fail(s.rel, `shared transition core differs: ${file}`);
  }
}

if(!failures.length) {
  const {library}=require('./site/library.cjs');
  const {collection}=require('./site/collection.cjs');
  const {index,config}=library(collection());
  const root=fs.readFileSync(path.join(ROOT,'README.md'),'utf8');
  // The public library must be usable while the gallery is offline.
  const docs = ['README.md', 'DEMOS.md', 'SCREENSHOTS.md', 'SCREENSHOTS.html', ...skills.map(s => path.join(s.rel, 'README.md'))];
  for (const file of docs) {
    if (fs.readFileSync(path.join(ROOT, file), 'utf8').includes(SITE + '/')) fail(file, 'link to the GitHub skill or source instead of the offline gallery');
  }
  if(!root.includes('<!-- library:start -->\n'+index.trim()+'\n<!-- library:end -->'))fail('README.md','refresh the library index');
  const cfg=path.join(ROOT,'skills.sh.json');
  if(!fs.existsSync(cfg)||fs.readFileSync(cfg,'utf8')!==JSON.stringify(config,null,2)+'\n')fail('skills.sh.json','run node scripts/build-gallery.cjs');
  if(config.groupings.length>50||Buffer.byteLength(JSON.stringify(config,null,2))>=100000||
      config.groupings.some(g=>!g.title||g.title.length>120||g.description.length>500||g.skills.length>500||g.skills.some(k=>k.length>120)))fail('skills.sh.json','group or file size limit');
}

if (failures.length) { console.error(failures.join('\n')); console.error(`\n${failures.length} problem(s) in ${skills.length} skills`); process.exit(1); }
console.log(`ok: ${skills.length} skills in ${categories(skills).length} categories pass the folder contract`.replace("1 categories", "1 category"));
