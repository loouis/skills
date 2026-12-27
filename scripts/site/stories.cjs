// The verified post owns the skill list. A partial set can never publish a story.
const {esc, posts, xURL} = require('./collection.cjs');

const arrow = direction => `<svg width="17" height="17" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="${({
  out:'M4 16 16 4M5 4h11v11', back:'M17 10H3m6 6-6-6 6-6', next:'M3 10h14m-6-6 6 6-6 6'
})[direction]}"/></svg>`;
const external = (href, label) => `<a class="mk-link" href="${esc(href)}" target="_blank" rel="noopener noreferrer">${esc(label)} ${arrow('out')}</a>`;
const skill = (s,end) => `<a class="mk-link" href="../../${s.id}/${end}">${esc(s.info.name)} ${arrow('next')}</a>`;
const demo = (s,end,label='Open demo',primary=false) => `<a class="mk-link${primary?' mk-primary':''}" data-demo="${esc(s.info.name)}" href="../../${s.id}/demo/${end}" aria-label="${esc(label+' · '+s.info.name)}"><svg width="13" height="13" viewBox="0 0 12 12" fill="currentColor" aria-hidden="true"><path d="M2 1v10l9-5z"/></svg> ${esc(label)}</a>`;
const copy = prompt => `<div class="mk-prompt"><p>${esc(prompt)}</p><button type="button" data-mk-copy hidden><svg width="16" height="16" aria-hidden="true" viewBox="0 0 20 20" stroke="currentColor" fill="none" stroke-linejoin="round" stroke-width="1.6"><path d="M7 7h10v11H7zM13 4V2H3v11h1"/></svg> <span aria-live="polite">Copy prompt</span></button></div>`;

// Each study is a set of native radio controls. The stills and their captions
// share one space so changing view never shifts the controls or the article.
function views(id,label,items,selected=0) {
  return `<div class="mk-views mk-v${items.length}" role="group" aria-label="${esc(label)}">
    ${items.map(([name,art,note],i)=>`<input type="radio" class="mk-pick sr" id="${id}-${i}" name="${id}" aria-describedby="${id}-note-${i}"${i===selected?' checked':''}>
      <label for="${id}-${i}">${esc(name)}</label>
      <figure>${art}<figcaption id="${id}-note-${i}">${esc(note)}</figcaption></figure>`).join('\n')}
  </div>`;
}
function renders(s,label,items,selected=0,hero=false) {
  const chrome=s.id==='blender-polished-chrome';
  return views(s.id+'-study',label,items.map(([name,file,alt,note],i)=>[name,
    `<img src="../../${s.id}/demo/${file}.jpg" alt="${esc(alt)}" ${chrome?'width="1600" height="1200" class="mk-metal"':'width="1280" height="720"'} ${hero && selected===i?'fetchpriority="high"':'loading="lazy" decoding="async"'}>`,note]),selected);
}

// The navigation here is the actual component from the skill. Give its links
// real destinations in the article, including with scripting switched off.
function ice() {
  const base='../../ice-shard-menu/assets/ice-shard/';
  const contours=Array.from({length:24},(_,i)=>
    `<use href="#mk-island" transform="scale(${(.5+i*.071).toFixed(3)} ${(.55+i*.095).toFixed(3)})" opacity="${i%4===0?'.72':'.39'}"/>`
  ).join('');
  return `<link rel="stylesheet" href="${base}ice-shard.css">
  <script defer src="${base}ice-shard.js"></script>
  <figure><div class="mk-ice">
    <svg aria-hidden="true" viewBox="0 0 800 465" preserveAspectRatio="xMidYMid slice">
      <defs><path id="mk-island" d="M-204 -30C-160 -96 -109 -44 -68 -121S115 -164 150 -133 177 -40 212 -7 195 85 156 81 82 83 54 137 -70 127 -87 92 -173 113 -202 53Z" vector-effect="non-scaling-stroke"/></defs>
      <g fill="none" stroke="#b5d7d6" stroke-width=".82" transform="translate(548 200) rotate(-19)">${contours}</g>
    </svg>
    <nav aria-label="In this article"><ice-shard><details open><summary>Chapters</summary><ul>
      <li><a href="#glint">The glint</a></li><li><a href="#seam">The seam</a></li><li><a href="#try-it">The prompt</a></li>
    </ul></details></ice-shard></nav>
  </div><figcaption>Try Chapters. The links in the ice take you down this page.</figcaption></figure>`;
}

