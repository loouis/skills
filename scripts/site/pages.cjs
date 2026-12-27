const {REPO}=require('../lib.cjs');
const {surfGuide}=require('./library.cjs');
const {guides}=require('./guides.cjs');
const {stills}=require('./stills.cjs');
const {esc, json, author, xURL, groups, posts}=require('./collection.cjs');
// The main collection may link to the published branch without importing its packages.
const surfHints={
  'Waterline Camera':['wet lens','wet camera','water transitions on the camera','water on the lens','wet glass'],
  'Underwater Barrel':['underwater tube','inside the wave','light through the lip'],
  'Surfboard Wake':['fin bubbles','board wake','back of the board','rail bubbles'],
  'Wave Spray':['spray off the lip','crest spray','wave mist'],
  'Ocean Water':['ocean colour','ocean color','ocean shader'],
  'Surf Riding':['tube riding','surfer stance','surf exit'],
  'Barrel Wave':['breaking wave','peeling wave','wave barrel','wave roll','wave lip']
};
const surfRefs=Object.values(require('./branch-notes.json')).filter(s=>s.branch==='3d/ocean-waves').map(s=>({
  name:s.name,href:REPO+'/tree/'+s.branch+'/'+s.folder+'/',terms:surfHints[s.name]||[]
}));
const {libraryMeta, skillMeta, meta}=require('./seo.cjs');

// Inline icons keep the pages legible offline and at any zoom.
const paths={
  up:'M5 19 19 5M5 5h14v14', right:'M4 12h16m-7-7 7 7-7 7',left:'M20 12H4m7-7-7 7 7 7',
  close:'M5 5l14 14M5 19 19 5', search:'M17 17l5 5M19 10.5a8.5 8.5 0 1 1-17 0 8.5 8.5 0 1 1 17 0',
  copy:'M8 8h12v13H8zM16 4V3H3v13h1', done:'M4 13l5 5 11-12',
  play:'M6 3 20 12 6 21Z', book:'M4 3h16v18H4zM8 3v18',
  link:'M10 13a4.6 4.6 0 0 0 6.4 0l3.1-3.1a4.6 4.6 0 0 0-6.4-6.4L11 5.6M14 11a4.6 4.6 0 0 0-6.4 0l-3.1 3.1a4.6 4.6 0 0 0 6.4 6.4l2.1-2.1',
};
const icon = (id,w=16) => `<svg aria-hidden="true" width="${w}" height="${w}" viewBox="0 0 24 24" fill="${id==='play'?'currentColor':'none'}" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[id]}"/></svg>`;
// The two counters mirror the double o in Loouis, even at favicon size.
const symbol = `<svg viewBox="0 0 40 40" aria-hidden="true" width="28" height="28"><g fill="none" stroke="#ff0090" stroke-width="6"><ellipse cx="12" cy="21" rx="8" ry="12" transform="rotate(17 12 21)"/><ellipse cx="28" cy="19" rx="8" ry="12" transform="rotate(17 28 19)"/></g></svg>`;
const ext = (url,text,css='') => `<a class="out ${css}" href="${esc(url)}" target="_blank" rel="noopener noreferrer">${text} ${icon('up',14)}</a>`;
const footer = (root,end) => `<footer class="frame foot"><a href="${root}${end}" class="credit">${symbol} Loouis</a>
  <div>${ext(author.portfolio,'Portfolio')} ${ext('https://x.com/'+author.handle,'X')} ${ext(author.profile,'Follow on GitHub')}</div></footer>`;
