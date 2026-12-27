// node scripts/check-site.cjs [out-dir] [--review <sample folder>]
// Check the actual HTML, including the portable demos after processing.
// Called by build-site.cjs. No browser, package install or network required.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { ROOT, SITE } = require('./lib.cjs');
const { collection, esc, xURL } = require('./site/collection.cjs');
const { jpegSize, webpSize } = require('./site/image-size.cjs');

function checkSite(out, cards) {
  const base = SITE + '/';
  const file = rel => path.join(out, rel);
  const read = rel => fs.readFileSync(file(rel),'utf8');
  const members = cards.filter(s => !s.branch);
  const urls = new Set(), images = new Set(), titles = new Set(), descriptions = new Set();
  let references = 0, pages = 0;
  function exact(set, items, label) {
    assert.equal(items.length, set.size, label+' count');
    assert.deepEqual(new Set(items),set,label);
  }
  function unique(set, item, label) {
    assert.ok(item && !set.has(item), 'Missing or duplicate '+label+' '+item);
    set.add(item);
  }
  function links(html, page) {
    const markup = html.replace(/(<script\b[^>]*>)[\s\S]*?<\/script>/gi,'$1')
      .replace(/<!--[\s\S]*?-->/g,'').replace(/<style\b[^>]*>[\s\S]*?<\/style>/gi,'');
    const tags = markup.match(/<(?:img|a|source|script|link|video|audio|track)\b[^>]*>/gi) || [];
    for (const tag of tags) {
      for (const [,value] of tag.matchAll(/\s(?:href|src|poster|srcset)\s*=\s*["']([^"']+)["']/gi)) {
        if (/^(?:data:|#|mailto:|tel:)/i.test(value)) continue;
        for (const item of (tag.includes('srcset=') ? value.split(',') : [value])) {
          const url = new URL(item.trim().split(/\s/)[0],page);
          if (!url.href.startsWith(base)) {
            assert.ok(url.protocol==='https:' && url.origin!==new URL(base).origin, 'Invalid site link '+url.href+' on '+page);
            continue;
          }
          let local = decodeURIComponent(url.pathname.slice(new URL(base).pathname.length));
          if (!local || local.endsWith('/')) local += 'index.html';
          const target = file(local);
          assert.ok(target.startsWith(out+path.sep) && fs.existsSync(target) && fs.statSync(target).isFile(),
            'Missing '+local+' on '+page);
          references++;
        }
      }
    }
  }
  function check(s, demo=false) {
    const rel = (s?s.id+'/':'')+(demo?'demo/':'');
    const url = base+rel;
    const html = read(rel+'index.html');
    const head = html.match(/<head\b[^>]*>([\s\S]*?)<\/head>/i)?.[1];
    assert.ok(head && /<html\b[^>]*\blang=["']en/i.test(html),url+' language or head');
    const one = (re,label,source=head) => {
      const rows=[...source.matchAll(re)];
      assert.equal(rows.length,1,url+' '+label);
      return rows[0][1]||rows[0][0];
    };
    one(/<h1\b/gi,'primary heading',html);
    one(/<meta\b[^>]*name=["']viewport["']/gi,'viewport');
    const title=one(/<title>([^<]+)<\/title>/gi,'title');
    const description=one(/<meta name="description" content="([^"]+)">/gi,'description');
    unique(titles,title,'title');
    unique(descriptions,description,'description');
    const robots = one(/<meta name="robots" content="([^"]+)">/gi,'robots');
    links(html,url);
    pages++;
    if(s && !demo) {
      assert.ok(html.includes('alt="'+esc(s.info.alt)+'"') && html.includes(esc(s.info.summary)),url+' missing cover description');
      assert.equal(title,esc(s.info.title),url+' heading');
      assert.ok(html.includes('href="'+s.source+'"'),url+' GitHub source');
      assert.ok(html.includes('data-url="'+(s.branch?s.source:s.url)+'"'),url+' public share link');
      if(s.demo && s.preview)assert.ok(html.includes('data-frame="demo/preview.jpg"') && fs.existsSync(file(rel+'demo/preview.jpg')),url+' demo screenshot');
      if(s.post)assert.ok(html.includes('href="'+xURL(s.post.post)+'"'),url+' original X post');
      if(s.post?.breakdown)assert.ok(html.includes('href="'+xURL(s.post.breakdown)+'"'),url+' X breakdown');
      assert.deepEqual(jpegSize(file(s.cover)),{w:1280,h:720},s.id+' social image');
      assert.deepEqual(webpSize(file(s.cover.replace(/\.jpg$/,'.webp'))),{w:768,h:432},s.id+' small cover');
    }
    if(demo)assert.ok(html.includes('id="skill-links"'),url+' link back to its skill');
    if(s?.branch) {
      assert.ok(robots.includes('noindex') && !head.includes('rel="canonical"') &&
        !head.includes('application/ld+json') && !head.includes('property="og:url"'),url+' unlisted preview');
      return;
    }
    assert.ok(!robots.includes('noindex'),url+' accidentally excluded');
    const image=base+(s?s.cover:'assets/skills-preview.jpg');
    unique(urls,url,'public URL');
    if(s && !demo)unique(images,image,'cover');
    assert.equal(one(/<link rel="canonical" href="([^"]+)">/gi,'canonical'),url);
    for(const [field,content] of Object.entries({'og:title':title,'og:description':description,
      'og:url':url,'og:image':image,'twitter:image':image,'twitter:title':title,
      'twitter:description':description,'twitter:card':'summary_large_image'})) {
      const attr=field.startsWith('og:')?'property':'name';
      assert.equal(one(new RegExp('<meta '+attr+'="'+field+'" content="([^"]+)">','gi'),field),content,url);
    }
    const alt=one(/<meta property="og:image:alt" content="([^"]+)">/gi,'OG alt');
    assert.equal(alt,one(/<meta name="twitter:image:alt" content="([^"]+)">/gi,'X alt'),url);
    const data=JSON.parse(one(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/gi,'structured data'));
    assert.equal(data['@context'],'https://schema.org');
    const nodes=data['@graph'];
    const type=demo?'WebPage':s?'LearningResource':'CollectionPage';
    const main=nodes.find(item=>item['@type']===type);
    assert.ok(main?.url===url && main.image===image && esc(main.description)===description,url+' schema');
    if(s) {
      const path=nodes.find(n=>n['@type']==='BreadcrumbList')?.itemListElement;
      assert.equal(path?.length,demo?3:2,url+' breadcrumbs');
      assert.equal(path.at(-1).item,url);
    } else {
      assert.equal(main.mainEntity.numberOfItems,members.length);
      assert.deepEqual(main.mainEntity.itemListElement.map(n=>n.url),members.map(c=>c.url));
      assert.equal((html.match(/<article class="tile"/g)||[]).length,cards.length,'static skill links');
    }
  }
  assert.deepEqual(jpegSize(file('assets/skills-preview.jpg')),{w:1280,h:720},'gallery preview');
  check(null);
  for(const s of cards) {
    check(s);
    if(s.demo)check(s,true);
  }
  const xml=read('sitemap.xml');
  exact(urls,[...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m=>m[1]),'public sitemap');
  exact(images,[...xml.matchAll(/<image:loc>([^<]+)<\/image:loc>/g)].map(m=>m[1]),'image sitemap');
  assert.ok(read('404.html').includes('noindex'),'error page must not be indexed');
  console.log(`Checked ${pages} pages and ${references} internal references. Sitemap has ${urls.size} public URLs and ${images.size} covers.`);
}

if(require.main===module) {
  const extra=process.argv[3]==='--review'?path.resolve(process.argv[4]):null;
  checkSite(path.resolve(ROOT,process.argv[2]||'_site'),collection(extra));
}
module.exports={checkSite};