// An illustrative plan view from references/landing.md. The front tyre points
// along the path before the rear axle comes into line. No footage or telemetry.
function bike() {
  function plan(frame,steer) {
    const rearY=(200-368*Math.sin(frame*Math.PI/180)).toFixed(1);
    const rearX=(583-368*Math.cos(frame*Math.PI/180)).toFixed(1);
    const wheel=`<rect x="-87" y="-11" width="174" height="22" rx="11" fill="#171918"/><path d="M-75 -5h150" stroke="#fff4df" stroke-width="1.4" opacity=".65"/><path d="M-80 6H80" stroke="#767069" stroke-dasharray="2 8" stroke-width="3"/>`;
    return `<svg class="mk-bike" viewBox="0 0 800 450" role="img" aria-label="Bike seen from above. The dashed line runs in the direction of travel.">
      <path stroke="#ffd1ad" stroke-opacity=".55" stroke-width="1.2" d="M0 90h800M0 310h800M215 0v450M583 0v450"/>
      <path stroke="#fff6d9" stroke-dasharray="9 10" stroke-width="3.5" d="M0 200h770"/>
      <path stroke="#fff6d9" stroke-width="4" fill="none" d="m742 185 19 15-19 15"/>
      <path stroke="#22201b" stroke-width="3" d="M${rearX} 200V${rearY}"/>
      <g transform="translate(583 200)" stroke-linecap="round" stroke-linejoin="round">
        <g transform="rotate(${frame})">
          <g transform="translate(-368 0)">${wheel}</g>
          <path d="M-368 18 -250 10 -90 5 -40 0 -90 -5 -250 -10 -368 -18Z" stroke="#1b1c19" stroke-width="8" fill="none"/>
          <path d="M-250 -27V27M-239 27h39m-50-54h-43" stroke="#1b1c19" stroke-width="10" fill="none"/>
          <path d="M-293 -42v28m93 27v28" stroke="#fff3d5" stroke-width="16"/>
          <path fill="#1b1c19" d="M-240 -25Q-284 -35 -276 0Q-284 35 -240 25L-191 9Q-170 0 -191 -9Z"/>
          <path d="M-170 0H-55" stroke="#fff3d5" stroke-width="7"/>
        </g>
        <g transform="rotate(${steer})">
          ${wheel}
          <path stroke="#1b1c19" stroke-width="9" d="M0 -18H-40V18H0M-40 0h35M-19 -144 -5 -27V27L-19 144" fill="none"/>
          <path stroke="#fff3d5" stroke-width="15" d="M-15 -98 -20 -146M-15 98 -20 146"/>
          <circle r="9" fill="#fff3d5"/>
        </g>
      </g>
      <circle cx="${rearX}" cy="${rearY}" r="9" fill="#fff3d5"/>
      <text x="34" y="46" font-size="20" letter-spacing="1.5" font-family="monospace" fill="#181916">TOP VIEW</text>
      <text x="34" y="416" font-size="20" letter-spacing="1.5" font-family="monospace" fill="#181916">ILLUSTRATION</text>
    </svg>`;
  }
  return views('bike','Stages of an illustrated BMX landing',[
    ['Approach', plan(-19,-11),'Both wheels are still turning towards the dashed line.'],
    ['Contact', plan(-10,0),'The front tyre points down the landing. The rear axle is still off to one side.'],
    ['Roll-out', plan(0,0),'The back wheel has caught up. Both tyres now follow the same line.']
  ],1);
}

