// Camera is a Three.js PerspectiveCamera. World units are metres, with Z up.
// The optional foreground is an RGBA render target, in display RGB, alpha premultiplied.
export function makeWater(T, renderer, source, {seed=350911, steps=56}={}) {
  if (!Number.isInteger(steps) || steps < 12 || steps > 128) throw RangeError("Use 12 to 128 steps");
  const samples=new Uint8Array(64**3*4);
  for(let i=0; i<samples.length; ++i){
    seed=(Math.imul(seed,1664525)+1013904223)>>>0;
    samples[i]=seed>>>24;
  }
  const bubbles=bubbleField(T,()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296});
  const field=new T.Data3DTexture(samples,64,64,64);
  field.format=T.RGBAFormat;
  field.wrapS=field.wrapT=field.wrapR=T.RepeatWrapping;
  field.minFilter=field.magFilter=T.LinearFilter;
  field.needsUpdate=true;
  const values={field,invProjection:new T.Matrix4(),basis:new T.Matrix3(),eye:new T.Vector3(),
    resolution:new T.Vector2(),clock:0,foam:1,ripples:1,swell:.185,shafts:1,caustics:1,grains:1,
    outside:null,hasOutside:false,foreground:null,hasSubject:false};
  const uniforms=Object.fromEntries(Object.entries(values).map(([key,value])=>[key,{value}]));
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
  return { uniforms,
    draw(camera, seconds, {foreground=null,outside=null}={}){
      if(!camera.isPerspectiveCamera) throw TypeError('A perspective camera is required');
      camera.updateWorldMatrix(true,false);
      uniforms.basis.value.setFromMatrix4(camera.matrixWorld);
      uniforms.eye.value.setFromMatrixPosition(camera.matrixWorld);
      uniforms.invProjection.value.copy(camera.projectionMatrixInverse);
      uniforms.clock.value=seconds;
      uniforms.hasSubject.value=!!foreground;
      uniforms.foreground.value=foreground;
      uniforms.hasOutside.value=!!outside;
      uniforms.outside.value=outside;
      const dest=renderer.getRenderTarget();
      if(dest) uniforms.resolution.value.set(dest.width,dest.height);
      else renderer.getDrawingBufferSize(uniforms.resolution.value);
      renderer.render(stage,screen);
      const strength=uniforms.foam.value*uniforms.grains.value;
      if(strength>0){
        bubbles.uniforms.clock.value=seconds;
        bubbles.uniforms.scale.value=uniforms.resolution.value.y/720;
        bubbles.uniforms.strength.value=strength;
        const clear=renderer.autoClear;
        renderer.autoClear=false;
        try{ renderer.render(bubbles.scene,camera) } finally{renderer.autoClear=clear}
      }
    },
    dispose(){bubbles.dispose();geometry.dispose();material.dispose();field.dispose()}
  };
}

// Small buoyant packets with a spread in age, radius and drift. Particles stay
// in world coordinates and fade near the ends of their life.
function bubbleField(T,random){
  const g=new T.BufferGeometry(),data=[];
  const bell=()=>random()+random()+random()-1.5;
  for(let k=0;k<141;k++){
    const x=.079+random()*4.87, rise=Math.min(1,Math.max(0,(x-1.36)/2.48));
    const h=rise*rise*(3-2*rise), y=1.59-.92*h+.29*bell();
    const z=-.578-.537*Math.min(x*.36,1)+(h*3.01+.15)*random();
    const radius=.05+.167*random();
    for(let i=0;i<107;i++){
      data.push(x+bell()*radius,y+bell()*radius,z+bell()*radius-(i%19===0?.235*random():0),random(),random(),random());
    }
  }
  const b=new T.InterleavedBuffer(new Float32Array(data),6);
  g.setAttribute('position',new T.InterleavedBufferAttribute(b,3,0));
  g.setAttribute('motion',new T.InterleavedBufferAttribute(b,3,3));
  const m=new T.ShaderMaterial({
    transparent:true,depthWrite:false,depthTest:false,
    uniforms:{clock:{value:0},scale:{value:1},strength:{value:1}},
    vertexShader:`attribute vec3 motion;
    varying float opacity;uniform float clock,scale,strength;
    void main(){
      float f=fract(motion.x+clock*(.36+.18*motion.z));
      vec3 p=position+vec3(.58*f-.19,.09*sin(f*6.+position.z),.36*f*f-.13);
      p.z+=.065*sin(5.*p.x+2.*clock);
      vec4 v=modelViewMatrix*vec4(p,1.);
      gl_Position=projectionMatrix*v;
      gl_PointSize=clamp(scale*(4.4+9.7*pow(motion.y,6.))/max(.28,-v.z),1.,6.);
      opacity=strength*(.14+.47*motion.z)*sin(f*3.141593)*smoothstep(.14,1.3,-v.z);
    }`,
    fragmentShader:`varying float opacity;
    void main(){
      vec2 a=gl_PointCoord*2.-1.;
      float radius=dot(a,a);
      if(radius>1.)discard;
      vec3 col=mix(vec3(.48,.73,.79),vec3(1.),.62-.46*a.y);
      gl_FragColor=vec4(col,opacity*(1.-smoothstep(.6,1.,radius)));
    }`});
  const scene=new T.Scene(),points=new T.Points(g,m);
  points.frustumCulled=false;scene.add(points);
  return {scene,uniforms:m.uniforms,dispose(){g.dispose();m.dispose()}};
}
