// Scalar reference for the still trough and a flat local interface.
// Use this to check scene scale and media order before adding detail.
export function crossing(origin,direction){
  const [x,y,z]=origin;
  const length=Math.hypot(...direction);
  if(!length) throw RangeError('Expected a nonzero direction');
  const [dx,dy,dz]=direction.map(v=>v/length);
  const a=.055*dy*dy,b=dz-.11*(y-2)*dy,c=.055*(y-2)**2-.22-z;
  if(c<=0) throw RangeError('Start below the surface');
  const disc=b*b-4*a*c;
  if(b<=0||disc<0)return null;
  const distance=2*c/(b+Math.sqrt(disc));
  return {distance,point:[x+distance*dx,y+distance*dy,z+distance*dz]};
}
export function split(degrees,index=1.333){
  if(!(degrees>=0 && degrees<=90 && index>1)) throw RangeError('Expected 0–90 degrees and a water index above 1');
  const a=degrees*Math.PI/180,ci=Math.cos(a),s=index*Math.sin(a);
  if(s>=1) return {exit:null,reflection:1};
  const ct=Math.sqrt(1-s*s);
  const rs=(index*ci-ct)/(index*ci+ct),rp=(ci-index*ct)/(ci+index*ct);
  return {exit:Math.asin(s)*180/Math.PI,reflection:(rs*rs+rp*rp)/2};
}
