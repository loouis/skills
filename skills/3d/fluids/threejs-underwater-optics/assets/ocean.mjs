import {solveBreaker} from './breaker.mjs';

// Solve once per scene in a module worker, without loading any simulation data.
export function buildBreaker(progress=()=>{}){
  if(typeof Worker==='undefined')return Promise.resolve(solveBreaker(progress));
  return new Promise((resolve,reject)=>{
    const worker=new Worker(new URL('./breaker.mjs',import.meta.url),{type:'module'});
    worker.onerror=e=>{worker.terminate();reject(Error(e.message||'Wave worker failed'))};
    worker.onmessage=({data})=>{
      if(data.result){worker.terminate();resolve(data.result)}else progress(data.progress);
    };
    worker.postMessage('start');
  });
}
// Camera is a Three.js PerspectiveCamera. World units are metres, with Z up.
// The optional foreground is an RGBA render target, in display RGB, alpha premultiplied.
export function makeWater(T, renderer, source, {seed=350911, steps=88, simulation}={}) {
  if (!Number.isInteger(steps) || steps < 12 || steps > 128) throw RangeError("Use 12 to 128 steps");
  const samples=new Uint8Array(64**3*4);
  for(let i=0; i<samples.length; ++i){
    seed=(Math.imul(seed,1664525)+1013904223)>>>0;
    samples[i]=seed>>>24;
  }
  const sim=simulation??solveBreaker();
  const {width,height,depth,xmin,zmin,first,fps,h,impact}=sim;
  const volume=data=>{
    const buffer=new Uint16Array(data.length);
    for(let i=0;i<buffer.length;i++)buffer[i]=T.DataUtils.toHalfFloat(data[i]);
    const texture=new T.Data3DTexture(buffer,width,height,depth);
    texture.type=T.HalfFloatType;texture.format=T.RGBAFormat;
    texture.minFilter=texture.magFilter=T.LinearFilter;
    texture.needsUpdate=true;return texture;
  };
  const liquid=volume(sim.values),transport=volume(sim.transport);
  const tube=new T.DataTexture(Uint16Array.from(sim.tube,v=>T.DataUtils.toHalfFloat(v)),depth,1,T.RGBAFormat,T.HalfFloatType);
  tube.minFilter=tube.magFilter=T.LinearFilter;tube.needsUpdate=true;
  const field=new T.Data3DTexture(samples,64,64,64);
  field.format=T.RGBAFormat;
  field.wrapS=field.wrapT=field.wrapR=T.RepeatWrapping;
  field.minFilter=field.magFilter=T.LinearFilter;
  field.needsUpdate=true;
  const values={field,liquid,tube,transport,renewal:new T.Vector2(first,fps/sim.period),
    origin:new T.Vector3(xmin,zmin,first-.5/fps),
    invSize:new T.Vector3(1/(width*h),1/(height*h),fps/depth),
    impact:new T.Vector3(impact.x,impact.z,impact.t),
    shore:new T.Vector2(-.264,-.96452).normalize(),
    // Shore and along-crest origin, geometric scale and peel speed.
    wave:new T.Vector4(-1.45,.47,1.27,9.8),
    drift:new T.Vector2(),breakerSpeed:6.45,section:false,
    invProjection:new T.Matrix4(),basis:new T.Matrix3(),eye:new T.Vector3(),
    resolution:new T.Vector2(),clock:0,foam:1,ripples:1,swell:.185,shafts:1,caustics:1,grains:1,
    outside:null,hasOutside:false,foreground:null,hasSubject:false};
  const uniforms=Object.fromEntries(Object.entries(values).map(([key,value])=>[key,{value}]));
  const bubbles=bubbleField(T,sim,uniforms,()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296});
  const material=new T.RawShaderMaterial({
    glslVersion:T.GLSL3,uniforms,defines:{STEPS:steps},
    vertexShader:'in vec3 position; void main(){gl_Position=vec4(position,1.);}',
    fragmentShader:source,depthTest:false,depthWrite:false
  });
  const geometry=new T.BufferGeometry();
  geometry.setAttribute('position',new T.Float32BufferAttribute([-1,-1,0,3,-1,0,-1,3,0],3));
  const stage=new T.Scene(),screen=new T.Camera(),mesh=new T.Mesh(geometry,material);
  mesh.frustumCulled=false;
  stage.add(mesh);
  return { uniforms, impact,
    draw(camera, seconds, {foreground=null,outside=null,follow=0,section=false}={}){
      if(!camera.isPerspectiveCamera) throw TypeError('A perspective camera is required');
      camera.updateWorldMatrix(true,false);
      uniforms.basis.value.setFromMatrix4(camera.matrixWorld);
      uniforms.eye.value.setFromMatrixPosition(camera.matrixWorld);
      uniforms.invProjection.value.copy(camera.projectionMatrixInverse);
      uniforms.clock.value=seconds;
      uniforms.section.value=section;
      const {wave,breakerSpeed}=uniforms;
      // Shift the observation frame only. Never change the speed of the solver.
      uniforms.drift.value.set(follow*seconds*breakerSpeed.value*wave.value.z,
                               follow*seconds*wave.value.w);
      uniforms.hasSubject.value=!!foreground;
      uniforms.foreground.value=foreground;
      uniforms.hasOutside.value=!!outside;
      uniforms.outside.value=outside;
      const dest=renderer.getRenderTarget();
      if(dest) uniforms.resolution.value.set(dest.width,dest.height);
      else renderer.getDrawingBufferSize(uniforms.resolution.value);
      renderer.render(stage,screen);
      const strength=uniforms.foam.value*uniforms.grains.value;
      if(strength>0&&!section){
        bubbles.uniforms.scale.value=uniforms.resolution.value.y/720;
        bubbles.uniforms.strength.value=strength;
        const clear=renderer.autoClear;
        renderer.autoClear=false;
        try{ renderer.render(bubbles.scene,camera) } finally{renderer.autoClear=clear}
      }
    },
    dispose(){bubbles.dispose();geometry.dispose();material.dispose();field.dispose();liquid.dispose();transport.dispose();tube.dispose()}
  };
}

