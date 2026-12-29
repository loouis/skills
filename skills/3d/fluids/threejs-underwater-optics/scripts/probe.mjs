// Scalar reference for the geometry in the section viewer. A column may
// cross the water surface more than once. Return hits from reef to sky.
export function column(sim,x,seconds){
  const {values,width,height,depth,first,fps,h,xmin,zmin}=sim;
  const i=Math.floor((x-xmin)/h),f=Math.round((seconds-first)*fps);
  if(!Number.isFinite(i+f)||i<0||i>=width||f<0||f>=depth)throw RangeError('Outside the simulated section');
  let k=(f*height*width+i)*4;
  const hits=[];
  for(let j=1;j<height;j++){
    const a=values[k];k+=width*4;
    const b=values[k];
    if((a<0)!==(b<0))hits.push(zmin+(j-.5+a/(a-b))*h);
  }
  return hits;
}
export function split(degrees,index=1.333){
  if(!(degrees>=0 && degrees<=90 && index>1)) throw RangeError('Expected 0–90 degrees and a water index above 1');
  const a=degrees*Math.PI/180,ci=Math.cos(a),s=index*Math.sin(a);
  if(s>=1) return {exit:null,reflection:1};
  const ct=Math.sqrt(1-s*s);
  const rs=(index*ci-ct)/(index*ci+ct),rp=(ci-index*ct)/(ci+index*ct);
  return {exit:Math.asin(s)*180/Math.PI,reflection:(rs*rs+rp*rp)/2};
}
