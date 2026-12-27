// Print compositions for a 1280 x 720 artboard. Shape and profile data
// come from each live effect. These are still illustrations, not demos.
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const range = (n, fn) => Array.from({length:n}, (_,i)=>fn(i)).join('');
const svg = (bg, body) => `<svg viewBox="0 0 1280 720" xmlns="http://www.w3.org/2000/svg" width="1280" height="720" style="display:block;background:${bg}">${body}</svg>`;
const line = (d, color, width, more='') => `<path d="${d}" stroke="${color}" stroke-width="${width}" fill="none" stroke-linecap="round" stroke-linejoin="round" ${more}/>`;
const dot = (x,y,r,fill) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}"/>`;

// Layer successive line widths over the six original Bézier centre lines.
async function strokes(skill) {
  const { getShape } = await import(pathToFileURL(path.join(skill.dir,'assets/core/shapes.mjs')));
  const shape = getShape();
  const [paper, shade, ink, edge] = {
    wave: ['#f4c8d7','#511046','#d52b68','#ffe7bf'],
    'wide-tide':['#cbddfc','#102961','#2048fa','#90eeff'],
    'diagonal-tide':['#dbe7ab','#112d21','#27694e','#d6ff26'],
    'double-swell':['#ffdbaf','#802226','#f14c23','#fcda66'],
    'figure-eight':['#32204f','#754fe0','#c5a4fb','#fcf1e5'],
    signature:['#242522','#716241','#e5db9f','#fffdea']
  }[shape.id];
  const map = (v,i) => (v * shape.scale + shape.offset) * (i%2 ? .59 : (shape.id==='wide-tide'?1.19:1.01)) + (i%2 ? 65 : (shape.id==='wide-tide'?45:135));
  const d = 'M' + shape.start.map(map).join(' ') + shape.curves.map(coords=>'C'+coords.map(map).join(' ')).join('');
  const w = shape.id === 'figure-eight' ? 110 : shape.id === 'signature' ? 128 : 149;
  return svg(paper, line(d,shade,w+11,'transform="translate(0,8)"') + line(d,ink,w) +
    range(15,i=>line(d,edge,1.8 + 1.9*i/15, 'opacity="'+(0.34+i*.036)+'" transform="translate('+(i-7)*1.7+','+(i-7)*5.3+')"')) );
}

// Use the installed engine's height profile directly. A series of amplitude
// samples makes its shoulders visible even at phone thumbnail size.
function liquid(skill) {
  const id = skill.id.slice('gooey-section-'.length);
  const variant = require(path.join(skill.dir,'assets/gooey-section.js')).variants[id];
  const [paper,ink,lineInk,cx,y,amp,sign] = {
    drift:   ['#d4efe3','#007360','#a3fec2',.77,445,267,1],
    elastic: ['#423656','#f1b8f4','#552564',.40,270,285,-1],
    goo:     ['#d1ef62','#18382b','#acf76d',.50,506,364,1],
    honey:   ['#ffbf39','#5e310e','#ffd46f',.63,245,346,-1],
    peel:    ['#ffd1be','#e34124','#ffe8c7',.72,276,287,-1],
    slosh:   ['#b3ccff','#173da9','#cdd5fc',.50,353,220,1],
    taffy:   ['#fbd4e1','#c22a53','#ffd587',.40,535,387,1],
    twin:    ['#faf0da','#263cbc','#c7b7ff',.29,522,375,1],
    wave:    ['#d9e5fb','#2a577a','#9bdefa',.36,515,354,1]
  }[id];
  function curve(t, dy=0){
    const sigma = variant.sig(142*t);
    const x0 = cx * 1600 - (variant.drift ? 870*(1-t) : 0);
    return range(161,i=>{
      const x=8*i, h=variant.profile(x*1.25,x0,sigma);
      return (i?' L':'M')+x+' '+(y-sign*amp*t*h+dy).toFixed(2);
    });
  }
  const far=sign>0?750:-30;
  const drag=curve(1);
  const layers=range(18,i=>{
    const q=(17-i)/17;
    const t=id==='honey'?Math.pow(q,.55):id==='peel'?q*q:q;
    const scale=id==='elastic'?1.28*t-.28:id==='taffy'?1.12*t-.12:t;
    return line(curve(scale,sign*(14+i*6)),lineInk,2.6-i*.072,'opacity="'+(.94-.018*i)+'"');
  });
  return svg(paper,`<path fill="${ink}" d="${drag} L1280 ${far} H0 Z"/>`+layers);
}

