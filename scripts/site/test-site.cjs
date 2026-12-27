// node scripts/site/test-site.cjs [--review <sample directory>]
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {collection,posts,xURL}=require('./collection.cjs');
const findSkills=require('./search.js');
const {searchRecord}=require('./pages.cjs');
const {features}=require('./features.cjs');
const {library}=require('./library.cjs');
const {sitemap}=require('./seo.cjs');

const {jpegSize}=require('./image-size.cjs');
assert.deepEqual(jpegSize(path.resolve(__dirname,'../../assets/featured/ice-shard-menu.jpg')),{w:720,h:405},'GitHub menu preview');
const {typography}=require('./type.cjs');
const fallback=typography(null,{fontDir:null});
assert.equal(fallback.match(/@font-face/g)?.length,3);
assert.ok(!fallback.includes('url('),'A fresh checkout must not request private webfonts');
assert.throws(()=>typography(null,{fontDir:null,required:true}),/SKILLS_FONT_DIR/);
assert.throws(()=>typography(null,{fontDir:__dirname,inline:true}),/outside the repository/);

const main=collection();
const review=process.argv[2]==='--review'?collection(process.argv[3]):main;
const sets=review===main?[main]:[main,review];
const samples=[
  ['glass menu','ice-shard-menu'],['sticky cards','scroll-card-stack'],
  ['pool caustics','water-pool-sunlight'],['logo reveal','logo-mask-motion'],
  ['3D interaction','fabric-hover'],['3d web','threejs-curved-deck'],['BMX planet','bmx-trick-analysis'],['WebGL shader','fabric-hover'],['WebGL 2','fabric-hover'],
  ['cloth hover','fabric-hover'],['liquid divider','gooey-section-taffy'],
  ['water pouring','water-pouring'],['face rig','blender-face-rigging'],
  ['chrome','blender-polished-chrome'],['product video','motion-director-film'],
  ['ink wipe','gsap-transition-wide-tide'],['iceberg button','ice-shard-menu'],
  ['black and chrome tap','blender-polished-chrome'],['tiny planet','bmx-trick-analysis'],
  ['curved deck','threejs-curved-deck'],['poster carousel','threejs-curved-deck'],
  ['Three.js carousel','threejs-curved-deck'],['bent cards','threejs-curved-deck'],
  ['learns to float','water-pool-sunlight'],['I want a glass nav','ice-shard-menu'],
  ['glsas menu','ice-shard-menu'],['a sticky list of cards','scroll-card-stack'],
  ['a portfolio hero with editorial typography','editorial-web-design'],
  ['a hover effect like fabric','fabric-hover'],['a logo that draws itself','logo-mask-motion'],
  ['water splashing around a bottle','water-product-splash'],
  ['sunlight through a pool','water-pool-sunlight'],
  ['How do I make a responsive portfolio website?','editorial-web-design'],
  ['a page that fades on scroll','scroll-section-reveal'],
  ['I want the page to bend at the bottom on scroll','gooey-section-taffy'],
  ['water transitions on the camera','blender-waterline-camera'],
  ['wet lens','blender-waterline-camera'],
  ['water droplets on my camera','blender-waterline-camera'],
  ['make water run off the lens','blender-waterline-camera'],
  ['bubbles coming out the back of a board','blender-surfboard-wake'],
  ['tiny bubbles trailing a surfboard','blender-surfboard-wake'],
  ['fin bubbles','blender-surfboard-wake'],
  ['make a wave roll towards the beach','blender-barrel-wave'],
  ['light coming through the lip of the wave','blender-underwater-barrel']
];
function testSearch(cards){
  const find=findSkills(cards.map(searchRecord));
  const ids=q=>find(q).items.map(s=>s.id);
  for(const s of cards)for(const key of [s.id,s.info.name,s.display]){
    assert.equal(ids(key)[0],s.id,'Lookup for '+key);
  }
  const tests=samples.filter(([,id])=>cards.some(c=>c.id===id));
  for(const [query,id] of tests)assert.equal(ids(query)[0],id,'Task search '+query);
  for(const project of Object.values(posts)){
    const expected=new Set(project.skills.filter(id=>cards.some(c=>c.id===id)));
    for(const id of [project.post,project.breakdown].filter(Boolean)){
      assert.deepEqual(new Set(ids(xURL(id)+'?s=20')),expected,'post URL '+id);
      assert.deepEqual(new Set(ids(id)),expected,'post ID '+id);
    }
  }
  assert.equal(ids('liquid dividers').length,9);
  assert.equal(ids('gsap transitions').length,6);
  for(const term of ['Three.js','threejs','three js'])assert.deepEqual(ids(term),['threejs-curved-deck']);
  assert(!ids('Blender').includes('threejs-curved-deck'));
  assert(ids('3d web').includes('fabric-hover'));
  const records=cards.map(searchRecord);
  const motion=records.filter(s=>s.areas.includes('motion'));
  assert.equal(motion.filter(s=>s.category==='ui-page-transitions').length,6);
  assert.equal(motion.filter(s=>s.category==='ui-sections').length,9);
  assert.deepEqual(ids('motion design'),motion.map(s=>s.id));
  assert.equal(ids('surf').length,cards.filter(s=>s.branch==='3d/ocean-waves').length);
  for(const s of cards){
    const text=s.info.adapt;
    assert(typeof text==='string'&&text.length>=75&&text.length<=240,s.id+' needs a short existing-project prompt');
  }
  assert.equal(new Set(cards.map(s=>s.info.adapt)).size,cards.length);
  assert.deepEqual(ids('creative coding for Claude Code'),ids('creative coding for Codex'));
  assert.equal(ids('creative coding').length,5);
  assert.equal(ids('How I made it').length,cards.filter(c=>c.post).length);
  assert.deepEqual(ids('zzzzzz'),[]);
  assert.deepEqual(ids('https://example.com/ice-shard-menu'),[]);
  assert.equal(ids('constructor')[0],undefined);
  console.log('Search checked for',cards.length,'names and IDs,',tests.length,'descriptions and the verified posts.');
}
for(const cards of sets)testSearch(cards);

const publicPages=features(main,'');
const extraPages=features(review,'index.html');
assert.deepEqual(sitemap(main,publicPages),sitemap(review,extraPages),'review examples must stay out of the public sitemap');
for(const p of extraPages)if(p.ids){
  assert.equal(!!p.branch,p.ids.some(id=>review.find(c=>c.id===id).branch),'wrong branch scope on '+p.slug);
}
const config=library(main).config;
assert.deepEqual(config.groupings.flatMap(s=>s.skills).sort(),main.map(s=>s.id).sort());
for(const c of review.filter(c=>c.branch)){
  assert.ok(!JSON.stringify(config).includes(c.id),'review item in the directory');
  assert.ok(!publicPages.some(p=>p.body.includes(c.id)),'review item on a main page');
}

// One real engine drives each pair. If a package diverges, update the
// comparison before it can claim to be showing that effect.
for(const [topic,file,count] of [['sections','gooey-section.js',9],['page-transitions','hand-drawn.js',6]]){
  const family=main.filter(c=>c.topic===topic);
  assert.equal(family.length,count,topic);
  const scripts=family.map(s=>fs.readFileSync(path.join(s.dir,'assets',file),'utf8').replace(/const DEFAULT_VARIANT = '[^']+';/,''));
  assert.equal(new Set(scripts).size,1,'check comparison engine parity for '+topic);
}
console.log('Checked collection, installer and branch separation, plus all 15 comparison engines.');
