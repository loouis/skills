// Ice Shard Menu. A dependency-free enhancement of native controls.
(() => {
  'use strict';
  if (customElements.get('ice-shard')) return;
  const assets = new URL('.', document.currentScript.src);
  const asset = name => new URL(name, assets).href;
  const W = 320, H = 132;
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  const clamp = n => Math.max(0, Math.min(1, n));
  const ease = t => 1 - (1 - clamp(t)) ** 3;
  const distance = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
  const mix = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
  const mesh = {
      vertices: [
        [8.5,35,1],[22.5,20,1.5],[191.5,21,1],[229.5,19,2],[286.5,21,2],
        [311.5,38,1],[311.5,56,-2],[294.5,60,-1],[295.5,71,0],[279.5,78,-2],
        [280.5,93,-1],[261.5,111,-2],[182.5,113,-1],[46.5,112,0],[13.5,103,-1],
        [8.5,86,0],[21.5,43,10],[41.5,30,11.5],[177.5,28,12],[238.5,26,11],
        [282.5,29,10],[299.5,39,6],[285.5,47,9],[276.5,58,6],[277.5,64,7],
        [267.5,74,7],[268.5,87,7.5],[257.5,101,9],[184.5,104,12],[42.5,101,11],
        [28.5,88,10],[22.5,68,9],[97.5,94,15],[117.5,41,18],[176.5,69,21],
        [238.5,57,14]
      ],
      faces: [
        [0,1,17],[0,17,16],[1,2,18],[1,18,17],[2,3,19],[2,19,18],[3,4,20],
        [3,20,19],[4,5,21],[4,21,20],[5,6,22],[5,22,21],[6,7,23],[6,23,22],
        [7,8,24],[7,24,23],[8,9,25],[8,25,24],[9,10,26],[9,26,25],[10,11,27],
        [10,27,26],[11,12,28],[11,28,27],[12,13,29],[12,29,28],[13,14,30],[13,30,29],
        [14,15,31],[14,31,30],[15,0,16],[15,16,31],[29,32,28],[17,32,29],[35,27,28],
        [17,31,16],[30,31,29],[31,17,29],[33,17,18],[33,32,17],[34,35,28],[35,34,18],
        [34,33,18],[32,34,28],[33,34,32],[25,26,27],[35,25,27],[19,35,18],[23,25,35],
        [19,23,35],[20,23,19],[23,24,25],[22,20,21],[20,22,23]
      ],
      ridges: [
        [16,17,18,19,20,21,22,23,24,25,26,27],
        [16,31,30,29,28,27,11],
        [0,1,2,3,4,5,6,7,8,9,10,11]
      ]
  };

  function path(vertices, closed = false) {
    const out = new Path2D();
    out.moveTo(...vertices[0]);
    vertices.slice(1).forEach(p => out.lineTo(...p));
    if (closed) out.closePath();
    return out;
  }

  function prepareCut(mesh) {
    const faces = [];
    function addFace(a,b,c) {
      const ab = b.map((v,i) => v-a[i]), ac = c.map((v,i) => v-a[i]);
      const normal = [ab[1]*ac[2]-ab[2]*ac[1], ab[2]*ac[0]-ab[0]*ac[2], ab[0]*ac[1]-ab[1]*ac[0]];
      if (Math.abs(normal[2]) < .01) return;
      const length = Math.hypot(...normal) * Math.sign(normal[2]);
      faces.push({
        shape: path([a,b,c],true),
        centre: [(a[0]+b[0]+c[0])/3,(a[1]+b[1]+c[1])/3],
        normal: normal.map(n => n/length), angle: Math.atan2(normal[1]/length,normal[0]/length)
      });
    }
    for (const [a,b,c] of mesh.faces) addFace(mesh.vertices[a],mesh.vertices[b],mesh.vertices[c]);
    const ridges = mesh.ridges.map(indices => indices.map(i => mesh.vertices[i]));
    const tracks = ridges.map(points => {
      const lengths = [0];
      points.slice(1).forEach((p,i) => lengths.push(lengths[i]+distance(p,points[i])));
      return {points, lengths, shape:path(points), total:lengths.at(-1)};
    });
    return {faces, tracks};
  }
  function nearestLength(track, contact) {
    let nearest = Infinity, at = 0;
    for (let i = 1; i < track.points.length; i++) {
      const a = track.points[i - 1], b = track.points[i];
      const length = track.lengths[i] - track.lengths[i - 1];
      const t = clamp(((contact[0] - a[0]) * (b[0] - a[0]) + (contact[1] - a[1]) * (b[1] - a[1])) / length ** 2);
      const d = distance(contact, mix(a, b, t));
      if (d < nearest) { nearest = d; at = track.lengths[i - 1] + t * length; }
    }
    return at;
  }

  function lightRidge(ctx, track, pos, radius, strength) {
    const i = Math.max(1, track.lengths.findIndex(n => n >= pos));
    const t = (pos - track.lengths[i - 1]) / (track.lengths[i] - track.lengths[i - 1]);
    const [x, y] = mix(track.points[i - 1], track.points[i], t);
    const light = ctx.createRadialGradient(x, y, 0, x, y, radius);
    light.addColorStop(0, 'rgba(255,255,248,' + strength + ')');
    light.addColorStop(.4, 'rgba(167,244,255,' + strength * .91 + ')');
    light.addColorStop(1, 'rgba(112,214,255,0)');
    ctx.strokeStyle = light;
    ctx.save();
    ctx.lineWidth = 4; ctx.globalAlpha *= .28; ctx.stroke(track.shape);
    ctx.restore();
    ctx.lineWidth = 1.45; ctx.stroke(track.shape);
  }

  function glint(ctx, tracks, point, elapsed) {
    const t = ease(elapsed / 660);
    tracks.forEach((track, n) => {
      const origin = nearestLength(track, point);
      ctx.lineWidth = .8;
      ctx.strokeStyle = n === 0 ? 'rgba(141,223,252,.66)' : 'rgba(207,245,255,.35)';
      ctx.stroke(track.shape);
      if (t < 1) {
        const spread = .85 * (1 - t);
        lightRidge(ctx, track, origin * (1 - t), 38, spread);
        lightRidge(ctx, track, origin + (track.total - origin) * t, 38, spread);
      }
      lightRidge(ctx, track, origin, n === 0 ? 63 : 42, n === 0 ? 1 : .73);
    });
  }


  function lightIce(ctx, faces, point) {
    const lx = (point[0] - W / 2) / (W / 2), ly = (point[1] - H / 2) / (H / 2);
    for (const {shape, normal: [nx, ny, nz], angle, centre} of faces) {
      const near = Math.exp(-distance(centre, point) / 84);
      ctx.save(); ctx.clip(shape);
      const opacity = ctx.globalAlpha;
      ctx.globalAlpha = opacity * .58;
      ctx.translate(point[0] + nx * 16, point[1] + ny * 8);
      ctx.rotate(angle + Math.PI / 2);
      ctx.scale(1, .32 + nz * .19);
      const blue = ctx.createRadialGradient(0,0,0,0,0,82);
      blue.addColorStop(0, 'rgba(202,254,255,.86)');
      blue.addColorStop(.12, 'rgba(56,223,255,.78)');
      blue.addColorStop(.35, 'rgba(0,168,248,.68)');
      blue.addColorStop(.72, 'rgba(0,82,198,.32)');
      blue.addColorStop(1, 'rgba(0,52,147,0)');
      ctx.fillStyle = blue; ctx.fillRect(-83,-83,166,166);
      ctx.restore();
    }
  }


  const cutMesh = prepareCut(mesh);

  function mountTablet(trigger, details, signal) {
    const ambient = trigger.querySelector('img');
    const label = trigger.querySelector('.inscription');
    const canvas = trigger.querySelector('canvas');
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const lit = new Image();
    const mask = ctx.createRadialGradient(0,0,0,0,0,1);
    mask.addColorStop(0, 'rgba(0,0,0,.92)');
    mask.addColorStop(.73, 'rgba(0,0,0,.90)');
    mask.addColorStop(1, 'transparent');
    let hovered = false, keyboard = false, touching = false, active = false;
    let from = 0, changed = 0, entered = 0, frame = 0, timer = 0;
    let point = [W / 2,H / 2], centre = point, radius = [1,1];

    function level(now) {
      if (still.matches) return Number(active);
      return from + (Number(active) - from) * ease((now - changed) / (active ? 140 : 175));
    }
    function paint(now) {
      frame = 0;
      ctx.setTransform(canvas.width/W,0,0,canvas.height/H,0,0);
      ctx.clearRect(0,0,W,H);
      const strength = level(now);
      if (strength > 0 && ambient.naturalWidth) {
        const contact = still.matches ? [W*.47,H*.45] : point;
        ctx.save(); ctx.globalAlpha = strength;
        if (lit.naturalWidth) ctx.drawImage(lit,0,0,W,H);
        lightIce(ctx, cutMesh.faces, contact);
        glint(ctx, cutMesh.tracks, contact, still.matches ? 660 : now-entered);
        ctx.restore();
        ctx.save();
        ctx.globalCompositeOperation = 'destination-out';
        ctx.translate(...centre); ctx.scale(...radius);
        ctx.fillStyle = mask; ctx.fillRect(-1,-1,2,2);
        ctx.restore();
        ctx.save(); ctx.globalCompositeOperation = 'destination-in';
        ctx.drawImage(ambient,0,0,W,H); ctx.restore();
      }
      if (!still.matches && ((active && now-entered<660) || now-changed<175)) schedule();
    }
    function schedule() { if (!frame) frame = requestAnimationFrame(paint); }
    function measure() {
      const box = canvas.getBoundingClientRect(), type = label.getBoundingClientRect();
      if (!box.width || !box.height) return;
      const dpr = Math.min(devicePixelRatio || 1,3);
      canvas.width = Math.round(box.width*dpr); canvas.height = Math.round(box.height*dpr);
      centre = [(type.x+type.width/2-box.x)*W/box.width,(type.y+type.height/2-box.y)*H/box.height];
      radius = [Math.max(1,type.width*.8*W/box.width), Math.max(1,type.height*.98*H/box.height)];
      schedule();
    }
    function sync() {
      const next = !trigger.disabled && Boolean(hovered || keyboard || touching || details?.open);
      if (next !== active) {
        const now = performance.now();
        from = level(now); active = next; changed = now;
        if (active) entered = now;
      }
      schedule();
    }
    function locate(e) {
      const box = canvas.getBoundingClientRect();
      point = [clamp((e.clientX-box.x)/box.width)*W,clamp((e.clientY-box.y)/box.height)*H];
    }
    trigger.addEventListener('pointerenter', e => {
      if (e.pointerType !== 'touch') { hovered = true; locate(e); sync(); }
    }, {signal});
    trigger.addEventListener('pointermove', e => { if (!still.matches) { locate(e); schedule(); } }, {signal});
    trigger.addEventListener('pointerleave', () => { hovered = false; sync(); }, {signal});
    trigger.addEventListener('pointerdown', e => {
      if (!e.isPrimary || e.button !== 0) return;
      clearTimeout(timer); touching = true; keyboard = false; locate(e); sync();
    }, {signal});
    function release(e) {
      if (!touching) return;
      clearTimeout(timer);
      timer = setTimeout(() => { touching = false; sync(); }, e.type==='pointerup' && e.pointerType==='touch' ? 380 : 0);
    }
    window.addEventListener('pointerup', release, {signal});
    window.addEventListener('pointercancel', release, {signal});
    window.addEventListener('blur', () => { hovered = keyboard = touching = false; sync(); }, {signal});
    trigger.addEventListener('focus', () => { keyboard = trigger.matches(':focus-visible'); sync(); }, {signal});
    trigger.addEventListener('blur', () => { keyboard = false; sync(); }, {signal});
    details?.addEventListener('toggle', sync, {signal});
    ambient.addEventListener('load', schedule, {signal});
    lit.addEventListener('load', schedule, {signal});
    still.addEventListener('change', sync, {signal});
    lit.src = asset('ice-lit.webp');
    const layout = new ResizeObserver(measure);
    layout.observe(canvas.parentElement); layout.observe(label);
    signal.addEventListener('abort', () => {
      layout.disconnect(); clearTimeout(timer); cancelAnimationFrame(frame);
    }, {once:true});
    measure(); sync();
  }

  function createPane(list, uid) {
    const template = document.createElement('template');
    template.innerHTML = `
  <div class="ice-leaf">
   <svg class="stepped-glass" viewBox="0 0 300 385" preserveAspectRatio="none" aria-hidden="true" focusable="false">
    <defs>
     <path id="${uid}-glass-perimeter" pathLength="1000" d="M4 15 16 4 82 2 152 4 215 1 277 3 292 16 288 35 298 55 289 82 294 106 285 132 295 161 286 190 296 220 285 246 292 274 282 301 289 325 271 350 257 378 222 369 144 380 37 374 7 352 9 282 3 213 8 154 4 95Z"/>
     <clipPath id="${uid}-glass-outline"><use href="#${uid}-glass-perimeter"/></clipPath>
     <clipPath id="${uid}-glass-growth"><path class="frozen-area" d="M0 0H300V385H0Z"/></clipPath>
     <clipPath id="${uid}-glass-rim"><path d="M277 0H300V385H220L242 358 252 344 269 326 265 302 280 272 271 247 282 222 274 192 285 162 274 134 285 106 275 81 278 60 269 40 278 25 267 12Z"/></clipPath>
     <pattern id="${uid}-glass-cut-face" width="300" height="74" patternUnits="userSpaceOnUse">
      <rect width="300" height="74" fill="#335766"/>
      <image data-image="ice-lit.webp" x="-18" y="-24" width="335" height="122" preserveAspectRatio="none"/>
     </pattern>
     <linearGradient id="${uid}-glass-edge-light" x2="1" y2=".2"><stop stop-color="#578a9d"/><stop offset=".42" stop-color="#d0f1fc"/><stop offset=".64" stop-color="#7199a9"/><stop offset="1" stop-color="#a1dcec"/></linearGradient>
     <path id="${uid}-glass-return-lip"/>
     <linearGradient id="${uid}-glass-return-blue" gradientUnits="userSpaceOnUse" x1="0" x2="300">
      <stop stop-color="#2379ad" stop-opacity=".38"/><stop offset=".15" stop-color="#80dfff"/>
      <stop offset=".38" stop-color="#009fe2" stop-opacity=".70"/><stop offset=".61" stop-color="#4ecbfa"/>
      <stop offset=".73" stop-color="#a0efff"/><stop offset=".85" stop-color="#37b8ef"/>
      <stop offset="1" stop-color="#2379ad" stop-opacity=".48"/>
     </linearGradient>
     <linearGradient id="${uid}-glass-reflection" x2="0" y2="1"><stop stop-color="#80cef2" stop-opacity="0"/><stop offset=".5" stop-color="#a6e1fb" stop-opacity=".55"/><stop offset="1" stop-color="#80cef2" stop-opacity="0"/></linearGradient>
     <linearGradient id="${uid}-glass-split-plane" x1="0" y1="1" x2=".91" y2=".12">
      <stop stop-color="#123141" stop-opacity=".08"/><stop offset=".39" stop-color="#bad9e1" stop-opacity=".29"/>
      <stop offset=".51" stop-color="#284c5b" stop-opacity=".16"/><stop offset=".83" stop-color="#94c5d1" stop-opacity=".47"/>
      <stop offset="1" stop-color="#d3e9ef" stop-opacity=".18"/>
     </linearGradient>
     <g id="${uid}-glass-fissures">
      <path d="M277 12l-11 12-13 5-8 14-16 8-13 18-18 10 15-17 11-17 15-10 10-12 10-2z"/>
      <path d="M247 39l-4 16-8 10-1 14-12 19 8-23 1-13 9-11z"/>
      <path d="M10 108l14 13 3 12 11 16 4 15-9-16-10-11-4-13z"/>
      <path d="M291 251l-12 8-14 2-9 6-24 3-14 7-18 1-21 9 20-12 16-2 15-9 22-3 12-9z"/>
      <path d="M269 258l-9 13-2 12-13 14-8 16 5-18 12-15 2-13z"/>
      <path d="M49 380l15-15 17-4 16-11 19-5 12-10-10 13-18 6-18 12-15 3z"/>
     </g>
     <g id="${uid}-glass-fracture-lips" fill="none">
      <path d="M277 12l-11 12-13 5-8 14-16 8-13 18-18 10m49-40-4 16-8 10-1 14-12 19"/>
      <path d="M10 108l14 13 3 12 11 16 4 15 M291 251l-12 8-14 2-9 6-24 3-14 7-18 1-21 9 M269 258l-9 13-2 12-13 14-8 16"/>
      <path d="M49 380l15-15 17-4 16-11 19-5 12-10"/>
     </g>
     <mask id="${uid}-glass-fissure-grain" maskUnits="userSpaceOnUse" x="0" y="0" width="300" height="385" style="mask-type:luminance">
      <rect width="300" height="385" fill="#999"/>
      <image data-image="ice-lit.webp" width="300" height="385" preserveAspectRatio="xMidYMid slice" opacity=".64"/>
     </mask>
     <!-- These apertures cut through the pane to the live cave. Coordinates are local CSS pixels. -->
     <linearGradient id="${uid}-pit-face" x1="0" y1=".75" x2=".98" y2=".2">
      <stop stop-color="#345565"/><stop offset=".21" stop-color="#b1d2db"/><stop offset=".28" stop-color="#486772"/>
      <stop offset=".51" stop-color="#19323f"/><stop offset=".7" stop-color="#82b1c2"/><stop offset=".77" stop-color="#c0dce2"/>
      <stop offset="1" stop-color="#334e5c"/>
     </linearGradient>
     <linearGradient id="${uid}-pit-lip" x2="1" y2=".14">
      <stop stop-color="#7799aa" stop-opacity=".4"/><stop offset=".2" stop-color="#def4f8"/>
      <stop offset=".38" stop-color="#7198ac" stop-opacity=".55"/><stop offset=".61" stop-color="#92bbc7"/>
      <stop offset=".81" stop-color="#e0f5ff"/><stop offset="1" stop-color="#82a7b8" stop-opacity=".5"/>
     </linearGradient>
     <mask id="${uid}-pit-grain" maskUnits="userSpaceOnUse" x="-43" y="-16" width="86" height="32" style="mask-type:luminance">
      <rect x="-43" y="-16" width="86" height="32" fill="#bbb"/>
      <image data-image="ice-lit.webp" x="-44" y="-18" width="88" height="36" opacity=".58"/>
     </mask>
     <path id="${uid}-melt-pocket-hole" d="M-18 1Q-18-2-14-3L-9-3Q-4-6 2-5L7-4 12-4Q17-3 18 0L15 3 9 4 5 6 0 5-4 6-10 4-14 4Z"/>
     <g id="${uid}-melt-pocket-rim">
      <use href="#${uid}-melt-pocket-hole" fill="none" stroke="#345769" stroke-width="1.4"/>
      <path d="M-18 1Q-18-2-14-3L-9-3Q-4-6 2-5L7-4 12-4 15-3 11-2 6-2 1-3-6-2-10 0-15 0Z" fill="#18323e"/>
      <path d="M-17 1l5 2 7 1 5 2 5-1 5-2 5-1-4 3-5 2-6 1-7-2-5-1z" fill="url(#${uid}-pit-face)"/>
      <path d="M-16 2l4 2 5 .4m5 2 3 .7 5-.8 4-2m3-6 3 1 2 2" fill="none" stroke="url(#${uid}-pit-lip)" stroke-width=".85"/>
      <path d="M-17 0l-4-2-3 .4-4-2m42 5 7-2 3-2" fill="none" stroke="#94becd" stroke-width=".58"/>
     </g>
     <mask id="${uid}-glass-aperture" maskUnits="userSpaceOnUse" x="0" y="0" width="300" height="385" style="mask-type:luminance">
      <rect width="300" height="385" fill="white"/>
      <g class="pit-position"><g class="pit-opening"><use class="pit-hole" href="#${uid}-melt-pocket-hole" fill="black"/></g></g>
     </mask>
     <g id="${uid}-glass-material">
      <use href="#${uid}-glass-perimeter" fill="#0d1a22"/>
      <image data-image="ice-pane.webp" width="300" height="385" preserveAspectRatio="none"/>
      <use href="#${uid}-glass-fissures" transform="translate(2 3)" fill="#031019" opacity=".56"/>
      <use href="#${uid}-glass-fissures" fill="url(#${uid}-glass-cut-face)" opacity=".29"/>
      <use href="#${uid}-glass-fissures" fill="url(#${uid}-glass-split-plane)" mask="url(#${uid}-glass-fissure-grain)"/>
      <use href="#${uid}-glass-fracture-lips" stroke="#b0d9e4" stroke-width=".72" opacity=".47"/>
      <path d="M275 13l-12 7-13 2-12 6m15 2-7 3-2 5m-7 11-4 8-12 12m46 193-10-1-11 4-10 1m22 7-4 6-12 11m-23-13-11-1-15 5 M62 367l3-8 9-9m6 12 16-6" fill="none" stroke="#a5c3d0" stroke-width=".68" opacity=".39"/>
      <path d="M266 23l-6 8-9 5m-12 12-7 10-8 5 M280 258l-13 3-10 5m-15 3-10 1-5 3m27 12-7 8 M79 363l10-4 7-5" fill="none" stroke="#d9edf2" stroke-width=".95" opacity=".52"/>
     </g>
     <mask id="${uid}-glass-bevel" maskUnits="userSpaceOnUse" x="0" y="0" width="300" height="385" style="mask-type:alpha">
      <use href="#${uid}-glass-perimeter" fill="none" stroke="white" stroke-width="9"/>
      <rect width="300" height="385" fill="white" clip-path="url(#${uid}-glass-rim)"/>
      <use href="#${uid}-glass-fracture-lips" stroke="white" stroke-width="1.6" opacity=".62"/>
     </mask>
     <mask id="${uid}-glass-outer-bevel" maskUnits="userSpaceOnUse" x="0" y="0" width="300" height="385" style="mask-type:luminance">
      <use href="#${uid}-glass-perimeter" stroke="white" fill="none" stroke-width="13"/>
      <rect width="300" height="385" fill="#c4c4c4" clip-path="url(#${uid}-glass-rim)"/>
      <use href="#${uid}-glass-perimeter" stroke="#b8b8b8" fill="none" stroke-width="4"/>
     </mask>
     <filter id="${uid}-blue-ice" color-interpolation-filters="sRGB">
      <feComponentTransfer>
       <feFuncR type="linear" slope=".97" intercept="-.035"/>
       <feFuncG type="linear" slope="1.36" intercept=".105"/>
       <feFuncB type="linear" slope="1.54" intercept=".22"/>
      </feComponentTransfer>
     </filter>
     <radialGradient id="${uid}-glass-catch-falloff">
      <stop stop-color="white"/><stop offset=".34" stop-color="white" stop-opacity=".74"/>
      <stop offset=".72" stop-color="white" stop-opacity=".2"/><stop offset="1" stop-color="white" stop-opacity="0"/>
     </radialGradient>
     <mask id="${uid}-glass-bottom-catch" maskUnits="userSpaceOnUse" x="0" y="340" width="300" height="45">
      <g fill="url(#${uid}-glass-catch-falloff)">
       <ellipse cx="147" cy="378" rx="170" ry="27" opacity=".66"/>
       <ellipse cx="206" cy="371" rx="51" ry="14" opacity=".84"/>
       <ellipse cx="42" cy="371" rx="29" ry="11" opacity=".52"/>
      </g>
     </mask>
     <mask id="${uid}-glass-facet-catches" maskUnits="userSpaceOnUse" x="0" y="0" width="300" height="385">
      <g fill="url(#${uid}-glass-catch-falloff)">
       <ellipse cx="270" cy="21" rx="41" ry="26" opacity=".67"/>
       <ellipse cx="9" cy="118" rx="19" ry="21" opacity=".42"/>
       <ellipse cx="286" cy="256" rx="30" ry="20" opacity=".48"/>
       <ellipse cx="170" cy="376" rx="46" ry="17" opacity=".64"/>
       <ellipse class="glass-facet-contact" rx="59" ry="42" opacity="0"/>
      </g>
     </mask>
     <filter id="${uid}-glass-specular" color-interpolation-filters="sRGB">
      <feComponentTransfer>
       <feFuncR type="linear" slope="1.65" intercept=".04"/>
       <feFuncG type="linear" slope="1.78" intercept=".21"/>
       <feFuncB type="linear" slope="1.72" intercept=".32"/>
      </feComponentTransfer>
     </filter>
     <linearGradient id="${uid}-pool-rim-light" x2=".18" y2="1">
      <stop stop-color="#bcedff" stop-opacity=".24"/><stop offset=".56" stop-color="#2379ad" stop-opacity=".12"/>
      <stop offset=".89" stop-color="#009fe2" stop-opacity=".36"/><stop offset="1" stop-color="#a0efff" stop-opacity=".63"/>
     </linearGradient>
     <radialGradient id="${uid}-glass-contact-blue">
      <stop stop-color="#cafeff" stop-opacity=".72"/><stop offset=".14" stop-color="#38dfff" stop-opacity=".66"/>
      <stop offset=".42" stop-color="#00a8f8" stop-opacity=".4"/><stop offset="1" stop-color="#003493" stop-opacity="0"/>
     </radialGradient>
     <linearGradient id="${uid}-glass-ink-tint">
      <stop stop-color="#07121b" stop-opacity="0"/><stop offset=".09" stop-color="#07121b" stop-opacity=".31"/>
      <stop offset=".79" stop-color="#07121b" stop-opacity=".31"/><stop offset=".94" stop-color="#07121b" stop-opacity="0"/>
     </linearGradient>
    </defs>
    <g clip-path="url(#${uid}-glass-outline)">
     <g clip-path="url(#${uid}-glass-growth)">
      <g class="glass-body">
       <use href="#${uid}-glass-material" opacity=".64"/>
       <use href="#${uid}-glass-material" mask="url(#${uid}-glass-bevel)" opacity=".78"/>
       <g class="glass-rim-light" mask="url(#${uid}-glass-outer-bevel)">
        <image data-image="ice-pane.webp" width="300" height="385" preserveAspectRatio="none" filter="url(#${uid}-blue-ice)"/>
        <rect class="edge-wash" width="300" height="385" fill="url(#${uid}-pool-rim-light)"/>
       </g>
       <rect class="glass-reflection" clip-path="url(#${uid}-glass-rim)" width="300" height="62" fill="url(#${uid}-glass-reflection)" opacity="0"/>
       <g class="glass-contact">
        <ellipse class="glass-caustic" rx="66" ry="16" fill="url(#${uid}-glass-contact-blue)" opacity=".38"/>
        <g mask="url(#${uid}-glass-bevel)">
         <g class="glass-contact-ridge">
          <rect class="glass-contact-flare" y="-29" width="300" height="58" fill="url(#${uid}-glass-reflection)"/>
         </g>
        </g>
       </g>
       <g mask="url(#${uid}-glass-facet-catches)">
        <g mask="url(#${uid}-glass-bevel)">
         <image data-image="ice-pane.webp" width="300" height="385" preserveAspectRatio="none" filter="url(#${uid}-glass-specular)"/>
        </g>
        <use href="#${uid}-glass-fissures" fill="url(#${uid}-glass-split-plane)" mask="url(#${uid}-glass-fissure-grain)"/>
        <use href="#${uid}-glass-fracture-lips" fill="none" stroke="#c7f4ff" stroke-width=".86" opacity=".87"/>
       </g>
       <rect width="300" height="385" fill="url(#${uid}-glass-ink-tint)"/>
      </g>
      <g class="glass-bottom-light" mask="url(#${uid}-glass-bottom-catch)">
       <g mask="url(#${uid}-glass-outer-bevel)">
        <image data-image="ice-pane.webp" width="300" height="385" preserveAspectRatio="none" filter="url(#${uid}-blue-ice)"/>
        <rect y="340" width="300" height="45" fill="url(#${uid}-pool-rim-light)"/>
       </g>
      </g>
      <g class="pit-rim" visibility="hidden"><g class="pit-position"><g class="pit-opening"><use class="pit-faces" href="#${uid}-melt-pocket-rim" mask="url(#${uid}-pit-grain)"/></g></g></g>
      <g class="glass-front" fill="none" stroke-linejoin="bevel">
       <path class="glass-section" stroke="url(#${uid}-glass-cut-face)" stroke-width="10"/>
       <path class="glass-edge" stroke="url(#${uid}-glass-edge-light)" stroke-width="2.6"/>
       <g class="glass-return-light">
        <use href="#${uid}-glass-return-lip" stroke="#009fe2" stroke-width="8" opacity=".36"/>
        <use href="#${uid}-glass-return-lip" stroke="url(#${uid}-glass-return-blue)" stroke-width="4.2" opacity=".92"/>
       </g>
       <path class="glass-terrace" stroke="#86bacb" stroke-opacity=".52" stroke-width="1.2"/>
      </g>
     </g>
    </g>
   </svg>
  </div>
  `;
    const leaf = template.content.firstElementChild;
    for (const image of leaf.querySelectorAll('image[data-image]')) {
      image.setAttribute('href', asset(image.dataset.image));
    }
    leaf.append(list);
    return leaf;
  }

  // A connected crystal face grows down from the underside of the tablet.
  function mountSteppedGlass(details, uid, signal) {
    const pane = details.querySelector('.ice-leaf');
    const ice = pane.querySelector('.stepped-glass');
    const list = pane.querySelector('ul');
    const links = Array.from(list.querySelectorAll('a'));
    const area = pane.querySelector('.frozen-area');
    const front = pane.querySelector('.glass-front');
    const section = front.querySelector('.glass-section');
    const edge = front.querySelector('.glass-edge');
    const terrace = front.querySelector('.glass-terrace');
    const returnLip = ice.querySelector(`#${uid}-glass-return-lip`);
    const reflection = pane.querySelector('.glass-reflection');
    const highContrast = matchMedia('(forced-colors: active)');
    const width = 300, height = 385, spacing = 2;
    const growthMs = 900, glintMs = 280;
    const clamp = value => Math.max(0, Math.min(1, value));
    const fullPane = `M0 0H${width}V${height}H0Z`;
    let columns;
    let frame = 0;
    const contact = pane.querySelector('.glass-contact');
    const caustic = contact.querySelector('.glass-caustic');
    const facetContact = pane.querySelector('.glass-facet-contact');
    const ridge = contact.querySelector('.glass-contact-ridge');
    const flare = contact.querySelector('.glass-contact-flare');
    const inscription = details.querySelector('.inscription');
    const glass = pane.querySelector('.glass-body');
    const rim = pane.querySelector('.pit-rim');
    const positions = pane.querySelectorAll('.pit-position');
    const openings = pane.querySelectorAll('.pit-opening');
    const textRange = document.createRange();
    const closeMs = 310;
    let growthTime = 0, labels = [];

    function alignList() {
      if (!details.open) return;
      const trigger = details.getBoundingClientRect();
      const width = pane.offsetWidth;
      const preferred = trigger.left + (trigger.width - width) / 2;
      const left = Math.max(4, Math.min(preferred, document.documentElement.clientWidth - width - 4));
      pane.style.left = (left - trigger.left) + 'px';
      pane.style.setProperty('--ice-inset', (inscription.getBoundingClientRect().left - left) + 'px');
    }

    function positionPit(link, box) {
      textRange.selectNodeContents(link);
      const text = textRange.getBoundingClientRect();
      const scaleX = width / box.width, scaleY = height / box.height;
      const x = (text.left + text.width / 2 - box.left) * scaleX;
      const y = (text.bottom + 5.5 - box.top) * scaleY;
      for (const group of positions) {
        group.setAttribute('transform', `translate(${x} ${y}) scale(${scaleX} ${scaleY})`);
      }
    }

    function openPit(link, box) {
      positionPit(link, box);
      glass.setAttribute('mask', `url(#${uid}-glass-aperture)`);
      rim.setAttribute('visibility', 'visible');
      for (const part of openings) {
        for (const running of part.getAnimations()) running.cancel();
        if (!still.matches) {
          part.animate([{transform:'scale(.05,.16)'}, {transform:'scale(1)'}],
            {duration:235, easing:'cubic-bezier(.18,.72,.22,1)'});
        }
      }
    }
    let activeLink = null, flareAnimation = null;

    function lightFacets(x, y) {
      facetContact.setAttribute('cx', x);
      facetContact.setAttribute('cy', y);
      // Shallow cuts at the rim return more light than the thick centre behind the type.
      const depth = Math.min(x, width - x, y, height - y);
      facetContact.setAttribute('opacity', 1 - .93 * clamp((depth - 15) / 38));
    }

    function clearContact() {
      activeLink = null;
      facetContact.setAttribute('opacity', '0');
      glass.removeAttribute('mask');
      rim.setAttribute('visibility', 'hidden');
      contact.classList.remove('is-lit');
      flareAnimation?.cancel();
      flareAnimation = null;
    }

    function lightLink(link, point, box) {
      if (!link || !details.open || highContrast.matches) { clearContact(); return; }
      const changed = activeLink !== link;
      if (!changed && still.matches && point) return;
      box ??= ice.getBoundingClientRect();
      const row = link.getBoundingClientRect();
      const usePointer = point && !still.matches;
      const x = usePointer ? point.x : width * clamp((row.left + row.width * .56 - box.left) / box.width);
      const y = usePointer ? point.y : height * clamp((row.top + row.height * .52 - box.top) / box.height);
      // A soft pool reflection sits below the type. The harder glint stays on the cut faces.
      caustic.setAttribute('transform', `translate(${x} ${y + 7}) rotate(${(x / width - .5) * 14})`);
      ridge.setAttribute('transform', `translate(0 ${y})`);
      if (!point) lightFacets(width * .94, y);
      if (changed) openPit(link, box);
      contact.classList.add('is-lit');
      activeLink = link;
      if (changed && !still.matches) {
        flareAnimation?.cancel();
        flareAnimation = flare.animate([
          {transform: 'scaleY(.24)'}, {transform: 'scaleY(1.55)', offset: .58}, {transform: 'scaleY(1)'}
        ], {duration: 510, easing: 'ease-out'});
      }
    }

    function followPointer(event) {
      if (!details.open || highContrast.matches) return;
      const box = ice.getBoundingClientRect();
      const point = {
        x: width * clamp((event.clientX - box.left) / box.width),
        y: height * clamp((event.clientY - box.top) / box.height)
      };
      const link = event.target.closest('a');
      if (link) lightLink(link, point, box);
      else if (activeLink) clearContact();
      // Even the bare corners refract the pointer light.
      lightFacets(point.x, point.y);
    }
    function followFocus() {
      lightLink(list.querySelector('a:focus-visible'));
    }
    pane.addEventListener('pointerenter', followPointer, {signal});
    pane.addEventListener('pointermove', followPointer, {signal});
    pane.addEventListener('pointerdown', followPointer, {signal});
    pane.addEventListener('pointerleave', followFocus, {signal});
    pane.addEventListener('pointercancel', clearContact, {signal});
    list.addEventListener('focusin', followFocus, {signal});
    list.addEventListener('focusout', clearContact, {signal});
    list.addEventListener('scroll', clearContact, {passive:true, signal});
    window.addEventListener('blur', clearContact, {signal});

    const layoutObserver = new ResizeObserver(() => {
      alignList();
      if (activeLink) positionPit(activeLink, ice.getBoundingClientRect());
    });
    for (const element of [inscription, details.querySelector('summary'), pane]) layoutObserver.observe(element);

    function facetTime(x, y, seedX, seedY, span, depth, tilt) {
      const dx = Math.abs(x - seedX - tilt * (y - seedY)) / span;
      const dy = Math.abs(y - seedY) / depth;
      return Math.max(.94 * dx, .47 * dx + .84 * dy, .99 * dy);
    }

    function makeGrowthField() {
      const first = (x, y) => facetTime(x, y, 218, 0, 282, 270, -.15);
      // Each new face starts after the first ice reaches its seed.
      const joinSecond = first(132, 77) + .017;
      const second = (x, y) => joinSecond + facetTime(x, y, 132, 77, 190, 358, .10);
      const joinThird = Math.min(first(200, 157), second(200, 157)) + .017;
      const grid = [];
      let end = 0;
      for (let x = 0; x <= width; x += spacing) {
        const times = new Float32Array(Math.ceil(height / spacing) + 1);
        let reached = 0;
        for (let row = 0; row < times.length; row++) {
          const y = Math.min(height, row * spacing);
          const earliest = Math.min(first(x, y), second(x, y),
            joinThird + facetTime(x, y, 200, 157, 226, 332, -.07));
          const band = (y / 52 + x / 91) % 1;
          const ledge = (clamp((band - .73) / .22) - band) * .075 * clamp(y / 52);
          // A terrace can project sideways, but it must stay attached above.
          reached = Math.max(reached, earliest + ledge);
          // Finite downward speed keeps a newly wetted column from appearing at full depth.
          times[row] = reached + .0008 * y;
        }
        end = Math.max(end, times[times.length - 1]);
        grid.push(times);
      }
      for (const times of grid) {
        for (let row = 0; row < times.length; row++) times[row] /= end;
      }
      return grid;
    }

    function frozenDepth(times, progress) {
      if (progress <= times[0]) return 0;
      if (progress >= times[times.length - 1]) return height;
      let low = 0, high = times.length - 1;
      while (high - low > 1) {
        const middle = (low + high) >> 1;
        if (times[middle] <= progress) low = middle;
        else high = middle;
      }
      const fraction = (progress - times[low]) / (times[high] - times[low]);
      return Math.min(height, (low + fraction) * spacing);
    }

    function contour(progress) {
      const points = [];
      let firstX = 0, lastX = 0;
      for (let i = 0; i < columns.length; i++) {
        const depth = frozenDepth(columns[i], progress);
        if (depth <= 0) continue;
        lastX = i * spacing;
        if (!points.length) firstX = lastX;
        points.push(`${lastX},${Math.round(depth * 10) / 10}`);
      }
      // Only the exposed lip carries pool light. The side walls still bound the ice face.
      const lip = points.join('L');
      const line = lip ? `M${firstX},0L${lip}L${lastX},0` : '';
      return {line, fill: line ? line + 'Z' : '', lip: lip ? 'M' + lip : ''};
    }

    function labelTimes() {
      const box = ice.getBoundingClientRect();
      const range = document.createRange();
      return links.map(link => {
        range.selectNodeContents(link);
        const text = range.getBoundingClientRect();
        const row = Math.min(columns[0].length - 1, Math.ceil(clamp((text.bottom - box.top) / box.height) * height / spacing));
        const first = Math.floor(clamp((text.left - box.left) / box.width) * width / spacing);
        const last = Math.ceil(clamp((text.right - box.left) / box.width) * width / spacing);
        let time = 0;
        for (let i = first; i <= last; i++) time = Math.max(time, columns[i][row]);
        return time;
      });
    }

    function setFront(path, trail, strength) {
      area.setAttribute('d', path.fill);
      section.setAttribute('d', path.line);
      edge.setAttribute('d', path.line);
      terrace.setAttribute('d', trail);
      returnLip.setAttribute('d', details.open ? '' : (path.lip || ''));
      front.setAttribute('opacity', strength);
    }

    function drawGrowth(elapsed) {
      growthTime = elapsed;
      const progress = clamp(elapsed / growthMs);
      if (progress < 1) {
        setFront(contour(progress), contour(progress - .037).line, clamp((1 - progress) / .07));
      } else {
        area.setAttribute('d', fullPane);
        front.setAttribute('opacity', '0');
      }
      links.forEach((link, i) => {
        const opacity = clamp((elapsed / growthMs - labels[i]) / .065);
        link.style.opacity = opacity;
        link.style.pointerEvents = opacity === 1 ? '' : 'none';
      });
      const light = details.open ? clamp((elapsed - growthMs) / glintMs) : 0;
      reflection.setAttribute('y', -62 + (height + 62) * light);
      reflection.setAttribute('opacity', Math.sin(Math.PI * light));
    }

    function settle() {
      cancelAnimationFrame(frame);
      frame = 0;
      growthTime = details.open ? growthMs + glintMs : 0;
      returnLip.removeAttribute('d');
      details.toggleAttribute('data-glass-open', details.open);
      pane.inert = !details.open;
      area.setAttribute('d', fullPane);
      front.setAttribute('opacity', '0');
      reflection.setAttribute('opacity', '0');
      for (const link of links) {
        link.style.removeProperty('opacity');
        link.style.removeProperty('pointer-events');
      }
    }

    function animate(from, to, duration, paint) {
      if (duration <= 1) { settle(); return; }
      const start = performance.now();
      function tick(now) {
        const t = clamp((now - start) / duration);
        paint(from + (to - from) * t);
        if (t < 1) frame = requestAnimationFrame(tick);
        else settle();
      }
      tick(start);
    }

    function onToggle() {
      cancelAnimationFrame(frame);
      frame = 0;
      clearContact();
      const visible = details.hasAttribute('data-glass-open');
      pane.inert = !details.open;
      if (details.open) {
        details.setAttribute('data-glass-open', '');
        alignList();
        if (!visible) list.scrollTop = 0;
        if (list.contains(document.activeElement)) {
          settle();
          followFocus();
          return;
        }
      } else if (!visible) {
        settle();
        return;
      }
      if (still.matches || highContrast.matches) { settle(); return; }

      columns ??= makeGrowthField();
      labels = labelTimes();
      const end = details.open ? growthMs + glintMs : 0;
      // Skip the opening glint on the way back. Allow the last inscription to fade first.
      const from = details.open ? growthTime : Math.min(growthTime, growthMs * 1.065);
      const duration = details.open ? end - from : closeMs * from / (growthMs * 1.065);
      animate(from, end, duration, drawGrowth);
    }

    details.setAttribute('data-glass-motion', '');
    // Native disclosure and navigation take effect immediately, while the inert ice can still be painted.
    const toggles = new MutationObserver(onToggle);
    toggles.observe(details, {attributes:true, attributeFilter:['open']});
    const finishIfMoving = () => { if (frame) settle(); };
    list.addEventListener('focusin', finishIfMoving, {signal});
    list.addEventListener('scroll', () => { if (list.scrollTop) finishIfMoving(); }, {passive:true, signal});
    window.addEventListener('resize', () => { alignList(); finishIfMoving(); }, {signal});
    const onPreferenceChange = () => {
      clearContact();
      if (still.matches || highContrast.matches) finishIfMoving();
    };
    still.addEventListener('change', onPreferenceChange, {signal});
    highContrast.addEventListener('change', onPreferenceChange, {signal});
    signal.addEventListener('abort', () => {
      cancelAnimationFrame(frame);
      toggles.disconnect();
      layoutObserver.disconnect();
      clearContact();
      for (const link of links) {
        link.style.removeProperty('opacity');
        link.style.removeProperty('pointer-events');
      }
      details.removeAttribute('data-glass-open');
      details.removeAttribute('data-glass-motion');
    }, {once:true});
    if (details.open) onToggle();
  }

  let serial = 0;
  class IceShard extends HTMLElement {
    connectedCallback() {
      if (this.controller) return;
      this.controller = new AbortController();
      const {signal} = this.controller;
      const start = () => {
        if (signal.aborted || this.hasAttribute('data-ice-ready')) return;
        const details = this.querySelector(':scope > details');
        const trigger = details?.querySelector(':scope > summary') || this.querySelector(':scope > a, :scope > button');
        const list = details?.querySelector(':scope > ul');
        if (!trigger || !trigger.childNodes.length || (details && !list?.querySelector('a'))) return;
        waiting.disconnect();

        const cut = document.createElement('span');
        cut.className = 'cut';
        cut.innerHTML = '<img alt="" width="960" height="396"><span class="ice-tint" aria-hidden="true"></span><canvas aria-hidden="true"></canvas><span class="inscription"></span>';
        cut.querySelector('img').src = asset('ice-rest.webp');
        const label = cut.querySelector('.inscription');
        label.append(...trigger.childNodes);
        trigger.append(cut);
        this.setAttribute('data-ice-ready','');
        if (details) {
          const uid = 'ice-shard-' + (++serial);
          const anchor = document.createComment('ice menu links');
          list.before(anchor);
          const pane = createPane(list, uid);
          details.append(pane);
          mountSteppedGlass(details, uid, signal);
          document.addEventListener('click', e => {
            if (details.open && (!details.contains(e.target) || e.target.closest('a')?.closest('ul') === list)) details.open = false;
          }, {signal});
          details.addEventListener('keydown', e => {
            if (e.key === 'Escape' && details.open) { details.open = false; trigger.focus(); }
          }, {signal});
          details.addEventListener('focusout', e => {
            if (e.relatedTarget && !details.contains(e.relatedTarget)) details.open = false;
          }, {signal});
          signal.addEventListener('abort', () => { anchor.replaceWith(list); pane.remove(); }, {once:true});
        }
        mountTablet(trigger, details, signal);
        signal.addEventListener('abort', () => {
          cut.replaceWith(...label.childNodes);
          this.removeAttribute('data-ice-ready');
        }, {once:true});
      };
      const waiting = new MutationObserver(start);
      waiting.observe(this, {childList:true, subtree:true});
      signal.addEventListener('abort', () => waiting.disconnect(), {once:true});
      start();
    }
    disconnectedCallback() { this.controller?.abort(); this.controller = null; }
  }
  customElements.define('ice-shard', IceShard);

})();
