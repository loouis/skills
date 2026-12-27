// One set of reader-facing groups for GitHub and skills.sh. The skill
// folders stay where the package manager and existing links expect them.
const {SITE}=require('../lib.cjs');
const buckets=[
  ['UI/UX and web design','Build responsive layouts, navigation, hover effects and SVG masks.','collections/ui-ux-web-design/',s=>s.group==='ui'&&!['sections','page-transitions'].includes(s.topic)],
  ['Motion design','Time your scroll effects, logos, films and character movement.','collections/motion-design/',s=>s.group==='motion'],
  ['Liquid scroll dividers','Choose how a section edge pulls, wobbles and settles.','compare/#liquid',s=>s.topic==='sections'],
  ['GSAP page transitions','Compare hand-drawn SVG wipes at the exact frame of a page change.','compare/#gsap',s=>s.topic==='page-transitions'],
  ['Blender water','Study liquid, optics, bubbles, product splashes and underwater lighting.','collections/blender-water-simulation/',s=>s.group==='3d'&&s.topic==='fluids'],
  ['3D and Blender','Light chrome and interiors, rig a face or build a branching form.','#area=3d',s=>s.group==='3d'&&s.topic!=='fluids'],
  ['Games','Test arcs, timing and landings.','#area=gaming',s=>s.group==='gaming']
];

function library(cards) {
  const used=new Set(), lines=[], groupings=[];
  for(const [title,description,url,test] of buckets) {
    const group=cards.filter(test);
    if(!group.length)continue;
    const skills=group.map(s=>s.id);
    groupings.push({title,description,skills});
    for (const id of skills) {
      if(used.has(id))throw Error('Duplicate group for '+id);
      used.add(id);
    }
    const links=group.map(s=>`[${s.info.name}](${s.rel}/)`).join(' · ');
    lines.push(`**[${title}](${SITE}/${url})**<br>`,links,'');
  }
  for(const c of cards)if(!used.has(c.id))throw Error('Choose a library group for '+c.id);
  return {
    index:[`**${cards.length} skills** · [Browse by image](${SITE}/) · [Explore collections](${SITE}/collections/) · [All demos and prompts](DEMOS.md)`,'',...lines].join('\n'),
    config:{$schema:'https://skills.sh/schemas/skills.sh.schema.json',notGrouped:'bottom',groupings}
  };
}
module.exports={library};
