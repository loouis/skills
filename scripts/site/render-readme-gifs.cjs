// node scripts/site/render-readme-gifs.cjs [ice-shard-menu|threejs-curved-deck|scroll-card-stack]
// Render the clickable GitHub interface previews from the actual demos. Requires
// Chrome, playwright-core, and ffmpeg with palettegen and paletteuse.
const {ROOT}=require('../lib.cjs');
const {collection}=require('./collection.cjs');
const path=require('node:path'),fs=require('node:fs');
const {once}=require('node:events');
const {spawn}=require('node:child_process');
const {pathToFileURL}=require('node:url');
const dir=path.join(ROOT,'assets','featured');
const choices=['ice-shard-menu','threejs-curved-deck','scroll-card-stack'];
const fps=20,frames=132;

async function menu(page,animate=true){
  await page.setViewportSize({width:960,height:540});
  await page.waitForSelector('nav ice-shard[data-ice-ready]');
  await page.addStyleTag({content:`
    header,section,footer,figure h1,figure figcaption,.tap-hint{display:none!important}
    main,figure{margin:0!important;width:960px!important;height:540px!important;min-height:0!important;overflow:hidden}
    figure{background-image:linear-gradient(#02091455,#02091440),url('cave.webp')!important}
    figure nav{top:9px;left:288px;right:auto}
    nav ice-shard{--ice-width:384px;--ice-type-size:46px;--ice-panel-width:117%;--ice-list-height:425px}
    nav ice-shard[data-ice-ready] .ice-leaf ul{padding-top:37px;padding-bottom:50px}
    nav ice-shard[data-ice-ready] .ice-leaf a{padding-block:7px;line-height:1.19}
    .glass-contact,.glass-rim-light{transition:none!important}
    #arrow{position:fixed;z-index:10;width:53px;height:65px;inset:0 auto auto 0;pointer-events:none;filter:drop-shadow(0 3px 3px #0006);transform-origin:2px 3px}
    #tap{position:fixed;z-index:9;width:72px;height:72px;border:4px solid white;border-radius:50%;pointer-events:none;left:-36px;top:-36px;opacity:0}
  `});
  await page.emulateMedia({reducedMotion:'no-preference'});
  await page.evaluate(async active=>{
    const image=new Image();image.src='cave.webp';await image.decode();
    if(active)document.body.insertAdjacentHTML('beforeend','<div id="tap"></div><svg id="arrow" viewBox="0 0 53 65"><path d="M3 3 4 51 17 39 28 61 39 56 28 35 47 34Z" fill="white" stroke="#091821" stroke-width="3" stroke-linejoin="round"/></svg>');
    await document.fonts.ready;
    await Promise.all(Array.from(document.images).filter(i=>i.src).map(i=>i.decode()));
    await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)));
    const pane=document.querySelector('nav .ice-leaf').getBoundingClientRect();
    if(pane.bottom>536||pane.height<280)throw Error('Check frame, menu bottom '+pane.bottom);
    if(!active)return;
    // Keep the original disclosure code and advance its animation clock at 60 Hz.
    const queue=new Map(),start=performance.now();
    let n=0,at=0;
    performance.now=()=>start+at*1000/60;
    window.requestAnimationFrame=fn=>{queue.set(++n,fn);return n};
    window.cancelAnimationFrame=i=>queue.delete(i);
    window.advanceTo=frame=>{
      while(at<frame*3){
        at++; const batch=[...queue.values()];queue.clear();
        for(const step of batch)step(performance.now());
      }
    };
  },animate);
  if(!animate)return;
  // Actual hover coordinates are measured from this particular font and crop.
  const target=await page.evaluate(()=>{
    const point=(e,f)=>{const b=e.getBoundingClientRect();return [b.x+b.width*f,b.y+b.height*.59]};
    return [point(document.querySelector('nav summary'),.787),
      ...Array.from(document.querySelectorAll('nav li a'),e=>point(e,.728))];
  });
  const [button,first,second]=target;
  const route=[[0,969,205],[3,969,205],[14,...button],[37,...button],
    [49,...first],[55,...first],[62,...second],[67,...second],[78,969,205]];
  return async i=>{
    await page.evaluate(f=>window.advanceTo(f),i);
    const b=route.findIndex(k=>k[0]>=i),a=Math.max(0,b-1);
    const [from,x0,y0]=route[a],[to,x1,y1]=route[b];
    const f=(i-from)/Math.max(1,to-from),u=f*f*(3-2*f);
    const x=x0+(x1-x0)*u,y=y0+(y1-y0)*u;
    await page.mouse.move(x,y);
    const age=Math.min(...[16,32].map(f=>i>=f?i-f:99));
    if(age===0)await page.mouse.click(x,y);
    await page.evaluate(({x,y,age})=>{
      const at='translate('+x+'px,'+y+'px)';
      document.querySelector('#arrow').style.transform=at+' scale('+(age<2?.81:1)+')';
      const click=document.querySelector('#tap');
      click.style.transform=at+' scale('+Math.min(1,.29+age*.13)+')';
      click.style.opacity=String(Math.max(0,.9-age*.135));
    },{x,y,age});
    if(i===29||i===78){
      const [open,lit]=await page.evaluate(()=>{const d=document.querySelector('nav details');return [d.open,d.hasAttribute('data-glass-open')]});
      if(open!==(i===78)||open!==lit)throw Error('Disclosure lost sync at '+i);
    }
  };
}

