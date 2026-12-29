precision highp float;
precision highp sampler3D;
uniform sampler3D field,liquid,transport;
uniform vec2 renewal;
uniform vec2 shore,drift;
uniform vec4 wave;
uniform vec3 origin,invSize,impact;
uniform float breakerSpeed;
uniform bool section;
uniform sampler2D foreground,tube;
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

// Delayed sections share the same travelling crest. At constant along-crest
// coordinate the section evolves at exactly one simulation second per second.
vec3 tankPoint(vec3 p){
  float phase=(dot(p.xy,vec2(shore.y,-shore.x))+drift.y-wave.y)/wave.w;
  float x=(dot(p.xy,shore)+drift.x-wave.x)/wave.z;
  return impact+vec3(x-breakerSpeed*phase,p.z/wave.z,clock-phase);
}
vec4 waterAt(vec3 q){
  vec3 st=(q-origin)*invSize;
  vec4 f=texture(liquid,st);
  float valid=smoothstep(0.,.045,min(st.z,1.-st.z))*smoothstep(.0,.035,min(st.x,1.-st.x));
  return mix(vec4(q.y-5.5,0.,q.xy),f,valid);
}
// Resolve surface corrugations smaller than a grid cell. Sample in the
// translating section frame so primary, normal and transmitted rays agree.
float chop(vec3 q){
  float along=(clock+impact.z-q.z)*wave.w+wave.y;
  vec3 t=vec3(q.x-.54*q.z,along,q.y);
  t.xy+=.15*wind(t*vec3(1.9,1.7,.8)).xy;
  vec3 k=t*vec3(1.32,1.05,.76);
  float cap=wind(floor(k)+smoothstep(vec3(0.),vec3(1.),fract(k))+.5).y;
  return ripples*(.115*cap+.027*wind(t*vec3(4.9,4.2,1.4)).z);
}
float boundary(vec3 q){return waterAt(q).r+chop(q);}
float heightAt(vec3 p){return boundary(tankPoint(p));}
vec3 gradient(vec3 p){
  vec2 e=vec2(.184,0.);
  return normalize(vec3(heightAt(p+e.xyy)-heightAt(p-e.xyy),
                        heightAt(p+e.yxy)-heightAt(p-e.yxy),
                        heightAt(p+e.yyx)-heightAt(p-e.yyx))+vec3(.0,.0,.0001));
}
vec3 surfaceNormal(vec3 p,vec3 m){
  vec3 q=p-vec3(.41,-.7,.1)*clock;
  q+=.165*wind(q*1.75).xyz;
  vec3 chop=wind(q*vec3(3.,5.,4.)).xyz*.142+wind(q*vec3(9.,15.,5.)).zwy*.086+
            wind(q*vec3(24.,44.,22.)).xzy*.057+wind(q*vec3(74.,122.,50.)).zyx*.029;
  return normalize(m+ripples*(chop*.48+wind(q*vec3(2.8,4.1,3.1)).yzx*swell));
}
// A second crossing in the air ray sees the actual back of the lip or the
// inside of the barrel. Outside light is visible only through its opening.
vec3 airLight(vec3 p,vec3 w){
  vec3 q=tankPoint(p),v=tankPoint(p+w)-q;
  float t=.185;
  vec3 blue=sky+vec3(.056,.035,.029)*(1.-w.z)+rough((p+w*3.)*2.)*.023;
  float closest=1.;
  float aperture=0.;
  for(int j=0;j<21;j++){
    vec3 a=q+t*v;
    vec4 f=waterAt(a);
    if(abs(f.x)<.21)f.x+=chop(a);
    aperture=max(aperture,f.x);
    closest=min(closest,f.x);
    if(f.x<-.012){
      vec3 pos=p+t*w;
      vec3 tex=pos+wind(pos*4.1).xyz*.16;
      float lace=rough(tex*vec3(6.,9.,4.))+.49*rough(tex*23.);
      float light=.75+.11*w.z+.05*pos.z+.35*lace+.28*foam*smoothstep(.003,.15,f.y);
      return mix(blue,mix(vec3(.15,.51,.61),milk,sat(light)),smoothstep(.036,.44,aperture)*(1.-smoothstep(3.,6.7,t)));
    }
    t+=clamp(f.x*.79,.097,.67);
    if(t>7.)break;
  }
  if(hasOutside)return texture(outside,w).rgb;
  return mix(blue,milk,.19*(1.-smoothstep(.0,.23,closest)));
}
vec3 interfaceLight(vec3 p,vec3 d,vec3 n,float bubbles){
  float ci=sat(dot(d,n)), k=1.-eta*eta*(1.-ci*ci);
  vec3 transmitted=refract(d,-n,eta), reflected=reflect(d,-n);
  float ct=sqrt(max(k,0.));
  float fresnel=.5*(sq((eta*ci-ct)/max(.001,eta*ci+ct))+
                    sq((ci-eta*ct)/max(.001,ci+eta*ct)));
  vec3 air=k>0.?airLight(p,transmitted):vec3(0.);
  vec3 q=p+reflected*.57-vec3(.41,-.7,.1)*clock;
  q.y+=.28*q.x+.20*sin(1.6*q.x)+.1*wind(q*4.).z;
  q+=wind(q*vec3(5.,10.,4.)).xyz*.065 + .059*wind(q*2.4).xyz;
  float lace=rough(q*vec3(6.3,24.,6.));
  float veils=rough((q+vec3(0.,-.31*q.x,0.))*vec3(9.,52.,14.));
  float glint=exp(-abs(k)*20.);
  vec3 mirror=mix(vec3(.12,.43,.476),vec3(.58,.735,.754),sat(.205+glint+.49*lace+.21*veils+.19*exp(-abs(k)*2.)));
  vec3 col=mix(air,mirror,k>0.?sat(fresnel):1.);
  col=mix(col,milk,.8*foam*smoothstep(.008,.12,bubbles));
  col+=glint*vec3(.21,.186,.177)*(1.-sat(bubbles*6.));
  // Backlit spray and the thickness above the first boundary scatter sky
  // into the mirror near the turning lip.
  vec3 here=tankPoint(p);
  vec4 roof=waterAt(here+vec3(0.,.71,0.));
  float thick=1.-smoothstep(-.24,.61,roof.x);
  float wrap=smoothstep(-.29,.08,here.z-impact.z+.12*lace);
  float transmit=smoothstep(-.74,.49,p.z+.23*veils);
  float mist=foam*transmit*(.22*thick+.69*wrap)*(.82+.32*lace+.18*veils);
  vec4 path=texture(transport,(here-origin)*invSize);
  float sectionY=(clock+impact.z-here.z)*wave.w+wave.y;
  float weight=smoothstep(.05,.96,abs(mod((here.z-renewal.x)*renewal.y,2.)-1.));
  float fibres=mix(rough(vec3(here.xy+path.xy,sectionY)*vec3(3.3,12.,1.43)),
                   rough(vec3(here.xy+path.zw,sectionY)*vec3(3.3,12.,1.43)),weight);
  float film=foam*wrap*smoothstep(.025,.55,fibres+.41*lace+.19*veils);
  mist+=film*.39;
  float face=1.-smoothstep(-.18,.205,here.z-impact.z+.066*lace);
  col=mix(col,sky+.035*lace,face*.95*smoothstep(.33,.73,d.z-.44*d.x));
  col=mix(col,vec3(.18,.466,.499),face*.52*(1.-smoothstep(.0,.34,d.z)));
  // The foam spilling down the far side also lights the thin lip. Sample
  // along the local section, in the same volume as the direct water ray.
  vec3 lower=here+vec3(-.08,-.38,.025);
  float returnAir=waterAt(lower).y+.54*waterAt(lower+vec3(-.36,-.15,.024)).y;
  float aerated=smoothstep(.001,.065,returnAir)*foam;
  mist+=aerated*(.68+.24*lace+.33*veils+.23*fibres);
  return mix(col,milk,sat(mist)*(1.-.68*face));
}
// Refracted illumination on a receding, slightly mottled floor.
float causticNet(vec2 p){
  vec2 q=p+.54*wind(vec3(p*.86,clock*.35)).xy;
  float a=wind(vec3(q*1.65,clock*.61)).x;
  float b=wind(vec3(q*1.94,clock*.7+13.)).y;
  return exp(-abs(a)*18.)*.85+exp(-abs(b)*23.)*.42;
}
vec3 openWater(vec3 d){
  float dist=clamp((-2.22-eye.z)/min(-.001,d.z),0.,32.);
  vec3 p=eye+d*dist;
  vec3 path=eye+5.6*d;
  float shade=smoothstep(.03,.44,tankPoint(path).z-impact.z);
  float beam=rough(vec3((path.xz-vec2(.29,.0)*path.z)*vec2(2.8,.25),clock*.5));
  float base=smoothstep(-.079,.09,d.z);
  vec3 haze=mix(vec3(.265,.601,.648),vec3(.373,.685,.725),base);
  haze=mix(haze,deep,shade*.92)+shafts*(beam*.053+.009);
  if(d.z>=-.01) return haze;
  float sand=rough(p*3.)+.5*rough(p*22.);
  float light=caustics*causticNet(p.xy*vec2(.653,.402));
  shade=sat(shade+.6*rough(p*.35));
  vec3 bed=mix(vec3(.198,.389,.424),vec3(.063,.279,.306),shade)
           +(.086*sand+.142*light)*(1.-shade*.73);
  return mix(bed,haze,smoothstep(6.,19.5,dist));
}


