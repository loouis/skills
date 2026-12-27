// node scripts/site/render-identity.cjs [output directory]
// Render both aspect ratios using the licensed local typefaces. The JPEGs
// contain the artwork and pixels only. No font resources go into Git.
const fs=require('node:fs'),path=require('node:path');
const {chromium}=require('playwright-core');
const {ROOT}=require('../lib.cjs');
const {typography}=require('./type.cjs');
const out=process.argv[2]&&path.resolve(process.argv[2]);
const sheet=typography(null,{inline:true,required:true});
const drawCursor=require('./cursor-art.cjs');
const art=`<!doctype html>
<html lang="en"><meta charset="utf-8">
<style>
${sheet}
*{box-sizing:border-box}
body{margin:0;display:grid;grid-template-rows:94px 1fr 94px;
  background:#fdfbf7;color:#101010;width:100vw;height:100vh;padding:20px 42px;
  font:400 34px/1 Matter;letter-spacing:-.041em;font-feature-settings:"ss01" 1}
header,footer,main{display:flex;align-items:center;justify-content:space-between}
header{border-bottom:1.5px solid #101010}
strong{font-size:51px;letter-spacing:-.06em;font-weight:500}
code{font:500 25px/1 "Matter Mono";letter-spacing:-.035em}
h1{font:500 294px/.9 Matter;letter-spacing:-.057em;margin:0 0 0 -.027em}
h1 span{padding-right:.032em}
#cursor{display:block;width:584px;height:300px;flex:none}
footer{border-top:1.5px solid #101010}
@media(min-height:700px){body{padding-block:39px;grid-template-rows:105px 1fr 105px}}
</style>
<header><strong>Loouis</strong><code>[github.com/loouis/skills]</code></header>
<main><h1>S<span>k</span>ills</h1><canvas id="cursor" aria-hidden="true"></canvas></main>
<footer><span>UI/UX, web &amp; motion design</span><span>Codex &amp; Claude Code</span></footer>
</html>`;
async function render(){
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,channel:process.env.CHROME_PATH?undefined:'chrome',args:['--disable-background-networking']});
  try {
    for(const height of (out?[720,640]:[720])){
      const page=await browser.newPage({viewport:{width:1280,height},deviceScaleFactor:1});
      await page.setContent(art);
      await page.evaluate(drawCursor);
      const valid=await page.evaluate(async()=>{
        await document.fonts.ready;
        const title=document.querySelector('h1').getBoundingClientRect();
        const art=document.querySelector('#cursor').getBoundingClientRect();
        return [...document.fonts].every(face=>face.status==='loaded') &&
          document.body.scrollWidth===1280 && document.body.scrollHeight===innerHeight &&
          title.right < art.left && art.right<=1238 && art.top>=document.querySelector('header').getBoundingClientRect().bottom &&
          art.bottom<=document.querySelector('footer').getBoundingClientRect().top;
      });
      if(!valid)throw Error('Check Matter and the headline fit');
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
