// All pages and navigation are usable before this progressive enhancement.
(() => {
  'use strict';
  const one = sel=>document.querySelector(sel);
  const all = sel=>[...document.querySelectorAll(sel)];
  const press = (button,value)=>button?.setAttribute('aria-pressed',String(value));
  const active = button=>button?.getAttribute('aria-pressed')==='true';
  const modal = one('#viewer');

  // A demo loads only when requested. Removing the frame stops its timeline
  // and frees its rendering context when the viewer closes.
  if (modal && typeof modal.showModal==='function') {
    document.addEventListener('click',event=>{
      const link = event.target.closest('a[data-demo]');
      if (!link || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      one('#demo-title').textContent=link.dataset.demo;
      one('#full').href=link.href;
      const frame=document.createElement('iframe');
      frame.title=link.dataset.demo+' demo';
      frame.src=link.href;
      frame.allowFullscreen=true;
      one('#stage').replaceChildren(frame);
      modal.showModal();
    });
    one('#close').onclick=()=>modal.close();
    modal.onclose=()=>one('#stage').replaceChildren();
    modal.addEventListener('click',e=>{
      if (e.target!==modal) return;
      const r=modal.getBoundingClientRect();
      if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom) modal.close();
    });
    // Same-origin demos can return keyboard focus with Escape. Cross-origin
    // or file previews always keep the close control outside the frame.
    one('#stage').addEventListener('load',event=>{
      if (event.target.tagName!=='IFRAME') return;
      try {
        const doc=event.target.contentDocument;
        doc?.addEventListener('keydown',e=>{
          if (e.key==='Escape'&&!e.defaultPrevented&&!doc.querySelector('dialog[open]')) modal.close();
        });
      } catch {}
    },true);
  }
  const share=one('#share');
  if (share) {
    const label=share.querySelector('span'),original=label.textContent;
    let timeout;
    share.onclick=async()=>{
      const value=share.dataset.url;
      try { await navigator.clipboard.writeText(value) }
      catch {
        const field=document.createElement('textarea');
        field.value=value;
        field.style.cssText='position:fixed;top:0;left:0;opacity:0';
        document.body.append(field);field.select();
        let saved=false;
        try{saved=document.execCommand('copy')}catch {}
        field.remove();share.focus({preventScroll:true});
        if(!saved){window.prompt(original,value);return}
      }
      label.textContent='Copied ✓';share.classList.add('copied');
      clearTimeout(timeout);
      timeout=setTimeout(()=>{label.textContent=original;share.classList.remove('copied')},1800);
    };
  }
  const viewButtons=all('[data-view]');
  if (viewButtons.length) {
    const cover=one('figure .cover'),poster=cover.querySelector('picture');
    const thumb=new Image(1280,720);
    let selected;
    for (const option of viewButtons)option.onclick=async()=>{
      selected=option;
      const frame=option.dataset.view==='frame';
      if(frame&&!thumb.isConnected){
        thumb.src=option.dataset.frame;thumb.alt=option.dataset.alt;
        try{await thumb.decode()}catch{location.assign(cover.href);return}
        if(selected!==option)return;
        cover.append(thumb);
      }
      poster.hidden=frame;
      thumb.hidden=!frame;
      viewButtons.forEach(b=>press(b,b===option));
    };
  }
  const copy=one('#copy');
  if(copy) {
    let timeout;
    const message=copy.querySelector('span');
    function reset(){clearTimeout(timeout);message.textContent='Copy prompt'}
    for (const option of all('[data-agent]')) option.onclick=()=>{
      for (const item of all('[data-agent]')) {
        press(item,item===option);
        document.getElementById(item.dataset.agent).hidden=item!==option;
      }
      reset();
    };
    copy.onclick=async()=>{
      const target=one('.prompt-text p:not([hidden])');
      const text=target.textContent;
      let copied=false;
      try {await navigator.clipboard.writeText(text);copied=true}
      catch {
        const range=document.createRange(), selection=getSelection();
        range.selectNodeContents(target);selection.removeAllRanges();selection.addRange(range);
        try{copied=document.execCommand('copy')}catch {}
        if(copied)selection.removeAllRanges();
      }
      reset();
      message.textContent=copied?'Copied ✓':'Text selected · copy it now';
      timeout=setTimeout(reset,2200);
    };
  }
  const input=one('#q');
  if(input) {
    const data=JSON.parse(one('#catalog').textContent);
    const nodes=new Map(all('.tile').map(n=>[n.dataset.id,n]));
    const collections=all('.collection');
    const toggles={demo:one('#demos'),posts:one('#onx'),branch:one('#extra')};
    const groups=all('[data-group]');
    const norm=s=>s.toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g,'')
      .replace(/\bgoey\b/g,'gooey').replace(/\bcaustiks\b/g,'caustics').replace(/[^a-z0-9]+/g,' ').trim();
    const ignore=new Set('the to a for and or with in as of an i it my at what this should like from is how can when on by do me make want you we an effect effects build give would add feel use create animate agent skill skills please show out into are let has more need its goes does coming think your'.split(' '));
    const stem=w=>w.length>3&&!/(ss|us|is|es|lens|gsap|js)$/.test(w)&&w.endsWith('s')?w.slice(0,-1):w;
    const words=s=>s.split(' ').filter(w=>w&&!ignore.has(w)).map(stem);
    const postID=q=>q.match(/^(?:(?:https?:\/\/)?(?:(?:www|mobile)\.)?(?:x\.com|twitter\.com)\/(?:loouis___|i(?:\/web)?)\/status\/)?(\d{19})(?:\/(?:photo|video)\/\d+)?\/?(?:[?#].*)?$/i)?.[1];
    data.forEach(s=>{
      s.fields=[s.id,s.title,s.display,s.headline,s.tags.join(' '),s.keys+(s.post?' x post':''),s.summary,
        s.section+' '+s.group+' '+(s.group==='3d'?'Blender':s.group==='ui'?'web design':s.group==='gaming'?'games':'')].map(norm);
      s.tokens=s.fields.map(field=>field.split(' ').map(stem));
    });
    function score(s,query,id) {
      if (id) return s.post===id||s.thread===id ? 1 : 0;
      if (!query) return 1;
      if (s.fields.slice(0,3).includes(query)) return 10000;
      // Preserve the editorial sequence for an entire section.
      if(words(norm(s.section)).join(' ')===words(query).join(' '))return 9000;
      const tokens=[...new Set(words(query))];
      if(!tokens.length)return s.fields.some(f=>(' '+f+' ').includes(' '+query+' '))?1:0;
      let total=0;
      for(const w of tokens) {
        let best=0;
        s.tokens.forEach((field,i)=>{
          const weight=[18,16,15,11,10,9,6,5][i];
          if(field.includes(w))best=Math.max(best,weight);
          else if (w.length>1&&field.some(v=>v.startsWith(w)))best=Math.max(best,weight*.46);
        });
        if(!best)return 0;
        total+=best;
      }
      return total+Math.max(...s.fields.map((v,i)=>(' '+v+' ').includes(' '+query+' ')?[110,99,90,66,61,58,33,20][i]:0));
    }
    let group='all',category='';
    function clean() {
      group='all'; category=''; input.value='';
      Object.values(toggles).forEach(button=>press(button,false));
    }
    function render(update=true) {
      const raw=input.value.trim(), query=norm(raw), id=postID(raw);
      const filtering=!!(raw||group!=='all'||category||Object.values(toggles).some(active));
      groups.forEach(button=>press(button,group===button.dataset.group&&!category));
      const found=data.filter(s=>(group==='all'||s.group===group)&&(!category||s.category===category)
        &&(!active(toggles.demo)||s.demo)&&(!active(toggles.branch)||s.branch)&&(!active(toggles.posts)||s.post))
        .map(s=>[s,score(s,query,id)]).filter(pair=>pair[1]>0).sort((a,b)=>b[1]-a[1]).map(p=>p[0]);
      const visible=new Set(found.map(s=>s.id));
      for(const [id,node] of nodes)node.hidden=!visible.has(id);
      for(const container of collections){
        const grid=container.querySelector('.grid');
        const matches=found.filter(s=>!!s.branch===(container.id==='branch-grid'));
        container.hidden=matches.length===0;
        const current=[...grid.children].filter(node=>!node.hidden);
        if(matches.some((s,i)=>nodes.get(s.id)!==current[i])) {
          for(const s of matches)grid.append(nodes.get(s.id));
        }
      }
      one('.empty').hidden=found.length>0;
      one('#clear').hidden=!input.value;
      one('.finder kbd').hidden=!!input.value;
      one('.feedback').hidden=!filtering;
      const first=found[0];
      const n=found.length;
      one('#result').textContent=n+(n===1?' skill':' skills')+(category&&first?' in '+first.section:'');
      if(!update)return;
      const params=new URLSearchParams();
      if(raw)params.set('q',id||raw);
      if(group!=='all')params.set('area',group);
      for(const [key,btn] of Object.entries(toggles)) if(active(btn))params.set(key,'1');
      if(category)params.set('category',category);
      const next=new URL(location.href);
      next.hash=params.toString();
      if(next.href!==location.href)history.replaceState(null,'',next.href);
    }
    function read(){
      const h=location.hash.slice(1), args=new URLSearchParams(h);
      if(h==='main')return;
      clean();
      if(groups.some(btn=>btn.dataset.group===args.get('area')))group=args.get('area');
      if(data.some(s=>s.category===h))category=h;
      if(data.some(s=>s.category===args.get('category')))category=args.get('category');
      input.value=(args.get('q')||'').slice(0,220);
      for(const [key,btn] of Object.entries(toggles))press(btn,args.get(key)==='1');
      render(false);
    }
    function search(q=''){clean();input.value=q;render();input.focus({preventScroll:true})}
    groups.forEach(btn=>btn.onclick=()=>{group=btn.dataset.group;category='';render()});
    Object.values(toggles).forEach(btn=>{if(btn)btn.onclick=()=>{press(btn,!active(btn));render()}});
    all('[data-query]').forEach(btn=>btn.onclick=()=>search(btn.dataset.query));
    one('#clear').onclick=()=>{input.value='';render();input.focus()};
    one('#reset').onclick=()=>search();
    input.oninput=()=>render();
    input.addEventListener('keydown',e=>{
      if(e.key==='Enter') {e.preventDefault();one('.tile:not([hidden]) .tile-link')?.click()}
      if(e.key==='Escape'){e.preventDefault();input.value='';render()}
    });
    window.addEventListener('hashchange',read);
    document.addEventListener('keydown',e=>{
      if(e.key==='/'&&!e.ctrlKey&&!e.metaKey&&!e.altKey&&!modal.open&&document.activeElement!==input){
        e.preventDefault();input.focus();input.select();
      }
    });
    read();
  }
  document.documentElement.classList.add('enhanced');
})();
