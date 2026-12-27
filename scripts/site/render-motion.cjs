// Regenerate only the requested silent excerpts from public skill packages.
// node scripts/site/render-motion.cjs <output-root> [--review <samples>] [skill-name ...]
// Requires local Chrome, playwright-core and ffmpeg with libx264.
// A regular site build just copies these assets. It never starts a browser.
const fs = require('node:fs');
const path = require('node:path');
const { spawn, execFileSync } = require('node:child_process');
const { once } = require('node:events');
const { pathToFileURL } = require('node:url');

const output = (file, quality=19) => [
  '-an','-map_metadata','-1','-c:v','libx264','-threads','4','-preset','slow',
  '-crf',String(quality),'-pix_fmt','yuv420p','-movflags','+faststart',file
];
const ffmpeg = ['-v','error','-nostdin','-n'];

// Contact sheets are read in the same order and at the same speed as
// their standalone viewers. No interpolated or generated in-between poses.
function media(id) {
  switch(id) {
    case 'blender-waterline-camera':
      return ['-i','transition.mp4','-vf','scale=576:324'];
    case 'blender-wave-spray':
      return ['-framerate','3/5','-i','impact-sheet.jpg','-vf','untile=5x5','-frames:v','25','-r','15'];
    case 'blender-surf-riding':
      return ['-framerate','4/7','-i','ride.jpg','-vf','untile=7x6','-frames:v','37','-r','24'];
    case 'water-pouring':
      return ['-i','pour.mp4','-i','surface.mp4','-filter_complex',
        '[0:v]scale=338:370,crop=338:360,pad=340:360:0:0:0xc4d7dd,setsar=1[a];'+
        '[1:v]fps=24,scale=-2:360,crop=300:360,setsar=1[b];[a][b]hstack','-ss','1.5','-t','4.5'];
    case 'blender-face-rigging':
      return ['-framerate','2','-i','frames/faces-%d.webp','-vf',
        'untile=4x3,crop=424:720:148:0,scale=212:360,loop=1:48,split=3[a][b][c];'+
        [10,18,27].map((n,i) => '['+'abc'[i]+']trim=start_frame='+n+
          ',setpts=PTS-STARTPTS'+(i<2?',pad=214:360:0:0:0xf0ddcd':'')+'[f'+i+'];').join('')+
        '[f0][f1][f2]hstack=inputs=3','-frames:v','48','-r','24'];
  }
}

// These captures retain the components' actual motion and adapt their
// surrounding layout or palette to the gallery's 16:9 covers.
const colors = {
  'gsap-transition-suite':          ['#f4c8d7','#511046','#d52b68'],
  'gsap-transition-wide-tide':      ['#cbddfc','#102961','#2048fa'],
  'gsap-transition-diagonal-tide':  ['#dbe7ab','#112d21','#27694e'],
  'gsap-transition-double-swell':   ['#ffdbaf','#802226','#f14c23'],
  'gsap-transition-figure-eight':   ['#32204f','#c5a4fb','#754fe0'],
  'gsap-transition-signature-loop': ['#242522','#e5db9f','#716241'],
};
const dividers = {
  drift:   ['#d4efe3','#007360','#a3fec2',.77, 1],
  elastic: ['#423656','#f1b8f4','#552564',.40,-1],
  goo:     ['#d1ef62','#18382b','#acf76d',.50, 1],
  honey:   ['#ffbf39','#5e310e','#ffd46f',.63,-1],
  peel:    ['#ffd1be','#e34124','#ffe8c7',.72,-1],
  slosh:   ['#b3ccff','#173da9','#cdd5fc',.50, 1],
  taffy:   ['#fbd4e1','#c22a53','#ffd587',.40, 1],
  twin:    ['#faf0da','#263cbc','#c7b7ff',.29, 1],
  wave:    ['#d9e5fb','#2a577a','#9bdefa',.36, 1]
};
const timing = {
  'button-underline':1.85, 'ice-shard-menu':2.5, 'fabric-hover':2.7,
  'scroll-card-stack':4.5, 'scroll-section-reveal':4.1,
  'logo-mask-motion':2.5, 'vector-masking':2.1
};
function duration(id) {
  return timing[id] || (colors[id] ? 2.4 : dividers[id.replace(/^gooey-section-/,'')] ? 4 : 0);
}

