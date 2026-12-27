(function(root){
  'use strict';
  const {index,release,advance,clamp}=root.DeckMotion;
  function mount(canvas,{posters,onChange=()=>{},onSettle=()=>{},three}){
    const screen=root.DeckSurface.surface(canvas,posters,three);
    const state={target:0,position:0,bend:0,dragging:false};
    const reduce=matchMedia('(prefers-reduced-motion: reduce)');
    const events=new AbortController(),n=posters.length;
    let hand=null,frame=0,t0=null,current=-1,settled=-1,visible=true,disposed=false,timer;
    const on=(node,name,fn,opts={})=>node.addEventListener(name,fn,{...opts,signal:events.signal});
    function draw(){
      screen.paint(state.position,state.bend);
      const item=index(state.position,n);
      if(item!==current){current=item;onChange(current)}
      if(!hand&&!timer&&!state.bend&&state.position===state.target&&
          Number.isInteger(state.position)&&item!==settled){
        settled=item;onSettle(item);
      }
    }
    function schedule(){
      if(!frame&&visible&&!disposed&&!document.hidden)frame=requestAnimationFrame(tick);
    }
    function tick(t){
      frame=0;
      if(document.hidden||!visible||disposed){t0=null;return}
      const dt=t0===null?1/60:Math.min(.06,(t-t0)*.001);
      t0=t;
      if(reduce.matches){state.position=state.target;state.bend=0}
      else advance(state,dt);
      draw();
      if(state.position!==state.target||state.bend!==0){
        if(state.dragging&&Math.abs(state.position-state.target)<.0001&&Math.abs(state.bend)<.001){
          state.position=state.target;state.bend=0;draw();t0=null;
        }else schedule();
      }else t0=null;
    }
    function resize(){screen.resize();draw()}
    function go(step){
      clearTimeout(timer);timer=null;
      state.target=Math.round(state.target)+step;schedule();
    }
    function down(e){
      if(!e.isPrimary||e.button!==0)return;
      clearTimeout(timer);timer=null;
      hand={id:e.pointerId,at:e.timeStamp,x:e.clientX,y:e.clientY,start:e.clientX,speed:0};
      canvas.setPointerCapture(e.pointerId);
    }
    function move(e){
      if(!hand||e.pointerId!==hand.id)return;
      const dx=hand.x-e.clientX,dy=hand.y-e.clientY;
      if(!state.dragging){
        if(Math.abs(dx)<6||Math.abs(dx)<Math.abs(dy))return;
        state.dragging=true;state.target=state.position;canvas.classList.add('held');
      }
      const step=dx/screen.pitch;
      hand.speed=.51*hand.speed+.49*step*1000/Math.max(9,e.timeStamp-hand.at);
      hand.at=e.timeStamp;hand.x=e.clientX;hand.y=e.clientY;
      state.target+=step;schedule();
    }
    function up(e){
      if(!hand||e.pointerId!==hand.id)return;
      const cancel=e.type!=='pointerup';
      // A fast flick may finish between two move samples.
      if(!cancel&&e.clientX!==hand.x)move(e);
      if(state.dragging){
        const speed=cancel||e.timeStamp-hand.at>95||reduce.matches?0:hand.speed;
        state.target=release(state.target,speed);
        state.dragging=false;canvas.classList.remove('held');
      }else if(!cancel&&Math.abs(e.clientX-hand.start)<7&&Math.abs(e.clientY-hand.y)<9){
        const b=canvas.getBoundingClientRect(),d=(e.clientX-b.left-b.width/2)/screen.pitch;
        if(Math.abs(d)>.43)go(Math.sign(d));
        else go(0);
      }else go(0);
      hand=null;schedule();
    }
    on(canvas,'pointerdown',down);on(canvas,'pointermove',move);
    for(const name of ['pointerup','pointercancel','lostpointercapture'])on(canvas,name,up);
    on(canvas,'keydown',e=>{
      if(e.metaKey||e.altKey||e.ctrlKey)return;
      if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
        e.preventDefault();go(e.key==='ArrowLeft'?-1:1);
      }
    });
    // Consume horizontal intent only. Leave vertical scrolling and pinch zoom to the page.
    on(canvas,'wheel',e=>{
      if(e.ctrlKey||Math.abs(e.deltaY)>=Math.abs(e.deltaX)||state.dragging)return;
      e.preventDefault();
      const units=e.deltaMode===1?16:e.deltaMode===2?screen.pitch:1;
      state.target+=clamp(e.deltaX*units/screen.pitch,-1.2,1.2);
      schedule();clearTimeout(timer);timer=setTimeout(()=>go(0),145);
    },{passive:false});
    const observer=new ResizeObserver(resize);observer.observe(canvas);
    const view=new IntersectionObserver(([entry])=>{
      visible=entry.isIntersecting;t0=null;if(visible)schedule();
    });
    view.observe(canvas);
    on(document,'visibilitychange',()=>{t0=null;schedule()});
    on(reduce,'change',schedule);
    on(canvas,'webglcontextrestored',resize);
    function dispose(){
      if(disposed)return;
      disposed=true;clearTimeout(timer);cancelAnimationFrame(frame);
      events.abort();observer.disconnect();view.disconnect();screen.dispose();
    }
    function seek(t,direction=1){
      cancelAnimationFrame(frame);frame=0;t0=null;
      const f=t-Math.floor(t);
      state.target=state.position=Math.floor(t)+.5-.5*Math.cos(Math.PI*f);
      state.bend=Math.sin(f*Math.PI)*.82*direction;
      draw();
    }
    draw();
    return {go,resize,seek,dispose,inspect:()=>({...state,current,pitch:screen.pitch,webgl:screen.webgl,memory:screen.stats()})};
  }
  root.CurvedDeck={mount};
})(globalThis);