// Each sprite follows a persistent parcel in the simulation. Give neighbouring
// sections different marker choices so they don't form lines across the crest.
function bubbleField(T,sim,shared,random){
  const {tracks,num,depth,first,fps}=sim;
  const paths=new T.DataTexture(tracks,num,depth,T.RGBAFormat,T.FloatType);
  paths.needsUpdate=true;
  const data=[],g=new T.BufferGeometry();
  for(let i=0;i<num;i++){
    let peak=0;
    for(let j=0;j<depth;j++)peak=Math.max(peak,tracks[4*(j*num+i)+2]);
    if(peak<.007)continue;
    for(let j=0;j<64;j++)data.push(i,random()*18-11,random(),random(),random(),random());
  }
  const b=new T.InterleavedBuffer(new Float32Array(data),6);
  g.setAttribute('position',new T.InterleavedBufferAttribute(b,3,0));
  g.setAttribute('spread',new T.InterleavedBufferAttribute(b,3,3));
  const m=new T.ShaderMaterial({
    transparent:true,depthWrite:false,depthTest:false,
    uniforms:{clock:shared.clock,shore:shared.shore,wave:shared.wave,impact:shared.impact,
      breakerSpeed:shared.breakerSpeed,drift:shared.drift,paths:{value:paths},
      timeline:{value:new T.Vector3(first,fps,depth)},scale:{value:1},strength:{value:1}},
    vertexShader:`attribute vec3 spread;
    varying float opacity;
    uniform float clock,scale,strength,breakerSpeed;
    uniform vec2 shore,drift;
    uniform vec3 impact,timeline;
    uniform vec4 wave;
    uniform highp sampler2D paths;
    void main(){
      float along=position.y, phase=(along-wave.y)/wave.w;
      float f=(impact.z+clock-phase-timeline.x)*timeline.y;
      int i=int(position.x),j=int(clamp(f,0.,timeline.z-2.));
      vec4 a=mix(texelFetch(paths,ivec2(i,j),0),texelFetch(paths,ivec2(i,j+1),0),clamp(f-float(j),0.,1.));
      float sx=wave.x+wave.z*(a.x-impact.x+breakerSpeed*phase)-drift.x;
      vec3 p=vec3(shore*sx+vec2(shore.y,-shore.x)*(along-drift.y),wave.z*(a.y-impact.y));
      p+=.17*(spread-.5);
      vec4 v=modelViewMatrix*vec4(p,1.);
      gl_Position=projectionMatrix*v;
      gl_PointSize=clamp(scale*(3.7+11.*pow(position.z,7.))/max(.35,-v.z),1.,7.);
      opacity=strength*(.23+.56*spread.x)*smoothstep(.003,.076,a.z)*(1.-smoothstep(-.03,.04,a.w))
        *smoothstep(.14,1.2,-v.z)*exp(.159*v.z)*smoothstep(0.,4.,timeline.z-f);
    }`,
    fragmentShader:`varying float opacity;
    void main(){
      vec2 a=gl_PointCoord*2.-1.;
      float radius=dot(a,a);
      if(radius>1.)discard;
      vec3 col=mix(vec3(.36,.63,.71),vec3(1.),.53-.43*a.y+.22*radius);
      gl_FragColor=vec4(col,opacity*(1.-smoothstep(.6,1.,radius)));
    }`});
  const scene=new T.Scene(),points=new T.Points(g,m);
  points.frustumCulled=false;scene.add(points);
  return {scene,uniforms:m.uniforms,dispose(){g.dispose();m.dispose();paths.dispose()}};
}
