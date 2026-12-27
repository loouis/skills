// Regenerate the offline Three.js subset. Requires three@0.187.0 and esbuild@0.28.2.
const fs=require('node:fs');
const path=require('node:path');
const {createRequire}=require('node:module');
const root=path.resolve(__dirname,'..');
const deps=path.resolve(process.argv[2]||root);
const local=createRequire(path.join(deps,'package.json'));
const esbuild=createRequire(path.resolve(process.argv[3]||deps,'package.json'))('esbuild');
const threeRoot=path.resolve(path.dirname(local.resolve('three')),'..');
const pkg=JSON.parse(fs.readFileSync(path.join(threeRoot,'package.json'),'utf8'));
if(pkg.version!=='0.187.0'||esbuild.version!=='0.28.2') throw Error('Expected three@0.187.0 and esbuild@0.28.2');
const api='WebGLRenderer,Scene,PerspectiveCamera,Mesh,PlaneGeometry,CanvasTexture,SRGBColorSpace,ShaderMaterial,Vector2,DoubleSide,REVISION';
const result=esbuild.buildSync({stdin:{contents:"export {"+api+"} from 'three'",resolveDir:deps},
  format:'iife',bundle:true,globalName:'DeckThree',treeShaking:true,write:false,minify:true,
  // Escape shader line breaks in strings to preserve their bytes in Git.
  legalComments:'inline',target:'es2020',charset:'utf8',supported:{'template-literal':false}});
const license=fs.readFileSync(path.join(threeRoot,'LICENSE'),'utf8').trim();
fs.writeFileSync(path.join(root,'assets','three.min.js'),'/*! Three.js '+pkg.version+'\n'+license+'\n*/\n'+result.outputFiles[0].text);