function surfProject(cards,end) {
  const get=id=>cards.find(s=>s.id==='blender-'+id);
  const barrel=get('barrel-wave'), lens=get('waterline-camera');
  const details=(s,request)=>`<div class="mk-tools">${demo(s,end,'Try the demo')}${skill(s,end)}</div>
    ${copy('Use $'+s.id+' to '+request)}`;
  const rest=[
    ['ocean-water','I match the colour above and below the surface by comparing areas of similar brightness. Then I check that the little ripples travel with the water.'],
    ['wave-spray','Fine spray lifts off the crest. A heavier splash springs up at impact. The pulse of mist comes from inside the tube. I time each to the bit of wave that made it.'],
    ['underwater-barrel','I look for the gap where I can see sky through the wave. Then I add the tumbling cloud of air beneath the lip and see how much of that gap survives.'],
    ['surf-riding','Watch the back knee drop as the board turns. Both feet stay planted while the rider shifts forward again on the way out.'],
    ['surfboard-wake','Under the board, three fine trails start at the fins. The wider fans come off the rails. I leave a little clear water between the trails so you can trace each one back.']
  ];
  return {
    slug:'surf', title:['Inside a','breaking wave'],
    description:'I broke a surf shot into seven Blender skills, from the shape of the barrel to the last drops of water sliding off the camera.',
    art:`<figure><video class="mk-film" width="768" height="432" playsinline controls muted preload="none" poster="../../${lens.id}/demo/split.jpg" src="../../${lens.id}/demo/transition.mp4" aria-label="Silent study of a camera diving past a buoy and rising through the surface"></video>
      <figcaption>My three-second lens test. Watch the white stripe bend as the camera comes back up.</figcaption></figure>`,
    navigation:`<nav class="mk-tools mk-jumps" aria-label="In this article"><a href="#barrel">The barrel</a><a href="#wet-lens">The wet lens</a><a href="#more-skills">Five more skills</a></nav>`,
    body:`<section id="barrel" class="mk-split">
      <div class="mk-open" id="${barrel.id}">
        <h2>How I made the barrel peel</h2>
        <p>A good test is to watch where the lip hits the sea. When that point stays put, the wave looks frozen, even with spray flying everywhere.</p>
      </div>
      ${renders(barrel,'Two views of the barrel',[
        ['From the water','front','The lip of a blue wave pitching forward into an open tube','I check the slope of the falling water before adding the spray.'],
        ['Inside the tube','inside','A wedge of sky framed by the curling wave','From inside, I look for room to ride and a clear line out.']
      ])}
      <div class="mk-copy">
        <p>I simulated a short stretch of breaking water. Then I put different moments from that run along the crest. In the study, a point seven metres farther along the crest is one second earlier in the simulation. I can slow down the playback and keep that spacing. That’s what makes the break travel.</p>
        <p>The tricky bit was opening up the tube. Widening it gave the rider more room, but from outside the lip dropped almost straight down. I checked the outline from water level and kept the lower edge pitching forwards. Then I followed a ripple up the wall, over the roof and down the lip to check the water was moving too.</p>
        ${details(barrel,'make a peeling reef break in Blender. Show me the outline from water level and inside the tube. Play a rough pass with the spray off so I can follow where the lip lands.')}
      </div>
    </section>
    <section id="wet-lens" class="mk-split">
      <div class="mk-open" id="${lens.id}">
        <h2>How the water comes off the lens</h2>
        <p>The camera can be clear of the sea and still have a terrible view. I used the white stripe on a buoy to see exactly when that changed.</p>
      </div>
      ${renders(lens,'Compare water on the camera with a clear view',[
        ['Wet lens','rise','The buoy distorted by a film of water clinging to the camera','The sheet bends the buoy’s white stripe as it runs down.'],
        ['Clear lens','clear','A sharp red and white buoy above the surface','Same camera and swell. With the dome clear, the stripe comes back into focus.']
      ])}
      <div class="mk-copy">
        <p>I modelled a curved dome around the camera and recorded when each part came out of the water. A thin sheet clings to the exposed surface. A gap opens, its edges pull into streaks and a few beads slide down after the rest has cleared.</p>
        <p>In the buoy test, the sea has cleared the dome by frame 46. Almost 99% of the sampled view still has water on it. Five frames later it’s down to 15%. Try the map in the demo. Teal shows the sea and amber shows the water left behind.</p>
        ${details(lens,'take a Blender camera below the surface and back up in one shot. Let the water tear into streaks as it drains. Show me the same frame with a wet and a dry lens, keeping focus and exposure fixed.')}
      </div>
    </section>
    <section class="mk-rest" id="more-skills"><h2>The other five parts of the shot</h2>
      <div class="mk-contact">${rest.map(([id,description])=>{
        const s=get(id);
        return `<section id="${s.id}"><a href="../../${s.id}/demo/${end}" data-demo="${esc(s.info.name)}" aria-label="Open the ${esc(s.info.name)} demo">
          <img src="../../${s.cover.replace(/\.jpg$/,'.webp')}" width="768" height="432" loading="lazy" decoding="async" alt="${esc(s.info.alt)}"></a>
          <h3>${skill(s,end)}</h3><p>${esc(description)}</p>
          <div class="mk-tools">${demo(s,end)}${external(s.source,'GitHub')}</div></section>`;
      }).join('\n')}</div>
    </section>`
  };
}

