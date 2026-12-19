// Exercise the saved study in a browser. No network or server is required.
'use strict';
const { chromium } = require('playwright');
const fs = require('node:fs/promises');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const assert = require('node:assert/strict');

async function main(){
  if(process.argv.length !== 3) throw Error('Usage: node verify_demo.cjs fresh-output-directory');
  const folder=path.resolve(process.argv[2]);
  await fs.mkdir(folder,{recursive:false});
  const errors=[];
  const browser=await chromium.launch({
    headless:true, executablePath:process.env.CHROME_PATH || undefined, args:['--disable-background-networking']
  });
  try{
    for(const [name,width,height] of [['desktop',1280,720],['phone',390,844],['small',320,740],['tablet',920,835]]){
      const page=await browser.newPage({viewport:{width,height},reducedMotion:'reduce'});
      page.on('pageerror',err=>errors.push(err.message));
      page.on('console',msg=>{ if(msg.type()==='error') errors.push(msg.text()); });
      await page.route(/^https?:/,route=>{errors.push('Unexpected network request');return route.abort();});
      // Use an intercepted same-origin URL for canvas pixel comparisons.
      // All other layouts exercise the ordinary local file directly.
      const dir=path.resolve(__dirname,'../demo');
      if(name==='desktop'){
        const local='https://study.invalid/';
        const files=['index.html','study.css','study.js','frames/poses.js',
          ...[0,1,2,3].map(i=>'frames/faces-'+i+'.webp')];
        await page.route(local+'**',route=>{
          const request=route.request().url().slice(local.length);
          if(files.includes(request)) return route.fulfill({path:path.join(dir,request)});
          errors.push('Unrecognized file '+request);
          return route.abort();
        });
        await page.goto(local+'index.html');
      } else await page.goto(pathToFileURL(path.join(dir,'index.html')).href);
      await page.evaluate(()=>window.__demoPose());
      await page.waitForSelector('#play:enabled',{timeout:8000});
      const read = () => page.evaluate(()=>({
        frame:Number(document.querySelector('#scrub').value),
        chart:Number(document.querySelector('#graph').value),
        a:document.querySelector('#v0').textContent, b:document.querySelector('#v1').textContent,
        play:document.querySelector('#play').getAttribute('aria-label'),
        width:document.documentElement.scrollWidth,
        textHeight:document.querySelector('#lesson').getBoundingClientRect().bottom
      }));
      const state=await read();
      assert(state.width<=width,name+' overflow');
      assert.equal(state.frame,27);
      assert.equal(state.play,'Play');
      assert.equal(state.b,'1.00');
      if(name==='desktop') assert(state.textHeight <= height,'Desktop caption is cropped');
      await page.screenshot({path:path.join(folder,name+'.jpg'),fullPage:name!=='desktop',type:'jpeg',quality:94});
      await page.getByRole('button',{name:'Blink',exact:true}).click();
      const blink=await read();
      assert.equal(blink.a,'0.74');
      assert.equal(blink.b,'0.77');
      assert.equal(blink.frame,18);
      assert.equal(blink.chart,18);
      await page.locator('#graph').press('ArrowRight');
      assert.equal((await read()).a,'1.00');
      assert.equal((await read()).b,'0.00');
      if(name==='desktop') await page.screenshot({path:path.join(folder,'contact.jpg'),type:'jpeg',quality:94});
      await page.locator('[data-view="0"]').click();
      assert.equal((await read()).frame,10);
      await page.locator('#scrub').press('Home');
      await page.click('#prev');
      assert.equal((await read()).frame,47);
      await page.click('#next');
      assert.equal((await read()).frame,0);
      await page.click('#speed');
      assert.equal(await page.textContent('#speed'),'0.5×');
      await page.click('#play');
      await page.waitForFunction(()=>Number(document.querySelector('#scrub').value)>1,null,{timeout:6000});
      await page.click('#play');
      const pause=await read();
      assert.equal(pause.play,'Play');
      assert.equal(pause.chart,pause.frame);
      // Scrub all native exposures. Compare each canvas with the corresponding source tile.
      if(name==='desktop'){
        const unique=await page.evaluate(()=>{
          const c=document.getElementById('dragon'), a=c.getContext('2d');
          const check=document.createElement('canvas');
          check.width=check.height=720;
          const b=check.getContext('2d',{alpha:false});
          const values=new Set();
          for(let n=0;n<48;n++){
            draw(n);
            b.drawImage(atlas[Math.floor(n/12)], n%4*720, Math.floor(n%12/4)*720,720,720,0,0,720,720);
            const p=a.getImageData(0,0,720,720).data, q=b.getImageData(0,0,720,720).data;
            let sum=0;
            for(let i=0;i<p.length;i+=103){
              if(p[i]!==q[i]) throw Error('Frame mismatch at '+n+' offset '+i+' values '+p[i]+' '+q[i]);
              sum=(sum*31+p[i])|0;
            }
            values.add(sum);
          }
          return values.size;
        });
        assert(unique>=45);
        console.log('48 sheet positions checked, '+unique+' distinct sampled portraits');
      }
      console.log(name, width, height, 'passed');
      await page.close();
    }
    assert.deepEqual(errors,[]);
  } finally {
    await browser.close();
  }
}
main().catch(e=>{console.error(e); process.exitCode=1;});