async function posters(page){
  await page.evaluate(()=>window.__demoPose('cover'));
  return async i=>{
    const phase=Math.min(1,Math.max(0,(i-81)/16),Math.max(0,(126-i)/16));
    await page.evaluate(([t,d])=>window.posterDeck.seek(t,d),[phase,i>=110?-1:1]);
  };
}

// Use the real sticky stage. The tighter capture keeps the moving title, keys
// and top card readable even in a 134px phone thumbnail.
function stackPosition(i){
  const ease=x=>.5-.5*Math.cos(Math.PI*Math.max(0,Math.min(1,x)));
  return [8,30,52,74].reduce((p,t)=>p+ease((i-t)/14),0)-4*ease((i-100)/26);
}

async function cards(page,skill){
  await page.setViewportSize({width:1280,height:720});
  await page.waitForFunction(()=>document.querySelector('[data-stack]')?.cardStack?.step>1);
  const art=require('./artwork.cjs').graphic(skill);
  await page.addStyleTag({content:`
    html,body{margin:0;padding:0;background:#13243d;scrollbar-width:none}
    .readout,.stack__head,.stack__words{display:none}
    .stack[data-on]{--h:500px;--w:394px;--top:118px;--bg:#13243d;--radius:0;--gap:118px;--end:118px}
    .stack[data-on] .stack__card{left:762px;box-shadow:0 13px 0 #06132848;border-radius:30px;background:var(--c)}
    .stack__card>svg{fill:#13243d;inline-size:67%;inset:32% auto auto 16.5%}
    .stack__num{font:700 73px/1 Arial,sans-serif;letter-spacing:-.07em;left:9%;top:6%;bottom:auto;color:#13243d}
    .stack[data-on] .stack__name,.stack[data-on] .stack__keys{left:22px;inline-size:692px}
    .stack[data-on] .stack__name{font:600 100px/1 "Helvetica Neue",Arial,sans-serif;letter-spacing:-.048em;top:346px;color:#faf9f6}
    .stack[data-on] .stack__keys{top:429px;gap:14px}
    .stack__key svg{inline-size:70px}
    .stack[data-on] .stack__list{mask-image:linear-gradient(#000 633px,transparent 675px)}
  `});
  await page.evaluate(async svg=>{
    const root=document.querySelector('[data-stack]');
    const ink=new DOMParser().parseFromString(svg,'image/svg+xml');
    const colors=Array.from(ink.querySelectorAll('g'),g=>g.querySelectorAll('rect')[1].getAttribute('fill'));
    for(const selector of ['[data-item]','[data-key]']){
      const nodes=root.querySelectorAll(selector);
      if(nodes.length!==colors.length||colors.length!==5)throw Error('Check stack palette');
      nodes.forEach((el,n)=>el.style.setProperty('--c',colors[n]));
    }
    await document.fonts.ready;
    root.cardStack.measure();
  },art);
  return async i=>{
    const at=stackPosition(i);
    await page.evaluate(async p=>{
      const stack=document.querySelector('[data-stack]').cardStack;
      scrollTo({top:stack.start+p*stack.step,behavior:'instant'});
      stack.frame();
      await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)));
      if(Math.abs(stack.p-p)>.003)throw Error('Unexpected scroll position');
      const keys=document.querySelector('.stack__keys').getBoundingClientRect();
      for(const title of document.querySelectorAll('[data-part="name"]')){
        if(+title.style.opacity>.01&&title.getBoundingClientRect().bottom>keys.top-8)
          throw Error('Title too close to the keys at '+p);
      }
      if(Number.isInteger(p)){
        const active=document.querySelector('[data-front] [data-part="name"]');
        const key=document.querySelector('[data-key][aria-current=true]');
        const box=active.getBoundingClientRect();
        if(key?.getAttribute('aria-label')!==active.textContent||box.height>110||+active.style.opacity<.999)
          throw Error('Check card title, key and width at '+p);
      }
    },at);
  };
}