async function render(cards, root) {
  const { chromium } = require('playwright-core');
  let browser;
  try {
    for (const card of cards) {
      const { id, dir, branch } = card;
      const seconds = duration(id), args = media(id);
      if (!seconds && !args) continue;
      const file = path.join(root,branch?'extra':'','assets','motion',id+'.mp4');
      if (fs.existsSync(file)) throw Error('Already exists. Use a fresh output folder for '+id);
      const cwd = path.join(dir,'demo');
      fs.mkdirSync(path.dirname(file),{recursive:true});
      if (args) {
        execFileSync('ffmpeg',[...ffmpeg,...args,...output(file,23)],{cwd});
      } else {
        if (!browser) browser = await chromium.launch({
          executablePath:process.env.CHROME_PATH,
          channel:process.env.CHROME_PATH ? undefined : 'chrome',
          args:['--enable-unsafe-swiftshader']
        });
        const page = await browser.newPage({viewport:{width:1280,height:720},deviceScaleFactor:.5});
        try {
          await prepare(page,id,pathToFileURL(path.join(cwd,'index.html')).href);
          await encode(page,id,file,seconds);
        } finally { await page.close(); }
      }
      console.log('motion',id,Math.round(fs.statSync(file).size/1024)+' KiB');
    }
  } finally { await browser?.close(); }
}

async function main() {
  const { collection } = require('./collection.cjs');
  const args = process.argv.slice(2);
  if (!args[0] || args[0].startsWith('-')) throw Error('Choose a fresh output folder for review');
  const root = path.resolve(args.shift());
  if (args[0] === '--review' && !args[1]) throw Error('Missing branch samples folder');
  const extra = args[0] === '--review' ? path.resolve(args.splice(0,2)[1]) : null;
  const cards = collection(extra).filter(s => !args.length || args.includes(s.id));
  for (const id of args) {
    if (!cards.find(s => s.id === id) || !(media(id) || duration(id))) {
      throw Error('No motion source for '+id);
    }
  }
  await render(cards,root);
}


// The canvas view only enlarges and outlines the section edge. The demo's
// real velocity response, springs and variant profiles determine each pose.
function divider([paper,ink,accent,cx,sign]) {
  const instance = GooeyEdge.instances[0], edge = instance.seams[0];
  instance.destroy();
  edge.w = 1600;
  edge.cx = cx;
  const { env, variant } = edge;
  const canvas = document.createElement('canvas');
  canvas.width = 1280;
  canvas.height = 720;
  const g = canvas.getContext('2d');
  env.pointer.y = 1;
  let tick = -20;
  window.capture = t => {
    while (tick <= Math.round(t*60)) {
      const f = tick++;
      const impulse = f < 11 ? 92 : f > 65 && f < 95 ? -83 : f > 149 && f < 180 ? 94 : 0;
      env.pointer.x = (f < 40 || f > 115 ? cx : 1 - cx) * edge.w;
      env.vel += (sign*impulse - env.vel) * .18;
      edge.step();
    }
    const amp = Math.min(160,Math.max(-160,edge.amp));
    const center = edge.cx * edge.w;
    const baseline = 360 + sign*18;
    const far = sign > 0 ? 722 : -2;
    function trace(u,offset) {
      const sigma = variant.sig(amp);
      g.beginPath();
      for (let i=0;i<=160;i++) {
        const dy = 1.84*amp*variant.profile(i*10,center,sigma);
        const y = baseline - dy + sign*(offset+Math.abs(dy)*(1-u)*.7);
        g.lineTo(8*i,y);
      }
    }
    g.fillStyle = paper;
    g.fillRect(0,0,1280,720);
    trace(1,0);
    g.lineTo(1280,far); g.lineTo(0,far);
    g.fillStyle = ink; g.fill();
    g.save(); g.clip(); g.strokeStyle = accent; g.lineWidth = 2.6;
    for (let i=0;i<15;i++) {
      trace(1-i/16,14+i*8.5);
      g.globalAlpha = .94-i*.03;
      g.stroke();
    }
    g.restore();
    return canvas.toDataURL().split(',')[1];
  };
}


