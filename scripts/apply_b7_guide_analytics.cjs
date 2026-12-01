/* Only the Beer Sheva guide, after generation and public staging. */
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const MARK = '<script defer src="/assets/b7-guide-analytics.js?v=20261201-1"></script>';
const direct = /G-WLEELK1WXG|googletagmanager\.com\/(?:gtag\/js|gtm\.js)|google-analytics\.com\/analytics\.js/i;
function transform(html, name) {
  if (/<meta\b[^>]*http-equiv\s*=\s*["']?refresh\b/i.test(html) || !/<body\b/i.test(html)) return null;
  const count = html.split(MARK).length - 1;
  if (count > 1 || direct.test(html)) throw new Error('Existing or duplicate analytics: ' + name);
  if (count === 1) return html;
  if (!/<\/head\s*>/i.test(html)) throw new Error('No head: ' + name);
  return html.replace(/<\/head\s*>/i, MARK + '\n$&');
}
function* htmlFiles(dir) {
  for (const entry of fs.readdirSync(dir,{withFileTypes:true})) {
    const p = path.join(dir,entry.name);
    if (entry.isDirectory()) yield* htmlFiles(p);
    else if (entry.isFile() && /\.html$/i.test(entry.name)) yield p;
  }
}
function run(root) {
  const guide = path.join(root,'events-preview','beer-sheva');
  const required = ['index.html','category.html','cinema/index.html','restaurants.html','attractions.html'];
  for (const file of required) assert.ok(fs.statSync(path.join(guide,file)).isFile(),file);
  for (const file of ['b7-guide-analytics.js','b7-guide-page-view.html']) assert.ok(fs.statSync(path.join(root,'assets',file)).isFile(),file);
  const covered = new Set();
  for (const file of htmlFiles(guide)) {
    const original = fs.readFileSync(file,'utf8');
    const changed = transform(original,file);
    if (changed === null) continue;
    if (changed !== original) fs.writeFileSync(file,changed,'utf8');
    const read = fs.readFileSync(file,'utf8');
    assert.equal(read.split(MARK).length,2,file);
    covered.add(path.relative(guide,file).split(path.sep).join('/'));
  }
  for (const file of required) assert.ok(covered.has(file),file);
  assert.ok([...covered].some(file=>/^movies\/[^/]+\/index\.html$/.test(file)), 'No generated film details tagged');
  console.log('Beer Sheva guide: '+covered.size+' public HTML pages tagged');
}
if (require.main === module) {
  const sample='<html><head></head><body></body></html>';
  const added=transform(sample,'test');
  assert.equal(transform(added,'test'),added);
  assert.equal(transform('<head><meta http-equiv="refresh" content="0;URL=/"></head><body></body>','fixture'),null);
  assert.throws(()=>transform(added.replace('</head>',MARK+'</head>'),'duplicate'));
  assert.throws(()=>transform(sample.replace('</head>','<script src="https://www.googletagmanager.com/gtm.js"></script></head>'),'existing tag'));
  assert.ok(process.argv[2],'Public artifact root required');
  run(process.argv[2]);
}
module.exports = {transform,run};
