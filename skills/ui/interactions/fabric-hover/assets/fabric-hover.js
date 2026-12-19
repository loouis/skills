/* Fabric Hover · one shared membrane for a row of real images and films. */
(function () {
"use strict";

// One damped sheet spans a project, including the gaps between screens.
// Integrate at 120 Hz so the folds travel at the same rate on different displays.
const STEP = 1 / 120;
const CELL = 15;

const fabrics = ["original", "silk", "canvas", "pleats", "flag"];

// Keep small type at display density on a laptop, with a fixed upper
// bound on texture and framebuffer work for very wide or tall rows.
function fabricScale(width, height, dpr) {
  return Math.min(dpr, 2, 4096 / Math.max(width, height), Math.sqrt(3_500_000 / (width * height)));
}

// On fast displays four 30 fps films can all arrive on the same tick.
// Share that burst across two draws. Always service a waiting film next.
function deferFilmUpdate(dt, uploads, waiting) {
  return !waiting && dt < 1 / 80 && uploads >= 2;
}

// Warp and weft transmit tension separately. Retention is the proportion of
// momentum carried into the next step. The return spring flattens the print.
const response = {
  original: { across: .19, down: .19, retain: .938, spring: .011 },
  silk:     { across: .22, down: .17, retain: .953, spring: .016 },
  canvas:   { across: .30, down: .30, retain: .872, spring: .009 },
  pleats:   { across: .06, down: .32, retain: .935, spring: .009 },
  flag:     { across: .41, down: .15, retain: .959, spring: .004 },
};

function membrane(width, height, fabric) {
  const cols = Math.ceil(width / CELL) + 3, rows = Math.ceil(height / CELL) + 3;
  const depth = new Float32Array(cols * rows);
  const velocity = new Float32Array(depth.length);
  const { across, down, retain, spring } = response[fabric];
  const radius = Math.min(100, width * .055);
  // Step to the nearest 120 Hz tick. At 120 Hz rounded timestamps can
  // alternate between 8.3 and 8.4 ms. Flooring would repeat a frame and
  // then take two steps even when the display delivered both on time.
  let carry = STEP / 2;

  // Force depends on distance from the hand, measured in brush radii.
  function wind(dx, dy, speed, vx, vy) {
    const r2 = dx * dx + dy * dy;
    const drag = dx * vx + dy * vy;
    switch (fabric) {
      case "original":
        return r2 > 9 ? 0 : (.18 + .32 * speed + .95 * drag) * Math.exp(-r2);
      case "silk": {
        // A narrow leading ridge and a smaller, trailing fold on reversal.
        if (r2 > 9) return 0;
        const along = drag / Math.max(.1, speed);
        return Math.exp(-1.7 * r2) * (.28 + speed * (1.1 * Math.cos(4 * along) + .95 * Math.sin(4 * along)));
      }
      case "canvas":
        // Distribute the load over the whole palm.
        return r2 > 25 ? 0 : (.23 + .22 * speed + .27 * drag) * Math.exp(-.42 * r2);
      case "pleats": {
        // The hanging folds bunch against the hand. Offset the hem as it
        // follows so the pleats lean in the direction of travel.
        const fold = dx + dy * .23 * vx;
        const envelope = .16 * fold * fold + .055 * dy * dy;
        return envelope > 6 ? 0 : (.5 + .8 * speed) * Math.sin(3.15 * fold) * Math.exp(-envelope);
      }
      case "flag": {
        // A broad gust transmits most of its energy along the row.
        const gust = dx * dx + .21 * dy * dy;
        return gust > 9 ? 0 : (.14 + .32 * speed + .74 * vx * dx + .36 * vy * dy) * Math.exp(-gust);
      }
    }
  }

  function step(dt, brush) {
    carry += dt;
    const { x, y, vx, vy, pressure } = brush;
    const speed = Math.hypot(vx, vy);
    while (carry >= STEP) {
      carry -= STEP;
      for (let row = 1; row < rows - 1; row++) {
        const dy = ((row - 1) * CELL - y) / radius;
        for (let col = 1; col < cols - 1; col++) {
          const i = row * cols + col;
          const dx = ((col - 1) * CELL - x) / radius;
          const horizontal = depth[i - 1] + depth[i + 1] - 2 * depth[i];
          const vertical = depth[i - cols] + depth[i + cols] - 2 * depth[i];
          velocity[i] = retain * velocity[i] + across * horizontal + down * vertical
            - spring * depth[i] + pressure * wind(dx, dy, speed, vx, vy);
        }
      }
      for (let i = 0; i < depth.length; i++) depth[i] += velocity[i];
    }
  }

  // A ripple briefly passes through flat on its way to another crest.
  // Check momentum too, so only imperceptible motion can stop the renderer.
  function settled() {
    for (let i = 0; i < depth.length; i++) {
      if (Math.abs(depth[i]) > .25 || Math.abs(velocity[i]) > .025) return false;
    }
    return true;
  }
  return { step, depth, cols, rows, settled };
}

// At .87 the last piece has passed .85 in the shader, even with its .09 delay.
const HANDOFF = .87;

// A single clock for the entire row. A picked piece catches first. Nearby
// pieces follow within 70ms, leaving time for the last hem to lie flat.
function pullTime(progress, distance) {
  const delay = Math.min(3, Math.abs(distance)) * .03;
  return Math.max(0, Math.min(1, (progress - delay) / (1 - delay)));
}

// At .85 the whole print lies flat in the gallery. Wind the ridge back
// from there and finish at the grid before exposing the live thumbnails.
function returnTime(progress, distance) {
  return .85 * (1 - pullTime(progress / HANDOFF, distance));
}

// Stop submitting a trailing print once even its upper edge is past the
// viewport. Allow a full tile of slack for tilt and 6% for the crest.
// Past halfway, smoothstep advances at least as far as linear travel.
function pullExit(box, page, height) {
  const edge = height + .06 * Math.max(box.height, page.height);
  if (page.top <= edge) return 1;
  const start = box.top - Math.max(box.height, box.width);
  return .135 + .64 * Math.max(.5, (edge - start) / (page.top - start));
}

// The panel is still in the original membrane's coordinates for sampling.
// Carry its actual tilted pose and folds forward, then pull each vertex to
// the corresponding point of the real gallery frame, in viewport pixels.
const pullShader = `
uniform vec2 sheetOrigin;
uniform vec4 destination;
uniform float pullTime;
void pullIntoGallery(vec2 start) {
  vec2 delta = destination.xy + .5 * destination.zw
             - (sheetOrigin + panel.xy + .5 * panel.zw);
  float distancePx = length(delta);
  vec2 dir = distancePx > 1. ? delta / distancePx : vec2(1., 0.);
  vec2 across = vec2(-dir.y, dir.x);
  vec2 extent = abs(dir) * panel.zw;
  float span = max(1., extent.x + extent.y);
  float behind = .5 - dot((uv - .5) * panel.zw, dir) / span;
  // Bound the stretch on pieces headed several screens down the gallery.
  float lag = min(.135, .18 * span / max(distancePx, 1.));
  float t = smoothstep(0., .64, pullTime - lag * behind);
  vec2 dimensions = mix(panel.zw, destination.zw, t);
  vec2 p = mix(start + sheetOrigin, destination.xy + uv * destination.zw, t);

  // A ridge travels from the pulled edge to the trailing hem. Bow its
  // crest across the grain and use its spatial derivative for the light.
  float side = dot(uv - .5, across);
  float phase = 9. * behind - 10. * pullTime + 2.4 * side * side;
  float amp = smoothstep(0., .24, pullTime) * (1. - smoothstep(.32, .85, pullTime));
  amp *= .075 * min(dimensions.x, dimensions.y);
  float rise = amp * (sin(phase) + .18 * sin(2. * phase + .7));
  float gradient = amp * (cos(phase) + .36 * cos(2. * phase + .7));
  slope = slope * (1. - t) + gradient *
    (-9. * dir * panel.zw / span + 4.8 * side * across) / max(dimensions, vec2(1.));
  p += rise * ((uv - .5) * .45 + vec2(.11, -.45));
  gl_Position = vec4(p / size * vec2(2., -2.) + vec2(-1., 1.), 0., 1.);
}
`;

const BORDER = 18;
const COLUMNS = 64, ROWS = 48;

// Rotate each image about the axis perpendicular to its pointer direction.
// Ease through the pivot and pull back slightly to keep the near corners
// clear of the title rule and neighbouring cards at full tilt.
function facePointer(box, span, dx, dy, turn) {
  const radius = Math.hypot(dx, dy);
  const amount = turn * radius / Math.hypot(radius, span * .16);
  const view = new DOMMatrix();
  view.m34 = -1 / Math.max(660, Math.max(box.width, box.height) * 2.8);
  return view.rotateAxisAngleSelf(-dy, dx, 0, 18 * amount).scaleSelf(1 - .026 * amount ** 2);
}

const materials = `
uniform int weave;
const int SILK = ${fabrics.indexOf("silk")};
const int CANVAS = ${fabrics.indexOf("canvas")};
const int PLEATS = ${fabrics.indexOf("pleats")};
const int FLAG = ${fabrics.indexOf("flag")};`;

// The top edge takes less of the wind. Local slope turns each fold towards
// or away from a broad light to the upper left. The print stays on the mesh.
const vertex = `#version 300 es
uniform sampler2D sheet;
uniform vec2 size;
uniform vec4 panel;
uniform mat4 pose;
uniform bool pinEdges;
${materials}
out vec2 uv;
out vec2 slope;
const int cols = ${COLUMNS};
const int rows = ${ROWS};
${pullShader}
float heightAt(vec2 p) {
  vec2 cell = p / ${CELL}.0 + 1.5;
  return texture(sheet, cell / vec2(textureSize(sheet, 0))).r;
}
void main() {
  uv = vec2(gl_VertexID % (cols + 1), gl_VertexID / (cols + 1)) / vec2(cols, rows);
  vec2 p = panel.xy + uv * panel.zw;
  float freeEdge = .17 + .83 * sin(uv.y * 1.57);
  float z = heightAt(p) * freeEdge;
  vec2 dx = vec2(10.,0.);
  slope = freeEdge * vec2(heightAt(p+dx)-heightAt(p-dx), heightAt(p+dx.yx)-heightAt(p-dx.yx)) / 20.;
  vec2 offset = z * vec2(.19,-.39) - 3. * slope;
  if (weave == SILK) {
    // Let the light cloth curl almost all the way up to the top edge.
    float loose = .48 + .52 * sin(uv.y * 1.57);
    slope *= loose / freeEdge;
    offset = vec2(.14,-.43) * loose * 30. * tanh(heightAt(p) / 30.) - 2.2 * slope;
  } else if (weave == CANVAS) {
    // A framed print stays taut along all four rails.
    vec2 tension = 4. * uv * (1. - uv);
    slope *= tension.x * tension.y / freeEdge;
    offset = (.3 * (uv - .5) + vec2(.19, -.39)) * heightAt(p) * tension.x * tension.y;
  } else if (weave == PLEATS) {
    // Gather at the rail and let the hem move more freely.
    float drop = smoothstep(0., .9, uv.y);
    slope *= drop / freeEdge;
    offset = vec2(.14,-.38) * drop * 33. * tanh(heightAt(p) / 33.) - 1.3 * slope;
  } else if (weave == FLAG) {
    // Each piece is tied along its left edge and free on the other three.
    float fly = sin(uv.x * 1.57);
    slope *= fly / freeEdge;
    offset = vec2(-.12,-.51) * fly * 30. * tanh(heightAt(p) / 30.) - 2. * slope;
  }
  // The flat grid can ripple inside the print without shifting
  // its margins or exposing the neighbouring gutter.
  if (pinEdges) {
    vec2 edge = min(uv, 1. - uv) * panel.zw;
    float weight = smoothstep(0., min(24., .14 * min(panel.z, panel.w)), min(edge.x, edge.y));
    offset = clamp(offset * weight, -edge, edge);
    slope *= weight;
  }
  // Bend in cloth space first. Pivot the entire rippling print around
  // its centre, keeping w so the texture follows the perspective.
  vec2 centre = panel.xy + panel.zw * .5;
  vec4 point = pose * vec4(p + offset - centre, 0., 1.);
  vec2 pixel = point.xy + centre * point.w;
  if (pullTime >= 0.) {
    pullIntoGallery(pixel / point.w);
    return;
  }
  gl_Position = vec4(pixel / size * vec2(2.,-2.) + vec2(-point.w,point.w), 0., point.w);
}`;
const fragment = `#version 300 es
precision highp float;
precision highp int;
${materials}
in vec2 uv;
in vec2 slope;
uniform sampler2D artwork;
out vec4 pixel;
void main() {
  // Live films may be several times wider than their cards. Average the
  // pixel footprint there without generating mipmaps on every video frame.
  vec2 footprint = fwidth(uv);
  vec2 samples = footprint * vec2(textureSize(artwork, 0));
  vec4 base;
  if (max(samples.x, samples.y) > 1.5) {
    vec2 a = .25 * footprint;
    vec2 b = vec2(a.x, -a.y);
    base = .25 * (textureLod(artwork, uv+a, 0.) + textureLod(artwork, uv-a, 0.)
                + textureLod(artwork, uv+b, 0.) + textureLod(artwork, uv-b, 0.));
  } else {
    base = textureLod(artwork, uv, 0.);
  }
  vec3 normal = normalize(vec3(-slope, 1.));
  float light = dot(normal, normalize(vec3(-.86,-.46,.5))) - .456;
  float sheen = max(0., light) * .34;
  if (weave == SILK) {
    // A narrow satin highlight travels along the crest. Flat areas stay clear.
    float glint = pow(max(0., dot(normal, normalize(vec3(-.46,-.13,1.)))), 36.);
    sheen += .24 * glint * smoothstep(.05,.32,length(slope));
  }
  if (weave == PLEATS) sheen *= .72;
  pixel = vec4(mix(base.rgb * (1. + .51 * min(0.,light)), vec3(1.), sheen), base.a);
}`;

// A still is rasterised once, at the effective density of its tile.
// Match CSS percentages (including off-centre crops) and pixel offsets.
function stillFrame(image, box, scale) {
  const copy = document.createElement("canvas");
  copy.width = Math.max(1, Math.round(box.width * scale));
  copy.height = Math.max(1, Math.round(box.height * scale));
  const ctx = copy.getContext("2d");
  const style = getComputedStyle(image);
  const left = parseFloat(style.paddingLeft), top = parseFloat(style.paddingTop);
  const width = box.width - left - parseFloat(style.paddingRight);
  const height = box.height - top - parseFloat(style.paddingBottom);
  const sx = width / image.naturalWidth, sy = height / image.naturalHeight;
  const ratio = style.objectFit === "cover" ? Math.max(sx, sy)
    : style.objectFit === "contain" ? Math.min(sx, sy)
    : style.objectFit === "scale-down" ? Math.min(1, sx, sy) : 1;
  const w = style.objectFit === "fill" ? width : image.naturalWidth * ratio;
  const h = style.objectFit === "fill" ? height : image.naturalHeight * ratio;
  const [x, y] = style.objectPosition.split(" ");
  const offset = (s, gap) => s.endsWith("%") ? gap * parseFloat(s) / 100
    : s.endsWith("px") ? parseFloat(s) : gap / 2;
  ctx.scale(copy.width / box.width, copy.height / box.height);
  ctx.imageSmoothingQuality = "high";
  ctx.fillStyle = style.backgroundColor;
  ctx.fillRect(0, 0, box.width, box.height);
  ctx.beginPath();
  ctx.rect(left, top, width, height);
  ctx.clip();
  ctx.drawImage(image, left + offset(x, width - w), top + offset(y, height - h), w, h);
  return copy;
}

const visible = box => box.bottom > 0 && box.top < innerHeight && box.right > 0 && box.left < innerWidth;
function renderer(lost) {
  const identity = new DOMMatrix().toFloat32Array();
  const canvas = document.createElement("canvas");
  const context = canvas.getContext("webgl2", { alpha: true, antialias: true, depth: false });
  if (!context) return;
  const gl = context;
  canvas.className = "fabric-mesh";
  canvas.setAttribute("aria-hidden", "true");
  canvas.addEventListener("webglcontextlost", lost, { once: true });
  const program = gl.createProgram();
  for (const [type, source] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]]) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    gl.attachShader(program, shader);
    gl.deleteShader(shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    gl.deleteProgram(program);
    return;
  }
  gl.useProgram(program);
  const maxTexture = gl.getParameter(gl.MAX_TEXTURE_SIZE);
  // The grid never changes. Share each displaced vertex between all the
  // neighbouring triangles, including the five height samples for lighting.
  const indices = new Uint16Array(COLUMNS * ROWS * 6);
  for (let y = 0, i = 0; y < ROWS; y++) {
    for (let x = 0; x < COLUMNS; x++) {
      const a = y * (COLUMNS + 1) + x, b = a + COLUMNS + 1;
      indices[i++] = a; indices[i++] = a + 1; indices[i++] = b;
      indices[i++] = a + 1; indices[i++] = b + 1; indices[i++] = b;
    }
  }
  const triangles = gl.createBuffer();
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, triangles);
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, indices, gl.STATIC_DRAW);
  const panel = gl.getUniformLocation(program, "panel");
  const sheetOrigin = gl.getUniformLocation(program, "sheetOrigin");
  const destination = gl.getUniformLocation(program, "destination");
  const progress = gl.getUniformLocation(program, "pullTime");
  gl.uniform1f(progress, -1);
  const pose = gl.getUniformLocation(program, "pose");
  gl.uniformMatrix4fv(pose, false, new DOMMatrix().toFloat32Array());
  const weaveId = gl.getUniformLocation(program, "weave");
  const pin = gl.getUniformLocation(program, "pinEdges");
  const size = gl.getUniformLocation(program, "size");
  gl.uniform1i(gl.getUniformLocation(program, "sheet"), 0);
  gl.uniform1i(gl.getUniformLocation(program, "artwork"), 1);
  function texture() {
    const map = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, map);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    return map;
  }
  const sheet = texture();

  // Cache a single row. A new candidate or a new crop invalidates the still.
  let current;
  const prints = new Map();
  function clearPrints() {
    for (const print of prints.values()) gl.deleteTexture(print.map);
    prints.clear();
  }
  function print(image, box, scale) {
    const previous = prints.get(image);
    const src = image.currentSrc;
    if (previous && previous.src === src && previous.scale === scale &&
        previous.box.width === box.width && previous.box.height === box.height) return previous.map;
    const map = previous?.map ?? texture();
    gl.bindTexture(gl.TEXTURE_2D, map);
    prints.set(image, { map, src, box, scale });
    try {
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, stillFrame(image, box, scale));
    } catch (error) {
      gl.deleteTexture(map);
      prints.delete(image);
      throw error;
    }
    return map;
  }
  function fit(row, frames, follow) {
    if (current !== row) {
      clearPrints();
      current = row;
    }
    const bounds = row.getBoundingClientRect();
    const bleed = follow ? Math.ceil(Math.max(...frames.map(f => Math.max(f.box.width, f.box.height))) * .05) : 0;
    const left = bounds.left - bleed;
    const top = Math.min(...frames.map(f => f.box.top)) - BORDER - bleed;
    const height = Math.max(...frames.map(f => f.box.bottom)) - top + BORDER + bleed;
    const width = bounds.width + 2 * bleed;
    const scale = Math.min(fabricScale(width, height, devicePixelRatio), maxTexture / Math.max(width, height));
    const w = Math.max(1, Math.round(width * scale)), h = Math.max(1, Math.round(height * scale));
    if (canvas.width !== w) canvas.width = w;
    if (canvas.height !== h) canvas.height = h;
    return { bounds, left, top, width, height, scale };
  }
  function prepare(row, frames, follow) {
    if (!frames.length || gl.isContextLost()) return;
    const { scale } = fit(row, frames, follow);
    gl.activeTexture(gl.TEXTURE1);
    for (const { node, box } of frames) {
      if (!visible(box) || node.querySelector("video")?.readyState >= 2) continue;
      const image = node.querySelector("img");
      if (image?.naturalWidth) {
        try { print(image, box, scale); } catch { /* Keep inaccessible pixels in the DOM. */ }
      }
    }
  }
  function mount(row, frames, fabric, follow) {
    const { bounds, left, top, width, height, scale } = fit(row, frames, follow);
    const cloth = membrane(width, height, fabric);
    gl.uniform1i(weaveId, fabrics.indexOf(fabric));
    gl.uniform1i(pin, Number(!follow && fabric === "original"));
    gl.uniformMatrix4fv(pose, false, identity);
    gl.uniform1f(progress, -1);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, sheet);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.R16F, cloth.cols, cloth.rows, 0, gl.RED, gl.FLOAT, null);
    gl.activeTexture(gl.TEXTURE1);
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.uniform2f(size, width, height);
    Object.assign(canvas.style, {
      width: width + "px", height: height + "px",
      top: (top - bounds.top - row.clientTop) + "px", left: (left - bounds.left - row.clientLeft) + "px"
    });
    row.appendChild(canvas);
    const pieces = frames.map(({ node, box }) => ({
      node, box, pose: identity, video: node.querySelector("video"), image: node.querySelector("img"),
      map: null, source: null, time: -1, shared: false, deferred: false, blocked: false
    }));
    function stopFrames(p) {
      if (p.pending !== undefined) p.video.cancelVideoFrameCallback(p.pending);
      p.pending = undefined;
      p.deferred = false;
    }
    function release(p) {
      stopFrames(p);
      delete p.node.dataset.draped;
      if (p.map && !p.shared) gl.deleteTexture(p.map);
      p.map = p.source = null;
      p.shared = false;
    }
    function upload(p, pair, dt, uploads, flying) {
      const { node, box } = p;
      if (p.blocked || (!pair && !visible(box))) return 0;
      const video = pair?.frame.querySelector("video") ?? (p.video ??= node.querySelector("video"));
      const still = pair?.frame.querySelector("img");
      const image = still?.naturalWidth ? still : (p.image ??= node.querySelector("img"));
      // A looping film can briefly drop below HAVE_CURRENT_DATA during a seek.
      // Keep its last uploaded frame instead of flashing the poster.
      if (video && video === p.source && video.readyState < 2 && !video.error) return 0;
      const media = video && video.readyState >= 2 && video.videoWidth ? video : image?.naturalWidth ? image : null;
      if (!media) return 0;
      if (media === image && !pair) {
        // Cache an idle poster too. The first decoded frame swaps to its own texture.
        if (p.map && !p.shared) release(p);
        p.map = print(media, box, scale);
        p.source = media;
        p.shared = true;
        return 0;
      }
      const watch = !flying && media === video && typeof video.requestVideoFrameCallback === "function";
      if (media === p.source) {
        if (media !== video || (watch ? p.pending !== undefined : p.time === video.currentTime)) return 0;
        if (watch && deferFilmUpdate(dt, uploads, p.deferred)) {
          p.deferred = true;
          return 0;
        }
      } else {
        stopFrames(p);
        if (p.shared) { p.map = null; p.shared = false; }
      }
      p.map ??= texture();
      gl.bindTexture(gl.TEXTURE_2D, p.map);
      const crop = pair ? pair.page : box;
      const density = pair ? Math.min(1, Math.sqrt(1_000_000 / (crop.width * crop.height))) : scale;
      if (media === video && Math.max(video.videoWidth, video.videoHeight) > maxTexture) throw new RangeError("Video too large");
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE,
        media === video ? media : stillFrame(media, crop, density));
      p.source = media;
      if (media !== video) return 0;
      p.deferred = false;
      if (watch) p.pending = video.requestVideoFrameCallback(() => { p.pending = undefined; });
      else p.time = video.currentTime;
      return 1;
    }
    function updateMedia(dt, returning, flying = false) {
      let uploads = 0;
      for (const p of pieces) {
        const pair = returning?.get(p.node);
        try { uploads += upload(p, pair && visible(pair.page) ? pair : null, dt, uploads, flying); }
        catch {
          // Tainted canvases and unavailable video frames must not hide a link.
          release(p);
          p.blocked = true;
        }
      }
    }
    let resting = false;
    function rest() {
      resting = true;
      canvas.style.visibility = "hidden";
      for (const p of pieces) {
        stopFrames(p);
        if (follow) p.node.style.setProperty("--fabric-pose", "matrix3d(" + p.pose.join(",") + ")");
        delete p.node.dataset.draped;
      }
    }
    function draw(dt, brush, turn) {
      if (gl.isContextLost()) return;
      if (resting) {
        resting = false;
        canvas.style.visibility = "";
        for (const p of pieces) p.node.style.removeProperty("--fabric-pose");
      }
      cloth.step(dt, { ...brush, x: brush.x - left, y: brush.y - top });
      gl.activeTexture(gl.TEXTURE0);
      gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, cloth.cols, cloth.rows, gl.RED, gl.FLOAT, cloth.depth);
      gl.activeTexture(gl.TEXTURE1);
      updateMedia(dt);
      gl.clear(gl.COLOR_BUFFER_BIT);
      for (const p of pieces) {
        if (!p.map) continue;
        const { node, box } = p;
        gl.bindTexture(gl.TEXTURE_2D, p.map);
        if (follow) {
          const dx = brush.x - box.left - box.width / 2;
          const dy = brush.y - box.top - box.height / 2;
          p.pose = facePointer(box, bounds.width, dx, dy, turn).toFloat32Array();
          gl.uniformMatrix4fv(pose, false, p.pose);
        }
        gl.uniform4f(panel, box.left - left, box.top - top, box.width, box.height);
        gl.drawElements(gl.TRIANGLES, indices.length, gl.UNSIGNED_SHORT, 0);
        if (!node.hasAttribute("data-draped")) node.dataset.draped = "";
      }
    }
    function remove() {
      canvas.remove();
      canvas.removeAttribute("style");
      for (const p of pieces) {
        p.node.style.removeProperty("--fabric-pose");
        release(p);
      }
    }
    function pull(origin, container, returning, done) {
      if (gl.isContextLost()) return;
      const targets = new Map(Array.from(container.querySelectorAll("[data-fabric-frame]"),
        el => [el.dataset.fabricFrame, el]));
      const pairs = new Map();
      for (const { node, box } of pieces) {
        const frame = targets.get(node.dataset.fabricTile);
        if (!frame) continue;
        const page = frame.getBoundingClientRect();
        if (page.width && page.height && (visible(box) || visible(page))) pairs.set(node, { frame, page });
      }
      if (!pairs.size) return;
      const duration = returning ? 670 : 780;
      const picked = pieces.findIndex(p => p.node === origin);
      if (returning || resting || !pieces.some(p => p.map)) updateMedia(0, returning ? pairs : null, true);
      const moving = pieces.flatMap((p, index) => {
        const pair = pairs.get(p.node);
        if (!p.map || !pair) return [];
        return [{ ...pair, p, index, exit: pullExit(p.box, pair.page, innerHeight) }];
      }).reverse();
      if (!moving.length) return;
      for (const p of pieces) stopFrames(p);

      // Freeze the last uploaded texture. Under it, synchronise matching
      // silent clips without resetting either player or overriding a pause.
      const covered = [];
      for (const { p, frame } of moving) {
        const movie = frame.querySelector("video");
        const from = returning ? movie : p.video, to = returning ? p.video : movie;
        if (from?.readyState >= 2 && to?.muted && Number.isFinite(to.duration) && to.duration > 0) {
          to.currentTime = from.currentTime % to.duration;
        }
        const el = returning ? p.node : frame;
        el.dataset.fabricCovered = "";
        covered.push(el);
      }
      const w = innerWidth, h = innerHeight;
      const density = Math.min(devicePixelRatio, 2, 3500 / Math.max(w, h), Math.sqrt(1_000_000 / (w * h)));
      canvas.width = Math.round(w * density);
      canvas.height = Math.round(h * density);
      canvas.style.cssText = `position:fixed;inset:0;width:${w}px;height:${h}px`;
      container.appendChild(canvas);
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.uniform2f(size, w, h);
      gl.uniform2f(sheetOrigin, left, top);
      const fade = canvas.animate([{ opacity: 1 }, { opacity: 1, offset: HANDOFF }, { opacity: 0 }],
        { duration, fill: "forwards" });
      const events = new AbortController();
      const started = performance.now();
      let raf = 0, prepared = false, resolve;
      const finished = new Promise(finish => { resolve = finish; });
      function reveal() {
        for (const node of covered) delete node.dataset.fabricCovered;
      }
      function stop() {
        if (events.signal.aborted) return;
        events.abort();
        cancelAnimationFrame(raf);
        fade.cancel();
        reveal();
        remove();
        done();
        resolve();
      }
      function tick(now) {
        const t = Math.max(0, (now - started) / duration);
        if (t >= 1 || gl.isContextLost()) return stop();
        if (!returning && !prepared && t > .2) {
          prepared = true;
          for (const { page, frame } of moving) {
            if (visible(page)) for (const image of frame.querySelectorAll("img")) {
              image.decode?.().catch(() => {});
            }
          }
        }
        gl.clear(gl.COLOR_BUFFER_BIT);
        for (const { p, page, index, exit } of moving) {
          const phase = returning ? returnTime(t, index - picked) : pullTime(t, index - picked);
          if (phase >= exit) continue;
          gl.bindTexture(gl.TEXTURE_2D, p.map);
          gl.uniformMatrix4fv(pose, false, p.pose);
          gl.uniform4f(panel, p.box.left - left, p.box.top - top, p.box.width, p.box.height);
          gl.uniform4f(destination, page.left, page.top, page.width, page.height);
          gl.uniform1f(progress, phase);
          gl.drawElements(gl.TRIANGLES, indices.length, gl.UNSIGNED_SHORT, 0);
        }
        if (t >= HANDOFF) return reveal();
        raf = requestAnimationFrame(tick);
      }
      const options = { signal: events.signal, capture: true, passive: true };
      // The previous close can queue a scroll event until after a rapid reopen.
      // Ignore it only if the measured layer has not actually moved.
      const { scrollLeft, scrollTop } = container;
      const pageX = window.scrollX, pageY = window.scrollY;
      window.addEventListener("scroll", event => {
        if (event.target === container && container.scrollLeft === scrollLeft && container.scrollTop === scrollTop) return;
        if (event.target === document && window.scrollX === pageX && window.scrollY === pageY) return;
        stop();
      }, options);
      for (const type of ["resize", "pointerdown", "wheel", "touchmove", "keydown"]) {
        window.addEventListener(type, stop, options);
      }
      document.addEventListener("visibilitychange", stop, options);
      fade.finished.then(stop, stop);
      tick(started);
      return { finished, stop };
    }
    return { row, frames, draw, settled: cloth.settled, rest, remove, pull };
  }
  function dispose() {
    canvas.removeEventListener("webglcontextlost", lost);
    clearPrints();
    gl.deleteBuffer(triangles);
    gl.deleteTexture(sheet);
    gl.deleteProgram(program);
    gl.getExtension("WEBGL_lose_context")?.loseContext();
  }
  return { prepare, mount, clearPrints, dispose };
}

