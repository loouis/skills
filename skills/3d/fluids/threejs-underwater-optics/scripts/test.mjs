import test from 'node:test';
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
import {readFile} from 'node:fs/promises';
import {crossing,split} from './probe.mjs';
import {makeWater} from '../assets/ocean.mjs';
const near=(v,w)=>assert.ok(Math.abs(v-w)<1e-7);
test('near root meets the curved surface from either side',()=>{
  for(const y of [-3,0,3,7]){
    const direction=[.4,(2-y)*.7,1];
    const hit=crossing([0,y,-1.35],direction);
    near(hit.point[2],.055*(hit.point[1]-2)**2-.22);
    near(hit.distance,crossing([0,y,-1.35],direction.map(v=>2*v)).distance);
  }
});
test('vertical, horizontal and missed rays',()=>{
  near(crossing([0,2,-1],[0,0,1]).distance,.78);
  assert.equal(crossing([0,2,-1],[1,0,0]),null);
  assert.equal(crossing([0,2,-1],[0,0,-1]),null);
  assert.throws(()=>crossing([0,2,.1],[0,0,1]),RangeError);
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
  const a=makeWater(T,renderer,source),b=makeWater(T,renderer,source);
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
  a.dispose();b.dispose();
});
