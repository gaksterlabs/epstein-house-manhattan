const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.resolve(__dirname, '..', 'house-plan');
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const floors = vm.runInNewContext(script.split('(() => {')[0] + '\nFLOORS');

test('index script compiles and every direct local file link resolves', () => {
  new vm.Script(script);
  for (const match of html.matchAll(/href="([^"]+)"/g)) {
    assert.ok(fs.statSync(path.join(root, match[1])).isFile(), match[1]);
  }
});
test('all floor assets exist and match the original source-sheet mapping', () => {
  assert.equal(floors.length, 7);
  floors.forEach((floor,i) => {
    assert.equal(floor.key, i === 0 ? 'basement' : String(i));
    assert.equal(path.basename(floor.pdf), `EFTA00000${771+i}.pdf`);
    for (const key of ['svg','trace','source','raw','pdf']) {
      if (i === 0 && ['svg','trace'].includes(key)) assert.equal(floor[key], null);
      else assert.ok(fs.statSync(path.join(root, floor[key])).isFile(), `${floor.name}: ${key}`);
    }
  });
});
test('standalone viewer links back to the file index', () => {
  const viewer = fs.readFileSync(path.join(root,'../3d-models/9E71_3d_viewer_offline.html'),'utf8');
  assert.match(viewer, /href="\.\.\/house-plan\/index\.html"[^>]*id="file-index"/);
});

test('original HTML entry points redirect to the relocated application', () => {
  for (const [entry, target] of [['index.html', 'house-plan/index.html'],
    ['9E71_3d_viewer_offline.html', '3d-models/9E71_3d_viewer_offline.html']]) {
    const redirect = fs.readFileSync(path.join(root, '..', entry), 'utf8');
    assert.equal(redirect.match(/content="0;url=([^"]+)"/)[1], target);
    assert.ok(fs.statSync(path.join(root, '..', target)).isFile());
  }
});
