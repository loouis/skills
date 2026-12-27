// node scripts/build-site.cjs [out-dir] [--review <folder from branch-samples.cjs>]
// GitHub Pages uses the first argument only. Local review links are also file:// safe.
const fs=require('node:fs'), path=require('node:path');
const { ROOT }=require('./lib.cjs');
const { collection }=require('./site/collection.cjs');
const { listing, skillPage, notFound, symbol }=require('./site/pages.cjs');
const { demoHTML, sitemap }=require('./site/seo.cjs');

const out=path.resolve(ROOT,process.argv[2]||'_site');
if (process.argv[3] && (process.argv[3]!=='--review' || !process.argv[4])) throw Error('Expected --review <samples folder>');
const extra=process.argv[3] ? path.resolve(process.argv[4]) : null;
const end=extra?'index.html':'';
const cards=collection(extra);
const live=cards.filter(s=>!s.branch), samples=cards.filter(s=>s.branch);
const marker='.skills-site';
if (out===ROOT || ROOT.startsWith(out+path.sep) || (extra && (extra===out || extra.startsWith(out+path.sep)))) throw Error('Refusing to overwrite source folders.');
if (fs.existsSync(out) && (fs.lstatSync(out).isSymbolicLink() || (fs.readdirSync(out).length && !fs.existsSync(path.join(out,marker))))) throw Error(out+' is not an empty gallery build folder');
for (const s of cards) {
  if (fs.existsSync(path.join(s.dir,'index.html'))) throw Error(s.rel+'/index.html would clash with the skill page');
  for (const img of [s.image,s.image.replace(/\.jpg$/,'.webp')]) if (!fs.existsSync(img)) throw Error('Missing cover. Run scripts/site/render-covers.cjs for '+s.id);
}
function write(rel,content) {
  const p=path.join(out,rel);
  fs.mkdirSync(path.dirname(p),{recursive:true});
  fs.writeFileSync(p,content);
}
const copy=(from,to)=>write(to,fs.readFileSync(from));
fs.rmSync(out,{recursive:true,force:true});
write(marker,'');
for (const asset of ['gallery.css','gallery.js']) copy(path.join(__dirname,'site',asset),'assets/'+asset);
copy(path.join(ROOT,'assets/skills-preview.jpg'),'assets/skills-preview.jpg');
write('assets/mark.svg',symbol.replace('<svg ','<svg xmlns="http://www.w3.org/2000/svg" '));
for (const s of cards) {
  fs.cpSync(s.dir,path.join(out,s.id),{recursive:true,filter:src=>!['.DS_Store','__pycache__'].includes(path.basename(src))});
  copy(s.image,s.cover);
  copy(s.image.replace(/\.jpg$/,'.webp'),s.cover.replace(/\.jpg$/,'.webp'));
  if (s.demo) {
    const page=s.id+'/demo/index.html';
    write(page,demoHTML(s,fs.readFileSync(path.join(out,page),'utf8'),end));
  }
  write(s.id+'/index.html',skillPage(s,s.branch?samples:live,end));
}
write('index.html',listing(cards,end));
write('404.html',notFound());
write('sitemap.xml',sitemap(cards));
require('./check-site.cjs').checkSite(out,cards);
console.log(`Built ${live.length} skills and ${live.filter(s=>s.demo).length} demos, plus ${samples.length} unlisted previews.`);
