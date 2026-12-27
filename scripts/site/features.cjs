const {esc,json}=require('./collection.cjs');
const {common,ext,icon,picture,searchRecord}=require('./pages.cjs');
const {featureMeta}=require('./seo.cjs');
const {stories}=require('./stories.cjs');
const {surfGuide}=require('./library.cjs');
const {guides}=require('./guides.cjs');
const {compare}=require('./compare.cjs');

const link=(url,text,css='btn source')=>`<a class="${css}" href="${url}">${esc(text)} ${icon('right')}</a>`;
function directory(id,entries,deck,end){
  const lead=entries[0];
  const rows=entries.map((p,i)=>`<a class="shelf" href="../${p.slug}/${end}">
    <div><img src="../${p.cover.replace(/\.jpg$/,'.webp')}" alt="${esc(p.alt)}" width="768" height="432" ${i===0?'fetchpriority="high"':i>2?'loading="lazy"':''}></div>
    <h2>${esc(p.label||p.title)} ${icon('right',23)}</h2>
    <p>${esc(p.description)}</p><span>${p.ids.length} ${p.ids.length===1?'skill':'skills'} ${p.branch?'<mark>Branch preview</mark>':''}</span>
  </a>`).join('');
  return {slug:id,page:id,title:deck.title,description:deck.description,type:'CollectionPage',
    alt:lead.alt,cover:lead.cover,styles:['features'],children:entries,
    body:`<div class="mast"><div><h1>${deck.h1}</h1><p>${deck.description}</p></div></div><div class="shelves">${rows}</div>`};
}

function guide(g,index,end) {
  const members=g.steps.map(([id])=>index.get(id)), hero=members[0];
  const ids=members.map(s=>s.id), branch=members.find(s=>s.branch)?.branch;
  const buttons=`<div class="route-actions">${link('../../'+g.next[0]+'/'+end+(g.next[2]||''),g.next[1],'btn primary')}
    ${branch?ext(hero.source,'View on GitHub','btn source'):link('../../install/'+end+'#'+ids.join(','),'Install collection')}</div>`;
  return {slug:'collections/'+g.id,page:'guide-page',title:g.title,label:g.label,description:g.description,
    ids,branch,cover:hero.cover,alt:hero.info.alt,type:'CollectionPage',styles:['features'],
    body:`<nav class="crumb-trail" aria-label="Breadcrumb"><a href="../${end}">${icon('left')} Collections</a> / ${esc(g.label)} ${branch?'<mark>Branch preview</mark>':''}</nav>
     <div class="route-hero"><div class="mast"><div>
       <h1>${esc(g.focus[0])} <em>${esc(g.focus[1])}</em></h1>
       <p>${esc(g.lead)}</p>${buttons}
       ${g.id==='blender-water-simulation'?`<p>${ext(surfGuide,'Seven surf studies on a separate GitHub branch','back')}</p>`:''}
       ${g.id==='motion-design'?`<p>${link('../../compare/'+end+'#gsap','Compare six GSAP transitions','back')}</p>`:''}
     </div></div><a class="route-art" href="../../${hero.id}/${end}">${picture(hero,'../../',true,true)}<span>${esc(hero.info.name)} ${icon('right')}</span></a></div>
     <div class="guide-layout">
       <div class="sequence">
         ${g.steps.map(([id,title,text],i)=>{
           const c=members[i];
           return `<section class="route-step"><span>${String(i+1).padStart(2,'0')}</span>
             <div><h2>${esc(title)}</h2><p>${esc(text)}</p>
             <div class="step-links">${link('../../'+id+'/'+end,'Open '+c.info.name,'back')}
             ${c.demo?`<a href="../../${id}/demo/${end}" aria-label="Demo for ${esc(c.info.name)}" data-demo="${esc(c.info.name)}">${icon('play',12)} Demo</a>`:ext(c.guide,'Read guide')}
             </div></div><a class="step-image" href="../../${id}/${end}" aria-label="${esc(c.info.name)} skill">${picture(c,'../../')}</a></section>`;
         }).join('')}
       </div>
       <aside class="route-prompt"><h2>Try this prompt</h2>
        <div class="prompt-text"><p>${esc(g.prompt)}</p><button type="button" id="copy" class="js">${icon('copy',16)}<span aria-live="polite">Copy prompt</span></button></div>
        <p>${branch?'Open each skill on its linked GitHub branch to copy the full folder.':'Choose a skill above or add the whole collection to your project.'}</p>
        ${link('../'+end,'All collections','back')}
       </aside>
     </div>`};
}

