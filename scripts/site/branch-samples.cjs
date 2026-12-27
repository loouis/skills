// node scripts/site/branch-samples.cjs <new temporary folder>
// Local review only. Export the eight examples without switching branches.
const fs = require('node:fs'), path = require('node:path');
const { execFileSync } = require('node:child_process');
const { ROOT, listSkills } = require('../lib.cjs');
const notes = require('./branch-notes.json');
if (!process.argv[2]) throw Error('Choose a fresh folder outside the repository');
const target = path.resolve(process.argv[2]);
if (target === ROOT || target.startsWith(ROOT + path.sep) || fs.existsSync(target)) throw Error('Select a new folder outside the checkout');
fs.mkdirSync(target);
const existing = new Set(listSkills().map(s=>s.name));
const samples = {};
const git = (...args) => execFileSync('git', args, { cwd: ROOT, maxBuffer: 48*1024*1024 });
const branches = [...new Set(Object.values(notes).map(row=>row.branch).filter(Boolean))];
for (const branch of branches) {
  const names = Object.keys(notes).filter(id=>notes[id].branch === branch && !existing.has(id));
  if (!names.length) continue;
  const ref = git('rev-parse', '--verify', 'refs/remotes/origin/' + branch + '^{commit}').toString().trim();
  const pages = JSON.parse(git('show',ref+':scripts/skill-pages.json'));
  for (const id of names) {
    if (!pages[id] || !/^skills\/[a-z0-9-]+\/[a-z0-9-]+\/[a-z0-9-]+$/.test(notes[id].folder)) throw Error('Invalid sample ' + id);
    samples[id] = pages[id];
  }
  execFileSync('tar',['-x','-C',target], { input:git('archive', ref, '--', ...names.map(id=>notes[id].folder)) });
  console.log('Included', names.length, 'examples from', branch, ref.slice(0,7));
}
fs.writeFileSync(path.join(target,'samples.json'), JSON.stringify(samples, null, 2)+'\n');
