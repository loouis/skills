precision highp float;
precision highp sampler3D;
uniform sampler3D field;
uniform sampler2D foreground;
uniform samplerCube outside;
uniform bool hasSubject, hasOutside;
uniform mat4 invProjection;
uniform mat3 basis;
uniform vec3 eye;
uniform vec2 resolution;
uniform float clock, foam, ripples, swell, shafts, caustics, grains;
out vec4 outColor;
const vec3 deep = vec3(.04,.386,.447);
const vec3 milk = vec3(.856,.934,.956);
const vec3 sky = vec3(.364,.65,.744);
const float eta = 1.333;
float sat(float x){return clamp(x,0.,1.);}
float sq(float x){return x*x;}
vec4 wind(vec3 p){return texture(field,p/64.)-.5;}
float rough(vec3 p){
  return wind(p).x+.50*wind(p*2.27).y+.23*wind(p*5.1).z+.13*wind(p*12.1).w;
}
float hash(vec2 p){
  vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
  q+=dot(q,q.yzx+33.33);
  return fract((q.x+q.y)*q.z);
}
mat2 spin(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}

// The near root is the first water-to-air boundary of a parabolic trough.
// Return closest approach too, for a soft transition through the grazing band.
vec3 trough(vec3 o, vec3 d){
  float a=.055*sq(d.y), b=d.z-.11*(o.y-2.)*d.y;
  float c=.055*sq(o.y-2.)-.22-o.z, disc=b*b-4.*a*c;
  float t=2.*c/max(.001,b+sqrt(max(0.,disc)));
  return vec3(t,disc,b);
}
vec3 surfaceNormal(vec3 p){
  vec3 q=p-vec3(1.7,.54,.06)*clock;
  q.xy+=.075*wind(q*2.2).yz;
  vec2 slope=wind(q*vec3(3.,5.,4.)).xy*.142+
    wind(q*vec3(9.,15.,5.)).zw*.086+wind(q*vec3(24.,44.,22.)).xz*.057+
    wind(q*vec3(74.,122.,50.)).zy*.029;
  return normalize(vec3((slope*vec2(.442,.405)+wind(q*vec3(2.8,4.1,3.1)).yz*swell)*ripples+vec2(-.132,.05+.11*(2.-p.y)),1.));
}
// Approximate the far wall with a second sample along the refracted ray.
// Use a cube when an actual outside scene is available.
vec3 airLight(vec3 p,vec3 w){
  if(hasOutside) return texture(outside,w).rgb;
  vec3 q=p+w*(1.1/max(.37,.75+w.z));
  vec3 a=q-vec3(1.4,.85,0.)*clock;
  a+=wind(a*3.49).xyz*.176 + wind(p*vec3(4.4,13.,7.)).xyz*.144;
  float cloud=rough(a*vec3(4.,7.,3.));
  float edge=smoothstep(-.02,.42,p.x+1.46*p.z+.24*cloud+.11*w.x-.013);
  vec3 blue=sky+vec3(.044,.026,.018)*(1.-w.z)+cloud*.018;
  float streaks=rough((a+.115*wind(a*6.).xyz)*vec3(18.,8.,11.));
  vec3 white=mix(vec3(.538,.733,.79),milk,.55+.54*cloud+.41*streaks);
  float wall=smoothstep(.33,1.48,abs(w.x))*smoothstep(-.3,.95,w.y);
  return mix(blue,mix(white,vec3(.09,.48,.59),wall*.58),edge);
}
vec3 interfaceLight(vec3 p,vec3 d,vec3 n){
  float ci=sat(dot(d,n)), k=1.-eta*eta*(1.-ci*ci);
  vec3 transmitted=refract(d,-n,eta), reflected=reflect(d,-n);
  float ct=sqrt(max(k,0.));
  float fresnel=.5*(sq((eta*ci-ct)/max(.001,eta*ci+ct))+
                    sq((ci-eta*ct)/max(.001,ci+eta*ct)));
  vec3 air=k>0.?airLight(p,transmitted):vec3(0.);
  vec3 q=p+reflected*.57-vec3(1.45,.6,0.)*clock;
  q.y+=.28*q.x+.20*sin(1.6*q.x)+.1*wind(q*4.).z;
  q+=wind(q*vec3(5.,10.,4.)).xyz*.065 + .059*wind(q*2.4).xyz;
  float lace=rough(q*vec3(6.3,24.,6.));
  float veils=rough((q+vec3(0.,-.31*q.x,0.))*vec3(9.,52.,14.));
  float foamy=smoothstep(-.55,1.353,p.x+.49*p.z-.22*p.y+.897*lace+.31*veils);
  float glint=exp(-abs(k)*21.);
  float haze=smoothstep(-.63,.25,p.z-.089*p.y)*(1.-.79*(1.-smoothstep(-2.58,-1.34,p.x))*smoothstep(-.55,.17,p.y));
  vec3 mirror=mix(vec3(.168,.444,.483),vec3(.62,.77,.79),sat(.17+glint+.94*lace+.41*veils+.23*exp(-abs(k)*2.)));
  mirror=mix(vec3(.256,.533,.566)+.056*lace,mirror,haze);
  mirror=mix(mirror,milk,foamy*(.79+.38*lace));
  vec3 col=mix(air,mirror,k>0.?sat(fresnel):1.);
  col+=glint*vec3(.31,.229,.209)*(1.-.94*max(foamy,smoothstep(-.71,.23,p.x)));
  return col;
}

