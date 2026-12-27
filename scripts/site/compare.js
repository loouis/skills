// Named timeline beats give both previews a repeatable 60 Hz gesture.
// The GSAP studies also expose a deterministic painter, so seeking works offline.
(() => {
  'use strict';
  const one=selector=>document.querySelector(selector);
  const all=selector=>[...document.querySelectorAll(selector)];
  const families=JSON.parse(one('#families').textContent);
  const rate=60, pullFrames=28, returnAt=99, pushFrames=26, stopAt=240;
  const drag=(t,n,direction)=>direction*89*Math.sin(Math.PI*(t+.5)/n)**1.4;
  const delta=t=>t<pullFrames ? drag(t,pullFrames,1) :
    t>=returnAt && t<returnAt+pushFrames ? drag(t-returnAt,pushFrames,-1) : 0;
  const play=one('#play-pair'), seek=one('#progress'), speed=one('#speed');
  const sides=all('.compare-side').map(node=>({
    select:node.querySelector('select'), stage:node.querySelector('.compare-stage'),
    skill:node.querySelector('.chosen-link'), cue:node.querySelector('.watch')
  }));
  const end=one('.playground').dataset.end;
  let family, duration, frame=0, request=0, start, first, previewStill=true;

  // Keep the original engine in charge of the curve, smoothing and overshoot.
  // Each instance gets a private scroll clock. Reversing replays only the
  // necessary ticks, so jumping and playing to a frame give the same image.
  function liquid(stage,key) {
    const size=1152;
    const scene=document.createElement('div');
    scene.className='seam-preview';
    scene.innerHTML='<div class="above"><span>01</span><b>Index</b></div><div class="below" data-goo-edge><span>02</span><b>Work</b></div>';
    stage.replaceChildren(scene);
    let tick,controller,current;
    const clock={
      document,innerWidth:size,innerHeight:window.innerHeight,devicePixelRatio:1.5,
      getComputedStyle:window.getComputedStyle.bind(window),
      addEventListener(){},removeEventListener(){},requestAnimationFrame(fn){tick=fn;return 1},cancelAnimationFrame(){}
    };
    const resize=()=>{scene.style.transform='scale('+stage.getBoundingClientRect().width/size+')'};
    const observer=new ResizeObserver(resize);
    const selector='.edge-'+key;
    scene.lastChild.classList.add(selector.slice(1));
    function reset() {
      controller?.destroy();
      clock.scrollY=0;
      current=0;
      scene.style.transform='none';
      controller=GooeyEdge.init({window:clock,selector,variant:key,reducedMotion:'manual'});
      resize();
    }
    reset();
    observer.observe(stage);
    return {
      paint(f){
        if(f<current)reset();
        // Skip raster work on intermediate steps when scrubbing.
        while(current<f) {
          clock.innerHeight=current+1===f?window.innerHeight:-1e6;
          clock.scrollY+=delta(current++);
          tick();
        }
        const seam=controller.seams[0];
        seam.draw();
        // A fractional CSS scale can reveal the DOM boundary underneath
        // transparent pixels. Back only that narrow strip, behind the curve.
        const {ctx,w,h,upper,color}=seam;
        ctx.save();
        ctx.globalCompositeOperation='destination-over';
        ctx.fillStyle=upper;
        ctx.fillRect(0,h/2-4,w,4);
        ctx.fillStyle=color;
        ctx.fillRect(0,h/2,w,4);
        ctx.restore();
      },
      destroy(){observer.disconnect();controller.destroy();scene.remove()}
    };
  }
  function wipe(stage,key) {
    stage.innerHTML='<div class="type-poster"><span>Index</span><span>Work</span></div><div class="ink-layer"></div>';
    const art=stage.firstElementChild;
    const shape=HandDrawn.getShape(key);
    const painter=HandDrawn.createPainter(stage.lastElementChild,{shape,color:'#fdfbf7'});
    return {
      paint(f){
        const t=f/rate;
        art.classList.toggle('incoming',HandDrawn.frame(t,shape).incoming);
        painter.paint(t);
      },
      destroy(){painter.destroy();stage.replaceChildren()}
    };
  }
  function render(position) {
    frame=Math.max(0,Math.min(duration,Math.round(position)));
    for(const s of sides)s.renderer.paint(frame);
    seek.value=frame;
    seek.style.setProperty('--now',100*frame/duration+'%');
    const seconds=(frame/rate).toFixed(2);
    seek.setAttribute('aria-valuetext',seconds+' seconds of '+(duration/rate)+' seconds');
    one('#moment').textContent=seconds+'s';
  }
  const share=one('#share');
  function updateLink() {
    const ids=sides.map(s=>s.select.value).join(',');
    const label=previewStill?'Copy pair link':'Copy frame link';
    const url=share.dataset.base+'#'+ids+(previewStill?'':'&frame='+frame+'&speed='+speed.value);
    if(share.dataset.url===url)return;
    share.dataset.url=url;
    share.dataset.label=label;
    share.setAttribute('aria-label',label);
    share.querySelector('span').textContent=label;
    share.classList.remove('copied');
  }
  function syncFrame() {
    if(previewStill||location.hash==='#main')return;
    const url=new URL(location.href);
    url.hash=new URL(share.dataset.url).hash;
    if(url.href!==location.href)history.replaceState(history.state,'',url.href);
  }
  // Pause before the shared clipboard handler reads the link.
  share.addEventListener('click',()=>{if(request)stop();updateLink()},true);
  function status(playing) {
    const label=playing?'Pause':frame===duration?'Replay':'Play';
    one('#play-label').textContent=label;
    play.classList.toggle('playing',playing);
    updateLink();
    if(!playing)syncFrame();
  }
  function stop() {
    cancelAnimationFrame(request);
    request=0;
    status(false);
  }
  function advance(time) {
    const f=first+(time-start)*rate*Number(speed.value)/1000;
    if(Math.round(f)!==frame)render(f);
    if(frame>=duration)stop();
    else request=requestAnimationFrame(advance);
  }
  function playFromHere() {
    if(previewStill||frame>=duration)render(0);
    previewStill=false;
    first=frame;
    start=performance.now();
    status(true);
    request=requestAnimationFrame(advance);
  }
  function mount(sync=false) {
    stop();
    for(const s of sides)s.renderer?.destroy();
    for(const s of sides) {
      const v=family.variants.find(v=>v.id===s.select.value);
      s.renderer=family.id==='liquid'?liquid(s.stage,v.key):wipe(s.stage,v.key);
      s.cue.textContent=v.cue;
      s.skill.href=v.url;
      s.skill.setAttribute('aria-label',v.name+' skill');
      for(const opt of s.select.options)opt.disabled=opt.value===sides.find(other=>other!==s).select.value;
    }
    const ids=sides.map(s=>s.select.value).join(',');
    one('#install-pair').href='../install/'+end+'#'+ids;
    one('#pair-state').textContent='Comparing '+sides.map(s=>s.select.selectedOptions[0].label).join(' with ');
    if(sync) {
      const url=new URL(location.href);
      url.hash=ids;
      history.replaceState(null,'',url.href);
    }
    render(frame);
    status(false);
  }
  function selectFamily(chosen,a,b,sync=false) {
    family=chosen;
    const id=family.id;
    duration=id==='liquid'?stopAt:Math.round(HandDrawn.TIMING.duration*rate);
    // Show a useful still on arrival. Nothing moves until requested.
    previewStill=true;
    frame=id==='liquid'?29:26;
    seek.max=duration;
    one('#duration').textContent='/ '+(duration/rate).toFixed(2)+'s';
    one('#technique').textContent=id==='liquid'?
      'Both edges get the same scroll down, pause and scroll back. Watch what happens just after each pull.':
      'Both wipes use the drawing code from the GSAP skills. The page switches at one second, when the ink covers the view.';
    const options=family.variants.map(v=>v.id);
    const left=options.includes(a)?a:options[0];
    const right=options.includes(b)&&b!==left?b:family.second!==left?family.second:options[0];
    sides.forEach(({select},i)=>{
      select.replaceChildren(...family.variants.map(v=>new Option(v.name,v.id)));
      select.value=i?right:left;
    });
    for(const button of all('[data-family]'))button.setAttribute('aria-pressed',String(id===button.dataset.family));
    mount(sync);
  }
  function load(){
    if (location.hash==='#main' && family) return;
    const [pair,...fields]=location.hash.slice(1).split('&');
    const [a,b]=pair.split(',');
    const params=new URLSearchParams(fields.join('&'));
    const target=families.find(f=>f.id===a || f.variants.some(v=>v.id===a))||families[0];
    selectFamily(target,a,b);
    const pos=params.get('frame');
    if(pos!==null&&/^\d+$/.test(pos)) {
      previewStill=false;
      if(['0.25','0.5','1'].includes(params.get('speed')))speed.value=params.get('speed');
      render(Number(pos));
      status(false);
    }
  }
  for(const s of sides)s.select.onchange=()=>mount(true);
  for(const button of all('[data-family]'))button.onclick=()=>{
    const target=families.find(f=>f.id===button.dataset.family);
    if(target!==family)selectFamily(target,null,null,true);
  };
  play.onclick=()=>request?stop():playFromHere();
  one('#rewind').onclick=()=>{stop();previewStill=false;render(0);status(false)};
  seek.oninput=()=>{stop();previewStill=false;render(Number(seek.value));status(false)};
  speed.onchange=()=>{
    if(request){first=frame;start=performance.now()}
    updateLink();
    if(!request)syncFrame();
  };
  document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});
  window.addEventListener('pagehide',stop);
  window.addEventListener('hashchange',load);
  load();
})();
