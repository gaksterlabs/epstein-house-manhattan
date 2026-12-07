const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname, '../tools/room-annotations.js'), 'utf8');
const ring = (x, y, w, h) => [[x,y],[x+w,y],[x+w,y+h],[x,y+h],[x,y]];
const space = (id, coordinates, type = 'Polygon') => ({entity_id: id, logical_room_id: id.split('-S')[0], entity_type: 'physical_space', geometry_px: {type, coordinates}});

function setup() {
  const elements = new Map(), calls = [], photographs = [{image_id: 'linked-photo'}];
  const floors = ['cellar', 'floor1', 'floor2', 'floor6', 'floor10'].map((key, i) => ({key, floor_id: key === 'cellar' ? 'Cellar' : 'F' + key.slice(5),
    trace_sha256: 'current', dimensions_px: [1344, 2400], entities: [space(`F${i}-A-S1`, [ring(0,0,100,100), ring(40,40,20,20)]),
      space(`F${i}-B-S1`, [[ring(200,0,100,100)], [ring(400,0,100,100)]], 'MultiPolygon')]}));
  const context = vm.createContext({structuredClone, URLSearchParams, Option: class {}, state: {floors, photographs}, floor: floors[1], box: [0,0,1344,2400],
    displayedRoomName: r => r.entity_id.endsWith('A-S1') ? 'Study' : '',
    location: {search: '?floor=floor1&photo=old'}, history: {replaceState: (...args) => calls.push(['history', args[2]])},
    $: id => {if (!elements.has(id)) elements.set(id, {value: '', checked: false, replaceChildren() {}}); return elements.get(id);},
    matchMedia: () => ({matches: false}),
    selectFloor: () => {context.floor = floors.find(f => f.key === elements.get('floor').value); calls.push(['floor', context.floor.key]);},
    selectSpace: id => calls.push(['space', id]), clearPhotoCollection: () => calls.push(['clearCollection']),
    setBox: () => calls.push(['box', structuredClone(context.box)])});
  vm.runInContext(source + `
    syncAnnotationUI=()=>{}; fitSelectedPhoto=()=>{};
    selectEditorPhoto=(id)=>{annotationEditor.photoId=id;globalThis.calls.push(['photo',id]);};
    globalThis.api={e:annotationEditor,rows:objectIndexRows,filtered:filteredObjectIndexRows,spaces:objectIndexSpaces,go:goToIndexedObject};`, context);
  context.calls = calls;
  const a = context.api;
  const data = (label, floor_key = 'floor1', points_px = ring(10,10,10,10)) => ({label, floor_key, points_px, frame_sha256: 'current', photo_ids: []});
  const record = (id, value, deleted = false) => a.e.records.set('furnishing:' + id, {kind: 'furnishing', annotation_id: id, data: value, deleted});
  return {a, floors, data, record, calls, elements};
}

test('index merges all floors and live drafts by ID, retaining duplicate names and excluding deletions/cameras', () => {
  const {a, data, record} = setup();
  record('first', data('Blue_checkered_chair'));
  record('second', data('Blue_checkered_chair', 'floor2'));
  record('deleted', data('Removed'), true);
  record('removed-draft', data('Pending removal'));
  a.e.records.set('camera:photo', {kind: 'camera', annotation_id: 'photo', data: data('Camera')});
  a.e.drafts.set('furnishing:first', {kind: 'furnishing', id: 'first', data: data('Renamed chair', 'floor6')});
  a.e.drafts.set('furnishing:removed-draft', {kind: 'furnishing', id: 'removed-draft', data: null});
  a.e.drafts.set('furnishing:new', {kind: 'furnishing', id: 'new', data: data('Unsaved chair')});
  assert.deepEqual(Array.from(a.rows(), r => [r.id, r.name, r.floor]), [['first','Renamed chair','F6'], ['second','Blue_checkered_chair','F2'], ['new','Unsaved chair','F1']]);
  a.e.drafts.get('furnishing:first').data = null;
  assert.equal(a.rows().length, 2);
});

test('room lookup uses physical polygons, holes and multipolygons, and leaves unmapped or stale objects unresolved', () => {
  const {a, data, floors, record} = setup(), target = floors[1];
  assert.equal(a.spaces(data('Chair'), target)[0].entity_id, 'F1-A-S1');
  assert.equal(a.spaces(data('In hole', 'floor1', ring(45,45,5,5)), target).length, 0);
  assert.equal(a.spaces(data('Other component', 'floor1', ring(410,10,5,5)), target)[0].entity_id, 'F1-B-S1');
  assert.equal(a.spaces(data('Boundary door', 'floor1', [[0,10],[0,30]]), target)[0].entity_id, 'F1-A-S1');
  record('chair', data('Chair')); record('outside', data('Outside', 'floor1', ring(150,150,5,5)));
  record('stale', {...data('Stale'), frame_sha256: 'old'});
  assert.deepEqual(Array.from(a.rows(), r => r.room), ['F1-A · Study', 'Outside mapped rooms', 'Reference changed — room unresolved']);
});