function stack() {
  const colors=['#fb613a','#ffc355','#6ad3ae','#476df6','#bd88fe'];
  const marks=['M20 4a16 16 0 1 1 0 32a16 16 0 1 1 0-32Z','M6 6h28v28H6Z','M20 4 37 34H3Z','M20 3 37 20 20 37 3 20Z','M15 4h10v11h11v10H25v11H15V25H4V15h11Z'];
  return svg('#13243d',range(5,i=>`<g transform="translate(${640+(i-2)*155},${348+Math.abs(i-2)*23}) rotate(${(i-2)*10})">
    <rect x="-184" y="-215" width="375" height="477" rx="29" fill="#010923" opacity=".27"/>
    <rect x="-192" y="-236" width="375" height="477" rx="29" fill="${colors[i]}"/>
    <text x="-153" y="-141" fill="#172539" font-family="Arial,sans-serif" font-size="69" font-weight="600" letter-spacing="-5">0${i+1}</text>
    <path fill="#162239" transform="translate(-165 103) scale(2.5)" d="${marks[i]}"/>
    ${i===4?'<path fill="#efe3ff" transform="translate(-63 -60) scale(5.4)" d="'+marks[i]+'"/>':''}
    </g>`));
}
function masks(){
  const frames = range(3,i=>{
    const x=203+i*385,y=390,a=[1,33,66][i];
    const petal = 'M0 84 C-72 43 -73 -54 0 -116 C73 -54 72 43 0 84Z';
    const flower = [-1,1,-.50,.50,0].map((k,j)=>`<g transform="rotate(${k*a},0,84)"><path d="${petal}" fill="${j===4?'#f9efbd':'#e3aed3'}" stroke="#361b59" stroke-width="10"/></g>`).join('');
    return `<g transform="translate(${x} ${y}) scale(1.12)">${flower}</g>`;
  });
  return svg('#e3aed3',frames);
}
function overlap(){
  const ink='#172e28', fill='#ebf4cc';
  return svg(fill, `<defs><mask id="window"><rect width="1280" height="720" fill="white"/><rect x="473" y="91" width="334" height="538" fill="black"/></mask></defs>
  <g stroke-width="23" stroke="${ink}" mask="url(#window)" fill="#bedc56">
  <rect x="164" y="129" rx="55" width="458" height="462"/><rect x="658" y="129" rx="55" width="458" height="462"/></g>
  <rect x="510" y="129" width="260" height="462" stroke-width="23" stroke="${ink}" fill="#fe7541"/>
  <path d="M473 75V645M807 75V645" stroke="${ink}" stroke-dasharray="11 13" stroke-width="3"/>
  ${[[510,129],[510,591],[770,129],[770,591]].map(([x,y])=>`<rect x="${x-15}" y="${y-15}" width="30" height="30" stroke="${ink}" stroke-width="6" fill="#fff4da"/>`).join('')}`);
}
function film(){
  const frames = range(3,i=>`<svg x="${82+378*i}" y="129" width="360" height="322" viewBox="0 0 360 322">
    <rect fill="${['#d4fa5b','#ebefe2','#c5bfee'][i]}" width="360" height="322"/>
    <g transform="translate(180 161) rotate(${[-32,43,56][i]}) scale(${[1,2.22,.91][i]})">
    ${range(51,j=>`<ellipse cx="${(j-25)*1.12}" cy="0" rx="${72+j*.19}" ry="107" fill="none" stroke="${j===50?'#0b553c':'#11352d'}" stroke-width="${j===50?52:1.5}"/>`)}
    </g></svg>`);
  return svg('#151718',frames+range(83,i=>`<rect x="${85+i*13.48}" y="87" width="1.2" height="${i%8===0?21:10}" fill="#ebefe2"/>`) +
  range(220,i=>{const h=4+Math.pow(Math.sin(i*.08),2)*62*(1+.48*Math.cos(2.24*i))*(.65+.37*Math.sin(i*.37));return line('M'+(85+i*5.08)+' '+(574-h*.5)+' v'+h,'#bbeb74',2.6)})+
  line('M85 486H1195','#656a6b',2)+line('M750 77V644','#ff6839',4)+'<path d="M733 76H767V96L750 111 733 96Z" fill="#ff6839"/>');
}
function bike(){
  const paper='#ff642f',ink='#191b1a';
  const wheel=(x,y)=>`<g transform="translate(${x},${y})">${range(16,i=>line('M0 0L'+135*Math.cos(i*Math.PI/8)+' '+135*Math.sin(i*Math.PI/8),ink,2.3))}<circle r="143" fill="none" stroke="${ink}" stroke-width="21"/><circle r="125" stroke="${ink}" stroke-width="3" fill="none"/>${dot(0,0,13,ink)}</g>`;
  const arc='M-40 608 Q520 -79 1340 481';
  return svg(paper,line(arc,'#ffead4',4,'stroke-dasharray="12 16"')+
    range(8,i=>{let t=(i+.5)/8;return dot(-40*(1-t)**2+1040*t*(1-t)+1340*t*t,608*(1-t)**2-158*t*(1-t)+481*t*t,7,'#ffead4')})+
    `<g transform="translate(58 38) scale(.91) rotate(-13 640 380)">${wheel(375,426)}${wheel(912,426)}${line('M375 426L489 257 792 226 580 425 375 426M580 425L470 218M912 426L792 226 772 179 805 154 763 65 699 65',ink,22)}
    ${line('M432 213L504 215',ink,28)}${line('M581 425L647 442M627 441L674 444',ink,13)}
    <circle cx="580" cy="425" r="46" stroke="${ink}" stroke-width="13" fill="none"/>
    ${line('M375 413L576 377M375 438L582 474',ink,4)}${dot(375,426,6,'#fffbd7')}${dot(912,426,6,'#fffbd7')}</g>`);
}
function landing(){
  const ink='#dbff5c',paper='#212936';
  return svg(paper,range(17,i=>line('M'+80*i+' 0V720','#37404f',1.5))+range(9,i=>line('M0 '+i*80+'H1280','#37404f',1.5))+
    '<path d="M0 530H210L383 740H0ZM697 740L940 492 1280 345V740Z" fill="#627181"/>'+
    line('M0 530H210M697 740L940 492 1280 345',ink,6)+
    range(16,i=>{const t=i/15;return dot(210+822*t,509-1412*t+1332*t*t,i===0||i===15?19:7,ink)})+
    '<circle cx="1032" cy="429" r="48" stroke="#dbff5c" stroke-width="3" fill="none"/>'+line('M1032 346V512M949 429H1115',ink,3));
}
function graphic(s) {
  if (s.topic==='page-transitions') return strokes(s);
  if (s.topic==='sections') return liquid(s);
  const draw = {'scroll-card-stack':stack,'logo-mask-motion':masks,'vector-masking':overlap,'motion-director-film':film,'bmx-trick-analysis':bike,'landing-prediction':landing}[s.id];
  return draw ? draw() : null;
}
module.exports = { graphic };