// Input is in viewport CSS pixels. Keep layout reads out of the drawing loop.
function measure(row) {
  const frames = Array.from(row.querySelectorAll("[data-fabric-tile]"),
    node => ({ node, box: node.getBoundingClientRect() })).filter(f => f.box.width && f.box.height);
  // Preserve space for late prints, but never start an entirely empty sheet.
  return frames.some(({node, box}) => visible(box) &&
    (node.querySelector("img")?.naturalWidth || node.querySelector("video")?.readyState >= 2)) ? frames : [];
}

function attach(root, { fabric = "original", follow = false, onSample } = {}) {
  if (!fabrics.includes(fabric)) throw new RangeError("Unknown fabric");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const hover = matchMedia("(any-hover: hover)");
  const events = new AbortController();
  const options = { signal: events.signal, passive: true };
  const brush = { x: 0, y: 0, vx: 0, vy: 0, pressure: 0 };
  const lag = 36, stroke = 82 * lag / 65;
  const clamp = n => Math.max(-1, Math.min(1, n));
  let gpu, active, flight, demo, timer;
  let x = 0, y = 0, turn = 0, pressed = false, unavailable = false;
  let raf = 0, last = 0, changed = 0, sample = 0, count = 0;
  const allowed = () => !events.signal.aborted && !unavailable && !document.hidden && !reduced.matches;
  function clear() {
    cancelAnimationFrame(raf);
    active?.remove();
    active = demo = undefined;
    pressed = false;
    turn = raf = 0;
  }
  function reset() {
    flight?.stop();
    clear();
    clearTimeout(timer);
  }
  function lost() {
    unavailable = true;
    reset();
  }
  function ready() {
    if (!allowed() || !window.DOMMatrix || !window.WebGL2RenderingContext) return false;
    if (!gpu) {
      gpu = renderer(lost);
      if (!gpu) unavailable = true;
    }
    return !!gpu;
  }
  function pick(row) {
    if (active?.row === row) return true;
    clear();
    if (!row || !root.contains(row)) return false;
    const frames = measure(row);
    if (!frames.length || !ready()) return false;
    active = gpu.mount(row, frames, fabric, follow);
    brush.pressure = 0;
    return true;
  }
  function tick(now, pickup = false) {
    raf = 0;
    if (!active) return;
    if (!allowed() || !active.row.isConnected || root.closest("[inert]")) return clear();
    const dt = pickup ? STEP : Math.min(.05, Math.max(0, (now - last) / 1000));
    last = now;
    if (demo !== undefined) {
      const t = Math.min(1, Math.max(0, (now - demo) / 1800));
      const frames = active.frames;
      const start = frames[0].box.left;
      const end = frames[frames.length - 1].box.right;
      x = start + (end - start) * (.5 - .45 * Math.cos(t * Math.PI));
      const box = frames.find(f => f.box.right >= x)?.box ?? frames[0].box;
      y = Math.max(0, box.top) + (.44 + .16 * Math.sin(t * 2 * Math.PI)) *
        (Math.min(box.bottom, innerHeight) - Math.max(0, box.top));
      changed = now;
      if (t === 1) { demo = undefined; pressed = false; }
    }
    const idle = now - changed;
    const held = pressed && idle < 100;
    if (!held && (idle > 1250 || (idle > (follow ? 660 : 288) && active.settled()))) {
      return follow && pressed ? active.rest() : clear();
    }
    const alpha = 1 - Math.exp(-dt * 1000 / lag);
    brush.vx = clamp((x - brush.x) / stroke);
    brush.vy = clamp((y - brush.y) / stroke);
    brush.x += (x - brush.x) * alpha;
    brush.y += (y - brush.y) * alpha;
    brush.pressure += (Number(held) - brush.pressure) * alpha;
    if (follow) turn += (Number(pressed) - turn) * (1 - Math.exp(-dt * 1000 / 110));
    active.draw(dt, brush, turn);
    raf = requestAnimationFrame(tick);
    if (onSample && !pickup) {
      if (!sample) sample = now;
      else count++;
      if (now - sample >= 500) {
        const ms = (now - sample) / count;
        sample = now;
        count = 0;
        onSample({ hz: 1000 / ms, ms });
      }
    }
  }
  function wake(sweep = false) {
    changed = performance.now();
    if (sweep) demo = changed;
    if (raf) return;
    last = changed;
    count = sample = 0;
    if (pressed) tick(changed, true);
    else raf = requestAnimationFrame(tick);
  }
  function release() {
    if (!active || !pressed || demo !== undefined) return;
    pressed = false;
    wake();
  }
  function move(event) {
    if (flight || !hover.matches || !allowed() || root.closest("[inert]")) return;
    if (event.pointerType === "touch") return clear();
    const row = event.target.closest("[data-fabric-row]");
    if (!row) return release();
    demo = undefined;
    x = event.clientX;
    y = event.clientY;
    if (row !== active?.row) {
      if (!pick(row)) return;
      brush.x = x;
      brush.y = y;
    }
    pressed = true;
    wake();
  }
  function sweep(row = root.querySelector("[data-fabric-row]")) {
    if (flight || root.closest("[inert]")) return false;
    clear();
    if (!pick(row)) return false;
    const box = active.frames[0].box;
    brush.x = box.left;
    brush.y = box.top + box.height * .4;
    pressed = true;
    wake(true);
    return true;
  }
  function pull(origin, container, returning = false) {
    if (!allowed() || !hover.matches || innerWidth < 768 || !container?.animate ||
        !origin?.matches("[data-fabric-tile]") || !root.contains(origin)) {
      // A direct open can interrupt an explicit Sweep on a touch screen.
      reset();
      return null;
    }
    flight?.stop();
    if (!pick(origin.closest("[data-fabric-row]"))) return null;
    flight = active.pull(origin, container, returning, () => { flight = undefined; });
    if (flight) active = undefined;
    clear();
    return flight ?? null;
  }
  const initial = performance.now() + 1000;
  function schedule() {
    clearTimeout(timer);
    if (!allowed() || !hover.matches) return;
    timer = setTimeout(() => {
      if (active || flight || root.closest("[inert]") || !root.isConnected || !allowed()) return;
      let best, score = 0;
      for (const row of root.querySelectorAll("[data-fabric-row]")) {
        const box = row.getBoundingClientRect();
        const height = Math.min(box.bottom, innerHeight) - Math.max(0, box.top);
        if (height > score) { score = height; best = row; }
      }
      if (best) {
        const frames = measure(best);
        if (frames.length && ready()) gpu.prepare(best, frames, follow);
      }
    }, Math.max(200, initial - performance.now()));
  }
  function invalidate() {
    reset();
    gpu?.clearPrints();
    schedule();
  }
  function configure(next = {}) {
    if (next.fabric !== undefined && !fabrics.includes(next.fabric)) throw new RangeError("Unknown fabric");
    reset();
    fabric = next.fabric ?? fabric;
    follow = next.follow ?? follow;
    schedule();
  }
  function destroy() {
    events.abort();
    reset();
    gpu?.dispose();
    gpu = undefined;
  }
  root.addEventListener("pointermove", move, options);
  root.addEventListener("pointerleave", release, options);
  root.addEventListener("pointercancel", clear, options);
  window.addEventListener("blur", reset, options);
  window.addEventListener("keydown", clear, options);
  window.addEventListener("scroll", () => { clear(); schedule(); }, { ...options, capture: true });
  window.addEventListener("resize", invalidate, options);
  document.addEventListener("visibilitychange", () => { reset(); schedule(); }, options);
  reduced.addEventListener("change", invalidate, options);
  hover.addEventListener("change", invalidate, options);
  schedule();
  return { sweep, pull, configure, invalidate, destroy };
}

if (typeof module === "object" && module.exports) {
  module.exports = { attach, fabrics, fabricScale, membrane, deferFilmUpdate, STEP, CELL, HANDOFF, pullTime, returnTime, pullExit };
}
if (typeof window !== "undefined") window.FabricHover = { attach, fabrics };
})();
