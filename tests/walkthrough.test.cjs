const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const html = fs.readFileSync(path.join(__dirname, '..', '3d-models/9E71_3d_viewer_offline.html'), 'utf8');
const model = html.slice(html.lastIndexOf('const M ='), html.indexOf('/* WALK_DATA_START */'));
const data = html.split('/* WALK_DATA_START */')[1].split('/* WALK_DATA_END */')[0];
const geometry = html.split('/* WALK_GEOMETRY_START */')[1].split('/* WALK_GEOMETRY_END */')[0];
const {M, W, D} = vm.runInNewContext(model + data + geometry + '\n({M, W:WalkGeometry, D:WALK_DATA})');

test('all embedded scripts compile', () => {
  for (const script of html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)) new vm.Script(script[1]);
});
test('room lookup uses boundaries, including concave polygons, without a nearest-letter fallback', () => {
  assert.equal(W.roomAt('1', 39, 15).code, 'A');
  assert.equal(W.roomAt('1', 25, 10).code, '');
  assert.equal(W.roomAt('basement', 27.5, 73).code, 'JJ');
  assert.equal(W.roomAt('1', -5, 15), null);
  assert.equal(W.inRing(3, 3, [[0,0],[4,0],[4,1],[1,1],[1,4],[0,4]]), false);
});
test('embedded boundaries match the traced source and preserve repeated codes', () => {
  const source = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'house-plan/9E71_all_floors_geometry.json'), 'utf8'));
  for (const [key, lv] of Object.entries(source.levels)) {
    const rooms = key === 'basement' ? lv.zones : lv.spaces;
    assert.equal(JSON.stringify(D[key].map(r => r.polygon)), JSON.stringify(rooms.filter(r => r.polygon).map(r => r.polygon)));
    assert.equal(JSON.stringify(D[key].map(r => r.code)), JSON.stringify(rooms.filter(r => r.polygon).map(r => r.code || r.zone || '')));
  }
  assert.equal(D['5'].filter(r => r.code === 'FF').length, 3);
});
test('human eye height follows the lowered entrance, steps, and main floor', () => {
  const lv = M.levels[1];
  assert.ok(Math.abs(W.EYE_HEIGHT * .3048 - 1.65) < 1e-9);
  assert.equal(W.surface(M, lv, 25, 5), 4.4);
  assert.equal(W.surface(M, lv, 25, 13), 4.91);
  assert.equal(W.surface(M, lv, 39, 15), 9.5);
});
test('floor edges and shafts block movement with a body margin and no tunnelling', () => {
  const lv = M.levels[2];
  assert.equal(W.canStand(M, lv, 43, 32), false); // elevator void
  assert.equal(W.canStand(M, lv, .2, 20), false);
  const moved = W.move(M, lv, {x:39,y:32}, 10, 0);
  assert.ok(moved.x < 40.1, JSON.stringify(moved));
  assert.ok(W.canStand(M, lv, moved.x, moved.y));
  const edge = W.move(M, lv, {x:10,y:20}, -100, 0);
  assert.ok(edge.x >= W.RADIUS - .001);
});
test('floor switching recovers from walls, shafts and different footprints', () => {
  for (const lv of M.levels) {
    const p = W.findStandingPoint(M, lv, {x:43,y:32});
    assert.ok(p, lv.key);
    assert.ok(W.canStand(M, lv, p.x, p.y), lv.key);
    assert.equal(W.inWall(M, lv, p.x, p.y), false, lv.key);
  }
});
test('doorless partitions allow passage, and supported diagonal movement slides at edges', () => {
  const lv = M.levels[1];
  const moved = W.move(M, lv, {x:39,y:24}, 0, 5);
  assert.ok(moved.y > 28.9, 'existing partition between A and the hall permits crossing');
  const slid = W.move(M, lv, {x:49,y:20}, 5, 3);
  assert.ok(slid.x < 50 && slid.y > 22.9);
});
test('every coded area has a reachable jump point inside its own boundary', () => {
  for (const lv of M.levels) {
    for (const room of D[lv.key].filter(r => r.code)) {
      const p = W.findStandingPoint(M, lv, null, room.polygon);
      assert.ok(p, `${lv.key}: ${room.code}`);
      assert.equal(W.roomAt(lv.key, p.x, p.y).code, room.code);
      assert.equal(W.inWall(M, lv, p.x, p.y), false);
    }
  }
});
