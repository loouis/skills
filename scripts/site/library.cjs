// One set of reader-facing groups for GitHub and skills.sh. The skill
// folders stay where the package manager and existing links expect them.
const {REPO}=require('../lib.cjs');
const surfGuide=REPO+'/blob/3d/ocean-waves/skills/3d/fluids/README.md#surf-shots';
const buckets=[
  ['UI/UX and web design','Build responsive layouts, navigation, hover effects and SVG masks.',s=>s.group==='ui'&&!['sections','page-transitions'].includes(s.topic)],
  ['Motion design','Time your scroll effects, logos, films and character movement.',s=>s.group==='motion'],
  ['Liquid scroll dividers','Choose how a section edge pulls, wobbles and settles.',s=>s.topic==='sections'],
  ['GSAP page transitions','Compare hand-drawn SVG wipes at the exact frame of a page change.',s=>s.topic==='page-transitions'],
  ['Three.js','Build a poster carousel that bends as you swipe.',s=>s.topic==='threejs'],
  ['Blender water','Study liquid, optics, bubbles, product splashes and underwater lighting.',s=>s.group==='3d'&&s.topic==='fluids'],
  ['3D and Blender','Light chrome and interiors, rig a face or build a branching form.',s=>s.group==='3d'&&!['fluids','threejs'].includes(s.topic)],
  ['Games','Test arcs, timing and landings.',s=>s.group==='gaming']
];

function library(cards) {
  const used=new Set(), lines=[], groupings=[];
  for(const [title,description,test] of buckets) {
    const group=cards.filter(test);
    if(!group.length)continue;
    const skills=group.map(s=>s.id);
    groupings.push({title,description,skills});
    for (const id of skills) {
      if(used.has(id))throw Error('Duplicate group for '+id);
      used.add(id);
    }
    const links=group.map(s=>`[${s.info.name}${s.id==='fabric-hover'?' (WebGL 2)':''}](${s.rel}/)`).join(' · ');
    lines.push(`**${title}**<br>`,links);
    if(title==='Blender water'&&!skills.includes('blender-barrel-wave'))lines.push('<br>[Seven Blender surf skills](#latest-skills) · [Surf guide]('+surfGuide+')');
    lines.push('');
  }
  for(const c of cards)if(!used.has(c.id))throw Error('Choose a library group for '+c.id);
  return {
    index:[`**${cards.length} skills on main** · [Demos and prompts](DEMOS.md) · [Screenshots](SCREENSHOTS.md)`,'',...lines].join('\n'),
    config:{$schema:'https://skills.sh/schemas/skills.sh.schema.json',notGrouped:'bottom',groupings}
  };
}
module.exports={library,surfGuide};
