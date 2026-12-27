// node scripts/site/render-small-assets.cjs [install|ice|loops]
// Only needed when covers, menu labels or source textures change.
// The Pages build consumes the checked-in, web-sized assets directly.
const fs=require('node:fs');
const path=require('node:path');
const {execFileSync}=require('node:child_process');
const {ROOT}=require('../lib.cjs');
const {collection}=require('./collection.cjs');
const cards=collection();
const output=path.join(ROOT,'assets');

async function installer() {
  const {chromium}=require('playwright-core');
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,channel:process.env.CHROME_PATH?undefined:'chrome'});
  try {
    const page=await browser.newPage();
    const columns=6;
    const sources=cards.map(c=>'data:image/jpeg;base64,'+fs.readFileSync(c.image).toString('base64'));
    const encoded=await page.evaluate(async ({columns,sources})=>{
      const image=document.createElement('canvas'), width=320,height=180;
      image.width=columns*width;
      image.height=height*Math.ceil(sources.length/columns);
      const ctx=image.getContext('2d',{alpha:false});
      ctx.imageSmoothingQuality='high';
      // Each position is stable even when the list is filtered or sorted.
      for(const [i,src] of sources.entries()){
        const item=new Image();
        item.src=src;
        await item.decode();
        ctx.drawImage(item,(i%columns)*width,Math.floor(i/columns)*height,width,height);
      }
      return image.toDataURL('image/webp',.82).split(',')[1];
    },{columns,sources});
    fs.writeFileSync(path.join(output,'installer-grid.webp'),Buffer.from(encoded,'base64'));
    const ids=cards.map(c=>c.id);
    fs.writeFileSync(path.join(output,'installer-grid.json'),JSON.stringify({columns,ids},null,2)+'\n');
    console.log('Prepared',ids.length,'installer thumbnails.');
  } finally { await browser.close() }
}

function ice() {
  const dir=path.join(output,'chapters');
  const source=path.join(cards.find(c=>c.id==='ice-shard-menu').dir,'assets/ice-shard');
  fs.mkdirSync(dir,{recursive:true});
  // At most 266 CSS pixels for the article button. Keep the package and
  // standalone demo at their original sizes.
  for(const part of ['lit','rest','pane']){
    const name='ice-'+part+'.webp';
    execFileSync('cwebp',['-quiet','-q','87','-m','6','-alpha_q','96','-resize',part==='pane'?'480':'560','0',
      path.join(source,name),'-o',path.join(dir,name)]);
  }
  const {stories}=require('./stories.cjs');
  const study=stories(cards,'').find(p=>p.slug==='ice-shard-menu');
  const menu=study.body.match(/<ice-shard>([\s\S]+?)<\/ice-shard>/)[1];
  const text=menu.replace(/<[^>]*>/g,' ').replace(/\s+/g,' ').trim();
  if(!text||/[&<>]/.test(text))throw Error('Review the article menu text before subsetting');
  execFileSync('hb-subset',[path.join(source,'fell-italic.ttf'),'--name-IDs=*','--name-languages=*','--text='+text,
    '-o',path.join(dir,'fell-italic.ttf')]);
  console.log('Prepared article menu assets for',text);
}

(async()=>{
  const choice=process.argv[2];
  if(choice && !['install','ice','loops'].includes(choice))throw Error('Expected install, ice or loops');
  if(!choice||choice==='loops'){
    execFileSync('cwebp',['-quiet','-q','90','-m','6','-resize','480','240',
      path.join(output,'loops.webp'),'-o',path.join(output,'loops-small.webp')]);
    console.log('Prepared 480px loop poster.');
  }
  if(!choice||choice==='install')await installer();
  if(!choice||choice==='ice')ice();
})().catch(error=>{console.error(error);process.exitCode=1});
