// One description and one cover follow the skill from GitHub to the gallery.
const fs = require('node:fs');
const path = require('node:path');
const { ROOT, REPO, SITE, listSkills, categories, skillPages, frontmatter, yamlInterface } = require('../lib.cjs');
const published = skillPages();
const notes = { ...published };
for (const [id,info] of Object.entries(require('./branch-notes.json'))) {
  if (!notes[id]) notes[id] = info;
}
const posts = require('./posts.json');
const byPost = new Map();
for (const project of Object.values(posts)) {
  for (const id of project.skills) {
    if (byPost.has(id)) throw new Error('Duplicate X project for ' + id);
    byPost.set(id, project);
  }
}

const author = { name: 'Louis Smith', profile: 'https://github.com/loouis', portfolio: 'https://loouis.co', handle: 'loouis___' };
const xURL = post => 'https://x.com/' + author.handle + '/status/' + post;
const json = obj => JSON.stringify(obj).replace(/</g, '\\u003c');
const esc = s => String(s).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;').replaceAll("'", '&#39;');
const groups = { ui: 'UI/UX', motion: 'Motion', '3d': '3D', threejs: 'Three.js', gaming: 'Games' };
const order = Object.keys(notes);

// A regular Pages build only sees skills in the checked-out tree. A local
// review can add the public examples exported by branch-samples.cjs.
function collection(extra) {
  const skills = listSkills();
  const pages = { ...published };
  const titles = Object.fromEntries(categories(skills).map(c => [c.id, c.title]));
  if (extra) {
    const samples = JSON.parse(fs.readFileSync(path.join(extra, 'samples.json'), 'utf8'));
    for (const [name, page] of Object.entries(samples)) {
      if (skills.some(s => s.name === name)) continue;
      const rel = notes[name]?.folder;
      if (!rel || !notes[name].branch) throw Error('Unknown example ' + name);
      const dir = path.join(extra,rel);
      const read = f => fs.readFileSync(path.join(dir, f), 'utf8');
      const fm = frontmatter(read('SKILL.md'));
      const ui = yamlInterface(read('agents/openai.yaml'));
      if (fm.name !== name) throw Error('Mismatched sample ' + name);
      const has = f => fs.existsSync(path.join(dir,f)) ? rel + '/' + f : null;
      skills.push({name, dir, rel, category:rel.split('/').slice(1,-1).join('/'), fm, ui,
        short:ui.short_description, display:ui.display_name, demo:has('demo/index.html'),
        prompt:has('demo/PROMPT.md'), preview:has('demo/preview.jpg'), branch:notes[name].branch});
      pages[name] = page;
    }
  }
  const cards = skills.map(s => {
    const id = s.name, info = notes[id], page = pages[id];
    if (!page || !info?.name || !info.related) throw Error('Add search copy and artwork for ' + id + ' in scripts/skill-pages.json');
    const [group, topic] = s.category.split('/');
    const slug = s.category.replaceAll('/', '-');
    const ref = s.branch || 'main';
    const url = SITE + '/' + id + '/';
    const source = REPO + '/tree/' + ref + '/' + s.rel;
    const guide = REPO + '/blob/' + ref + '/' + s.rel + '/SKILL.md';
    const kind = topic === 'sections' ? 'Liquid dividers' : topic === 'page-transitions' ? 'GSAP transitions' : titles[s.category] || 'Physics';
    const covers = path.join(s.branch ? extra : ROOT, 'assets', 'covers');
    return {...s, id, info, group, topic, slug, kind, groupLabel:groups[group], source, guide, url,
      tags:page.tags, post:byPost.get(id), cover:'assets/covers/' + id + '.jpg', image:path.join(covers,id+'.jpg')};
  }).sort((a,b) => order.indexOf(a.id) - order.indexOf(b.id));
  const index = new Map(cards.map(s=>[s.id,s]));
  for (const s of cards) {
    s.related = s.info.related.map(id=>index.get(id)).filter(Boolean);
    if (s.related.length < 2) {
      const more = cards.filter(i=>i !== s && !s.related.includes(i) && !i.branch)
        .sort((a,b)=>Number(b.group === s.group)-Number(a.group === s.group));
      s.related.push(...more.slice(0, 2-s.related.length));
    }
  }
  return cards;
}
module.exports = { collection, groups, notes, posts, author, xURL, json, esc };
