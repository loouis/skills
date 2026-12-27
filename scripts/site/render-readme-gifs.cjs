// node scripts/site/render-readme-gifs.cjs [ice-shard-menu|threejs-curved-deck]
// Render the two clickable GitHub thumbnails from the actual demos. Requires
// Chrome, playwright-core, and ffmpeg with palettegen and paletteuse.
const {ROOT}=require('../lib.cjs');
const {collection}=require('./collection.cjs');
const path=require('node:path'),fs=require('node:fs');
const {once}=require('node:events');
const {spawn}=require('node:child_process');
const {pathToFileURL}=require('node:url');
const dir=path.join(ROOT,'assets','featured');
const choices=['ice-shard-menu','threejs-curved-deck'];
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

async function render(browser,skill){
  const isMenu=skill.id===choices[0];
  const page=await browser.newPage({viewport:{width:960,height:540},reducedMotion:'no-preference',offline:true});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  if(isMenu)await page.emulateMedia({reducedMotion:"reduce"});
  await page.goto(pathToFileURL(path.join(skill.dir,'demo/index.html')).href);
  const position=await (isMenu?menu(page):posters(page));
  const file=path.join(dir,skill.id+'.gif');
  const [size,colors,dither]=isMenu?['512:288',256,'bayer:bayer_scale=4']:['400:225',112,'none'];
  const palette='scale='+size+':flags=lanczos,split[src][pal];[pal]palettegen=max_colors='+colors+'[p];[src][p]paletteuse=dither='+dither+':diff_mode=rectangle';
  const proc=spawn('ffmpeg',['-hide_banner','-loglevel','error','-y','-f','image2pipe','-framerate',String(fps),'-i','-','-filter_complex',palette,'-loop','0',file],{stdio:['pipe','ignore','inherit']});
  const exit=once(proc,'close');
  let chunk,failure,initial;
  proc.stdin.on('error',e=>failure=e);
  try{
    for(let i=0;i<frames;i++){
      // Leave the two GIFs on the same clock. Hold one while the other plays.
      if(!chunk||(isMenu?i<=78:(i>81&&i<=97||i>110&&i<=126))){
        await position(i);
        chunk=await page.screenshot({type:'png'});
        if(!i)initial=chunk;
      }
      if(isMenu&&i>=79)chunk=initial;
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