const projects = {
  ice:()=>({
    slug:'ice-shard-menu', title:['A menu made of','ice'],
    description:'I made a dropdown that grows out of a chipped piece of ice. The trick was getting the light to catch along the broken edge as it moved.',
    art: ice(), action:'Try the atlas demo',
    notes:[
      ['glint','The glint follows the cuts','I lined up two photos of the ice, one at rest and one lit up. A canvas draws the light across the faces closest to your pointer. Move slowly along a corner and you can see a glint run down the cut. The lettering stays still.'],
      ['seam','A quicker way back','I used an SVG mask to reveal the panel a step at a time. It takes 900 milliseconds to grow down. On close, a thin blue seam runs back up in about a third of a second. Underneath it’s a native disclosure with ordinary links, so I can use it from the keyboard and skip the animation with reduced motion.']
    ],
    prompt:'add a Chapters menu to my site using the section links already on the page. Let the background show through the ice. Check the longest label on a phone, then test Tab, Enter, Escape and reduced motion.'
  }),
  pool:s=>({
    slug:'pool-sunlight', title:['Sunlight on the','pool floor'],
    description:'Follow a shaft of sunlight down through the water. It should land on a bright patch of tile. I used one light map in Blender to keep the two together.',
    art:renders(s,'Pool lighting passes',[
      ['Floor','floor','A tiled pool floor covered with irregular patches of light','Look for the short bright curves that fade out across the tiles.'],
      ['Rays','rays','Slanting shafts of sunlight in blue water above a plain pool floor','With the floor light off, you can see where the shafts end.'],
      ['Both','both',s.info.alt,'Switch between the passes and follow one shaft down to the tiles.']
    ],2,true), action:'Open pool demo',
    notes:[
      ['ripples','Where the ripples meet','I sent rays through a few sets of ripples and counted where they landed. Each ripple bends the light a little. Where several work together, the rays bunch up into bright curves. Those patches of concentrated light are called caustics.'],
      ['shafts','One map, two views','For the shafts I read a softer version of that same map along the angle of the sunlight. I check the result small first. I want to see one pool of light and a stretch of quiet water. Then I zoom in to see the fine lines come and go.']
    ],
    prompt:'light a tiled pool in Blender Cycles. Leave one corner in shade. Make the caustics and rays from the same map and show me three views from one camera with the floor light alone, the rays alone and both together.'
  }),
  tap:s=>({
    slug:'polished-chrome', title:['What polished','metal reflects'],
    description:'For the chrome tap on X, the tricky part was controlling the reflection. I used a cylinder and a ring here to show what changes when you add a dark card.',
    art:renders(s,'Polished metal lighting comparison',[
      ['Satin','satin','A steel cylinder and ring with broad, soft highlights','The satin starting point has a roughness of 0.120.'],
      ['Polish','polish-only','Sharper reflections with pale grey across the lower part of the ring','At 0.035 the reflections sharpen. The grey floor fills much of the lower curve.'],
      ['Dark card','controlled',s.info.alt,'Same polish. Look at the dark band inside the ring and around the base.']
    ],2,true), action:'Compare the renders',
    notes:[
      ['roughness','The ring gives it away','I used a plain cylinder and ring for the Blender study. They make it easy to see what changed. I kept the steel, camera and exposure the same and dropped the roughness from 0.120 to 0.035. Check the rim of the cylinder to see the change in sharpness.'],
      ['reflection','Getting the dark band to wrap','I kept the floor and its contact shadows, then angled a dark card into the reflection. A hard edge can leave a little rectangle in the metal. Feathering the card lets the dark band taper as it travels round the ring. I check the base as well, where that same card can swallow the bottom edge.']
    ],
    prompt:'compare two renders of my metal object in Blender. Lower the roughness in the first, then add a soft-edged dark reflection card in the second. Keep the original metal, model, camera and exposure. Show me the base and the full object.'
  }),
  bike:()=>({
    slug:'bmx-trick-analysis', title:['A BMX landing,','wheel by wheel'],
    description:'The front tyre can be pointing down the landing while the back wheel is still coming round. I follow them separately when I’m animating a BMX rider.',
    art:bike(),
    notes:[
      ['rider','I start with the whole jump','I watch the run-up and ride-away at normal speed. Then I step through the take and mark the last tyre off, the top of the jump and the first tyre back on. If the ramp hides contact, I leave that moment open.'],
      ['wheels','When does the turn finish?','I follow one grip to see what the bars are doing, then check the shoulders against the bike. On the way down I draw a line through the front wheel in the direction of travel. In the illustration above, the back wheel is still off that line at contact. Carrying the turn a little further gives the rider time to straighten out.']
    ],
    prompt:'compare my riding clip with my game animation. Mark takeoff, peak bank and landing. Track the shoulders, front tyre and rear axle through the roll-out. Flag anything hidden by the ramp and suggest one change to the pose timing. Leave the game physics alone.'
  }),
  surf:(_,cards,end)=>surfProject(cards,end)
};

