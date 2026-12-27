'use strict';

// A static render of the profile's chrome pointer for the README and sharing card.
// This function runs in Chrome during export. The finished images need no WebGL.
module.exports=function drawCursor(){
  function cursorModel(size){
   const surface=document.createElement('canvas');surface.width=surface.height=size;
   const gl=surface.getContext('webgl2',{preserveDrawingBuffer:true,antialias:false,alpha:true,premultipliedAlpha:false});
   if(!gl)throw Error('WebGL required for cursor');
   const shader=(type,code)=>{const obj=gl.createShader(type);gl.shaderSource(obj,code);gl.compileShader(obj);if(!gl.getShaderParameter(obj,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(obj));return obj};
   const prog=gl.createProgram();
   gl.attachShader(prog,shader(gl.VERTEX_SHADER,'#version 300 es\nvoid main(){gl_Position=vec4(vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.,0.,1.);}'));
   gl.attachShader(prog,shader(gl.FRAGMENT_SHADER,`#version 300 es
  precision highp float;
  out vec4 outColor;
  uniform float spin;
  uniform float phase;
  uniform float size;
  mat2 turn(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
  const vec2 outline[7]=vec2[7](vec2(.0,1.035),vec2(.713,-.445),vec2(.154,-.300),vec2(.154,-.993),vec2(-.154,-.993),vec2(-.154,-.300),vec2(-.713,-.445));
  float pointer(vec2 p){
   float d=6.,s=1.;
   for(int i=0,j=6;i<7;j=i,i++){
    vec2 a=outline[i],b=outline[j],v=b-a,w=p-a;
    vec2 de=w-v*clamp(dot(w,v)/dot(v,v),0.,1.);
    d=min(d,dot(de,de));
    bvec3 c=bvec3(p.y>=a.y,p.y<b.y,v.x*w.y>v.y*w.x);
    if(all(c)||all(not(c)))s=-s;
   }
   return sqrt(d)*s;
  }
  float shape(vec3 p){
   p.xy=turn(-.481)*p.xy;
   p.yz=turn(.155)*p.yz;
   p.xz=turn(-.34+spin)*p.xz;
   float d=pointer(p.xy);
   p.z+=.15*p.y*p.y+.21*p.x*p.x+.07*p.x*p.y;
   vec2 k=vec2(d+.069,abs(p.z)-.028);
   return min(max(k.x,k.y),0.)+length(max(k,0.))-.157;
  }
  vec3 gradient(vec3 p){
   float h=.002;
   vec2 e=vec2(h,0.);
   return normalize(vec3(shape(p+e.xyy)-shape(p-e.xyy),shape(p+e.yxy)-shape(p-e.yxy),shape(p+e.yyx)-shape(p-e.yyx)));
  }
  float strip(float a,float w,float f){return 1.-smoothstep(w-f,w+f,abs(a));}
  vec3 studio(vec3 r,vec3 p){
   r=normalize(r+p*.105);
   float h=r.y+.37*r.x+.264*r.z;
   float v=r.x-.33*r.y+.135*r.z;
   float front=smoothstep(-.15,.75,r.z);
   float key=smoothstep(.065,.55,h);
   float dock=1.-smoothstep(-.78,-.22,h);
   float val=.008+.87*key+.77*dock;
   val+=.65*strip(h-.038,.064,.058)*front;
   val+=.14*strip(h-.078,.145,.145)*front;
   val+=.25*strip(v+.76,.14,.095)*front*smoothstep(-.38,-.01,h);
   val*=1.-.98*strip(v+.125,.155,.04)*front;
   val*=1.-.91*strip(h+.755,.04,.034)*(1.-front);
   val*=1.-.95*strip(v+.52,.18,.05)*(1.-front);
   val+=.17*strip(h+.348,.105,.11)*front;
   float white=.96*strip(h-.591,.19,.095)*strip(v+.31,.64,.173)*front;
   white+=.63*strip(h-.32,.014,.012)*strip(v+.35,.69,.16)*front;
   white+=.86*strip(h+.76,.052,.04)*strip(r.z+.11,.57,.07);
   white+=.95*strip(v-.73,.054,.04)*strip(h-.09,.61,.21);
   white+=.75*strip(v+.896,.041,.04)*strip(h-.04,.45,.15);
   white+=.91*strip(h-.31,.08,.046)*(1.-front);
   white+=.92*strip(h+.44,.024,.026)*front;
   white+=.06*strip(h+.214,.015,.014);
   vec3 col=vec3(.89,.955,1.02)*val+vec3(white);
   float pink=smoothstep(.3,.815,r.x)*strip(h+.24,.39,.275)+.47*strip(v+.784,.06,.085)*smoothstep(-.8,.12,r.y);
   col+=vec3(1.,.003,.195)*pink;
   col+=vec3(.05,.02,.0)*key;
   float k=1.-smoothstep(.0,.22,abs(v-.34*h+1.66-3.32*phase));
   col+=vec3(1.3,.97,1.16)*k*(1.-smoothstep(.5,1.,abs(r.y)))*front;
   return col;
  }
  void main(){
   vec2 xy=(gl_FragCoord.xy-size*.5)/(.375*size);
   vec3 start=vec3(xy,2.3),ray=vec3(0.,0.,-1.);
   float t=1.94;
   vec3 p;
   float d=5.;
   for(int i=0;i<90;i++){
    p=start+ray*t;d=shape(p);
    if(d<.00015||t>3.08)break;
    t+=.8*d;
   }
   if(t>3.08||d>.0007){outColor=vec4(0.);return;}
   vec3 n=gradient(p),r=reflect(ray,n);
   vec3 soft=studio(r,p);
   float occ=0.;float w=1.;
   for(int i=1;i<=5;i++){
    float f=.06*float(i);
    occ+=w*max(0.,f-shape(p+f*n));w*=.7;
   }
   float edge=pow(1.-max(0.,dot(n,-ray)),4.);
   vec3 color=(max(soft,.0001)+.09*edge)*clamp(1.-1.2*occ,.3,1.);
   outColor=vec4(pow(color,vec3(.48)),1.);
  }`));
   gl.linkProgram(prog);
   if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));
   gl.useProgram(prog);gl.viewport(0,0,size,size);
   // Zero rotation and no moving highlight reproduce the profile's resting pose.
   gl.uniform1f(gl.getUniformLocation(prog,'spin'),0);
   gl.uniform1f(gl.getUniformLocation(prog,'phase'),0);
   gl.uniform1f(gl.getUniformLocation(prog,'size'),size);
   gl.drawArrays(gl.TRIANGLES,0,3);
   return surface;
  }

  // The artwork is laid out in a 584 x 300 region of the 1280 px card.
  // Render the same pointer as the profile's opening frame at four times
  // the target resolution to keep its bevel and small outlines sharp.
  const canvas=document.createElement('canvas');
  const ctx=canvas.getContext('2d');
  const density=4, width=584, height=300;
  canvas.width=width*density;
  canvas.height=height*density;
  ctx.scale(density,density);
  const metal=cursorModel(1280);

  const path=new Path2D();
  const points=[[0,1.035],[.713,-.445],[.154,-.3],[.154,-.993],[-.154,-.993],[-.154,-.3],[-.713,-.445]];
  for(const [i,[x,y]] of points.entries()){
    if(i===0)path.moveTo(x,-y);
    else path.lineTo(x,-y);
  }
  path.closePath();
  const sampleCount=26;
  const paper=getComputedStyle(document.body).backgroundColor;
  // Farthest outline first. A paper-coloured fill hides the previous tip.
  for(let i=0;i<sampleCount;i++){
    const t=(i/sampleCount)**.94;
    const scale=(23+185*t)*.458;
    const x=569-501*t;
    const y=150+55*Math.sin((t*2.17-.22)*Math.PI)*(1-.64*t);
    ctx.save();
    ctx.translate(x,y);
    ctx.rotate(-.48+.335*Math.sin(t*Math.PI*2-.15));
    ctx.scale(scale,scale);
    ctx.lineJoin='round';
    ctx.lineWidth=.16+5/scale;
    ctx.strokeStyle='#ff0090';
    ctx.stroke(path);
    ctx.fillStyle=ctx.strokeStyle=paper;
    ctx.fill(path);
    ctx.lineWidth=.16;
    ctx.stroke(path);
    ctx.restore();
  }
  ctx.imageSmoothingQuality='high';
  ctx.drawImage(metal,-84.3,2.1,293.12,293.12);
  // A missing model or clipped outline should fail the render.
  const rgba=ctx.getImageData(0,0,canvas.width,canvas.height).data;
  let metalPixels=0,trailPixels=0;
  for(let i=0;i<rgba.length;i+=4){
    if(!rgba[i+3])continue;
    const x=(i/4)%canvas.width,y=Math.floor(i/4/canvas.width);
    if(x===0||x===canvas.width-1||y===0||y===canvas.height-1)throw Error('Cursor is clipped');
    if(x<120*density&&rgba[i]<110&&rgba[i+1]<110&&rgba[i+2]<110)metalPixels++;
    if(x>200*density&&rgba[i]>220&&rgba[i+1]<60&&rgba[i+2]>90)trailPixels++;
  }
  if(metalPixels<500*density**2||trailPixels<2500*density**2)throw Error('Missing chrome or trail');

  const target=document.querySelector('#cursor');
  target.width=width;
  target.height=height;
  const output=target.getContext('2d');
  output.imageSmoothingQuality='high';
  output.drawImage(canvas,0,0,width,height);
}
