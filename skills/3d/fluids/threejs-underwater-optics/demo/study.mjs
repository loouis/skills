import {makeWater} from '../assets/ocean.mjs';
const $=s=>document.querySelector(s);
const canvas=$('canvas'), status=$('p'), buttons=document.querySelectorAll('[data-effect]');
async function open(){
  const [T,response]=await Promise.all([
    import('https://cdn.jsdelivr.net/npm/three@0.180.0/build/three.module.js'),
    fetch('../assets/water.frag')
  ]);
  if(!response.ok) throw Error('Cannot load the surface shader');
  const renderer=new T.WebGLRenderer({canvas,antialias:false,preserveDrawingBuffer:true});
  renderer.setSize(1280,720,false);
  renderer.debug.onShaderError=(gl,program,vs,fs)=>{throw Error(gl.getShaderInfoLog(fs)||gl.getProgramInfoLog(program))};
  const engine=makeWater(T,renderer,await response.text());
  const camera=new T.PerspectiveCamera(58.72,16/9,.04,50);
  camera.up.set(0,0,1);
  let raf=0,yaw=0,tilt=0,time=0,start=0,active=false,drag,sky;
  // Capture an original far-field landmark, wholly above the surface.
  function outsideWorld(){
    const environment=new T.Scene(),cube=new T.WebGLCubeRenderTarget(512);
    environment.background=new T.Color(.39,.69,.79);
    const camera360=new T.CubeCamera(.05,100,cube);
    const white=new T.MeshBasicMaterial({color:new T.Color(.94,.95,.93)});
    const red=new T.MeshBasicMaterial({color:new T.Color(.96,.33,.17)});
    const pole=new T.CylinderGeometry(.85,.99,2.04,24);
    for(let i=0;i<13;i++){
      const segment=new T.Mesh(pole,i%2?red:white);
      segment.rotation.x=Math.PI/2;segment.position.set(-7.,10.,.98+2*i);
      environment.add(segment);
    }
    camera360.update(renderer,environment);
    pole.dispose();white.dispose();red.dispose();
    return cube;
  }
  function draw(){
    camera.position.set(.9779+.48*yaw,-3.451,-1.219+.23*tilt);
    camera.lookAt(camera.position.clone().add(new T.Vector3(yaw,1,.3249+tilt)));
    engine.draw(camera,time,{outside:sky?.texture});
  }
  function toggle(on){
    cancelAnimationFrame(raf);active=on;$('#motion').textContent=active?'Pause':'Play';
    if(on){start=performance.now();raf=requestAnimationFrame(tick)}
  }
  function tick(now){
    if(!active)return;
    time+=Math.min(.06,(now-start)*.001)*.32;
    start=now;draw();raf=requestAnimationFrame(tick);
  }
  function look(x,y){yaw=T.MathUtils.clamp(x,-.7,.7);tilt=T.MathUtils.clamp(y,-.36,.64);draw()}
  canvas.onpointerdown=e=>{drag=[e.clientX,e.clientY,yaw,tilt];canvas.setPointerCapture(e.pointerId)};
  canvas.onlostpointercapture=()=>{drag=null};
  canvas.onpointermove=e=>{
    if(drag)look(drag[2]+(drag[0]-e.clientX)/canvas.clientWidth,drag[3]+(e.clientY-drag[1])/canvas.clientHeight);
  };
  canvas.onkeydown=e=>{
    const move={ArrowUp:[0,.06],ArrowDown:[0,-.06],ArrowLeft:[-.06,0],ArrowRight:[.06,0]}[e.key];
    if(move){e.preventDefault();look(yaw+move[0],tilt+move[1])}
  };
  for(const b of buttons)b.onclick=()=>{
    const u=engine.uniforms[b.dataset.effect];
    u.value=1-u.value;b.setAttribute('aria-pressed',!!u.value);draw();
  };
  $('select').onchange=e=>{
    sky?.dispose();sky=e.target.selectedIndex?outsideWorld():null;
    if(sky)look(-.19,.15);else look(0,0);
    status.textContent=sky?'Play and toggle Ripples to see how the moving surface breaks up the stripes.':hint;
  };
  $('#motion').onclick=()=>toggle(!active);
  $('#reset').onclick=()=>{
    toggle(false);time=0;sky?.dispose();sky=null;$('select').selectedIndex=0;
    for(const b of buttons){engine.uniforms[b.dataset.effect].value=1;b.setAttribute('aria-pressed','true')}
    status.textContent=hint;look(0,0);
  };
  document.addEventListener('visibilitychange',()=>{if(document.hidden)toggle(false)});
  const hint='Drag to look around. Choose Striped mast to see the outside world through the water.';
  draw();status.textContent=hint;
}
open().catch(e=>{status.textContent='Could not start. Serve the skill folder over HTTP with WebGL 2 enabled. '+e.message});