async function render(browser,skill){
  const isMenu=skill.id===choices[0],isStack=skill.id==='scroll-card-stack';
  const page=await browser.newPage({viewport:{width:960,height:540},reducedMotion:'no-preference',offline:true});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  if(isMenu)await page.emulateMedia({reducedMotion:"reduce"});
  await page.goto(pathToFileURL(path.join(skill.dir,'demo/index.html')).href);
  const position=await (isMenu?menu(page):isStack?cards(page,skill):posters(page));
  const file=path.join(dir,skill.id+'.gif');
  const [size,colors,dither]=isMenu ? ['512:288',256,'bayer:bayer_scale=4']
                         : isStack ? ['480:270',160,'none'] : ['400:225',112,'none'];
  const palette='scale='+size+':flags=lanczos,split[src][pal];[pal]palettegen=max_colors='+colors+'[p];[src][p]paletteuse=dither='+dither+':diff_mode=rectangle';
  const proc=spawn('ffmpeg',['-hide_banner','-loglevel','error','-y','-f','image2pipe','-framerate',String(fps),'-i','-','-filter_complex',palette,'-loop','0',file],{stdio:['pipe','ignore','inherit']});
  const exit=once(proc,'close');
  let chunk,failure,initial;
  proc.stdin.on('error',e=>failure=e);
  try{
    for(let i=0;i<frames;i++){
      // Menu and posters move in turn. Scrub the sticky stack in both directions.
      const moving=isMenu ? i<=78 : isStack ? stackPosition(i)!==stackPosition(i-1)
                                               : (i>81&&i<=97||i>110&&i<=126);
      if(!chunk||moving){
        await position(i);
        chunk=await page.screenshot({type:'png'});
        if(!i)initial=chunk;
      }
      if((isMenu&&i>=79)||(isStack&&i>=126))chunk=initial;
      if(errors.length||failure)throw failure||Error(errors.join(', '));
      if(!proc.stdin.write(chunk))await once(proc.stdin,'drain');
    }
  }finally{proc.stdin.end();await page.close()}
  if((await exit)[0]||failure)throw failure||Error('ffmpeg could not write '+skill.id);
  console.log(skill.id,Math.round(fs.statSync(file).size/1024)+' KiB');
}

async function run(){
  fs.mkdirSync(dir,{recursive:true});
  const selected=process.argv.slice(2);
  if(!selected.every(s=>choices.includes(s)))throw Error('Choose one of '+choices.join(', '));
  const {chromium}=require('playwright-core');
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,channel:process.env.CHROME_PATH?undefined:'chrome',args:['--enable-unsafe-swiftshader']});
  try{
    for(const skill of collection())if(choices.includes(skill.id)&&(!selected.length||selected.includes(skill.id)))await render(browser,skill);
  }finally{await browser.close()}
}
module.exports={menu};
if(require.main===module)run().catch(e=>{console.error(e);process.exitCode=1});
