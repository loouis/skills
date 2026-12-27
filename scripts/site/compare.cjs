// Both sides of each comparison use the same engine and the same input.
const {esc,json}=require('./collection.cjs');
const {SITE}=require('../lib.cjs');
const {icon}=require('./pages.cjs');
const families=[
  {id:'liquid',label:'Liquid dividers',topic:'sections',second:'gooey-section-slosh'},
  {id:'gsap',label:'GSAP transitions',topic:'page-transitions',second:'gsap-transition-figure-eight'}
];
function compare(cards,end) {
  const choices=families.map(f=>{
    const variants=cards.filter(c=>c.topic===f.topic&&!c.branch).map(c=>({
      id:c.id, name:c.info.name, summary:c.info.summary, cue:c.info.tip, url:'../'+c.id+'/'+end,
      key:c.id.replace(/^(gooey-section|gsap-transition)-/,'')
    }));
    return {...f,variants};
  });
  const links=(f)=>f.variants.map(c=>`<a href="${c.url}">${esc(c.name)}</a>`).join('');
  const side=label=>`<section class="compare-side" aria-labelledby="caption-${label}">
    <div class="choice-line">
      <label><span id="caption-${label}">${label}</span><select aria-label="Effect ${label}"></select></label>
      <a class="chosen-link back">Skill ${icon('right',17)}</a>
    </div>
    <div class="compare-stage" aria-hidden="true"></div>
    <p class="watch"></p>
  </section>`;
  const ids=choices.flatMap(f=>f.variants.map(c=>c.id));
  const first=cards.find(c=>c.id===ids[0]);
  return {
    slug:'compare',page:'compare',title:'Compare liquid dividers and GSAP page transitions',
    description:'Play nine scroll dividers and six hand-drawn transitions in pairs. Slow them down and scrub the same frames to see how each shape changes.',
    cover:'assets/compare.jpg',alt:'A pink Taffy divider and a violet Figure Eight GSAP transition, side by side.',styles:['compare'],
    scripts:['../'+first.id+'/assets/gooey-section','../'+choices[1].variants[0].id+'/assets/hand-drawn','compare'],
    ids,type:'WebPage',
    body:`<div class="mast">
      <div><h1>Compare <em>motion.</em></h1><p>Choose two effects. Play them together or drag the timeline.</p></div>
      <div class="family-switch js" role="group" aria-label="Type of effect">${choices.map(f=>`<button data-family="${f.id}" aria-pressed="${f===choices[0]}">${f.label} <span>${f.variants.length}</span></button>`).join('')}</div>
    </div>
    <div class="playground js" data-end="${end}">
      <div class="pair">${side('A')}${side('B')}</div>
      <div class="transport">
        <button class="btn primary" type="button" id="play-pair"><span>${icon('play',13)}</span><span id="play-label">Play</span></button>
        <button id="rewind" type="button" aria-label="Back to the start" title="Back to the start">
          <svg width="18" height="18" aria-hidden="true" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7a7 7 0 1 1 .5 7M4 2v5h5"/></svg>
        </button>
        <input type="range" id="progress" aria-label="Animation position" min="0" max="240" step="1" value="0">
        <div class="timing" aria-hidden="true"><span id="moment"></span> <span id="duration"></span></div>
        <label class="rate"><span class="sr">Speed</span><select id="speed" aria-label="Playback speed"><option value="0.25">0.25×</option><option value="0.5">0.5×</option><option value="1" selected>1×</option></select></label>
      </div>
      <div class="play-notes"><p id="technique"></p>
        <div class="pair-actions">
          <button id="share" type="button" data-base="${SITE}/compare/" aria-label="Copy link to this pair">${icon('link',16)}<span aria-live="polite">Copy pair link</span></button>
          <a class="btn source" id="install-pair">Install both ${icon('right',16)}</a>
        </div>
      </div>
      <span class="sr" id="pair-state" role="status"></span>
      <script type="application/json" id="families">${json(choices)}</script>
    </div>
    <div class="effect-list">${choices.map(f=>`<section><h2>${f.label}</h2><div>${links(f)}</div></section>`).join('')}</div>`
  };
}
module.exports={compare};