function solo(story,s,end) {
  return `<div class="mk-notes">
    ${story.notes.map(([id,title,text])=>`<section id="${id}"><h2>${esc(title)}</h2><p>${esc(text)}</p></section>`).join('\n')}
  </div>
  <section class="mk-try" id="try-it"><div>
    <h2>Try it in your project</h2>
    <div class="mk-tools">${skill(s,end)}${s.branch?external(s.source,'GitHub'):`<a class="mk-link" href="../../install/${end}#${s.id}">Install the skill ${arrow('next')}</a>`}</div>
  </div>${copy('Use $'+s.id+' to '+story.prompt)}</section>`;
}

function stories(cards,end='') {
  const byId=new Map(cards.map(s=>[s.id,s]));
  const articles=[];
  for (const [key,build] of Object.entries(projects)) {
    const post=posts[key], ids=post.skills;
    const members=ids.map(id=>byId.get(id));
    if (members.some(s=>!s)) continue;
    const s=members[0], branch=members.find(c=>c.branch)?.branch || '';
    const story=build(s,members,end);
    const {slug,title,description,art,navigation}=story;
    const action=s.demo
      ? demo(s,end,story.action||'Explore the wave',true)
      : external(s.guide,'Read the guide');
    const body=`<article class="making">
      <div class="mk-top"><a class="mk-link" href="../${end}">${arrow('back')} How I made it</a>
        <div>${branch?'<mark>Branch preview</mark>':''}${members.length>1?'<span>Seven Blender skills</span>':skill(s,end)}</div></div>
      <div class="mk-lead">
        <div class="mk-intro">
          <h1>${esc(title[0])} <em>${esc(title[1])}</em></h1>
          <p>${esc(description)}</p>
          <div class="mk-tools">${action}${external(xURL(post.post),post.breakdown?'Film on X':'Original on X')}
          ${post.breakdown?external(xURL(post.breakdown),'Breakdown on X'):''}</div>
          ${navigation||''}
        </div>
        ${art}
      </div>
      ${story.body || solo(story,s,end)}
    </article>`;
    articles.push({slug,title:title.join(' '),description,alt:s.info.alt,cover:s.cover,body,branch,ids});
  }
  return articles;
}
module.exports={stories};