function install(cards,end){
  const main=cards.filter(s=>!s.branch);
  const {columns,ids}=require('../../assets/installer-grid.json');
  const rows=Math.ceil(ids.length/columns);
  const data=main.map(s=>{
    const record=searchRecord(s);
    const at=ids.indexOf(s.id);
    if(at<0)throw Error('Rebuild installer thumbnails for '+s.id);
    const tile=[columns,rows,at%columns,Math.floor(at/columns)];
    return {...record,name:record.title,kind:record.section,groupId:record.group,group:s.topic==='threejs'?'Three.js':s.groupLabel,tile};
  });
  const example=main[0];
  return {slug:'install',page:'install',title:'Install design skills for Codex and Claude Code',
    description:'Pick individual skills or a collection, choose Codex or Claude Code and copy a command to install them in one project or across projects.',
    type:'WebPage',alt:example.info.alt,cover:example.cover,styles:['installer','features'],scripts:['search','installer'],
    body:`<div class="mast"><div><h1>Install <em>skills.</em></h1><p>Pick the skills you want. Copy the command and run it in your project folder.</p></div>
      <a class="back" href="#manual">Manual setup ${icon('right')}</a></div>
    <script id="install-data" type="application/json">${json(data)}</script>
    <div data-installer></div>
    <noscript><p><a href="#manual">Read the manual steps below</a> or <a href="../${end}">browse the complete library</a>.</p></noscript>
    <section class="manual" id="manual">
      <h2>Install by hand</h2>
      <div><p>Open a <a href="../${end}">skill page</a> and follow its GitHub link. Copy the whole skill folder, including its references, scripts and assets. Keep the folder name.</p>
       <p>For Codex, put it in <code>.agents/skills/</code> inside the project. For Claude Code, use <code>.claude/skills/</code>. Open the project in your agent and copy the prompt from the skill page.</p>
       <p>For example, try <code>$${example.id}</code> in Codex or <code>/${example.id}</code> in Claude Code. <a href="../${example.id}/${end}">See the first example</a>.</p></div>
    </section>`};
}

const articleTitles={
  'ice-shard-menu':'How I made an ice menu with SVG masks and canvas',
  'pool-sunlight':'How I made underwater sunlight and pool caustics in Blender',
  'polished-chrome':'How I lit a polished chrome tap in Blender Cycles',
  'bmx-trick-analysis':'How I timed a BMX landing from a reference video',
  'surf':'How I made a breaking wave and an underwater barrel in Blender'
};
function features(cards,end) {
  const index=new Map(cards.map(s=>[s.id,s]));
  const projects=stories(cards,end).map(p=>{
    const ice=p.slug==='ice-shard-menu';
    const files=ice?['chapters/article']:['stories'];
    const preload=ice?['pane','lit','rest'].map(id=>'chapters/ice-'+id+'.webp'):[];
    return {...p,metaTitle:articleTitles[p.slug],slug:'made/'+p.slug,page:'article-page',type:'Article',styles:files,scripts:files,preload};
  });
  const sets=guides.filter(g=>g.steps.every(([id])=>index.has(id))).map(g=>guide(g,index,end));
  return [
    install(cards,end),compare(cards,end),
    directory('made',projects,{h1:'How I <em>made it.</em>',title:'How I made it · Design and motion breakdowns by Louis Smith',
      description:'A look inside my projects. See the finished work on X, try the studies and take the skills into your own projects.'},end),...projects,
    directory('collections',sets,{h1:'Skill <em>collections.</em>',title:'Design skill collections for websites, motion and Blender',
      description:'Start with what you want to make. Each collection has a sequence of examples, a prompt and the skills to try it.'},end),...sets
  ];
}
function featurePage(p,cards,end) {
  const root='../'.repeat(p.slug.split('/').length);
  return common({...p,root,end,metadata:featureMeta(p,cards)});
}
module.exports={features,featurePage};
