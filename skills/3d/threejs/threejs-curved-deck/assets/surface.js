(function(root){
  'use strict';
  const vertexShader=`
    uniform float slot, drive;
    varying vec2 vUv;
    varying vec3 surface;
    void main(){
      vUv=uv;
      float localX=uv.x*2.-1.;
      float height=uv.y*2.-1.;
      // Deform a shared ribbon first. Neighbouring sheets keep their order.
      float x=slot*1.083+position.x-.052*height*drive;
      float q=clamp(x/1.84,-1.,1.);
      float crest=pow(max(0.,cos(q*1.5707963)),1.35);
      float z=-1.26*(1.-crest);
      // The crest leans against the movement. Each print curls independently.
      float bulge=(1.-localX*localX)*(1.-.65*drive*localX);
      float y=position.y+height*bulge*(.031+.093*abs(drive));
      z-=(.068+.083*abs(drive))*localX*localX;
      surface=vec3(x,y,z);
      gl_Position=projectionMatrix*modelViewMatrix*vec4(surface,1.);
    }`;
  const fragmentShader=`
    uniform sampler2D ink;
    varying vec2 vUv;
    varying vec3 surface;
    void main(){
      vec3 normal=normalize(cross(dFdx(surface),dFdy(surface)));
      vec3 view=normalize(cameraPosition-surface);
      float rim=1.-max(0.,dot(view,normal));
      float diffuse=.69+.32*normal.z-.12*normal.x;
      float sheen=.16*pow(max(0.,rim),1.55);
      vec3 paper=texture2D(ink,vUv).rgb*diffuse+sheen;
      gl_FragColor=vec4(paper,1.);
      #include <colorspace_fragment>
    }`;
  function surface(canvas,posters,T=root.DeckThree){
    if(!posters.length)throw Error('Supply at least one poster');
    const mod=root.DeckMotion.index;
    let w=1,h=1,span=1,side=1;
    const gl=T&&canvas.getContext('webgl2',{alpha:true,antialias:true});
    const gpu=gl?new T.WebGLRenderer({canvas,context:gl,alpha:true,antialias:true}):null;
    const ctx=gpu?null:canvas.getContext('2d');
    const scene=gpu&&new T.Scene(),cam=gpu&&new T.PerspectiveCamera(40,1,.1,18);
    const geo=gpu&&new T.PlaneGeometry(1,1.25,64,20);
    const maps=!gpu?[]:posters.map(page=>{
      const tex=new T.CanvasTexture(page);tex.colorSpace=T.SRGBColorSpace;
      tex.anisotropy=Math.min(4,gpu.capabilities.getMaxAnisotropy());return tex;
    });
    const pool=[];
    function build(){
      const mat=new T.ShaderMaterial({vertexShader,fragmentShader,
        uniforms:{slot:{value:0},drive:{value:0},ink:{value:maps[0]}}});
      const mesh=new T.Mesh(geo,mat);mesh.frustumCulled=false;scene.add(mesh);pool.push(mesh);
    }
    function resize(){
      w=Math.max(1,canvas.clientWidth);h=Math.max(1,canvas.clientHeight);
      span=Math.min(w*.686,h*.65);
      side=Math.ceil(w/span*.66+.85);
      const scale=Math.min(devicePixelRatio||1,2.25,Math.sqrt(2700000/(w*h)));
      if(!gpu){
        canvas.width=Math.round(w*scale);canvas.height=Math.round(h*scale);
        ctx.setTransform(scale,0,0,scale,0,0);return;
      }
      gpu.setPixelRatio(scale);gpu.setSize(w,h,false);
      cam.aspect=w/h;cam.position.z=4.1;
      cam.fov=2*Math.atan(h/(2*cam.position.z*span))*180/Math.PI;
      cam.updateProjectionMatrix();
      while(pool.length<2*side+1)build();
      pool.forEach((mesh,k)=>mesh.visible=k<2*side+1);
    }
    function paint(now,bend){
      if(ctx)ctx.clearRect(0,0,w,h);
      const nearest=Math.round(now);
      for(let i=-side;i<=side;i++){
        const value=nearest+i,idx=mod(value,posters.length),slot=value-now;
        if(ctx){
          ctx.drawImage(posters[idx],w/2+span*(slot*1.083-.5),h/2-span*.625,span,span*1.25);
        }else{
          const u=pool[i+side].material.uniforms;
          u.slot.value=slot;u.drive.value=bend;u.ink.value=maps[idx];
        }
      }
      if(gpu)gpu.render(scene,cam);
    }
    function dispose(){
      pool.forEach(m=>m.material.dispose());maps.forEach(m=>m.dispose());
      geo?.dispose();gpu?.dispose();
    }
    resize();
    return {paint,dispose,resize,get pitch(){return span*1.083},get webgl(){return !!gpu},
      stats(){return gpu?{...gpu.info.memory}:{} }};
  }
  root.DeckSurface={surface,vertexShader,fragmentShader};
})(globalThis);
