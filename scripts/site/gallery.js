// All pages and navigation are usable before this progressive enhancement.
(() => {
  'use strict';
  const one = sel=>document.querySelector(sel);
  const all = sel=>[...document.querySelectorAll(sel)];
  const press = (button,value)=>button?.setAttribute('aria-pressed',String(value));
  const active = button=>button?.getAttribute('aria-pressed')==='true';
  const theme=one('.tone'),system=matchMedia('(prefers-color-scheme: dark)'),html=document.documentElement;
  const scheme=()=>html.dataset.theme || (system.matches?'dark':'light');
  function indicate(){
    press(theme,scheme()==='dark');
    theme.title='Switch to '+(scheme()==='dark'?'light':'dark')+' colours';
  }
  if(theme){
    indicate();
    theme.addEventListener('click',()=>{
      const next=scheme()==='dark'?'light':'dark';
      html.dataset.theme=next;
      try{localStorage.setItem('loouis-scheme',next)}catch{}
      indicate();
    });
    system.addEventListener('change',indicate);
    window.addEventListener('pageshow',()=>{
      try{
        const saved=localStorage.getItem('loouis-scheme');
        if(saved==='light'||saved==='dark')html.dataset.theme=saved;
      }catch{}
      indicate();
    });
  }
  const menu=one('.menu');
  if (menu){
    const opened=()=>menu.getAttribute('aria-expanded')==='true';
    function show(open){
      menu.setAttribute('aria-expanded',String(open));
      menu.textContent=open?'Close':'Menu';
      one('#sections').classList.toggle('visible',open);
    }
    menu.onclick=()=>{
      show(!opened());
      if(opened())one('#sections a')?.focus({preventScroll:true});
    };
    document.addEventListener('keydown',e=>{
      if (opened()&&e.key==='Escape'){show(false);menu.focus()}
    });
    document.addEventListener('click',e=>{
      if (opened()&&!e.target.closest('header'))show(false);
    });
  }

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
        if(!saved){window.prompt(share.dataset.label||original,value);return}
      }
      label.textContent='Copied ✓';share.classList.add('copied');
      clearTimeout(timeout);
      timeout=setTimeout(()=>{label.textContent=share.dataset.label||original;share.classList.remove('copied')},1800);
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
    const agents=all('[data-agent]'), projects=all('[data-project]');
    let agent='codex',context='first';
    function updatePrompt(){
      if(!agents.length)return; // Collection pages have a single prompt.
      agents.forEach(item=>press(item,item.dataset.agent===agent));
      projects.forEach(item=>press(item,item.dataset.project===context));
      for(const link of all('.install-link, .prompt-actions a')){
        const base=link.getAttribute('href').split('&agent=')[0];
        const target=base+(agent==='claude'?'&agent=claude-code':'');
        if(target!==link.getAttribute('href'))link.setAttribute('href',target);
      }
      const id=agent+(context==='existing'?'-existing':'');
      all('.prompt-text p').forEach(p=>p.hidden=p.id!==id);
      reset();
    }
    agents.forEach(button=>button.onclick=()=>{agent=button.dataset.agent;updatePrompt()});
    projects.forEach(button=>button.onclick=()=>{
      context=button.dataset.project;
      updatePrompt();
      const url=new URL(location.href);
      url.hash=context==='existing'?'existing':'use';
      history.replaceState(null,'',url.href);
    });
    function readPrompt(){
      context=location.hash==='#existing'?'existing':'first';
      updatePrompt();
    }
    readPrompt();
    window.addEventListener('hashchange',readPrompt);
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
    const surfLinks=JSON.parse(one('#surf-links').textContent);
    const nodes=new Map(all('.tile').map(n=>[n.dataset.id,n]));
    const collections=all('.collection');
    const toggles={demo:one('#demos'),posts:one('#onx'),branch:one('#extra')};
    const layouts=all('[data-layout]');
    const isIndex=()=>document.body.classList.contains('as-index');
    function layout(index){
      if(isIndex()!==index)document.dispatchEvent(new Event('layoutchange'));
      document.body.classList.toggle('as-index',index);
      for(const button of layouts)press(button,(button.dataset.layout==='index')===index);
    }
    for(const button of layouts)button.onclick=()=>{
      layout(button.dataset.layout==='index');
      render();
    };
    // Suggestions appear on focus and remain available while moving through them.
    const stack=one('.search-stack'),hint=one('.hint');
    let suggest=false;
    stack.addEventListener('focusin',()=>{suggest=true;hint.hidden=!!input.value});
    stack.addEventListener('focusout',e=>{
      if (!stack.contains(e.relatedTarget)){suggest=false;hint.hidden=true}
    });
    // Safari doesn't move focus to a pressed button on macOS.
    hint.addEventListener('mousedown',e=>e.preventDefault());
    input.addEventListener('pointerdown',()=>{suggest=true;hint.hidden=!!input.value});
    const groups=all('[data-group]');
    const find=window.SkillFinder(data);
    const paths=JSON.parse(one('#paths').textContent);
    const collectionLink=one('.match-collection');
    let group='all',category='';
    function clean() {
      group='all'; category=''; input.value='';
      Object.values(toggles).forEach(button=>press(button,false));
    }
    function render(update=true) {
      const raw=input.value.trim(), {items,post:id}=find(raw);
      const filtering=!!(raw||group!=='all'||category||Object.values(toggles).some(active));
      groups.forEach(button=>press(button,group===button.dataset.group&&!category));
      const found=items.filter(s=>(group==='all'||s.areas.includes(group))&&(!category||s.category===category)
        &&(!active(toggles.demo)||s.demo)&&(!active(toggles.branch)||s.branch)&&(!active(toggles.posts)||s.post));
      const visible=new Set(found.map(s=>s.id));
      // A branch study can be the most relevant result in a local review.
      if (collections.length>1) {
        const first=found[0]?.branch?collections[1]:collections[0];
        if (one('section.collection')!==first) one('section.collection').before(first);
      }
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
      // Remote guides are signposts only. They are never added to the install list.
      const surf=one('#surf-guide'), study=one('#surf-study');
      const surfQuery=surf.dataset.posts.split(',').includes(id)||/\b(surf(?:ing|er|board)?|barrels?|waterline|ocean|wet lens|fin bubbles|wave spray|peeling waves?|breaking waves?|board wake|water on (?:the )?lens|water transitions? on (?:the )?camera|wet camera|wave lip|wave roll|tube riding|bubbles? (?:coming )?out (?:the )?back|underwater tube)\b/i.test(raw);
      const normalized=raw.toLowerCase().replace(/[-_]+/g,' ').trim();
      const named=surfLinks.find(link=>normalized.includes(link.name.toLowerCase()));
      const keyed=surfLinks.find(link=>link.terms.some(phrase=>normalized.includes(phrase)));
      const related=named||keyed;
      const showSurf=(group==='3d'&&!raw&&!category)||surfQuery||related||category==='3d-fluids';
      surf.hidden=!showSurf||!['all','3d'].includes(group)||!!one('#extra');
      study.hidden=surf.hidden||!related;
      if(!study.hidden){
        study.href=related.href;
        study.querySelector('span').textContent=related.name;
      }
      const relatedWebGL=/\bthree[. -]?js\b/i.test(raw);
      one('#webgl-study').hidden=!relatedWebGL;
      const motion=group==='motion'||/^motion( design)?$/i.test(raw.trim());
      const has=type=>found.some(s=>s.category===type);
      one('#compare-wipes').hidden=!(motion||/gsap|transition|wipe/i.test(raw)||category==='ui-page-transitions')||!has('ui-page-transitions');
      one('#compare-edges').hidden=!(motion||/liquid|gooey|divider/i.test(raw)||category==='ui-sections')||!has('ui-sections');
      one('.empty').hidden=found.length>0||!surf.hidden||relatedWebGL;
      one('#clear').hidden=!input.value;
      one('.finder kbd').hidden=!!input.value;
      one('.feedback').hidden=!filtering;
      const first=found[0];
      const n=found.length;
      one('#result').textContent=n+(n===1?' skill':' skills')+(category&&first?' in '+first.section:'')+(raw&&first?' · Best match is '+first.title:'');
      if(!surf.hidden)one('#result').textContent=n?n+' skills · Separate surf branch':'Separate surf branch';
      if(!n&&relatedWebGL)one('#result').textContent='No matching Three.js demo';
      hint.hidden=!suggest||!!input.value;
      const phrase=raw.toLowerCase().replace(/-/g,' ');
      const topic=paths.find(p=>phrase.includes(p.name.toLowerCase())||phrase.includes(p.query));
      collectionLink.hidden=!(topic&&first)||!one('#compare-wipes').hidden||!one('#compare-edges').hidden;
      if(topic&&first){collectionLink.href=topic.url;collectionLink.textContent='Open collection →'}
      if(!update)return;
      const params=new URLSearchParams();
      if(raw)params.set('q',id||raw);
      if(group!=='all')params.set('area',group);
      for(const [key,btn] of Object.entries(toggles)) if(active(btn))params.set(key,'1');
      if(category)params.set('category',category);
      if(isIndex())params.set('layout','index');
      const next=new URL(location.href);
      next.hash=params.toString();
      if(next.href!==location.href)history.replaceState(null,'',next.href);
    }
    function read(){
      const h=location.hash.slice(1), args=new URLSearchParams(h);
      if(h==='main')return;
      layout(args.get('layout')==='index');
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
    one('#reset').onclick=()=>{
      clean();suggest=false;render();groups[0].focus({preventScroll:true});
    };
    input.oninput=()=>render();
    input.addEventListener('keydown',e=>{
      if(e.key==='Enter'&&!e.isComposing) {
        e.preventDefault();
        const matchedSurf=one('#surf-study:not([hidden]),#surf-guide:not([hidden])');
        const match=(input.value.trim()&&matchedSurf)||one('.tile:not([hidden]) .tile-link')||one('.matches a:not([hidden])');
        match?.click();
      }
      if(e.key==='Escape'){e.preventDefault();input.value='';suggest=false;render()}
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