// Volume extinction in the entrained water. Fold the fine texture with
// Lagrangian marker positions. Light extinction comes from the column above.
vec4 scatter(vec3 p,vec3 q,vec4 state,float ds){
  float along=dot(p.xy,vec2(shore.y,-shore.x))+drift.y;
  vec3 uv=vec3(state.z,along,state.w);
  vec4 offset=texture(transport,(q-origin)*invSize);
  vec3 a=vec3(q.xy+offset.xy,along);
  vec3 b=vec3(q.xy+offset.zw,along);
  float w=abs(mod((q.z-renewal.x)*renewal.y,2.)-1.);
  vec2 blend=normalize(smoothstep(.06,.94,vec2(1.-w,w)));
  // Group the air on sheets along the peel direction. The computed
  // departure points stretch and overturn those sheets with the liquid.
  a.x-=.63*a.z;b.x-=.63*b.z;
  a+=.13*wind(a*vec3(2.3,2.7,1.32)).xyz;
  b+=.13*wind(b*vec3(2.3,2.7,1.32)).xyz;
  vec3 scale=vec3(3.6,6.5,1.35);
  float fold=dot(blend,vec2(rough(a*scale),rough(b*scale)));
  float strand=dot(blend,vec2(wind(a*scale*vec3(2.1,2.5,1.4)).x,wind(b*scale*vec3(2.1,2.5,1.4)).x));
  vec3 drifted=vec3(q.x,along,q.y)-vec3(3.7,0.,.28)*q.z;
  vec3 e=wind(drifted*vec3(2.3,1.6,2.7)).xyz;
  float detail=.96*fold+.24*strand+.27*rough((drifted+e*.17)*vec3(4.7,3.6,6.));
  float fines=wind(uv*vec3(3.7,5.,6.1)).y+.52*wind(drifted*38.).z;
  // Follow the measured centre of the enclosed air. The angular coordinate
  // starts at the plunging tip, then runs down, under and back up the face.
  vec4 core=texture(tube,vec2((q.z-origin.z)*invSize.z,.5));
  vec2 arm=q.xy-core.xy;
  float rad=length(arm);
  float angle=atan(-arm.y,arm.x+1e-6);
  if(angle<-.75)angle+=6.2831853;
  float age=q.z-impact.z;
  float arcSpeed=mix(4.1,5.35,smoothstep(4.1,6.2,q.y));
  float phase=angle-age*arcSpeed/max(1.04,core.z);
  float radius=rad-core.z;
  vec3 ribbon=vec3(5.2*radius,1.87*phase,2.4*along);
  vec3 rope=wind(ribbon*vec3(.5,.81,.57)).xyz;
  ribbon+=.78*rope+.32*e+.29*fold;
  float knots=rough(ribbon)+.36*wind(ribbon*vec3(2.4,1.4,1.95)).w;
  float twist=sin(3.3*ribbon.x+3.1*rope.y+.7*ribbon.y+1.32*knots);
  float thread=smoothstep(.14,.52,knots+.21*twist);
  float turn=core.w*smoothstep(.005,.16,age)*(1.-smoothstep(.67,1.45,radius))
            *smoothstep(-.73,.22,angle)*(1.-smoothstep(3.8,5.44,angle));
  detail=mix(detail,.92*knots+.23*twist+.26*detail,.69*turn);
  float froth=sat(.51+1.12*detail+.52*e.x+.24*fines);
  float amount=waterAt(q+vec3(.16*e.x+.09*detail,.26*e.y+.06*fines,.027*e.z)).y*foam;
  amount*=mix(1.,.27+1.05*thread,turn);
  float above=waterAt(q+vec3(-.21,.34,0.)).y;
  float shadow=above+.54*waterAt(q+vec3(-.36,.7,0.)).y;
  float light=exp(-3.16*shadow);
  float edge=1.-smoothstep(.025,.235,amount);
  float energy=sat(.098+.815*light+.71*detail+.20*fines+.27*e.y+.065*state.x+.066*p.z+.23*edge+
                   turn*(.34*thread+.122*twist-.093)+.22*(1.-smoothstep(.10,.39,age)));
  energy+=.25*smoothstep(.33,1.,state.x+1.43)*(1.-smoothstep(.045,.22,amount));
  vec3 scattered=mix(vec3(.003,.357,.432),milk,sat(energy));
  float coreStrength=1.-smoothstep(.07,.39,age);
  float depthGate=smoothstep(3.69,4.27,q.y+.109*detail);
  float density=depthGate*mix(.66,1.16,coreStrength)*27.*pow(amount,.85)*(.004+froth*froth*froth*3.1);
  return vec4(scattered,1.-exp(-ds*density));
}
// The diagnostic is a direct cut through exactly the same 3-D texture.
vec3 cutaway(vec2 uv){
  vec3 q=impact+vec3((uv.x-.51)*15.,(uv.y-.31)*8.4375,clock);
  vec4 a=waterAt(q);
  vec3 c=sky+.13*(1.-uv.y);
  if(a.x<0.){
    c=mix(vec3(.01,.208,.275),vec3(.09,.642,.691),exp(.67*a.x));
    float lines=cos(17.*a.w+.8*sin(a.z*2.));
    c+=.035*lines+.18*exp(20.*a.x);
    c=mix(c,milk,foam*smoothstep(.003,.31,a.y));
  }
  float rise=.5*log(1.+exp(1.2*(q.x-41.)));
  float reef=3.7-.5*log(1.+exp(2.*(3.7-rise)));
  if(q.y<reef)c=vec3(.045,.15,.18)+.025*rough(q*7.);
  return c;
}
void main(){
  vec2 uv=gl_FragCoord.xy/resolution;
  if(section){outColor=vec4(cutaway(uv),1.);return;}
  vec3 d=normalize(basis*(invProjection*vec4(uv*2.-1.,-1.,1.)).xyz);
  float rnd=hash(gl_FragCoord.xy);
  vec3 col=openWater(d);
  vec3 o=tankPoint(eye),v=tankPoint(eye+d)-o;
  float ds=11./float(STEPS),t=ds*(.29+.70*rnd),prev=0.;
  vec3 haze=vec3(0.);
  float tr=1.;
  float end=d.z<-.001?min(11.,(-2.22-eye.z)/d.z):11.;
  float subjectRange=length(eye);
  vec3 front=vec3(0.);
  float clear=1.;
  for(int i=0;i<STEPS;i++,t+=ds){
    if(t>end)break;
    vec3 q=o+t*v;
    vec4 a=waterAt(q);
    if(abs(a.x)<.21)a.x+=chop(q);
    if(a.x>0.){
      float high=t,low=prev;
      for(int j=0;j<6;j++){
        float mid=.5*(high+low);
        if(boundary(o+v*mid)>.0)high=mid;else low=mid;
      }
      vec3 p=eye+high*d;
      vec3 n=surfaceNormal(p,gradient(p));
      col=mix(interfaceLight(p,d,n,a.y),col,max(smoothstep(4.9,10.4,high),.62*(1.-smoothstep(-.14,.09,d.z))));
      break;
    }
    if(foam>0. && a.y>.00035){
      vec4 f=scatter(eye+t*d,q,a,t-prev);
      haze+=tr*f.a*f.rgb;
      tr*=1.-f.a;
      if(t<subjectRange-.32){front=haze;clear=tr;}
      if(tr<.009)break;
    }
    prev=t;
  }
  col=col*tr+haze;
  if(hasSubject){
    // A narrow underwater point spread softens high-contrast silhouette edges.
    vec2 px=1./resolution;
    vec2 offset=wind(vec3(d.xy*110.,clock*2.)).xy*px*.87*ripples;
    vec4 subject=.48*texture(foreground,uv+offset);
    subject+=.13*(texture(foreground,uv+vec2(px.x,0.))+texture(foreground,uv-vec2(px.x,0.))
                   +texture(foreground,uv+vec2(0.,px.y))+texture(foreground,uv-vec2(0.,px.y)));
    col=col*(1.-subject.a)+subject.rgb*clear+front*subject.a;
  }
  outColor=vec4(col+(.008+.068*smoothstep(.062,.19,-d.z))*(rnd-.5),1.);
}
