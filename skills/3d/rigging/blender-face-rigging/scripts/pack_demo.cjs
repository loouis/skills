// Pack only the study's 48 rendered frames and seven evaluated scalar channels.
'use strict';
const path = require('node:path');
const fs = require('node:fs/promises');
const assert = require('node:assert/strict');
const sharp = require('sharp');

async function main() {
  if (process.argv.length !== 5) throw Error('Usage: node pack_demo.cjs study-directory report.json new-directory');
  const [input, report, dest] = process.argv.slice(2).map(p => path.resolve(p));
  const check = JSON.parse(await fs.readFile(report, 'utf8'));
  assert(check.passed === true && check.failures.length === 0 && check.samples.length === 97);
  const tracks = JSON.parse(await fs.readFile(path.join(input, 'tracks.json'), 'utf8'));
  assert(tracks.length === 48);
  for (const [n, row] of tracks.entries()) {
    assert(Array.isArray(row) && row.length === 7 && row.every(v => Number.isFinite(v) && v >= 0 && v <= 1));
    const sample = check.samples[n * 2];
    assert.equal(sample.frame, n);
    for (const side of ['L', 'R']) {
      const eye = sample.windows[side];
      assert.equal(eye.detached, 0);
      assert.equal(eye.visible === 0, row[2] === 1);
    }
    assert(Math.abs(row[2] - sample.values.lid) < 1e-5);
    assert(Math.abs(row[6] - sample.values.arc) < 1e-5);
    assert(Math.abs(row[4] * .29 - sample.values.jaw) < 1e-5);
  }
  await fs.mkdir(dest);
  const edge = 720;
  for (let page=0; page<4; page++) {
    const tiles = [];
    for (let i=0; i<12; i++) {
      const src = path.join(input, String(page*12+i).padStart(2,'0') + '.png');
      const meta = await sharp(src).metadata();
      assert(meta.width === meta.height && meta.width >= edge && meta.format === 'png');
      tiles.push({input:await sharp(src).resize(edge).png().toBuffer(), left:i%4*edge, top:Math.floor(i/4)*edge});
    }
    await sharp({create:{width:4*edge, height:3*edge, channels:3, background:'#efd8c9'}})
      .composite(tiles).webp({quality:93, effort:5, smartSubsample:true})
      .toFile(path.join(dest, 'faces-' + page + '.webp'));
  }
  await fs.writeFile(path.join(dest, 'poses.js'), '// Look, Lift, Blink, Smile, Open, Turn, Arc support\n' +
    'const tracks = [\n' + tracks.map(v=>'  '+JSON.stringify(v)).join(',\n') + '\n];\n');
}
main().catch(e=>{ console.error(e); process.exitCode=1; });
