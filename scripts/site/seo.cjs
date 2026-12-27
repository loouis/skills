// Destination pages, images and schema all describe the same visible example.
const { SITE } = require('../lib.cjs');
const { author, xURL, esc, json } = require('./collection.cjs');
const site = SITE + '/';
const name = 'loouis / skills';
const person = { '@type': 'Person', name:author.name, url:author.profile, sameAs:[author.portfolio,'https://x.com/'+author.handle].filter(Boolean) };
const website = { '@type':'WebSite', '@id':site+'#website', name, url:site, author:person };
const graph = (...items) => `<script type="application/ld+json">${json({'@context':'https://schema.org','@graph':items})}</script>`;

function meta({title, description, url, image, alt, schema, unlisted=false, type='website'}) {
  const social = !unlisted && image;
  return [
    `<title>${esc(title)}</title>`,
    `<meta name="description" content="${esc(description)}">`,
    `<meta name="robots" content="${unlisted?'noindex, follow':'max-image-preview:large'}">`,
    !unlisted && `<link rel="canonical" href="${esc(url)}">`,
    !unlisted && `<link rel="sitemap" type="application/xml" href="${site}sitemap.xml">`,
    `<meta property="og:type" content="${type}">`,
    `<meta property="og:site_name" content="${name}">`,
    `<meta property="og:title" content="${esc(title)}">`,
    `<meta property="og:description" content="${esc(description)}">`,
    !unlisted && `<meta property="og:url" content="${esc(url)}">`,
    social && `<meta property="og:image" content="${image}">`,
    social && '<meta property="og:image:type" content="image/jpeg">',
    social && '<meta property="og:image:width" content="1280">',
    social && '<meta property="og:image:height" content="720">',
    social && `<meta property="og:image:alt" content="${esc(alt)}">`,
    `<meta name="twitter:card" content="${social?'summary_large_image':'summary'}">`,
    `<meta name="twitter:creator" content="@${author.handle}">`,
    `<meta name="twitter:title" content="${esc(title)}">`,
    `<meta name="twitter:description" content="${esc(description)}">`,
    social && `<meta name="twitter:image" content="${image}">`,
    social && `<meta name="twitter:image:alt" content="${esc(alt)}">`,
    !unlisted && schema
  ].filter(Boolean).join('\n');
}
function libraryMeta(skills) {
  const listed=skills.filter(s=>!s.branch);
  const title='UI/UX, web and motion design skills for Codex and Claude Code';
  const description='Explore Louis Smith’s free design skills. Try interactive UI and Three.js demos, compare motion effects and follow Blender projects from the result to the prompt.';
  const image=site+'assets/skills-preview.jpg';
  const list = { '@type':'ItemList', numberOfItems:listed.length,
    itemListElement:listed.map((s,i)=>({ '@type':'ListItem',position:i+1,name:s.info.name,url:s.url })) };
  return meta({title, description, url:site, image, alt:'View my skills. A silver cursor leaves a pink trail on black.',
    schema:graph(website,{ '@type':'CollectionPage', name:title, description, url:site, image, isPartOf:{'@id':website['@id']},mainEntity:list })});
}
function skillMeta(s, demo=false) {
  const { info }=s, image=site+s.cover, url=s.url+(demo?'demo/':'');
  const title=demo ? info.name+' demo · '+info.title.split(' · ').at(-1) : info.title;
  const description=demo ? `Try the ${info.name} demo. ${info.tip}` : info.summary;
  const trail=[['Skills',site],[info.name,s.url]];
  if(demo) trail.push(['Demo',url]);
  const breadcrumb={'@type':'BreadcrumbList','@id':url+'#path',itemListElement:trail.map(([name,item],i)=>({'@type':'ListItem',position:i+1,name,item}))};
  const subject={ '@type':demo?'WebPage':'LearningResource',name:info.name+(demo?' demo':''),headline:title,description,url,image,
    author:person,inLanguage:'en',isPartOf:demo?{'@type':'WebPage',url:s.url,name:info.name}:website,
    keywords:s.tags.join(', '), ...(demo ? {breadcrumb:{'@id':breadcrumb['@id']}} : {
      learningResourceType:'Guide',teaches:info.summary,
      ...(s.post?{citation:xURL(s.post.post)}:{}),
      ...(s.demo ? {hasPart:{'@type':'WebPage',name:info.name+' demo',url:s.url+'demo/'}}:{}),
      isBasedOn:s.guide
    }) };
  return meta({title,description,url,image,alt:demo?'Illustration for '+info.name+'. '+info.alt:info.alt,
    schema:graph(subject,breadcrumb),unlisted:!!s.branch});
}

