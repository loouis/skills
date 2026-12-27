// Positions are measured in whole poster pitches, independent of screen size.
(function(root){
  'use strict';
  const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
  const index=(n,count)=>((Math.round(n)%count)+count)%count;
  const mix=(now,end,hz,dt)=>now+(end-now)*(1-Math.exp(-hz*dt));
  const release=(target,speed)=>Math.round(target+clamp(speed*.14,-.76,.76))||0;
  function advance(s,dt){
    if(dt<=0)return;
    const p=s.position;
    s.position=mix(p,s.target,s.dragging?32:11.8,dt);
    const demand=clamp((s.position-p)/dt/4.3,-1,1);
    const load=Math.abs(demand)>Math.abs(s.bend)||s.bend*demand<0;
    s.bend=mix(s.bend,demand,load?13:6.8,dt);
    if(!s.dragging&&Math.abs(s.target-s.position)<.00035&&Math.abs(s.bend)<.001){
      s.position=s.target;s.bend=0;
    }
  }
  const api={index,clamp,mix,release,advance};
  if(typeof module==='object'&&module.exports)module.exports=api;
  else root.DeckMotion=api;
})(globalThis);
