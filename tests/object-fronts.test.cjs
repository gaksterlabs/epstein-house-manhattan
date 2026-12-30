const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname, '../tools/room-annotations.js'), 'utf8');
const furnishings = fs.readFileSync(path.join(__dirname, '../tools/reconstruction-furnishings.js'), 'utf8');

// Plan pixels → metres with the y-flip the floor registrations use: 12.7 mm per pixel.
const METRIC = {source_to_building: [0.0127, 0, 0, -0.0127, 0, 30], basis: 'test'};

function load(roles = {}, metric = METRIC) {
  const floor = {key: 'floor1', trace_sha256: 'current', plan_metric: metric};
  const context = vm.createContext({structuredClone, floor, state: {floors: [floor], object_display_roles: roles},
    $: () => ({checked: false}), planRotation: 0});
  vm.runInContext(source + '\nglobalThis.api={objectFront,objectSizeMm,resizeObjectMm,planDistanceMm,rotatedObjectPoints,' +
    'DETAILED_FURNISHING_STYLES,DETAILED_FRONTS,GENERIC_FRONTS};', context);
  return context.api;
}
const draft = (id, points = [[10, 20], [90, 20], [90, 60], [10, 60]]) =>
  ({kind: 'furnishing', id, data: {shape_type: 'rectangle', points_px: points}, undo: []});
const dir = front => Array.from(front.dir, v => v + 0);
const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} ≈ ${b}`);

test('detailed style list matches the 3D furnishing builder', () => {
  const list = furnishings.match(/const supported=new Set\(\[([\s\S]*?)\]\);/)[1];
  const supported = new Set([...list.matchAll(/'([a-z-]+)'/g)].map(m => m[1]));
  for (const style of furnishings.match(/const fitnessStyles=new Set\(\[([^\]]*)\]\)/)[1].matchAll(/'([a-z-]+)'/g)) supported.add(style[1]);
  const api = load();
  assert.deepEqual([...api.DETAILED_FURNISHING_STYLES].sort(), [...supported].sort());
  for (const style of Object.keys(api.DETAILED_FRONTS)) assert.ok(supported.has(style), style);
});

test('bed faces away from the headboard, and Turn 180° reverses it', () => {
  const api = load({bed: {style: 'bed', detailed: true}}), bed = draft('bed');
  // Long side A→B runs +x; the headboard is at B's end, so the bed faces back towards A.
  assert.deepEqual(dir(api.objectFront(bed)), [-1, 0]);
  bed.data.points_px = api.rotatedObjectPoints(bed.data.points_px, 180);
  const turned = api.objectFront(bed).dir;
  near(turned[0], 1); near(turned[1], 0);
});

test('long axis is chosen from corner A whichever side was drawn first', () => {
  const api = load({bed: {style: 'bed', detailed: true}});
  const upright = draft('bed', [[10, 20], [50, 20], [50, 120], [10, 120]]);
  assert.deepEqual(dir(api.objectFront(upright)), [0, -1]);
});

test('cupboards face their doors; generic chairs face building north', () => {
  const api = load({w: {style: 'wardrobe', detailed: true}, c: {style: 'chair', detailed: true}, s: {style: 'sofa', detailed: false}});
  assert.deepEqual(dir(api.objectFront(draft('w'))), [0, 1]);
  const chair = api.objectFront(draft('c')).dir;
  near(chair[0], 0); near(chair[1], -1);
  assert.deepEqual(dir(api.objectFront(draft('s'))), [0, 1]);
});

test('objects without a front or a role say so', () => {
  const api = load({b: {style: 'bed', detailed: false}, v: {style: 'vase', detailed: true}});
  assert.equal(api.objectFront(draft('b')).status, 'none');
  assert.equal(api.objectFront(draft('v')).status, 'none');
  assert.equal(api.objectFront(draft('x')).status, 'unstyled');
});

test('sizes in mm, and resizing keeps the centre and corner order', () => {
  const api = load(), item = draft('x'), size = api.objectSizeMm(item.data);
  near(size.width, 80 * 12.7); near(size.depth, 40 * 12.7);
  assert.equal(api.resizeObjectMm(item, 'width', 2000), true);
  near(api.objectSizeMm(item.data).width, 2000);
  const centre = item.data.points_px.reduce((c, p) => [c[0] + p[0] / 4, c[1] + p[1] / 4], [0, 0]);
  near(centre[0], 50); near(centre[1], 40);
  assert.ok(item.data.points_px[1][0] > item.data.points_px[0][0], 'A→B still runs +x');
  assert.equal(api.resizeObjectMm(item, 'depth', 5), false);
  assert.equal(load({}, null).objectSizeMm(item.data), null);
});