// Capture only the working surface. Keep controls and labels in the demo.
const views = {
  'ice-shard-menu': `
    header,section,footer,figure h1,figure figcaption{display:none!important}
    main,figure{margin:0!important;width:1280px!important;min-height:720px!important;height:720px!important;overflow:hidden}
    figure{background:radial-gradient(ellipse at 50% 70%,#3c7885 0,#173b4e 51%,#071922 99%)!important}
    nav{top:64px!important;right:auto!important;left:466px!important;transform-origin:top left;transform:scale(1.56)}
    .chart{transform:scale(1.35) translateX(-12%);opacity:.83!important}`,
  'fabric-hover': `
    main{padding:0!important;max-width:none!important}main> :not(#grid){display:none!important}
    #grid{width:1280px!important;margin:0!important;position:absolute;left:0;top:0}
    [data-fabric-row]{grid-template-columns:590px 690px!important;gap:0!important;align-items:stretch!important}
    [data-fabric-row] button:nth-child(n+3),.caption{display:none!important}
    [data-fabric-row] button{background:#f4f1e6;display:flex;align-items:stretch}
    [data-fabric-tile]{height:720px!important;overflow:hidden!important;width:100%}
    [data-fabric-tile] img{height:100%!important;object-fit:cover}
    [data-fabric-row] button:first-child{background:#193ced}
    [data-fabric-tile=orbit]{height:640px!important;margin-block:auto}
    [data-fabric-tile=orbit] img{object-fit:contain!important;background:#193ced}`,
  'button-underline': `
    .button-underline[data-underline=sweep]:has(svg){
      display:grid;place-content:center;position:fixed;inset:0;width:100%;height:100%;
      color:#eff1df;background:#20211e;font:400 161px/1.08 Arial;letter-spacing:-.052em;z-index:20;
      --bu-weight:9px
    }
    .button-underline span::before,.button-underline span::after{background:#c3f767}`,
  'logo-mask-motion': `
    #top{position:fixed;inset:0;z-index:10;border:0;border-radius:0;width:100%;height:100%;background:#e3aed3}
    #top .petal{fill:#e3aed3;stroke:#361b59;stroke-width:3}
    #top .petal:not([data-p]){fill:#f9efbd}`,
  'vector-masking': `
    #art{position:fixed;inset:0;z-index:10;width:100%;height:100%;max-width:none;background:#ebf4cc}
    #left-piece,#right-piece{fill:#bedc56}
    #front-piece{fill:#fe7541}`,
  'scroll-card-stack': `
    .readout{display:none}body{padding:0}.stack__card{background:var(--c)}
    .stack{--bg:#13243d}.stack__card>svg{fill:#162239}.stack__num{color:#162239}
    .stack__line{font-size:28px}.stack__more{display:none}`,
  'scroll-section-reveal': `
    .pair{visibility:hidden}.slot p{display:none}
    .programme{padding-block:8px}h1{letter-spacing:-.056em}
    .slot h2{font-size:7vw}`
};

