// Two hand-shaped loops, lit with reflected strips and flags.
(() => {
  'use strict';

  const { sin, cos, PI } = Math;
  // Each path returns x, y, depth and the local thickness radius.
  function stroke(t, right) {
    const c = cos(t), s = sin(t);
    return right ? [
      .806 + .66*c + .14*s - .037*cos(2*t-.6) + .061*c*s*s,
      .043 + .559*s + .018*c + .016*sin(2*t+.3) + .041*s*c*c,
      .031 + .265*c - .178*s + .079*sin(2*t-.5),
      .253 + .052*cos(t+.46) - .004*sin(2*t-.13)
    ] : [
      -.803 + .717*c + .195*s + .036*sin(2*t+1.2),
      -.025 + .58*s + .031*c + .018*sin(2*t+.91),
      .02 + .313*c + .097*s - .103*sin(2*t-.4),
      .247 + .031*cos(t+1.9) - .02*sin(2*t+.37)
    ];
  }

  function mesh() {
    const steps = 192, sides = 72, count = steps * sides;
    const vertices = new Float32Array(count * 12);
    const faces = new Uint16Array(count * 12);
    const unit = (x,y,z) => {
      const inv = 1 / Math.hypot(x,y,z);
      return [x*inv,y*inv,z*inv];
    };
    const cross = ([x,y,z],[a,b,c]) => unit(y*c-z*b,z*a-x*c,x*b-y*a);
    for (let k=0;k<2;k++) {
      const index = (i,j) => k*count + ((i+steps)%steps)*sides + ((j+sides)%sides);
      for (let i=0;i<steps;i++) {
        const t = 2*PI*i/steps;
        const [x,y,z,r] = stroke(t,k);
        const a = stroke(t-.001,k), b = stroke(t+.001,k);
        const along = unit(b[0]-a[0],b[1]-a[1],b[2]-a[2]);
        const out = cross(along,[0,0,1]), up = cross(out,along);
        for (let j=0;j<sides;j++) {
          const phase = 2*PI*j/sides;
          const w = cos(phase)*r, h = sin(phase)*r;
          const n = index(i,j)*6;
          vertices[n]   = x + out[0]*w + up[0]*h;
          vertices[n+1] = y + out[1]*w + up[1]*h;
          vertices[n+2] = z + out[2]*w + up[2]*h;
          faces.set([index(i,j),index(i+1,j),index(i,j+1),
                     index(i+1,j),index(i+1,j+1),index(i,j+1)],n);
        }
      }
      // Differentiate the surface itself so normals follow the varying radius.
      function difference(a,b) {
        const i=a*6,j=b*6;
        return [vertices[i]-vertices[j],vertices[i+1]-vertices[j+1],vertices[i+2]-vertices[j+2]];
      }
      for (let i=0;i<steps;i++) for (let j=0;j<sides;j++) {
        const along = difference(index(i+1,j),index(i-1,j));
        const around = difference(index(i,j+1),index(i,j-1));
        vertices.set(cross(along,around),index(i,j)*6+3);
      }
    }
    return {vertices,faces};
  }

  const vertex = `#version 300 es
  layout(location=0) in vec3 position;
  layout(location=1) in vec3 normal;
  uniform mat3 turn;
  out vec3 p;
  out vec3 n;
  out vec2 bounce;
  uniform vec4 arcs[34];
  void main() {
    p = turn*position;
    n = turn*normal;
    // Check the reflected ray against a coarse capsule model of both strokes.
    vec3 V = normalize(transpose(turn)*vec3(0.,0.,13.3333)-position);
    vec3 R = reflect(-V,normal);
    bounce = vec2(0.);
    for (int k=0;k<2;k++) {
      for (int j=0;j<16;j++) {
        int i=k*17+j;
        vec3 delta = arcs[i].xyz-position;
        vec3 arc = arcs[i+1].xyz-arcs[i].xyz;
        vec3 side = arc-R*dot(arc,R);
        vec3 center = delta+arc*.5;
        float u = clamp(-dot(delta,side)/max(dot(side,side),.00001),0.,1.);
        float radius = mix(arcs[i].w,arcs[i+1].w,u);
        vec3 nearest = delta+u*arc;
        float t = dot(nearest,R);
        float edge = length(nearest-R*t)-radius;
        float falloff = smoothstep(.03,.19,t-radius);
        bounce.x = max(bounce.x, (1.-smoothstep(-.08,.08,edge))*falloff);
        float d = dot(center,center);
        bounce.y += max(dot(center,normal),0.)*radius*length(arc)/(d*sqrt(d));
      }
    }
    gl_Position = vec4(p.x*.5-.012,p.y+.025,-p.z*.3,1.-p.z*.075);
  }`;

  const fragment = `#version 300 es
  precision highp float;
  in vec3 p;
  in vec3 n;
  in vec2 bounce;
  out vec4 color;

  float strip(float x, float width, float feather) {
    float edge = max(feather,min(.09,.55*fwidth(x)));
    return smoothstep(-width-edge,-width+edge,x)-smoothstep(width-edge,width+edge,x);
  }

  void main() {
    vec3 N = normalize(n);
    vec3 V = normalize(vec3(0.,0.,13.3333)-p);
    vec3 r = normalize(reflect(-V,N) + p*.115);
    float cosV = clamp(dot(N,V),0.,1.);
    float fresnel = pow(1.-cosV,3.);
    float h = r.y+.13*r.x-.14*r.z;
    float v = r.x-.16*r.y+.06*r.z;
    float key = smoothstep(.08,.74,h);
    float floorLight = 1.-smoothstep(-.8,-.25,h);
    float level = .04+.88*key+.87*floorLight;
    level += .13*strip(h-.16,.12,.09);
    level += .45*smoothstep(.16,.7,r.z)*strip(v+.45,.32,.16);
    level += .78*strip(h+.085,.049,.033);
    level *= 1.-.96*strip(v-.46,.11,.07)*smoothstep(-.25,.33,r.z);
    level *= 1.-.95*strip(h+.68,.046,.03)*(1.-smoothstep(-.56,.04,r.z));
    level *= 1.-.91*strip(v+.31,.19,.03)*(1.-smoothstep(-.33,.1,r.z));
    float white = 0.;
    float softbox = strip(h-.69,.204,.049)*strip(v+.3,.58,.12)*smoothstep(-.44,.3,r.z);
    white += softbox * smoothstep(.41,.891,h);
    white += .82*strip(h-.48,.021,.02)*strip(v+.34,.55,.1)*smoothstep(-.44,.3,r.z);
    white += .62*strip(h+.9,.076,.053)*strip(r.z+.11,.44,.07);
    white += .92*strip(v-.87,.044,.03)*strip(h-.15,.5,.19);
    white += .99*strip(v+.814,.069,.068)*strip(h-.17,.41,.1);
    white += .83*strip(h-.301,.08,.043)*(1.-smoothstep(-.41,.02,r.z));
    white += .97*strip(h+.485,.025,.013)*smoothstep(-.25,.47,r.z);
    white += .34*strip(h+.246,.016,.015);
    level += white*1.2;
    vec3 metal = vec3(1.22,.002,.34)*max(.002,level);
    metal *= mix(vec3(.78,.43,.83),vec3(1.08,.86,1.3),.5+.5*r.x);
    metal += vec3(1.8,.94,1.35)*white*white;
    metal = mix(metal,vec3(level),fresnel*.8);
    vec3 secondary = vec3(.12+.41*level, .001,.068+.038*level);
    secondary += .59*vec3(1.,.036,.48)*strip(h-.43,.17,.08);
    metal = mix(metal,secondary,bounce.x*.88);
    metal *= exp(-1.36*bounce.y);
    color = vec4(sqrt(metal),1.);
  }`;

  function init(canvas) {
    const gl = canvas.getContext('webgl2',{alpha:true,antialias:true,powerPreference:'low-power'});
    if (!gl) return;
    const deadline = performance.now()+2500;
    const parallel = gl.getExtension('KHR_parallel_shader_compile');
    const program = gl.createProgram();
    function attach(type,code) {
      const shader=gl.createShader(type);
      gl.shaderSource(shader,code);
      gl.compileShader(shader);
      gl.attachShader(program,shader);
      gl.deleteShader(shader);
    }
    attach(gl.VERTEX_SHADER,vertex);
    attach(gl.FRAGMENT_SHADER,fragment);
    gl.linkProgram(program);
    gl.flush();
    gl.enable(gl.DEPTH_TEST);
    gl.enable(gl.CULL_FACE);
    const {vertices,faces} = mesh();
    gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER,vertices,gl.STATIC_DRAW);
    for (let a=0;a<2;a++) {
      gl.enableVertexAttribArray(a);
      gl.vertexAttribPointer(a,3,gl.FLOAT,false,24,a*12);
    }
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,faces,gl.STATIC_DRAW);
    let turn;
    const arcs = [];
    for (let k=0;k<2;k++) for (let i=0;i<=16;i++) arcs.push(...stroke(PI*i/8,k));

    const count = faces.length;
    return (x,y) => {
      if (!turn) {
        if (parallel && !gl.getProgramParameter(program,parallel.COMPLETION_STATUS_KHR)) {
          if (performance.now() > deadline) throw new Error('WebGL link timed out');
          return false;
        }
        if (!gl.getProgramParameter(program,gl.LINK_STATUS)) throw new Error('WebGL link failed');
        gl.useProgram(program);
        turn = gl.getUniformLocation(program,'turn');
        gl.uniform4fv(gl.getUniformLocation(program,'arcs'),arcs);
      }
      const a=cos(x), b=sin(x), c=cos(y), d=sin(y);
      gl.viewport(0,0,canvas.width,canvas.height);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.uniformMatrix3fv(turn,false,[a,0,-b,b*d,c,a*d,b*c,-d,a*c]);
      gl.drawElements(gl.TRIANGLES,count,gl.UNSIGNED_SHORT,0);
      return true;
    };
  }

  // Keep the static poster until a pointer approaches the sculpture.
  const canvas = document.querySelector('canvas[data-loops]');
  if (!canvas) return;
  const reduce = matchMedia('(prefers-reduced-motion: reduce), (prefers-reduced-data: reduce)');
  const connection = navigator.connection;
  const yaw = {angle:0, goal:0, speed:0};
  const pitch = {angle:0, goal:0, speed:0};
  const axes = [yaw,pitch];
  let draw, frame, last, box, failed = false, visible = true;

  function request() {
    if (!frame) frame = requestAnimationFrame(tick);
  }

  function tick(time) {
    frame = 0;
    try {
      if (!draw) draw = init(canvas);
      if (!draw) return disable();
      if (!canvas.dataset.ready) {
        // Match the poster before tilting. Poll asynchronous links without blocking.
        if (!draw(0,0)) return request();
        canvas.dataset.ready = 'true';
        canvas.style.visibility = '';
        if (yaw.goal || pitch.goal) request();
        return;
      }

      // Closed-form damped spring, independent of the display frame rate.
      const dt = last ? Math.min(.05,(time-last)/1000) : 1/60;
      const decay = Math.exp(-13*dt);
      const c = cos(10*dt), s = sin(10*dt)/10;
      let moving = false;
      for (const axis of axes) {
        const gap = axis.angle-axis.goal;
        axis.angle = axis.goal + decay*(gap*c+(axis.speed+13*gap)*s);
        axis.speed = decay*(axis.speed*c-(13*axis.speed+269*gap)*s);
        if (Math.abs(axis.angle-axis.goal) + Math.abs(axis.speed)*.05 < .00035) {
          axis.angle = axis.goal;
          axis.speed = 0;
        } else moving = true;
      }
      draw(yaw.angle,pitch.angle);
      last = moving ? time : 0;
      if (moving) request();
    } catch {
      disable();
    }
  }

  function follow(event) {
    if (event.pointerType === 'touch') return;
    box ||= canvas.getBoundingClientRect();
    if (!box.width || !box.height) {
      box = null;
      return;
    }
    const x = (event.clientX-box.left)/box.width*2-1;
    const y = (event.clientY-box.top)/box.height*2-1;
    const weight = Math.min(1,(1.5-Math.max(Math.abs(x),Math.abs(y)))*2);
    if (weight <= 0) return settle();
    const width = 2*Math.max(1,Math.min(600,Math.round(box.width)));
    if (canvas.width !== width || canvas.height !== width/2) {
      canvas.width = width;
      canvas.height = width/2;
    }
    yaw.goal = x*weight*.193;
    pitch.goal = y*weight*.145;
    request();
  }

  function settle() {
    if (!yaw.goal && !pitch.goal) return;
    yaw.goal = pitch.goal = 0;
    request();
  }

  function reset() {
    box = null;
    if (frame) cancelAnimationFrame(frame);
    frame = last = 0;
    for (const axis of axes) axis.angle = axis.speed = axis.goal = 0;
    if (canvas.dataset.ready) {
      delete canvas.dataset.ready;
      canvas.style.visibility = 'hidden';
    }
  }

  function enable() {
    if (failed || !visible || document.hidden || reduce.matches || connection?.saveData) {
      window.removeEventListener('pointermove',follow);
      reset();
    } else {
      window.addEventListener('pointermove',follow,{passive:true});
    }
  }

  function disable() {
    failed = true;
    enable();
  }

  canvas.addEventListener('webglcontextlost',disable,{once:true});
  document.addEventListener('visibilitychange',enable);
  document.documentElement.addEventListener('pointerleave',settle);
  window.addEventListener('blur',settle);
  window.addEventListener('scroll',() => { box = null; settle(); },{passive:true});
  window.addEventListener('resize',reset,{passive:true});
  reduce.addEventListener('change',enable);
  connection?.addEventListener?.('change',enable);
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      enable();
    }).observe(canvas);
  }
  enable();
})();
