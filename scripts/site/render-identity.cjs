// The Skills README has no banner. This renderer only makes link previews.
// Use SKILLS_PROFILE_ART to share the original profile PNG, or render the
// artwork from source using the licensed local Matter font files.
const fs=require('node:fs'),path=require('node:path');
const {chromium}=require('playwright-core');
const {ROOT}=require('../lib.cjs');
const {typography}=require('./type.cjs');
const drawCursor=require('./cursor-art.cjs');
const out=process.argv[2]&&path.resolve(process.argv[2]);
const original=process.env.SKILLS_PROFILE_ART;
const sheet=original?'':typography(null,{inline:true,required:true});
const source=original?'data:image/png;base64,'+fs.readFileSync(original).toString('base64'):'';
const art=`<!doctype html><html lang="en"><meta charset="utf-8">
<style>
${sheet}
body{margin:0;display:grid;place-items:center;height:100vh;background:#101010}
#cursor{display:block;width:100%;height:auto}
</style>
${source?'<img id="cursor" src="'+source+'" alt="View my skills">':'<canvas id="cursor" width="1800" height="600"></canvas>'}
</html>`;
async function render(){
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,channel:process.env.CHROME_PATH?undefined:'chrome',args:['--disable-background-networking']});
  try {
    for(const height of (out?[720,640]:[720])){
      const page=await browser.newPage({viewport:{width:1280,height},deviceScaleFactor:1,offline:true});
      await page.setContent(art);
      if(!source){
        await page.evaluate(async()=>{
          const faces=await document.fonts.load('500 92px Matter');
          if(!faces.length)throw Error('Missing Matter Medium');
        });
        await page.evaluate(drawCursor);
      }
      const valid=await page.evaluate(async()=>{
        const el=document.querySelector('#cursor');
        if(el.tagName==='IMG')await el.decode();
        const r=el.getBoundingClientRect();
        return (el.naturalWidth||el.width)===1800 && (el.naturalHeight||el.height)===600 &&
          r.width===1280 && r.y>0 && Math.abs(r.top-(innerHeight-r.bottom))<1;
      });
      if(!valid)throw Error('Expected full 1800 × 600 profile art centred on black.');
      // Keep colour at full resolution. Chroma subsampling blurs thin pink lines.
      const png=await page.screenshot({type:'png'});
      const jpg=await page.evaluate(async src=>{
        const img=new Image();
        img.src=src;
        await img.decode();
        const canvas=document.createElement('canvas');
        canvas.width=img.naturalWidth;
        canvas.height=img.naturalHeight;
        canvas.getContext('2d').drawImage(img,0,0);
        return canvas.toDataURL('image/jpeg',1).split(',')[1];
      },'data:image/png;base64,'+png.toString('base64'));
      const image=Buffer.from(jpg,'base64');
      if (image.length>=1e6) throw Error('Image exceeds the sharing budget');
      const name=height===720?'skills-preview.jpg':'repo-card.jpg';
      const dest=out||path.join(ROOT,'assets');
      fs.mkdirSync(dest,{recursive:true});
      fs.writeFileSync(path.join(dest,name),image);
      console.log(name,image.length,'bytes');
      await page.close();
    }
  } finally { await browser.close(); }
}
render().catch(err=>{console.error(err);process.exitCode=1});
