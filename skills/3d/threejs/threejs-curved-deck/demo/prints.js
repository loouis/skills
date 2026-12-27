// Five original prints. The gallery accepts the same array of ordinary images.
(function(root){
  'use strict';
  const ink='#111110',milk='#fffcea';
  const palette=[
    ['Swell','#ff69b7',ink,'Wave after wave'],
    ['Orbit','#2838e1',milk,'Round the sun'],
    ['Bloom','#ed452c','#ffdbd0','In full flower'],
    ['Phase','#181819','#bdff66','A shift in time'],
    ['Fold','#f9e649',ink,'Back and forth']
  ];
  function line(ctx,x,y,X,Y){ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(X,Y);ctx.stroke()}
  function swell(c){
    // Alternating bands of ink on a moving crest.
    c.translate(-120,383);
    for(let i=0;i<29;i++){
      const f=i/28;
      const edge=(t,sign)=>{
        const x=t*1100;
        const y=f*701+135*Math.sin(t*6.95+f*3.7-.7)+47*Math.sin(t*12.4+f*4.4-.5)-196*t;
        const width=6.2+4.7*Math.sin(6.9*t+3.1*f-1.3);
        return [x,y+sign*width];
      };
      c.beginPath();
      for(let n=0;n<=180;n++)c.lineTo(...edge(n/180,1));
      for(let n=180;n>=0;n--)c.lineTo(...edge(n/180,-1));
      c.closePath();c.fill();
    }
  }
  function orbit(c){
    c.translate(397,559);
    for(let i=0;i<33;i++){
      const a=i/32;
      c.beginPath();c.lineWidth=6;
      c.ellipse(0,0,372,58+45*a,-a*2.2+.48,0,Math.PI*2);c.stroke();
    }
  }
  function bloom(c){
    c.translate(416,542);
    for(let i=0;i<23;i++){
      c.rotate(2*Math.PI/23);
      c.beginPath();c.ellipse(190,0,214+Math.sin(i*6*Math.PI/23)*112,33,0,0,Math.PI*2);c.fill();
    }
  }
  function phase(c){
    c.translate(-145,294);c.lineWidth=14;
    for(let i=0;i<46;i++){
      c.beginPath();c.moveTo(i*23,0);
      c.bezierCurveTo(i*23-44,230,i*23+427*Math.cos(i*.127),275,i*23+64,652);
      c.stroke();
    }
  }
  function fold(c){
    c.translate(400,552);c.rotate(.27);
    for(let i=0;i<14;i++){
      c.rotate(.138);c.scale(.94,.94);
      c.fillRect(-335,-321,670,642);c.save();
      c.fillStyle=palette[4][1];c.fillRect(-313,-299,626,598);c.restore();
    }
  }
  function draw([name,paper,color,subtitle],i){
    const canvas=document.createElement('canvas');
    canvas.width=960;canvas.height=1200;
    const c=canvas.getContext('2d',{alpha:false});c.scale(1.2,1.2);
    c.fillStyle=paper;c.fillRect(0,0,800,1000);
    c.fillStyle=c.strokeStyle=color;
    c.save();
    c.beginPath();c.rect(0,222,800,688);c.clip();
    [swell,orbit,bloom,phase,fold][i](c);
    c.restore();
    c.letterSpacing='-13px';c.font='600 204px Matter,"Helvetica Neue",Arial,sans-serif';
    c.fillText(name,24,184,741);
    c.lineWidth=2.5;line(c,34,910,766,910);
    c.letterSpacing='-.95px';c.font='500 33px Matter,"Helvetica Neue",Arial,sans-serif';
    c.fillText(subtitle,34,967);c.textAlign='right';c.fillText('0'+(i+1)+' / 05',766,967);
    // Small physical variations in the pigment, stable across frames.
    const map=c.getImageData(0,0,960,1200),p=map.data;
    let seed=95+i*17;
    for(let k=0;k<p.length;k+=4){
      seed=(Math.imul(seed,1664525)+1013904223)>>>0;
      const a=(seed/4294967296-.5)*12;
      p[k]+=a;p[k+1]+=a;p[k+2]+=a;
    }
    c.putImageData(map,0,0);return canvas;
  }
  root.DeckPrints={names:palette.map(row=>row[0]),create:()=>palette.map(draw)};
})(globalThis);