const nav = (root,end,page) => [
  ['', 'Skills', ['index','detail']], ['made/', 'How I made it', ['made','article-page']],
  ['compare/', 'Compare', ['compare']], ['collections/', 'Collections', ['collections','guide-page']],
  ['install/', 'Install', ['install']]
].map(([path,label,pages])=>`<a href="${root}${path}${end}"${pages.includes(page)?' aria-current="'+(pages[0]===page?'page':'location')+'"':''}>${label}</a>`).join('');
const maker = () => `<aside class="maker" aria-label="About the designer">
  <div><h2>Made by <a href="${author.portfolio}">Louis Smith${icon('up',35)}</a></h2>
  <p>I design interfaces and websites, and make things move. When something takes me a while to figure out, I turn it into a skill you can use.</p></div>
  <div>${ext(author.profile,'Follow on GitHub','btn primary')} ${ext(author.portfolio,'My portfolio','btn source')}</div>
</aside>`;
const common = ({root, end, metadata, body, page, styles=[], scripts=[], preload=[]})=>`<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<script>
{
  const root=document.documentElement;
  // Reserve the toolbar while the deferred scripts arrive. A failed script
  // still leaves the ordinary navigation and catalogue at DOMContentLoaded.
  root.classList.add('preparing');
  document.addEventListener('DOMContentLoaded',()=>root.classList.remove('preparing'),{once:true});
  try{
    const theme=localStorage.getItem('loouis-scheme');
    if(theme==='light'||theme==='dark')root.dataset.theme=theme;
  }catch{}
}
</script>
<meta name="viewport" content="width=device-width, initial-scale=1">
${metadata}${preload.map(image=>'\n<link rel="preload" as="image" type="image/webp" fetchpriority="high" href="'+root+'assets/'+image+'">').join('')}
<link rel="icon" type="image/svg+xml" href="${root}assets/mark.svg">
<link rel="stylesheet" href="${root}assets/type.css">
<link rel="stylesheet" href="${root}assets/gallery.css">
${styles.map(css=>`<link rel="stylesheet" href="${root}assets/${css}.css">`).join('\n')}
${page==='index'?`<script src="${root}assets/search.js" defer></script>`:''}
<script src="${root}assets/gallery.js" defer></script>
${scripts.map(js=>`<script src="${root}assets/${js}.js" defer></script>`).join('\n')}
</head>
<body class="${page}">
<a class="skip" href="#main">Skip to content</a>
<header class="frame header">
 <a class="brand" href="${root}${end}" aria-label="Loouis skills home">Loouis</a>
 <nav aria-label="Main" class="main-links" id="sections">${nav(root,end,page)}</nav>
 <div class="header-side">${ext(author.portfolio,'Portfolio','folio')} ${ext(REPO,'GitHub','github')}
  <button class="tone js" type="button" title="Switch colour scheme" aria-label="Use dark colours" aria-pressed="false"><span aria-hidden="true"></span></button>
  <button type="button" class="menu js" aria-expanded="false" aria-controls="sections">Menu</button>
 </div>
</header>
<main class="frame" id="main">${body}${page==='missing'?'':maker()}</main>
${footer(root,end)}
<dialog id="viewer" aria-labelledby="demo-title">
 <div class="demo-top"><strong id="demo-title"></strong><a id="full" target="_blank" rel="noopener" aria-label="Open full demo in a new tab">Full demo ${icon('up')}</a><button type="button" id="close" aria-label="Close preview" autofocus>${icon('close',20)}</button></div>
 <div id="stage"></div>
 <div class="byline"><span>Made by <a href="${author.portfolio}" target="_blank" rel="noopener">Louis Smith</a></span>${ext(author.profile,'Follow on GitHub')}</div>
</dialog>
</body>
</html>\n`;