// Provide a route back to the skill for visitors arriving at a demo from
// search. The modal already has a close button and keeps the original canvas.
function demoLinks(s, end) {
  const bar = `<div id="skill-links" role="navigation" aria-label="Skill links">
  <a href="../${end}"><span aria-hidden="true">←</span> ${esc(s.info.name)} skill</a>
  <a href="../../${end}">All skills</a>
  <a href="${author.profile}" target="_blank" rel="noopener noreferrer">Follow Louis <span aria-hidden="true">↗</span></a>
</div>`;
  const readability=s.topic==='sections'?'.cream .eyebrow{opacity:.68}#topBtn{background:var(--dark);border-radius:100px}':({
    'blender-polished-chrome':'button[data-version] span{opacity:.75}',
    'blender-screen-water':':root{--dim:#596760}',
    'vector-masking':':root{--muted:#576560}'
  })[s.id]||'';
  const css = `<link rel="stylesheet" href="../../assets/type.css">
<style id="skill-navigation">
${readability}
#skill-links{position:relative;display:flex;align-items:center;justify-content:space-between;gap:10px;
  box-sizing:border-box;width:100%;background:#fdfbf7;border-bottom:1px solid #cfcec8;
  padding:0 14px;color:#101010;font:500 15px/1.25 "Matter","Helvetica Neue",Arial,sans-serif;font-feature-settings:"ss01" 1;
  letter-spacing:-.01em;text-align:left;text-transform:none}
#skill-links a{display:inline-flex;align-items:center;gap:8px;min-height:44px;
  text-decoration:none;color:inherit;background:transparent}
#skill-links a:first-child{color:#ab005f}
#skill-links a:last-child{flex:none}
#skill-links a:nth-child(2){margin-left:auto;margin-right:16px}
@media(max-width:540px){#skill-links a:nth-child(2){display:none}}
#skill-links a:hover,#skill-links a:focus-visible{text-decoration:underline;text-underline-offset:3px}
#skill-links a:focus-visible{outline:2px solid #ab005f;outline-offset:-2px}
html.skill-embedded #skill-links{display:none}
@media(max-width:400px){#skill-links{font-size:13px}}
${s.topic==='page-transitions'?`@media(max-width:460px){
  main nav[aria-label="Transition variant"]{grid-template-columns:repeat(2,minmax(0,1fr))}
  main nav[aria-label="Transition variant"] button{min-height:52px;gap:7px;padding:8px}
  main nav[aria-label="Transition variant"] svg{width:35px}
}`:''}
</style>
<script>if(self!==top)document.documentElement.classList.add('skill-embedded')</script>`;
  return {bar,css};
}