function setup({id,palette}) {
  const el = selector => document.querySelector(selector);
  const ease = x => .5-.5*Math.cos(Math.PI*Math.max(0,Math.min(x,1)));
  if (palette) {
    const [back,front,ink] = palette;
    const stage = el('#desktop');
    stage.style.cssText='position:fixed;inset:0;width:100%;height:100%;border-radius:0;z-index:1';
    const color = el('#color');
    color.value=ink;
    color.dispatchEvent(new Event('input'));
    for (const page of stage.querySelectorAll('.page')) {
      const inView = page.classList.contains('page-a');
      page.style.cssText='display:grid;place-content:center;text-align:center';
      page.style.background=inView ? back : front;
      page.style.color=inView ? front : back;
      page.querySelectorAll('span').forEach(s=>s.remove());
      page.querySelector('strong').style.cssText='font:500 178px/.95 Helvetica Neue,Arial;letter-spacing:-.07em';
    }
    const frame = el('#frame');
    window.capture = t => {
      frame.value=Math.min(135,Math.round(60*(t+.07)));
      frame.dispatchEvent(new Event('input'));
    };
  } else if (id==='scroll-card-stack') {
    const stack = el('[data-stack]').cardStack;
    window.capture = t => {
      const n = Math.min(3,Math.floor(t/1.1));
      const p = n+ease(t/1.1-n);
      scrollTo({top:stack.start+p*stack.step,behavior:'instant'});
      stack.frame();
    };
  } else if (id==='scroll-section-reveal') {
    window.capture = t => {
      const y = ease(t/1.5)+ease((t-1.76)/1.8);
      scrollTo({top:Math.min(y,2)*innerHeight,behavior:'instant'});
    };
  } else if (id==='logo-mask-motion') {
    window.capture = t => { window.setT(Math.min(2,t+.09)); };
  } else if (id==='vector-masking') {
    window.capture = t => { window.vectorMaskDemo.seek(t*25); };
  } else if (id==='button-underline') {
    const button = el('.button-underline');
    button.querySelector('span').firstChild.textContent='View work';
    void button.offsetWidth;
    button.dataset.active='true';
    const transitions = button.getAnimations({subtree:true});
    if (!transitions.length) throw Error('Underline transitions unavailable');
    transitions.forEach(anim=>anim.pause());
    window.capture = t => {
      const elapsed = t<1 ? t : Math.max(0,1.8-t);
      for (const anim of transitions) anim.currentTime=elapsed*1000;
    };
  } else {
    // Give both procedural effects a stable 60 Hz clock when recording.
    const callbacks = new Map();
    let next = 0, now = performance.now(), first = now;
    performance.now = () => now;
    window.requestAnimationFrame = fn => { callbacks.set(++next,fn); return next; };
    window.cancelAnimationFrame = key => callbacks.delete(key);
    if (id==='fabric-hover') {
      el('#sweep').click();
      if (!el('canvas')) throw Error('Fabric needs WebGL2');
    }
    const menu = el('nav details');
    window.capture = t => {
      if (menu) menu.open = t>=.62;
      while (now < first + t*1000) {
        now += 1000/60;
        const queue = Array.from(callbacks.values());
        callbacks.clear();
        for (const fn of queue) fn(now);
      }
    };
  }
}

async function prepare(page,id,url) {
  // The transition demo's frame inspector works locally, without GSAP.
  await page.route(/^https?:/,route => route.abort());
  await page.goto(url);
  await page.addStyleTag({content:'#skill-links{display:none!important}'});
  await page.evaluate(async () => {
    await document.fonts.ready;
    await Promise.all(Array.from(document.images).filter(img=>img.src).map(img=>img.decode()));
  });
  if (id.startsWith('gooey-section-')) {
    await page.evaluate(divider,dividers[id.slice('gooey-section-'.length)]);
  } else {
    if (views[id]) await page.addStyleTag({content:views[id]});
    await page.evaluate(() => new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
    await page.evaluate(setup,{id,palette:colors[id]});
  }
}

async function encode(page,id,file,seconds) {
  const proc = spawn('ffmpeg',[...ffmpeg,'-f','image2pipe','-framerate','30','-i','-',
    '-vf','scale=640:360',...output(file)],{stdio:['pipe','ignore','inherit']});
  const done = once(proc,'close');
  // Stop writing as soon as the encoder reports an error.
  let failure;
  proc.stdin.on('error',error=>{failure=error;});
  try {
    for (let f=0;f<Math.round(30*seconds);f++) {
      const encoded = await page.evaluate(t => window.capture(t),f/30);
      const chunk = encoded ? Buffer.from(encoded,'base64') : await page.screenshot({type:'png'});
      if (failure) throw failure;
      if (!proc.stdin.write(chunk)) await once(proc.stdin,'drain');
    }
  } finally { proc.stdin.end(); }
  const [code] = await done;
  if (failure || code) throw Error('Failed to encode '+id);
}

main().catch(e=>{console.error(e);process.exitCode=1;});