function picture(s,root,large=false,eager=false) {
  const jpeg=root+s.cover, small=jpeg.replace(/\.jpg$/,'.webp');
  // Small art for cards, up to 1280 x 720 in the viewer.
  return `<picture><source type="image/webp" ${large?'media="(max-width: 480px)" ':''}srcset="${small}"><img src="${jpeg}" width="1280" height="720" alt="${esc(s.info.alt)}" ${eager?'loading="eager"':'loading="lazy"'} ${large||eager==='first'?'fetchpriority="high"':'decoding="async"'}></picture>`;
}
const shortCategory = s=>s.kind.replace(/ Skills$/,'').replace(/^3D /,'');
const example = (s, label='On X')=> s.post?ext(xURL(s.post.post),label,'original'):'';
const demo = (s,url,label,css='')=>`<a class="demo ${css}" href="${url}" data-demo="${esc(s.info.name)}" aria-label="${esc(label)} for ${esc(s.info.name)}">${icon('play',13)} ${esc(label)}</a>`;
function card(s,root,end,eager=false,anchor=false,code='') {
  const link=root+s.id+'/', detail=link+end;
  const action=s.demo ? demo(s,link+'demo/'+end,'Demo') : `<a href="${s.guide}" class="read" aria-label="Guide for ${esc(s.info.name)}">${icon('book',14)} Guide</a>`;
  return `<article class="tile" data-id="${s.id}"${root?'':s.motion?` data-motion="${s.motion}"`:stills(s)} ${anchor?'id="'+s.slug+'"':''}>
   <a class="tile-link" href="${detail}" aria-label="${code?'['+code+'] ':''}${esc(s.info.name)} · ${esc(shortCategory(s))}">
    <div class="tile-art">${picture(s,root,false,eager)}<span class="more" aria-hidden="true">${icon('right',21)}</span></div>
    ${code?`<span class="tile-id">[${code}] </span>`:''}<h3>${esc(s.info.name)}</h3>
   </a>
   <div class="tile-line"><span>${esc(shortCategory(s))}</span>${example(s)}${action}</div>
  </article>`;
}
// Gallery filters can overlap. Keep the installer's directory and source paths unique.
const areas = s=>s.group==='ui' && ['sections','page-transitions','interactions'].includes(s.topic)
  ? ['ui','motion'] : [s.group];
const searchRecord = s=>({areas:areas(s),collections:guides.filter(g=>g.steps.some(([id])=>id===s.id)).map(g=>g.label),id:s.id,title:s.info.name,display:s.display,group:s.group,category:s.slug,section:shortCategory(s),headline:s.info.title,
    summary:s.info.summary,keys:s.info.search,tags:s.tags,branch:s.branch,demo:!!s.demo,post:s.post?.post,thread:s.post?.breakdown});