// Refracted illumination on a receding, slightly mottled floor.
float causticNet(vec2 p){
  vec2 q=p+.54*wind(vec3(p*.86,clock*.35)).xy;
  float a=wind(vec3(q*1.65,clock*.61)).x;
  float b=wind(vec3(q*1.94,clock*.7+13.)).y;
  return exp(-abs(a)*18.)*.85+exp(-abs(b)*23.)*.42;
}
vec3 openWater(vec3 d){
  float dist=clamp((-2.14-eye.z)/min(-.001,d.z),0.,32.);
  vec3 p=eye+d*dist;
  vec3 path=eye+5.6*d;
  float shade=smoothstep(-.05,3.05,path.x);
  float beam=rough(vec3((path.xz-vec2(.29,.0)*path.z)*vec2(2.8,.25),clock*.5));
  float base=smoothstep(-.079,.09,d.z);
  vec3 haze=mix(vec3(.284,.597,.652),vec3(.416,.668,.714),base);
  haze=mix(haze,deep,shade*.92)+shafts*(beam*.053+.009);
  if(d.z>=-.01) return haze;
  float sand=rough(p*3.)+.5*rough(p*22.);
  float light=caustics*causticNet(p.xy*vec2(.653,.402));
  shade=sat(shade+.6*rough(p*.35));
  vec3 bed=mix(vec3(.198,.389,.424),vec3(.063,.279,.306),shade)
           +(.086*sand+.142*light)*(1.-shade*.73);
  return mix(bed,haze,smoothstep(6.,19.5,dist));
}

