// A vertical section of a plunging breaker. X shoreward, Z up, SI outside the solver.
// The moving water can overturn, separate, and rejoin. No height map or prescribed lip.
const saturate=x=>Math.max(0,Math.min(1,x));
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
export function reef(x) {
  const soft=q=>.5*Math.log1p(Math.exp(2*q));
  return 3.7-soft(3.7-soft(.6*(x-41)));
}
function swell(x) {
  return 3.4/Math.cosh(.1238*(x-18))**2-1.2/Math.cosh(.16*(x-36))**2;
}
function interp(a,x,z,n) {
  const i=x|0,j=z|0,k=i+j*n;
  x-=i;z-=j;
  return (1-z)*(a[k]+x*(a[k+1]-a[k]))+z*(a[k+n]+x*(a[k+1+n]-a[k+n]));
}
// Scatter the affine particle velocity to four staggered faces.
function give(a,m,n,x,z,v,gx,gz){
  const i=x|0,j=z|0,k=j*n+i;
  const dx=x-i,dz=z-j;
  v-=gx*dx+gz*dz;
  const b=dx*(1-dz),c=(1-dx)*dz,d=dx*dz,e=(1-dx)*(1-dz);
  a[k]+=v*e; a[k+1]+=(v+gx)*b; a[k+n]+=(v+gz)*c; a[k+n+1]+=(v+gx+gz)*d;
  m[k]+=e; m[k+1]+=b; m[k+n]+=c; m[k+n+1]+=d;
}
function take(a,b,n,x,z,p,k){
  const i=x|0,j=z|0,q=j*n+i;
  const dx=x-i,dz=z-j;
  const ll=a[q],lr=a[q+1],ul=a[q+n],ur=a[q+n+1];
  const gx=lr-ll,gz=ul-ll,gxz=ur-ul-gx;
  const pic=ll+gx*dx+gz*dz+gxz*dx*dz;
  const flip=p[k]+pic-interp(b,x,z,n);
  const blend=.21;
  p[k]=clamp(pic+blend*(flip-pic),-17,17);
  p[k+1]=clamp((gx+gxz*dz)*.94,-3,3);
  p[k+2]=clamp((gz+gxz*dx)*.94,-3,3);
}
export function tank({h=.15,iterations=27}={}){
  const n=Math.ceil(64/h),m=Math.ceil(12/h),N=n*m;
  const fill=()=>new Float32Array(N);
  const mass=fill(),u=fill(),w=fill(),mu=fill(),mw=fill(),u0=fill(),w0=fill();
  const air=fill(),adv=fill(),heat=fill(),pressure=fill(),div=fill(),inv=fill();
  const solid=new Uint8Array(N),wet=new Uint8Array(N),fluid=new Int32Array(N);
  const floor=new Float32Array(n);
  const stride=10,P=new Float32Array(N*4*stride);
  let count=0,seed=998751;
  const random=()=>{seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296};
  for(let i=0;i<n;i++){
    floor[i]=Math.max(1,Math.round(reef((i+.5)*h)/h));
    for(let j=0;j<m;j++){
      const k=j*n+i;
      if(i<1||i>=n-1||j<floor[i]||j>=m-1){solid[k]=1;continue}
      for(let l=0;l<4;l++){
        const x=i+.5*((l&1)+.18+.64*random()),z=j+.5*((l>>1)+.18+.64*random());
        const depth=5.5+swell(x*h);
        if(z*h>depth)continue;
        const slope=(swell(x*h+.05)-swell(x*h-.05))*10;
        const a=count++*stride;
        P[a]=x;P[a+1]=z;
        P[a+2]=9.344*(depth-5.5)/depth;P[a+5]=-9.344*5.5*slope*z*h/(depth*depth);
        P[a+8]=x*h;P[a+9]=z*h;
      }
    }
  }
  for(let k=n+1;k<N-n-1;k++){
    const adj=4-solid[k-1]-solid[k+1]-solid[k-n]-solid[k+n];
    inv[k]=adj?1/adj:0;
  }
  let seconds=0,impact=null,peak=0,stepIndex=0;
  function step(dt){
    const s=dt/h;
    u.fill(0);w.fill(0);mu.fill(0);mw.fill(0);mass.fill(0);
    for(let a=0;a<count*stride;a+=stride){
      const x=P[a],z=P[a+1];
      give(u,mu,n,x,z-.5,P[a+2],P[a+3],P[a+4]);
      give(w,mw,n,x-.5,z,P[a+5],P[a+6],P[a+7]);
      mass[(x|0)+n*(z|0)]++;
    }
    let nf=0;
    for(let k=n;k<N-n;k++){
      if(mu[k])u[k]/=mu[k];
      if(mw[k])w[k]/=mw[k];
      u0[k]=u[k]; w0[k]=w[k];
      w[k]-=9.81*dt;
      if(solid[k]||solid[k-1])u[k]=0;
      if(solid[k]||solid[k-n])w[k]=0;
      if(mass[k]&&!solid[k]){
        fluid[nf++]=k;wet[k]=1;
      }else{wet[k]=0;pressure[k]=0}
    }
    // Pressure projection with zero normal flow at solid faces and atmospheric
    // pressure in dry cells. Warm-start the acceleration potential across steps.
    for(let f=0;f<nf;f++){
      const k=fluid[f];
      div[k]=(u[k]-u[k+1]+w[k]-w[k+n])/dt;
    }
    for(let pass=0;pass<iterations;pass++){
      for(let f=0;f<nf;f++){
        const k=fluid[f];
        const value=(div[k]+pressure[k-1]+pressure[k+1]+pressure[k-n]+pressure[k+n])*inv[k];
        pressure[k]+=1.79*(value-pressure[k]);
      }
    }
    for(let k=n;k<N-n;k++){
      if(!solid[k]){
        if(!solid[k-1]&&(wet[k]||wet[k-1]))u[k]+=dt*(pressure[k-1]-pressure[k]);
        if(!solid[k-n]&&(wet[k]||wet[k-n]))w[k]+=dt*(pressure[k-n]-pressure[k]);
      }
    }
    // Transport the entrained fraction in the *sea* frame. Falling and
    // returning water must actually meet before there is an air source.
    adv.fill(0);heat.fill(0);
    for(let f=0;f<nf;f++){
      const k=fluid[f],x=k%n,z=(k/n)|0;
      const vx=.5*(u[k]+u[k+1]),vz=.5*(w[k]+w[k+n]);
      const fromX=clamp(x-s*vx,0,n-1.001),fromZ=clamp(z-s*(vz+.23),0,m-1.001);
      adv[k]=interp(air,fromX,fromZ,n)*Math.exp(-dt*.64);
      if(seconds<1.8||x*h<32||z*h>6.1||z*h<3.2)continue;
      const closing=w0[k]-w0[k+n];
      const strain=Math.hypot(u[k+n]-u[k-n],w[k+1]-w[k-1],u[k+1]-u[k],w[k+n]-w[k]);
      if(wet[k+n]&&wet[k-n]&&w0[k+n]<-1.65&&closing>1.12&&pressure[k]>2){
        if(!impact)impact={t:seconds,x:(x+.5)*h,z:(z+.5)*h};
        heat[k]=Math.min(.91,.19*closing);
      }
      if(impact&&Math.abs((x+.5)*h-impact.x-(seconds-impact.t)*6.45)<3.6){
        const shear=saturate((strain-1.36)*.52);
        heat[k]=Math.max(heat[k],shear*saturate(adv[k]*6+Math.max(0,-vz-1.42)*.4)*dt*16);
      }
    }
    air.fill(0);
    for(let f=0;f<nf;f++){
      const k=fluid[f];
      const b=adv[k]*.76+.06*(adv[k-1]+adv[k+1]+adv[k-n]+adv[k+n]);
      air[k]=Math.min(1,b+heat[k]+.38*(heat[k-1]+heat[k+1]+heat[k-n]+heat[k+n]));
    }
    peak=0;
    for(let a=0;a<count*stride;a+=stride){
      let x=P[a],z=P[a+1];
      take(u,u0,n,x,z-.5,P,a+2);take(w,w0,n,x-.5,z,P,a+5);
      const vx=P[a+2],vz=P[a+5];
      const nx=clamp(x+.5*s*vx,1.005,n-1.005),nz=clamp(z+.5*s*vz,1.005,m-1.005);
      let xx=clamp(x+s*interp(u,nx,nz-.5,n),1.005,n-1.005);
      let zz=Math.min(m-1.005,z+s*interp(w,nx-.5,nz,n));
      if(zz<floor[xx|0]+.005){
        if(zz<floor[xx|0]-.14&&floor[xx|0]>floor[x|0]){xx=x;P[a+2]=0}
        zz=Math.max(zz,floor[xx|0]+.005);P[a+5]=Math.max(0,P[a+5]);
      }
      P[a]=xx;P[a+1]=zz;
      peak=Math.max(peak,Math.abs(vx),Math.abs(vz));
    }
    seconds+=dt;stepIndex++;
  }
  return {n,m,h,mass,u,w,air,wet,solid,pressure,P,count,stride,
    step,get time(){return seconds},get impact(){return impact},get peak(){return peak},get steps(){return stepIndex},
    advance(until){
      while(until-seconds>1e-8){
        const dt=Math.min(.016,h*.88/Math.max(6,peak));
        const left=until-seconds;
        step(left<=dt*1.05?left:left<dt*1.65?left*.5:dt);
      }
    }};
}