test('name/room sorting is natural and case insensitive; floor sorting starts at cellar and works in both directions', () => {
  const {a, data, record, elements} = setup();
  for (const [id, label, floor] of [['a','Chair_10','floor10'], ['b','chair_2','floor2'], ['c','Blue_checkered_chair','cellar']]) record(id, data(label, floor));
  assert.deepEqual(Array.from(a.filtered(), r => r.id), ['c','b','a']);
  a.e.objectIndexSort = 'floor';
  assert.deepEqual(Array.from(a.filtered(), r => r.floor), ['Cellar','F2','F10']);
  a.e.objectIndexDescending = true;
  assert.deepEqual(Array.from(a.filtered(), r => r.floor), ['F10','F2','Cellar']);
  elements.get('object-index-search').value = '  BLUE_CHECKERED  ';
  assert.deepEqual(Array.from(a.filtered(), r => r.id), ['c']);
  elements.get('object-index-search').value = 'Study'; assert.equal(a.filtered().length, 3);
  elements.get('object-index-search').value = 'F10'; assert.equal(a.filtered()[0].id, 'a');
  elements.get('object-index-search').value = 'missing'; assert.equal(a.filtered().length, 0);
  elements.get('object-index-search').value = ''; a.e.objectIndexSort = 'room';
  assert.deepEqual(Array.from(a.filtered(), r => r.id), ['a','b','c']);
  a.e.objectIndexDescending = false;
  assert.deepEqual(Array.from(a.filtered(), r => r.id), ['c','b','a']);
});

test('notes include saved values and live edits, support searching/sorting, and default to blank', () => {
  const {a, data, record, elements} = setup();
  record('saved', {...data('Chair'), notes: 'Zebra upholstery\nSecond line'});
  record('draft', {...data('Desk'), notes: 'Old note'});
  record('blank', data('Lamp'));
  a.e.drafts.set('furnishing:draft', {kind: 'furnishing', id: 'draft', data: {...data('Desk'), notes: 'Antique wood'}});
  assert.deepEqual(Array.from(a.rows(), r => r.notes), ['Zebra upholstery\nSecond line', 'Antique wood', '']);
  elements.set('object-index-search', {value: 'UPHOLSTERY'});
  assert.deepEqual(Array.from(a.filtered(), r => r.id), ['saved']);
  elements.get('object-index-search').value = ''; a.e.objectIndexSort = 'notes';
  assert.deepEqual(Array.from(a.filtered(), r => r.id), ['blank', 'draft', 'saved']);
  a.e.objectIndexDescending = true;
  assert.deepEqual(Array.from(a.filtered(), r => r.id), ['saved', 'draft', 'blank']);
});

test('Go to selects the correct floor, space, linked photo and object in image mode while retaining drafts', () => {
  const {a, data, record, calls} = setup();
  record('chair', {...data('Blue_checkered_chair', 'floor2'), photo_ids: ['missing-photo', 'linked-photo']});
  a.e.drafts.set('camera:other', {kind:'camera', id:'other', data:{notes:'Keep this draft'}});
  a.go('chair');
  assert.equal(a.e.referenceView, 'photo'); assert.equal(a.e.activeKind, 'furnishing'); assert.equal(a.e.objectId, 'chair');
  assert.equal(a.e.photoId, 'linked-photo');
  assert.deepEqual(structuredClone(calls.slice(0,3)), [['floor','floor2'], ['space','F2-A-S1'], ['photo','linked-photo']]);
  assert.ok(calls.some(c => c[0] === 'box'));
  assert.equal(a.e.drafts.get('camera:other').data.notes, 'Keep this draft');
  record('unlinked', data('No photo'));
  a.go('unlinked'); assert.equal(a.e.photoId, null);
  assert.ok(calls.some(c => c[0] === 'history' && !c[1].includes('photo=')));
  a.go('missing'); assert.equal(a.e.objectId, 'unlinked');
  record('outside', data('Outside', 'floor1', ring(150,150,5,5)));
  a.go('outside');
  assert.ok(calls.some(c => c[0] === 'space' && c[1] === ''), 'unmapped object clears an unrelated selected room');
});