function listing(cards, end) {
  const first=new Set();
  const rows=(array)=>array.map((s,i)=>{
    const anchor=!first.has(s.slug);first.add(s.slug);
    return card(s,'',end,!s.branch && (i===0?'first':i<3),anchor,(s.branch?'B':'S')+String(i+1).padStart(2,'0'));
  }).join('\n');
  const live=cards.filter(s=>!s.branch), extra=cards.filter(s=>s.branch);
  const data=cards.map(searchRecord);
  const filter=(k,name,n)=>`<button type="button" data-group="${k}" aria-pressed="${k==='all'}">${name}<span>${n}</span></button>`;
  const toggler=(id,txt)=>`<button type="button" id="${id}" aria-pressed="false"><i aria-hidden="true">${icon('done',12)}</i>${txt}</button>`;
  const view = (id,name,shape)=>`<button type="button" data-layout="${id}" aria-pressed="${id==='gallery'}" aria-label="${name} view" title="${name} view"><svg viewBox="0 0 20 20" width="19" height="19" aria-hidden="true"><path fill="currentColor" d="${shape}"/></svg> <span>${name}</span></button>`;
  return common({root:'./',end,page:'index',styles:['motion','stills'],scripts:['motion','stills','loops'],metadata:libraryMeta(cards),preload:live.slice(0,1).map(c=>c.cover.replace(/^assets\//,'').replace(/\.jpg$/,'.webp')),body:`
  <div class="opening">
    <h1><span aria-hidden="true">S<span class="kern">k</span>ills</span><span class="sr">Skills for UI/UX, web and motion design</span><sup aria-hidden="true">[${cards.length}]</sup></h1>
    <div class="loops" aria-hidden="true"><img src="assets/loops.webp" srcset="assets/loops-small.webp 480w, assets/loops.webp 1400w" sizes="(max-width: 760px) 40vw, (max-width: 1000px) 27vw, 560px" fetchpriority="low" width="1400" height="700" alt=""><canvas data-loops></canvas></div>
    <div class="intro">
      <p>I turn my UI/UX, web and motion design work into free skills for Codex and Claude Code.</p>
      <div class="search-stack js">
        <div class="finder" role="search">${icon('search',20)}<input id="q" type="search" name="q" spellcheck="false" autocomplete="off" placeholder="Search skills" maxlength="220" aria-keyshortcuts="/" aria-label="Search by task, skill, tool or X post link"><kbd>/</kbd><button type="button" id="clear" aria-label="Clear search" hidden>${icon('close',18)}</button></div>
        <div class="hint" hidden>Try <button type="button" data-query="I want a glass menu">a glass menu</button><button type="button" data-query="Stack cards as I scroll">stacking cards</button><button type="button" data-query="Sunlight through a pool">pool light</button></div>
      </div>
    </div>
  </div>
  <div class="tools js">
    <div class="topics" role="group" aria-label="Filter by type">
      ${filter('all','All',cards.length)}
      ${Object.entries(groups).map(([k,n])=>{const total=data.filter(s=>s.areas.includes(k)).length;return total?filter(k,k==='3d'?'Blender':n,total):''}).join('')}
    </div>
    <div class="refine" role="group" aria-label="Filter by availability">
      ${toggler('demos','Demos')}${toggler('onx','On X')}${extra.length?toggler('extra','Branch previews'):''}
    </div>
    <div class="layout" role="group" aria-label="Layout">
      ${view('gallery','Grid','M1 1h8v8H1zm10 0h8v8h-8zM1 11h8v8H1zm10 0h8v8h-8z')}
      ${view('index','Index','M1 2h18v2H1zm0 7h18v2H1zm0 7h18v2H1z')}
    </div>
  </div>
  <div class="feedback" hidden><div class="matches"><span id="result" role="status" aria-live="polite"></span>
    <a class="match-collection" hidden></a>
    <a id="compare-wipes" href="compare/${end}#gsap" hidden>Compare six GSAP transitions ${icon('right',15)}</a>
    <a id="compare-edges" href="compare/${end}#liquid" hidden>Compare nine liquid dividers ${icon('right',15)}</a>
    <a id="webgl-study" href="fabric-hover/${end}" hidden>Fabric Hover · native WebGL 2 ${icon('right',15)}</a>
    <a id="surf-study" hidden><span></span> ${icon('up',14)}</a>
    <a id="surf-guide" data-posts="${posts.surf.post},${posts.surf.breakdown}" href="${surfGuide}" hidden>All 7 surf studies on GitHub ${icon('up',14)}</a>
  </div><button id="reset" type="button">Reset filters</button></div>
  <section id="main-grid" class="collection">
    <h2 class="sr">Skills on main</h2>
    <div class="grid">${rows(live)}</div>
  </section>
  ${extra.length?`<section class="collection" id="branch-grid">
    <div class="divider"><h2>Branch previews</h2><p>These studies are on separate GitHub branches and aren’t part of the live gallery.</p></div>
    <div class="grid">${rows(extra)}</div>
  </section>`:''}
  <section class="empty" hidden><h2>No matching skills</h2><p>Try a shorter search, paste an original X link or remove a filter.</p>
   <div><button data-query="glass menu">Glass menu</button><button data-query="pool caustics">Pool caustics</button><button data-query="page transition">Page transition</button></div>
  </section>
  <div class="discover"><a href="made/${end}">How I made it ${icon('right',20)}<span>See a finished project and the skills behind it.</span></a><a href="compare/${end}">Compare effects ${icon('right',20)}<span>Test two dividers or page transitions together.</span></a><a href="collections/${end}">Browse collections ${icon('right',20)}<span>Pick a project and work through it step by step.</span></a></div>
  <script id="paths" type="application/json">${json(guides.filter(g=>g.steps.every(([id])=>cards.some(c=>c.id===id))).map(g=>({name:g.label,query:g.id.replaceAll('-',' '),url:'collections/'+g.id+'/'+end})))}</script>
  <script id="surf-links" type="application/json">${json(extra.length?[]:surfRefs)}</script>
  <script id="catalog" type="application/json">${json(data)}</script>`});
}

function skillPage(s, scope, end, extras=[]) {
  const {info,source,guide}=s;
  const i=scope.indexOf(s);
  const neighbor = step=>{
    const dest=scope[(i+step+scope.length)%scope.length];
    const label=(step===1?'Next':'Previous')+' skill, '+dest.info.name;
    return `<a class="neighbor" href="../${dest.id}/${end}" aria-label="${esc(label)}" title="${esc(label)}">${icon(step===1?'right':'left',18)}</a>`;
  };
  const plainPrompt=s.ui.default_prompt;
  const projectPrompt='Use $'+s.id+'. '+info.adapt;
  const task=plainPrompt.replace('Use $'+s.id,'').trim().replace(/^to /,'').replace(/^for the water transitions/,'Create the water transitions');
  const claude='/'+s.id+' '+task.replace(/^[a-z]/,ch=>ch.toUpperCase());
  const action = s.demo ? demo(s,'demo/'+end,'Open demo','btn primary') : ext(guide,'Read guide','btn primary');
  const title = esc(info.name);
  const cover=picture(s,'../',true,true);
  const portrait = s.demo
    ? `<a class="cover" href="demo/${end}" data-demo="${title}" aria-label="Try the ${title} demo">${cover}</a>`
    : `<a class="cover" href="${guide}" aria-label="Read the ${title} guide">${cover}</a>`;
  const shareLabel=s.branch?'Copy GitHub link':'Copy link';
  const share=`<button type="button" id="share" class="js" data-url="${esc(s.branch?source:s.url)}" aria-label="${shareLabel}" title="${shareLabel}">
      ${icon('link',16)}<span aria-live="polite">${shareLabel}</span></button>`;
  const views=s.demo&&s.preview?`<div class="switch views js" role="group" aria-label="Preview image">
     <button type="button" data-view="art" aria-pressed="true">Cover</button>
     <button type="button" data-view="frame" data-frame="demo/preview.jpg" data-alt="${title} demo screenshot" aria-pressed="false">Demo frame</button>
   </div>`:'';
  const projects = extras.filter(p=>p.type==='Article' && p.ids.includes(s.id));
  const connections = [
    ...projects.map(p=>[p.slug+'/', 'How I made it']),
    ...(['page-transitions','sections'].includes(s.topic)?[['compare/','Compare this effect']]:[]),
    ...extras.filter(p=>p.slug.startsWith('collections/')&&p.ids.includes(s.id)).slice(0,1).map(p=>[p.slug+'/',p.label]),
  ];
  const installLink = s.branch?'':`<a class="btn source install-link" href="../install/${end}#${s.id}">Install skill ${icon('right')}</a>`;
  const install = s.branch
    ? `Open the ${ext(source,'skill folder')} on <code>${s.branch}</code>. Copy the entire <code>${s.id}</code> directory from that branch into the project’s skills folder.`
    : `Copy the complete ${ext(source,'skill folder')} into the project’s skills directory. Include the references, scripts and assets.`;
  const step=`<div class="prompt" id="use">
          <div class="agent-row"><h2>Use this skill</h2><div class="switch js" role="group" aria-label="Prompt format"><button type="button" data-agent="codex" aria-pressed="true">Codex</button><button type="button" data-agent="claude" aria-pressed="false">Claude Code</button></div></div>
          <div class="use-case js" role="group" aria-label="Project type">
           <button type="button" aria-pressed="true" data-project="first">Quick start</button>
           <button type="button" id="existing" aria-pressed="false" data-project="existing">Existing project</button>
          </div>
          <div class="prompt-text"><p id="codex">${esc(plainPrompt)}</p><p id="claude" hidden>${esc(claude)}</p>
          <p id="codex-existing" hidden>${esc(projectPrompt)}</p><p id="claude-existing" hidden>${esc('/'+s.id+' '+info.adapt)}</p>
          <div class="prompt-actions"><button type="button" id="copy" class="js">${icon('copy',16)}<span aria-live="polite">Copy prompt</span></button>
            ${s.branch?'':`<a href="../install/${end}#${s.id}">Install this skill ${icon('right',14)}</a>`}</div></div>
          <noscript><h3>Existing project</h3><p>${esc(projectPrompt)}</p></noscript>
          <details><summary>Manual installation</summary><p>${install} Use <code>.agents/skills/</code> for Codex or <code>.claude/skills/</code> for Claude Code. Open the project and try the prompt above.</p>
          ${s.id==='ice-shard-menu'?`<p>For a manual install, copy the ${ext(REPO+'/blob/main/LICENSE','root MIT licence')} into the skill folder as <code>LICENSE</code>. Keep the ${ext(REPO+'/blob/main/'+s.rel+'/assets/ice-shard/OFL.txt','font licence')} beside the font.</p>`:''}
          ${s.demo?ext(guide,'Read SKILL.md')+' '+ext(REPO+'/blob/'+(s.branch||'main')+'/'+s.rel+'/demo/PROMPT.md','Demo notes'):''}
          </details>
        </div>`;
  return common({root:'../',end,page:'detail',metadata:skillMeta(s),body:`
    <div class="pathrow"><nav class="crumbs" aria-label="Breadcrumb"><a class="back" href="../${end}">${icon('left',16)} All skills</a><span>/</span><a href="../${end}#${s.slug}">${esc(shortCategory(s))}</a></nav>
     <div class="neighbors">${share}<span class="number">${String(i+1).padStart(2,'0')} <i>/</i> ${String(scope.length).padStart(2,'0')}</span> ${neighbor(-1)}${neighbor(1)}</div>
    </div>
    <article class="study">
     <figure>
       ${portrait}
       <figcaption><span>${esc(info.tip)}</span>${views} ${s.demo?ext('demo/'+end,'Full demo','full'):ext(guide,'SKILL.md')}</figcaption>
     </figure>
     <div class="story">
       <div class="category">${esc(s.groupLabel)}<span></span>${esc(shortCategory(s))}${s.branch?' <mark>Branch preview</mark>':''}</div>
       <h1>${title}</h1>
       <p class="summary">${esc(info.summary)}</p>
       <div class="actions">${action} ${installLink} ${ext(source,'GitHub','btn source')} ${example(s,'View on X')}</div>
       ${step}
     </div>
     <div class="notes">
        <h2>What to look for</h2>
        <p>${esc(info.lesson)}</p>
        ${s.post?.breakdown?`<div class="post">${ext(xURL(s.post.breakdown),'Seven surf skills explained on X')}</div>`:''}
        <ul aria-label="Topics">${s.tags.slice(0,5).map(t=>`<li>${esc(t)}</li>`).join('')}</ul>
        ${connections.length?`<div class="related-guides">${connections.map(([go,label])=>`<a href="../${go}${end}${go.startsWith('compare/')?'#'+s.id:''}">${esc(label)} ${icon('right',15)}</a>`).join('')}</div>`:''}
     </div>
    </article>
    <section class="related"><div class="divider"><h2>Try next</h2><a class="back" href="../${end}">All skills ${icon('right')}</a></div>
      <div class="grid">${s.related.map(o=>card(o,'../',end)).join('')}</div>
    </section>`});
}
const notFound = ()=>common({root:'/skills/',end:'',page:'missing',metadata:meta({title:'Page not found · loouis / skills',description:'Find the full collection of web, motion and Blender skills.',unlisted:true}),
 body:'<h1>Page not found</h1><p>The skill may have moved. <a href="/skills/">Browse the library</a>.</p>'});
module.exports={listing,skillPage,notFound,symbol,common,ext,icon,picture,card,searchRecord};
