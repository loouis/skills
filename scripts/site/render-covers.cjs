// node scripts/site/render-covers.cjs [--review <sample-root>] [skill…]
// The full demo screenshots stay in demo/preview.jpg. These separately
// composed covers are used on GitHub, on the site and in link previews.
const fs = require('node:fs'), path = require('node:path');
const { pathToFileURL } = require('node:url');
const { ROOT } = require('../lib.cjs');
const { collection } = require('./collection.cjs');
const { graphic } = require('./artwork.cjs');
const { chromium } = require('playwright-core');
const args = process.argv.slice(2);
const extra = args[0]==='--review' ? path.resolve(args.splice(0,2)[1]) : null;
const cards = collection(extra);
const photos = {
  'water-pool-sunlight':'both.jpg', 'water-product-splash':'beauty.jpg',
  'blender-polished-chrome':'controlled.jpg', 'coastal-interior-render':'hero.png',
  'blender-barrel-wave':'front.jpg', 'blender-waterline-camera':'split.jpg',
  'blender-underwater-barrel':'roll.jpg', 'blender-wave-spray':'impact.jpg',
  'blender-surfboard-wake':'under.jpg', 'blender-ocean-water':'above.jpg', 'blender-surf-riding':'turn.jpg',
};
const styles = {
  'ice-shard-menu': `
    header,section,footer,figure h1,figure figcaption{display:none!important}
    main,figure{margin:0!important;width:1280px!important;min-height:720px!important;height:720px!important;overflow:hidden}
    figure{background:radial-gradient(ellipse at 50% 70%,#3c7885 0,#173b4e 51%,#071922 99%)!important}
    nav{top:64px!important;right:auto!important;left:466px!important;transform-origin:top left;transform:scale(1.56)}
    .chart{transform:scale(1.35) translateX(-12%);opacity:.83!important}
  `,
  'editorial-web-design': `
    .hero{position:fixed!important;inset:0!important;height:720px!important;background:#7f482c;z-index:9999}
    .hero h1{font-size:142px!important;line-height:.96;letter-spacing:-.066em}
  `,
  'fabric-hover': `
    main{padding:0!important;max-width:none!important}main> :not(#grid){display:none!important}
    #grid{width:1280px!important;margin:0!important;position:absolute;left:0;top:0}
    [data-fabric-row]{grid-template-columns:590px 690px!important;gap:0!important;align-items:stretch!important}
    [data-fabric-row] button:nth-child(n+3){display:none!important}
    .caption{display:none!important}
    [data-fabric-row] button{background:#f4f1e6;display:flex;align-items:stretch}
    [data-fabric-tile]{height:720px!important;overflow:hidden!important;width:100%}
    [data-fabric-tile] img{height:100%!important;object-fit:cover}
    [data-fabric-row] button:first-child{background:#193ced}
    [data-fabric-tile=orbit]{height:640px!important;margin-block:auto}
    [data-fabric-tile=orbit] img{object-fit:contain!important;background:#193ced}
  `
};
function studio(id) {
  const photo = (name,css='')=>'<img src="'+name+'" style="'+css+'">';
  if (photos[id]) return photo(photos[id], id==='blender-polished-chrome'?'object-position:center 27%':'');
  switch(id) {
    case 'blender-face-rigging': return '<div style="display:flex;gap:4px;background:#f0ddcd">'+[10,18,27].map(f=>{
      const j=f%12;
      return '<div style="width:424px;height:720px;background:url(frames/faces-'+Math.floor(f/12)+'.webp) -'+(720*(j%4)+148)+'px -'+(720*Math.floor(j/4))+'px"></div>';
    }).join('')+'</div>';
    case 'water-pouring':return '<div style="display:grid;height:100%;grid-template-columns:53fr 47fr;gap:5px;background:#c4d7dd">'+photo('pour.jpg')+photo('surface.jpg','object-position:49% 50%')+'</div>';
    case 'water-optics-clear-studio':return '<div style="display:flex">'+photo('droplet.jpg','width:50%')+photo('cavity.jpg','width:50%')+'</div>';
    case 'branching-rosette':return '<div style="display:flex;background:#111e20">'+photo('guides.jpg','width:50%;object-fit:contain')+photo('surface.jpg','width:50%;object-fit:contain')+'</div>';
    case 'blender-screen-water':return '<div style="display:flex;background:black">'+photo('cold.jpg','width:50%;object-position:50% 38%')+photo('hot.jpg','width:50%;object-position:50% 60%')+'</div>';
    case 'button-underline':return `<div style="background:#20211e;color:#eff1df;display:grid;height:100%;place-content:center">
      <div style="font:400 161px/1.08 Arial;letter-spacing:-.052em;position:relative">View work
        <svg width="115" height="115" viewBox="0 0 100 100"><path d="M7 93 91 9 M10 9H91V90" fill="none" stroke="currentColor" stroke-width="10"/></svg>
        <div style="margin-top:17px;height:9px;background:linear-gradient(to right,#c3f767 59%,transparent 59% 66%,#c3f767 66%)"></div>
        <svg width="96" height="117" style="position:absolute;top:144px;left:577px;filter:drop-shadow(1px 6px 6px #0006)" viewBox="0 0 96 117"><path d="M8 6 86 61 53 66 73 102 55 111 36 75 12 99Z" fill="#fff" stroke="#161714" stroke-width="5" stroke-linejoin="round"/></svg>
      </div></div>`;
    case 'scroll-section-reveal': return `<div style="font:600 232px/.85 Helvetica Neue,Arial;letter-spacing:-.051em;height:100%;background:#ecfe5d;color:#13151a;">
      <div style="height:414px;display:flex;box-sizing:border-box;align-items:center;padding:0 41px">Daybreak<span style="font-size:83px;letter-spacing:-.07em;transform:translate(6px,-58px)">FM</span></div>
      <div style="height:306px;background:#2439e0;color:#fff3cb;display:flex;align-items:center;gap:70px;font-size:181px;letter-spacing:-.06em;padding:0 48px"><span>06:00</span><span style="font-size:86px;letter-spacing:-.048em">First train</span><span style="font-size:140px;margin-left:auto">↓</span></div></div>`;
    default: return '';
  }
}
const style = `*{box-sizing:border-box}html,body{margin:0;width:1280px;height:720px;overflow:hidden}img{display:block;min-width:0;width:100%;height:720px;object-fit:cover}`;
const wrapper = body=>'<html><head><meta charset="utf-8"><style>'+style+'</style></head><body>'+body+'</body></html>';
async function render(page,s) {
  const base = pathToFileURL(path.join(s.dir,'demo/index.html')).href;
  if(styles[s.id]) {
    await page.goto(base);
    await page.addStyleTag({content:styles[s.id]});
    if (s.id==='fabric-hover') await page.evaluate(()=>window.__demoPose?.());
    if (s.id==='ice-shard-menu') await page.waitForSelector('[data-ice-ready]');
  } else {
    const drawing = await graphic(s);
    const html = drawing || studio(s.id);
    if(!html) throw Error('Missing cover for '+s.id);
    if(!drawing && s.demo) await page.goto(pathToFileURL(path.join(s.dir,'demo/PROMPT.md')).href);
    await page.setContent(wrapper(html));
  }
  await page.evaluate(async()=>{
    await document.fonts.ready;
    await Promise.all([...document.images].filter(img=>img.src).map(img=>img.decode()));
    await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)));
  });
  fs.mkdirSync(path.dirname(s.image),{recursive:true});
  // Encode both sizes from the same composition. A scaled DevTools clip
  // can reflow SVG content independently of the viewport.
  const png = await page.screenshot({type:'png',animations:'disabled'});
  const [large,small] = await page.evaluate(async src=>{
    const frame = new Image();
    frame.src=src;
    await frame.decode();
    const encode = (w,h,mime,q)=>{
      const canvas=document.createElement('canvas');
      canvas.width=w; canvas.height=h;
      const ctx=canvas.getContext('2d',{alpha:false});
      ctx.imageSmoothingQuality='high';
      ctx.drawImage(frame,0,0,w,h);
      return canvas.toDataURL(mime,q).split(',')[1];
    };
    return [encode(1280,720,'image/jpeg',.84),encode(768,432,'image/webp',.82)];
  },'data:image/png;base64,'+png.toString('base64'));
  fs.writeFileSync(s.image,Buffer.from(large,'base64'));
  fs.writeFileSync(s.image.replace(/\.jpg$/,'.webp'),Buffer.from(small,'base64'));
  // The compact README row needs the glass to hold up at phone size.
  // Frame the trigger and first option in the actual demo, leaving the full
  // four-chapter composition for the gallery and individual skill page.
  if(s.id==='ice-shard-menu'){
    await page.setViewportSize({width:720,height:405});
    await page.addStyleTag({content:`
      main,figure{width:720px!important;min-height:405px!important;height:405px!important}
      nav{top:3px!important;left:74px!important;transform:scale(2.55)!important}
      nav .tap-hint{display:none!important}
      nav .ice-leaf{left:-22.4px!important;--ice-inset:30%!important}
      nav .ice-leaf li:nth-child(n+2){visibility:hidden}
      nav ice-shard{--ice-width:224px;--ice-type-size:25px}
      figure .chart{transform:scale(1.8) translateX(-9%)}
    `});
    const first=page.locator('nav .ice-leaf a').first();
    await first.hover({position:{x:28,y:37}});
    await page.evaluate(async()=>{await document.fonts.ready;await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)))});
    const out=path.join(ROOT,'assets','featured');
    fs.mkdirSync(out,{recursive:true});
    await page.screenshot({type:'jpeg',quality:90,path:path.join(out,'ice-shard-menu.jpg'),animations:'disabled'});
  }
}
async function renderPair(page) {
  // Compose from the engines' curves. The same link preview represents
  // both comparison modes, even when a link opens at a particular frame.
  const panel=async id=>{
    const art=await graphic(cards.find(s=>s.id===id));
    return '<div style="overflow:hidden;width:640px;height:720px"><div style="width:1280px;transform:translateX(-25%)">'+art+'</div></div>';
  };
  await page.setContent(wrapper('<div style="display:flex">'+await panel('gooey-section-taffy')+await panel('gsap-transition-figure-eight')+'</div>'));
  await page.screenshot({path:path.join(ROOT,'assets','compare.jpg'),type:'jpeg',quality:90});
}
(async()=>{
  const browser = await chromium.launch({executablePath:process.env.CHROME_PATH,channel:process.env.CHROME_PATH?undefined:'chrome',args:['--enable-unsafe-swiftshader']});
  try {
    const queue = cards.filter(s=>!args.length||args.includes(s.id));
    for(const arg of args) if(!queue.some(s=>s.id===arg)) throw Error('Unknown skill '+arg);
    for(const s of queue) {
      const p = await browser.newPage({viewport:{width:1280,height:720},deviceScaleFactor:1,reducedMotion:'reduce'});
      try {
        await render(p,s);
        if(s.id==='gooey-section-taffy' || (s.id==='gsap-transition-figure-eight' && !queue.some(c=>c.id==='gooey-section-taffy')))await renderPair(p);
        console.log('cover',s.id);
      } finally { await p.close(); }
    }
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});