// Flood-fill dry cells. A plunging sheet can reconnect at two separate points.
// Keep the largest trapped volume, excluding any component open to the sky.
export function pocket(values,w,h,frame){
  const off=frame*w*h,seen=new Uint8Array(w*h),queue=new Int32Array(w*h);
  const dry=i=>values[(off+i)*4]>0;
  let best=null;
  for(let i=0;i<w*h;i++){
    if(seen[i]||!dry(i))continue;
    seen[i]=1;queue[0]=i;
    let head=0,tail=1,x=0,z=0,open=false;
    while(head<tail){
      const k=queue[head++],u=k%w,v=(k/w)|0;
      x+=u+.5;z+=v+.5;
      if(u===0||v===0||u===w-1||v===h-1){open=true;continue}
      for(const j of [k-1,k+1,k-w,k+w]){
        if(!seen[j]&&dry(j)){seen[j]=1;queue[tail++]=j}
      }
    }
    if(!open&&tail>8&&(!best||tail>best.size))best={x:x/tail,z:z/tail,size:tail};
  }
  return best;
}
function traceTube({values,width,height,depth,xmin,zmin,h,fps}){
  const tube=new Float32Array(depth*4);
  let previous=-1;
  for(let f=0;f<depth;f++){
    const p=pocket(values,width,height,f);
    if(!p||p.size*h*h<.36)continue;
    const i=f*4;
    tube[i]=xmin+p.x*h;tube[i+1]=zmin+p.z*h;
    tube[i+2]=Math.sqrt(p.size/Math.PI)*h;tube[i+3]=1;
    // Bridge only brief openings of a thin sheet at grid resolution.
    if(previous>=0&&f-previous<=Math.ceil(.15*fps)){
      for(let l=previous+1;l<f;l++){
        const k=(l-previous)/(f-previous);
        for(let j=0;j<4;j++)tube[4*l+j]=(1-k)*tube[4*previous+j]+k*tube[i+j];
      }
    }
    previous=f;
  }
  return tube;
}
// Build a continuous liquid boundary from particle volume. Store metres to air
// (negative under water), entrainment and two material coordinates. Solid reef
// is handled by a separate floor intersection and never counts as sky.
function recorder(a,first,last,fps){
  const {P,h,n,m,stride,count,air,solid}=a,N=n*m;
  const grid=()=>new Float32Array(N);
  const amount=grid(),weight=grid(),rx=grid(),rz=grid(),dist=grid(),fog=grid(),sign=grid();
  const i0=Math.ceil(27/h),j0=Math.floor(2.1/h),width=n-2-i0,height=m-2-j0;
  const depth=Math.round((last-first)*fps)+1;
  const values=new Float32Array(width*height*depth*4);
  // Two overlapping sets of material coordinates, staggered by half a
  // renewal period. Reset only the set that has zero weight at this frame.
  const transport=new Float32Array(values.length);
  const tags=new Float32Array(count*4);
  const ax=grid(),az=grid(),bx=grid(),bz=grid(),tmp=grid();
  const period=12;
  const ids=[];
  for(let i=0;i<count;i+=5){
    const k=i*stride;
    if(P[k+8]>25&&P[k+9]>2.5)ids.push(k);
  }
  // Stable marker IDs across the entire shot, even through reconnection.
  const tracks=new Float32Array(ids.length*depth*4);
  const details={values,transport,period,tracks,num:ids.length,width,height,depth,xmin:i0*h,zmin:j0*h,first,last,fps,h};
  function spread(k,l,b){
    const d=dist[l]+b;
    if(d>=dist[k])return;
    dist[k]=d;
    if(!weight[k]){rx[k]=rx[l];rz[k]=rz[l]}
  }
  function capture(f){
    ax.fill(0);az.fill(0);bx.fill(0);bz.fill(0);tmp.fill(0);
    amount.fill(0);weight.fill(0);rx.fill(0);rz.fill(0);
    for(let a=0;a<stride*count;a+=stride){
      const x=P[a]-.5,z=P[a+1]-.5;
      const b=4*(a/stride);
      if(f%period===0){
        const slot=b+2*((f/period)%2);
        tags[slot]=P[a]*h;tags[slot+1]=P[a+1]*h;
        if(!f){tags[b+2]=tags[b];tags[b+3]=tags[b+1]}
      }
      if(x<i0-6)continue;
      give(ax,tmp,n,x,z,tags[b],0,0);give(az,tmp,n,x,z,tags[b+1],0,0);
      give(bx,tmp,n,x,z,tags[b+2],0,0);give(bz,tmp,n,x,z,tags[b+3],0,0);
      give(rx,amount,n,x,z,P[a+8],0,0);
      give(rz,weight,n,x,z,P[a+9],0,0);
    }
    for(let k=0;k<N;k++){
      if(weight[k]){rx[k]/=weight[k];rz[k]/=weight[k]}
      amount[k]=solid[k]?1:Math.min(1,amount[k]*.25);
    }
    dist.fill(100);sign.fill(-1);
    for(let k=n+1;k<N-n-1;k++){
      const s=amount[k]*.52+.12*(amount[k-1]+amount[k+1]+amount[k-n]+amount[k+n]);
      fog[k]=.56*air[k]+.11*(air[k-1]+air[k+1]+air[k-n]+air[k+n]);
      sign[k]=s>.412?-1:1;
      if(s>.01&&s<.96)dist[k]=Math.abs(.412-s)*1.55;
    }
    for(let k=n+1;k<N-n-1;k++){
      spread(k,k-1,1);spread(k,k-n,1);spread(k,k-n-1,1.414);spread(k,k-n+1,1.414);
    }
    for(let k=N-n-2;k>n;k--){
      spread(k,k+1,1);spread(k,k+n,1);spread(k,k+n+1,1.414);spread(k,k+n-1,1.414);
    }
    for(let k=0;k<N;k++)dist[k]*=h*sign[k];
    let a=f*width*height*4;
    for(let j=j0;j<j0+height;j++)for(let i=i0;i<i0+width;i++){
      const k=j*n+i;
      // Express the departure points as metre offsets for half precision.
      const x=(i+.5)*h,z=(j+.5)*h;
      if(weight[k]) {
        transport[a]=ax[k]/weight[k]-x;
        transport[a+1]=az[k]/weight[k]-z;
        transport[a+2]=bx[k]/weight[k]-x;
        transport[a+3]=bz[k]/weight[k]-z;
      }
      values[a++]=.56*dist[k]+.11*(dist[k-1]+dist[k+1]+dist[k-n]+dist[k+n]);
      values[a++]=fog[k];
      values[a++]=rx[k];values[a++]=rz[k];
    }
    let at=f*ids.length*4;
    for(const k of ids){
      const x=P[k],z=P[k+1];
      tracks[at++]=x*h;tracks[at++]=z*h;
      tracks[at++]=interp(fog,x-.5,z-.5,n);
      tracks[at++]=interp(dist,x-.5,z-.5,n);
    }
  }
  return {details,capture};
}
export function solveBreaker(progress=()=>{}){
  const a=tank(),first=1.5,last=4.5,fps=40;
  const r=recorder(a,first,last,fps);
  for(let j=1;j<=first*4;j++){a.advance(j/4);progress(a.time/last)}
  for(let f=0;f<r.details.depth;f++){
    a.advance(first+f/fps);r.capture(f);
    if(f%4===0)progress(a.time/last);
  }
  if(!a.impact)throw Error('No plunging collision was resolved');
  return {...r.details,tube:traceTube(r.details),impact:a.impact,steps:a.steps,particles:a.count};
}
if(typeof WorkerGlobalScope!=='undefined' && self instanceof WorkerGlobalScope){
  self.onmessage=()=>{
    const result=solveBreaker(progress=>self.postMessage({progress}));
    self.postMessage({result},[result.values.buffer,result.tube.buffer,result.transport.buffer,result.tracks.buffer]);
  };
}