// Two intersecting air masses: a low return flow and a deep revolving breaker.
// The coarse shape is independent of the carried turbulent coordinates.
vec4 barrel(vec3 o,vec3 d,float rnd){
  float dt=7.75/float(STEPS), t=.74+dt*(.33+.34*rnd);
  vec3 rgb=vec3(0.);
  float tr=1.;
  for(int i=0;i<STEPS;i++,t+=dt){
    vec3 p=o+t*d;
    float travel=.146*sin(1.64*clock);
    float x=p.x-travel;
    if(x<-.6 || x>10.)continue;
    float age=smoothstep(-.27,3.76,x);
    float head=smoothstep(1.28,3.95,x);
    float spread=sqrt(sat(.8*(x+.23)));
    float top=-.395+.218*spread+.455*age+1.61*head;
    float bot=-.494-.416*spread-.298*age;
    vec2 radius=vec2(.24+.64*spread+.94*head,.5*(top-bot));
    vec2 c=vec2(1.74+.22*sin(.93*x),.5*(top+bot));
    vec2 r=(p.yz-c)/max(vec2(.012),radius);
    float len=length(r);
    // The detached impact pocket cuts across the main axis.
    vec3 pocket=(p-vec3(2.09+travel*1.38,1.57,-.27))/vec3(.90,.69,.535);
    float secondary=length(pocket);
    if(len>1.55 && secondary>1.45)continue;
    // Inverse flow about two offset vortex cores. Sample the fine detail
    // after deformation to curl it around each clear-water pocket.
    vec3 flow=p-vec3(.78,.27,.09)*clock;
    vec3 eddy=wind(flow*2.89).xyz;
    vec3 micro=wind(flow*9.15).xyz+.46*wind(flow*23.4).xyz;
    vec3 warped=p+.138*eddy+.059*micro;
    vec2 centre=vec2(2.24+.23*sin(p.y*2.2),.71+.14*cos(3.1*p.y));
    vec2 a=warped.xz-centre;
    float radial=length(a);
    a=spin(-.87*exp(-sq(radial-1.25)*1.5)+.64*clock)*a;
    vec2 b=a-vec2(.28,-.84);
    a+=spin(1.12*exp(-dot(b,b)*2.3))*b-b;
    vec3 axis=vec3(a,warped.y*.61-.19*clock);
    float tufts=rough(axis*vec3(6.,4.,3.5));
    float ripple=wind(axis*vec3(12.,8.,5.)).r;
    float froth=wind(flow*28.).y+.53*wind(flow*61.).w;
    float lobes=wind(axis*vec3(3.6,2.63,2.7)).z;
    float curl=.97*lobes+.74*tufts+.32*ripple+.16*froth;
    float scallop=.18*sin(7.1*p.x-4.*clock+eddy.x*3.)+.55*eddy.x+.54*tufts;
    float v=max(1.-len,.93-secondary)+.102*curl+.214*scallop+.051*froth;
    float leading=length((warped-vec3(.116+travel,1.79,-.432))/vec3(.262,.482,.223));
    v=max(v,1.-leading);
    float body=smoothstep(-.127,.038,x+.14*tufts)*smoothstep(-.08,.147,v);
    if(body<.001)continue;
    float crest=1.-smoothstep(.17,.78,head);
    float lip=smoothstep(.45,.99,r.y+.12*curl);
    float underside=1.-smoothstep(-1.,-.51,r.y);
    float shadow=exp(-sq((r.y-.12)*1.59));
    // Concentrate forward scatter on curved threads, leaving the space
    // between them transparent enough to show the less aerated layer.
    float offset=2.7*lobes+3.4*tufts+2.6*eddy.y+1.5*sin(6.4*a.y+.41*clock);
    float vein=.65*sin(16.5*radial+offset+1.21*a.x+1.12*clock)
              +.47*sin(23.*radial+offset*.53+1.9*a.y-1.58*clock);
    float fingers=smoothstep(.09,.93,vein+.69*lobes);

    float shade=.481+.295*crest+.259*lip+.044*underside-.116*shadow;
    // Separate the rolling, diffuse bulk from patches of bright air
    // near the surface. Soft local extinction breaks the continuous bands.
    vec3 scroll=axis*vec3(4.1,4.8,2.7);
    vec3 cell=floor(scroll);
    vec3 g=fract(scroll)-.5;
    vec3 bias=wind(cell+.5).xyz;
    float packet=1.-smoothstep(.16,.57,length(g+.23*bias));
    float shadowPath=wind(flow*vec3(2.1,2.2,1.6)+vec3(-.23,.14,.38)).r;
    float ribbon=sat(.58+.8*lobes+.92*shadowPath);
    float aerated=smoothstep(-.23,.42,curl+.31*vein*ribbon+.23*packet);
    float trans=exp(-max(0.,(.18-shadowPath)*1.05-v*.18));
    float energy=sat(shade+.58*curl+.153*vein*ribbon+.095*fingers*ribbon+.124*froth
                     +.106*packet+.225*(trans-.58)-.025);
    float rim=smoothstep(.17,.63,v+.3*tufts)*(.81+.19*trans);
    // Follow the returning lip in a polar frame. Vary radial phase with
    // angle and depth, then interrupt the folds with individual air pockets.
    vec2 arc=warped.xz-vec2(1.48+.17*cos(p.y*1.7),1.175+.18*sin(p.y*1.8));
    float rad=length(arc), phi=atan(arc.y,arc.x);
    vec3 course=vec3(rad+.083*sin(phi*4.+clock*.58),phi-.49*clock,warped.y);
    vec3 jets=wind(course*vec3(4.53,3.4,1.45)).xyz;
    float wisp=rough(course*vec3(11.,6.,3.));
    float clear=smoothstep(-.18,.43,jets.x+.68*jets.z+.225*wisp);
    float filaments=sin(22.*rad+3.1*jets.y+1.95*wisp-2.*phi+clock*2.);
    float lipCore=smoothstep(-.42,.48,jets.y+.33*filaments+.66*wisp+.25*lobes);
    float channel=smoothstep(1.81,3.26,p.x)*(1.-smoothstep(.69,1.54,p.z));
    float side=smoothstep(-.91,.14,p.z);
    float scalloped=mix(.72,1.,smoothstep(.12,.61,packet+.42*tufts));
    float turn=mix(.23,.40,side)*channel;
    energy=sat(energy*.83+.17*shade+.105*lipCore-.044-.126*channel
               +turn*(lipCore-clear*.66+.18*filaments)+.05*wisp);
    vec3 l=mix(vec3(.021,.355,.428),vec3(.801,.898,.921),energy);
    l+=vec3(.033,.026,.02)*rim;
    float density=body*(5.65+1.67*crest)*(.51+aerated*1.26+.4*lipCore+.18*fingers)
                   *(1.-.54*channel*clear)*scalloped;
    float al=1.-exp(-dt*density);
    rgb+=tr*al*l;
    tr*=1.-al;
    if(tr<.013)break;
  }
  return vec4(rgb,1.-tr);
}
void main(){
  vec2 uv=gl_FragCoord.xy/resolution;
  vec3 d=normalize(basis*(invProjection*vec4(uv*2.-1.,-1.,1.)).xyz);
  vec3 h=trough(eye,d);
  vec3 col=openWater(d);
  if(h.z>0. && h.y>-.045){
    vec3 p=eye+d*h.x;
    vec3 water=interfaceLight(p,d,surfaceNormal(p));
    float through=smoothstep(-.04,.068,h.y+.017*rough(p*1.14));
    col=mix(col,water,through);
  }
  float rnd=hash(gl_FragCoord.xy);
  if(foam>0.){
    vec4 billow=barrel(eye,d,rnd);
    col=col*(1.-foam*billow.a)+foam*billow.rgb;
  }
  if(hasSubject){
    // A narrow underwater point spread softens high-contrast silhouette edges.
    vec2 px=1./resolution;
    vec2 offset=wind(vec3(d.xy*110.,clock*2.)).xy*px*.87*ripples;
    vec4 subject=.48*texture(foreground,uv+offset);
    subject+=.13*(texture(foreground,uv+vec2(px.x,0.))+texture(foreground,uv-vec2(px.x,0.))
                   +texture(foreground,uv+vec2(0.,px.y))+texture(foreground,uv-vec2(0.,px.y)));
    col=col*(1.-subject.a)+subject.rgb;
  }
  outColor=vec4(col+(.008+.068*smoothstep(.062,.19,-d.z))*(rnd-.5),1.);
}
