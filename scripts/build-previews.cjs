// node scripts/build-previews.cjs [skill-name ...]
// Renders every skill's demo/index.html to demo/preview.jpg (1280 x 720).
// Run scripts/site/render-covers.cjs to update the gallery and README art.
// A demo can define window.__demoPose() to set up the frame worth showing
// (the gooey demos use it to freeze an edge mid-pull). Needs puppeteer:
//   npm i --no-save puppeteer   (or point NODE_PATH at an install that has it)
const fs = require('node:fs'), path = require('node:path'), { pathToFileURL } = require('node:url');
let puppeteer;
try { puppeteer = require('puppeteer'); } catch { console.error('puppeteer not found: npm i --no-save puppeteer, or set NODE_PATH'); process.exit(1); }
const root = path.resolve(__dirname, '..', 'skills');
const only = process.argv.slice(2);
const demos = [];
(function walk(dir) {
  for (const name of fs.readdirSync(dir)) {
    const full = path.join(dir, name);
    if (!fs.statSync(full).isDirectory()) continue;
    const html = path.join(full, 'demo', 'index.html');
    if (fs.existsSync(path.join(full, 'SKILL.md'))) { if (fs.existsSync(html) && (!only.length || only.includes(name))) demos.push({ name, html }); }
    else walk(full);
  }
})(root);
(async () => {
  const browser = await puppeteer.launch({ headless: true, args: ['--enable-unsafe-swiftshader'] });
  for (const d of demos) {
    const page = await browser.newPage();
    await page.setViewport({ width: 1280, height: 720, deviceScaleFactor: 1 });
    await page.goto(pathToFileURL(d.html).href, { waitUntil: 'load' });
    await page.evaluate(() => document.fonts && document.fonts.ready);
    await page.evaluate(() => typeof window.__demoPose === 'function' && window.__demoPose());
    await new Promise(r => setTimeout(r, 150));
    // viewport-only capture: a beyond-viewport capture resizes the page, which wipes canvases
    await page.screenshot({ path: path.join(path.dirname(d.html), 'preview.jpg'), type: 'jpeg', quality: 82, captureBeyondViewport: false });
    await page.close();
    console.log('preview', d.name);
  }
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