// Work on the built copy only. Several portable demos intentionally rely on
// HTML's implicit head and body. Keep the original UI and scripts intact.
function demoHTML(s,html,end='') {
  if (!/<head\b/i.test(html)) {
    if (!/<main\b/i.test(html) || /<body\b/i.test(html)) throw Error('Review implicit head in '+s.id);
    html=html.replace(/<html\b[^>]*>/i,'$&\n<head>').replace(/<main\b/i,'</head>\n<body>\n<main');
    if(!/<\/body>/i.test(html)) html=/<\/html>/i.test(html)?html.replace(/<\/html>/i,'</body>\n</html>'):html+'\n</body>\n</html>\n';
  }
  if(!/<\/head>/i.test(html)) throw Error('No head boundary in '+s.id);
  html=html.replace(/<head\b[^>]*>[\s\S]*?<\/head>/i, head=>head
    .replace(/<title\b[^>]*>[\s\S]*?<\/title>/gi,'')
    .replace(/<meta\b(?=[^>]*(?:name|property)=["'](?:description|robots|og:[^"']+|twitter:[^"']+)["'])[^>]*>/gi,'')
    .replace(/<link\b(?=[^>]*rel=["'](?:canonical|sitemap)["'])[^>]*>/gi,'')
    .replace(/<\/head>/i,()=>skillMeta(s,true)+'\n</head>'));
  // Keep the original heading's dimensions and expose the demo title to AT.
  if (s.id==='scroll-card-stack' && !/<h1\b/i.test(html)) {
    html=html.replace('class="before"><b>Scroll card stack</b>','class="before"><h1 style="margin:0;font:inherit"><b>Scroll card stack</b></h1>');
  }
  // Keep original package sources intact. Scope the accessibility changes
  // to the published copy and leave the click and scroll engines untouched.
  if ((s.id==='scroll-card-stack'||s.topic==='sections')&&!/<main\b/i.test(html)) {
    html=html.replace(/<body\b[^>]*>/i,tag=>tag+'\n<main>').replace(/<\/body>/i,'</main>\n</body>');
  }
  if(s.id==='blender-waterline-camera'){
    html=html.replace('aria-label="Play at quarter speed"', 'aria-label="1×, play at quarter speed"')
      .replace("slow?'Play at normal speed':'Play at quarter speed'", "slow?'¼×, play at normal speed':'1×, play at quarter speed'");
  }
  const {bar,css} = demoLinks(s,end);
  html=html.replace(/<\/head>/i,()=>css+'\n</head>')
    .replace(/<body\b[^>]*>/i,tag=>tag+'\n'+bar);
  // The dialog already places its close button first. File previews block
  // a second autofocus request inside the frame.
  if(s.id==='fabric-hover')html=html.replace('<button id="close" autofocus>','<button id="close">');
  return html;
}
function featureMeta(p,cards) {
  const url=site+p.slug+'/', image=site+p.cover;
  const trail=[['Skills',site]];
  if(p.slug.includes('/')) {
    const parent=p.slug.split('/')[0];
    trail.push([parent==='made'?'How I made it':'Collections',site+parent+'/']);
  }
  trail.push([p.title,url]);
  const breadcrumb={'@type':'BreadcrumbList','@id':url+'#path',itemListElement:trail.map(([name,item],i)=>({'@type':'ListItem',position:i+1,name,item}))};
  const items=p.children?p.children.filter(c=>!c.branch).map(c=>[c.label||c.title,site+c.slug+'/']):
    (p.ids||[]).map(id=>cards.find(s=>s.id===id)).filter(c=>c&&!c.branch).map(s=>[s.info.name,s.url]);
  const project=p.type==='Article'?cards.find(s=>s.id===p.ids[0])?.post:null;
  const record={'@type':p.type,name:p.title,headline:p.title,description:p.description,url,image,author:person,inLanguage:'en',isPartOf:website,
    breadcrumb:{'@id':breadcrumb['@id']},
    ...(project?{citation:xURL(project.post),mainEntityOfPage:url}:{}),
    ...(p.type==='CollectionPage'?{mainEntity:{'@type':'ItemList',numberOfItems:items.length,
       itemListElement:items.map(([name,url],i)=>({'@type':'ListItem',position:i+1,name,url}))}}:{})};
  return meta({title:p.metaTitle||p.title,description:p.description,url,image,alt:p.alt,schema:graph(record,breadcrumb),
    unlisted:!!p.branch,type:p.type==='Article'?'article':'website'});
}
function sitemap(skills,features=[]) {
  const row=(url,image)=>'  <url><loc>'+esc(url)+'</loc>'+
    (image?'<image:image><image:loc>'+esc(site+image)+'</image:loc></image:image>':'')+'</url>';
  const rows=[row(site)];
  for(const s of skills.filter(s=>!s.branch)) {
    rows.push(row(s.url,s.cover));
    if(s.demo)rows.push(row(s.url+'demo/'));
  }
  for(const p of features.filter(p=>!p.branch))rows.push(row(site+p.slug+'/'));
  return `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
        xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">
${rows.join('\n')}
</urlset>\n`;
}
module.exports={ libraryMeta, skillMeta, demoHTML, meta, featureMeta, sitemap };
