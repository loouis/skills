'use strict';
const byId = id => document.getElementById(id);
const ctx = byId('dragon').getContext('2d', {alpha:false});
const switches = [...document.querySelectorAll('[data-view]')];
const views = [
  { pair:[0,5], names:['Eye aim','Head turn'], frame:10,
    lead:'Let the eyes lead.', body:'The eyes arrive at frame 7. The head keeps turning until frame 13. Those six frames let the glance read before the head catches up.' },
  { pair:[2,6], names:['Blink','Arc support'], frame:18,
    lead:'Keep the lid on the globe.', body:'The extra shape pushes the lid forward halfway through closing. It releases at full contact and returns during opening.' },
  { pair:[3,4], names:['Smile','Jaw open'], frame:27,
    lead:'Watch the upper fangs.', body:'The cheeks lift first. The chin and tongue drop with the jaw. The lip slides past the fangs, which stay fixed to the head.' }
];
const pad = n => String(n).padStart(2,'0');
const atlas = Array.from({length:4}, (_,n)=>{
  const sheet = new Image();
  sheet.src = 'frames/faces-' + n + '.webp';
  return sheet;
});
let now = 27, view = 2, rate = 1, playing = false, tick = 0, from, start, ready = false;

function draw(f){
  now = (Math.round(f)+48)%48;
  if(ready){
    const i = now%12;
    ctx.drawImage(atlas[Math.floor(now/12)], (i%4)*720, Math.floor(i/4)*720, 720,720,0,0,720,720);
  }
  const pct = now/47*100;
  byId('count').textContent = 'F ' + pad(now) + ' / 47';
  for (const id of ['scrub','graph']){
    byId(id).value = now;
    byId(id).setAttribute('aria-valuetext', 'Frame '+ now +' of 0 through 47');
  }
  byId('scrub').style.setProperty('--x',pct+'%');
  byId('cursor').setAttribute('transform','translate('+now*10+' 0)');
  views[view].pair.forEach((channel,i)=>{
    const value = tracks[now][channel];
    byId('dot'+i).style.left = pct+'%';
    byId('dot'+i).style.top = 95-value*90+'%';
    byId('v'+i).textContent = value.toFixed(2);
  });
}

function select(index, focus=true){
  view=index;
  switches.forEach((button,i)=>button.setAttribute('aria-pressed',String(index===i)));
  const detail = views[index];
  detail.pair.forEach((channel,i)=>{
    byId('name'+i).textContent=detail.names[i];
    const path=tracks.map((v,f)=>(f?'L':'M')+f*10+' '+(114-108*v[channel]).toFixed(3)).join(' ');
    byId('line'+i).setAttribute('d',path);
  });
  const strong=document.createElement('strong');
  strong.textContent=detail.lead;
  byId('lesson').replaceChildren(strong,' '+detail.body);
  if(focus){ pause(); draw(detail.frame); }
  else draw(now);
}

function pause(){
  playing=false;
  cancelAnimationFrame(tick);
  byId('icon').setAttribute('d','M6 3L21 12L6 21Z');
  byId('play').setAttribute('aria-label','Play');
}

function step(time){
  if(!playing) return;
  const next=(from+Math.floor((time-start)*24*rate/1000))%48;
  if(next!==now) draw(next);
  tick=requestAnimationFrame(step);
}

function play(){
  if(!ready) return;
  playing=true;
  start=performance.now();
  from=now;
  byId('icon').setAttribute('d','M5 4h5v16H5zM14 4h5v16h-5z');
  byId('play').setAttribute('aria-label','Pause');
  tick=requestAnimationFrame(step);
}
byId('play').onclick=()=>playing ? pause() : play();
byId('prev').onclick=()=>{pause();draw(now-1);};
byId('next').onclick=()=>{pause();draw(now+1);};
byId('speed').onclick=()=>{
  const resume=playing;
  pause();
  rate=rate === 1 ? .5 : rate === .5 ? .25 : 1;
  byId('speed').textContent=rate+'×';
  byId('speed').setAttribute('aria-label','Playback speed, '+rate+' times');
  if(resume)play();
};
for(const slider of [byId('scrub'),byId('graph')]){
  slider.addEventListener('input',e=>{pause();draw(e.target.valueAsNumber);});
  slider.addEventListener('pointerdown',pause);
}
switches.forEach((button,i)=>button.onclick=()=>select(i));
document.addEventListener('visibilitychange',()=>{if(document.hidden) pause();});
select(2,false);
byId('play').disabled=true;
const loaded=Promise.all(atlas.map(pic=>pic.decode())).then(()=>{
  if(atlas.some(p=>p.naturalWidth!==2880 || p.naturalHeight!==2160)) throw Error('Unexpected atlas size');
  ready=true;
  byId('loading').hidden=true;
  byId('play').disabled=false;
  draw(now);
}).catch(e=>{
  byId('loading').textContent='Could not load the face study. Keep the four WebP sheets in the frames folder.';
  console.error(e);
});
window.__demoPose=async ()=>{ await loaded; select(2); };
