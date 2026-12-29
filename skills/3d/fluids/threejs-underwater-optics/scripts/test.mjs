import test from 'node:test';
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
import {readFile} from 'node:fs/promises';
import {column,split} from './probe.mjs';
import {makeWater} from '../assets/ocean.mjs';
const near=(v,w)=>assert.ok(Math.abs(v-w)<1e-7);
import {solveBreaker,pocket} from '../assets/breaker.mjs';
const sim=solveBreaker();
const {impact,first,fps,width,height,h,xmin,zmin,depth,values,tracks,num,transport,tube}=sim;
const frame=t=>Math.round((impact.t+t-first)*fps);
const area=f=>pocket(values,width,height,f)?.size*h*h||0;
function foam(f,predicate=()=>true){
  let count=0;
  for(let z=0;z<height;z++)for(let x=0;x<width;x++){
    const k=((f*height+z)*width+x)*4;
    if(values[k+1]>.08&&predicate(xmin+x*h,zmin+z*h))count++;
  }
  return count;
}
test('solve remains finite and the falling sheet meets the reef-side trough',()=>{
  assert.ok(sim.particles>50000&&sim.steps>300);
  assert.ok(impact.t>2.7&&impact.t<3.05&&impact.x>48&&impact.x<51&&impact.z>4&&impact.z<5.6);
  for(const data of [values,transport,tube,tracks])assert.ok(data.every(Number.isFinite));
  assert.equal(tracks.length,num*depth*4);
});
test('overhang grows and descends before closure',()=>{
  function profile(t){
    const hits=Array.from({length:width},(_,i)=>column(sim,xmin+(i+.5)*h,impact.t+t)).filter(a=>a.length>=3);
    // X increases shoreward. The foremost multi-hit column contains the
    // falling tip. The smallest gap can instead be at the back of the tube.
    const tip=hits.at(-1);
    return {width:h*hits.length,gap:tip[1]-tip[0],lip:tip[1]};
  }
  const early=profile(-.5),late=profile(-.125);
  assert.ok(early.width>.6&&late.width>early.width+.3);
  assert.ok(late.gap<early.gap-.6&&late.lip<early.lip-.9);
  assert.throws(()=>column(sim,0,0),RangeError);
});
test('open tube closes, moves shoreward, then contracts',()=>{
  const a=frame(-.15),b=frame(.25),c=frame(.75);
  assert.equal(area(a),0);
  assert.ok(area(b)>3.2&&area(c)<area(b)*.86&&area(c)>1.2);
  assert.ok(tube[4*c]>tube[4*b]+2.6);
  assert.ok(tube[4*c+1]<tube[4*b+1]);
});
test('entrainment begins after contact, dives and curls up behind the pocket',()=>{
  for(let f=0;f<frame(0);f++)assert.equal(foam(f),0);
  const dive=frame(.125),rise=frame(.75);
  const returning=f=>foam(f,(x,z)=>x<tube[4*f]&&z>5.72);
  assert.ok(foam(dive,(x,z)=>z<4.51)>5);
  assert.equal(returning(dive),0);
  assert.ok(returning(rise)>24);
});
test('bubble IDs move with water and material coordinates renew in staggered pairs',()=>{
  let active=0,moving=0;
  const f=frame(.375);
  for(let j=0;j<num;j++){
    const i=(f*num+j)*4,k=i+num*4*4;
    if(tracks[i+2]<.11)continue;
    active++;
    if(Math.hypot(tracks[i]-tracks[k],tracks[i+1]-tracks[k+1])>.12)moving++;
  }
  assert.ok(active>20&&moving>active*.4);
  for(const t of [sim.period*5,sim.period*6]){
    let totals=[0,0];
    for(let i=t*width*height*4;i<(t+1)*width*height*4;i+=4){
      if(values[i+1]>.05)for(const k of [0,1])totals[k]+=Math.hypot(transport[i+2*k],transport[i+2*k+1]);
    }
    assert.ok(totals[(t/sim.period)%2]*2<totals[1-(t/sim.period)%2]);
  }
});
test('normal incidence and reciprocity',()=>{
  near(split(0).reflection,(.333/2.333)**2);
  for(let i=0;i<48;i++)near(Math.sin(split(i).exit*Math.PI/180),1.333*Math.sin(i*Math.PI/180));
});
test('transmission closes at the critical angle',()=>{
  const c=Math.asin(1/1.333)*180/Math.PI;
  assert.ok(split(c-.001).exit>89);
  assert.deepEqual(split(c+.001),{exit:null,reflection:1});
  assert.throws(()=>split(-1),RangeError);
});
test('invalid volume budgets fail before allocation',()=>{
  for(const steps of [0,10.5,129,NaN])assert.throws(()=>makeWater(null,null,'',{steps}),RangeError);
});
test('renderer state, deterministic field, camera and effect isolation',{skip:!process.env.THREE_MODULE},async()=>{
  const T=await import(pathToFileURL(process.env.THREE_MODULE));
  const source=await readFile(new URL('../assets/water.frag',import.meta.url),'utf8');
  const camera=new T.PerspectiveCamera(59,16/9,.04,50);
  camera.position.set(1,-3,-1);
  const calls=[];
  const renderer={autoClear:true,getRenderTarget:()=>null,getDrawingBufferSize:v=>v.set(1280,720),
    render(scene){calls.push(scene.children[0].type)}};
  const a=makeWater(T,renderer,source,{simulation:sim}),b=makeWater(T,renderer,source,{simulation:sim});
  assert.deepEqual(a.uniforms.field.value.image.data,b.uniforms.field.value.image.data);
  a.draw(camera,.25);
  assert.equal(a.uniforms.clock.value,.25);
  assert.deepEqual(a.uniforms.eye.value.toArray(),[1,-3,-1]);
  assert.deepEqual(calls,['Mesh','Points']);
  assert.equal(renderer.autoClear,true);
  a.uniforms.foam.value=0;
  a.draw(camera,1);
  assert.deepEqual(calls,['Mesh','Points','Mesh']);
  assert.equal(b.uniforms.foam.value,1);
  a.draw(camera,.5,{section:true});
  assert.deepEqual(calls,['Mesh','Points','Mesh','Mesh']);
  assert.equal(a.uniforms.section.value,true);
  assert.equal(a.uniforms.liquid.value.image.depth,sim.depth);
  assert.equal(a.uniforms.transport.value.type,T.HalfFloatType);
  a.draw(camera,.3,{follow:1});
  near(a.uniforms.drift.value.y,.3*a.uniforms.wave.value.w);
  a.dispose();b.dispose();
});
