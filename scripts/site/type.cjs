// Optional webfonts are supplied at build time by the designer. A normal
// public checkout uses installed faces and the CSS system stack.
const fs=require('node:fs'),path=require('node:path');
const {ROOT}=require('../lib.cjs');
const families = [
  ['Matter',400,'matter-400','Matter Regular','Matter-Regular'],
  ['Matter',500,'matter-500','Matter Medium','Matter-Medium'],
  ['Matter Mono',500,'matter-mono-500','Matter Mono Medium','MatterMono-Medium']
];

function typography(write,{inline=false,required=false,fontDir=process.env.SKILLS_FONT_DIR}={}) {
  if(required&&!fontDir)throw Error('Set SKILLS_FONT_DIR to your licensed Matter WOFF2 directory');
  if (fontDir) {
    const real=fs.realpathSync(fontDir),repo=fs.realpathSync(ROOT);
    if(real===repo || real.startsWith(repo+path.sep))throw Error('Keep the licensed font directory outside the repository');
  }
  return families.map(([family,weight,file,full,ps])=>{
    const src=[];
    if(fontDir){
      const data=fs.readFileSync(path.join(fontDir,file+'.woff2'));
      if (data.toString('ascii',0,4)!=='wOF2') throw Error('Expected a WOFF2 webfont for '+file);
      if (inline) src.push('url("data:font/woff2;base64,'+data.toString('base64')+'") format("woff2")');
      else {
        write('assets/'+file+'.woff2',data);
        src.push('url("'+file+'.woff2") format("woff2")');
      }
    }
    src.push('local("'+full+'")','local("'+ps+'")');
    return '@font-face{font-family:"'+family+'";font-weight:'+weight+';font-style:normal;font-display:swap;src:'+src.join(',')+'}';
  }).join('\n')+'\n';
}
module.exports={typography};
