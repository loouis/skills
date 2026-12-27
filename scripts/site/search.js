// Search stays local. Index only the records included in the current build.
((root,create)=>{
  if(typeof module==='object' && module.exports)module.exports=create;
  else root.SkillFinder=create;
})(typeof window==='object'?window:null, function SkillFinder(items) {
  'use strict';
  const norm=s=>s.toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g,'')
    .replace(/\bthree[ .-]?js\b/g,'three js').replace(/\bweb[ -]?gl(?:\s*2)?\b/g,'webgl')
    .replace(/\bgoey\b/g,'gooey').replace(/\bcaustiks\b/g,'caustics')
    .replace(/\b(?:show[\s-]?reel|demo[\s-]?reel)\b/g,'reel')
    .replace(/\bsurf[ -]board/g,'surfboard').replace(/webdesign/g,'web design').replace(/\buiux\b/g,'ui')
    .replace(/\b(?:ui\s*\/\s*ux|ux)\b/g,'ui').replace(/\bdrop[ -]down/g,'dropdown')
    .replace(/[^a-z0-9]+/g,' ').trim();
  const common=new Set(('the to a for and or with in as of an i it my at what this should like from is how can when on by do me make want you we effect effects build give would add feel use create animate agent skill skills please show out into are let has more need its goes does coming think your '+
    'our ive im trying looking making wanted could help find get where using have which working am be that some was about something then can will just creating there around got s d m get up off so list codex claude code free ai also another').split(' '));
  const alias={
    animated:'animation',animating:'animation',animations:'animation', divider:'divider',boundary:'divider',separator:'divider',border:'divider',edges:'edge',bottom:'edge',bend:'stretch',animates:'animation',
    navbar:'navigation',nav:'navigation',menus:'menu',frost:'frosted',icy:'ice',
    scrolling:'scroll',scrolled:'scroll',scrolls:'scroll',stacked:'stack',stacking:'stack',pinned:'sticky',
    lenses:'lens',droplets:'drop',droplet:'drop',drops:'drop',drips:'drip',oceanic:'ocean',
    bubbles:'bubble',trailing:'trail',trails:'trail',fins:'fin',crashes:'crash',
    rolls:'roll',waves:'wave',wipes:'wipe',pages:'page',images:'image',changes:'change',
    bikes:'bike',eyes:'eye',rays:'ray',caustics:'caustic',websites:'web',website:'web',
    lettering:'type',typography:'type',typographic:'type',fabrics:'fabric',buttons:'button',
    ripples:'ripple',rigging:'rig',drawing:'draw',draws:'draw',drawn:'draw',sketch:'draw',
    highlights:'highlight',splashes:'splash',splashing:'splash',fades:'fade',fading:'fade',dividers:'divider',transitions:'transition',glassy:'glass'
  };
  const stem=w=>Object.hasOwn(alias,w)?alias[w]:w.length>3&&!/(ss|us|is|es|lens|gsap|js)$/.test(w)&&w.endsWith('s')?w.slice(0,-1):w;
  const split=s=>[...new Set(s.split(' ').filter(w=>w&&!common.has(w)).map(stem))];
  const index=items.map(s=>{
    const fields=[s.id,s.title,s.display,s.headline,s.tags.join(' '),s.keys+' '+(s.collections||[]).join(' ')+(s.post?' x post':''),s.summary,
      s.section+' '+s.group+' '+(s.group==='threejs'?'three js interactive graphics':s.group==='3d'?'Blender':s.group==='ui'?'web design interface':s.group==='gaming'?'games':'motion design')].map(norm);
    const tokens=fields.map(f=>f.split(' ').map(stem));
    return {item:s, fields, tokens, section:split(norm(s.section)).join(' ')};
  });
  const vocabulary=new Set(index.flatMap(d=>d.tokens.flat()));
  // One inserted, removed or replaced letter, or a neighbouring transposition.
  function close(a,b) {
    if(a.length<4||b.length<4||Math.abs(a.length-b.length)>1)return false;
    let i=0;
    while(i<a.length && a[i]===b[i])i++;
    if(a.length!==b.length)return a.length>b.length?a.slice(i+1)===b.slice(i):b.slice(i+1)===a.slice(i);
    return a.slice(i+1)===b.slice(i+1) || (a[i]===b[i+1] && b[i]===a[i+1] && a.slice(i+2)===b.slice(i+2));
  }
  const weights=[18,16,15,11,10,9,6,5];
  function plan(word) {
    const exact=vocabulary.has(word);
    const starts=word.length>1 && [...vocabulary].some(t=>t.startsWith(word));
    const similar=(!exact&&!starts)?[...vocabulary].filter(t=>close(word,t)||close(word+'s',t)):[];
    return {word, starts, similar, known:exact||starts||similar.length>0};
  }
  function search(raw) {
    const post=raw.match(/^(?:(?:https?:\/\/)?(?:(?:www|mobile)\.)?(?:x\.com|twitter\.com)\/(?:loouis___|i(?:\/web)?)\/status\/)?(\d{19})(?:\/(?:photo|video)\/\d+)?\/?(?:[?#].*)?$/i)?.[1];
    if(post)return {post,items:items.filter(s=>s.post===post||s.thread===post)};
    if(/^(https?:\/\/|x\.com\/|twitter\.com\/)/i.test(raw))return {items:[]};
    const query=norm(raw.slice(0,220));
    if(!query || /^(?:codex|claude(?: code)?|agent skills?|ai agents?)$/.test(query))return {items};
    if(/^(how (?:i|you) made (?:it|this)|case studies|breakdowns?|stories|originals?|on x|x posts?)$/.test(query))return {items:items.filter(s=>s.post)};
    if(/^(motion|motion design)$/.test(query))return {items:items.filter(s=>s.areas.includes('motion'))};
    // “Surf” is a subject. It must not match “surface” in unrelated material tests.
    if(/^(surf|surfing|surf shots|surf film)$/.test(query))return {items:items.filter(s=>/\b(surf|surfing)\b/i.test(s.keys))};
    const terms=split(query),plans=terms.map(plan);
    const phrases=[110,99,90,66,61,58,33,20];
    function score({fields,tokens,section}) {
      if(fields.slice(0,3).includes(query))return 10000;
      if(terms.length && section===terms.join(' '))return 9000;
      if(!terms.length)return fields.some(f=>(' '+f+' ').includes(' '+query+' '))?1:0;
      let total=0,hits=0,known=0;
      for(const {word,starts,similar,known:present} of plans) {
        let best=0;
        known+=Number(present);
        tokens.forEach((field,i)=>{
          if(field.includes(word))best=Math.max(best,weights[i]);
          else if(word!=='surf'&&starts&&field.some(v=>v.startsWith(word)))best=Math.max(best,weights[i]*.46);
          else if(similar.length&&field.some(v=>similar.includes(v)))best=Math.max(best,weights[i]*.42);
        });
        if(!best&&['camera','lens','surfboard','fin'].includes(word))return 0;
        if(best)hits++;
        total+=best;
      }
      // Short keyword searches stay precise. Longer descriptions can contain
      // adjectives and context that no skill explicitly names.
      if(hits<terms.length && (hits<2 || hits<Math.ceil(known*.68) || hits<Math.ceil(terms.length*.45)))return 0;
      const phrase=Math.max(...fields.map((v,i)=>(' '+v+' ').includes(' '+query+' ')?phrases[i]:0));
      return hits*30+total+phrase;
    }
    const results=index.map(d=>[d.item,score(d)]).filter(([,n])=>n>0).sort((a,b)=>b[1]-a[1]);
    return {items:results.map(([s])=>s)};
  }
  return search;
});
