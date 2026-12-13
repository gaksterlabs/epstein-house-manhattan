const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const crypto = require('node:crypto');
const source = fs.readFileSync(path.join(__dirname, '../tools/room-annotations.js'), 'utf8');

function editor(shape = 'rectangle', saved = true) {
  const elements = new Map(), floor = {key: 'floor1', trace_sha256: 'current'};
  const context = vm.createContext({structuredClone, crypto, floor, state: {floors: [floor]},
    Option: class {}, $: id => {
      if (!elements.has(id)) elements.set(id, {replaceChildren() {}, focus() {this.focused = true;}});
      return elements.get(id);
    }});
  vm.runInContext(source + '\nsyncAnnotationUI=()=>{};globalThis.api={e:annotationEditor,duplicate:duplicateEditorObject,convert:convertFootprintType,active:activeAnnotation,dirty:annotationDirty};', context);
  const a = context.api, id = 'OBJ-AAAAAAAAAAAA';
  const data = {feature_id: id, floor_key: 'floor1', frame: {trace_sha256: 'current'},
    object_id: 'Object_0042', reference_image_id: 'a'.repeat(64), label: 'Desk_01', shape_type: shape,
    points_px: ['door', 'window'].includes(shape) ? [[10, 20], [40, 60]] : [[10, 20], [40, 60], [0, 90], [-30, 50]],
    photo_ids: ['photo-a'], photo_sources: [{image_id: 'photo-a', sha256: 'photo-hash'}],
    confidence: 'probable', notes: 'Layout estimate', annotator: 'Owner',
    ...(shape === 'door' ? {hinge_side: 'right', swing_side: 'out', door_leaves: 2} : {})};
  a.e.initialized = true; a.e.objectId = id; a.e.activeKind = 'furnishing'; a.e.mode = 'object';
  a.e.drafts.set('furnishing:' + id, {kind: 'furnishing', id, data, revision: saved ? 3 : 0,
    baseline: saved ? structuredClone(data) : null, undo: []});
  return {a, elements, original: a.active()};
}

for (const shape of ['rectangle', 'polygon', 'wall', 'open_space', 'door', 'window', 'toilet', 'sink', 'bidet', 'stairs', 'closet']) {
  test(`duplicates a rotated ${shape} as an independent draft, preserving its details`, () => {
    const {a, elements, original} = editor(shape), before = structuredClone(original);
    a.duplicate();
    const copy = a.active();
    assert.notEqual(copy.id, original.id);
    assert.match(copy.id, /^OBJ-[A-F0-9]{12}$/);
    assert.equal(copy.data.feature_id, copy.id);
    assert.equal(copy.data.object_id, undefined, 'permanent identity is never copied');
    assert.equal(copy.data.reference_image_id, original.data.reference_image_id, 'reference image can be shared independently');
    assert.equal(copy.data.label, 'Desk_02');
    assert.equal(copy.revision, 0); assert.equal(copy.baseline, null); assert.equal(a.dirty(copy), true);
    assert.equal(JSON.stringify(copy.undo), '[null]', 'one undo discards the new object');
    assert.deepEqual(structuredClone(copy.data.points_px), before.data.points_px.map(([x, y]) => [x + 20, y + 20]));
    for (const key of ['shape_type', 'frame', 'photo_ids', 'photo_sources', 'confidence', 'notes', 'annotator', ...(shape === 'door' ? ['hinge_side', 'swing_side', 'door_leaves'] : [])]) {
      assert.deepEqual(structuredClone(copy.data[key]), before.data[key]);
    }
    copy.data.points_px[0][0] = 999; copy.data.photo_ids.push('photo-b'); copy.data.frame.trace_sha256 = 'different';
    assert.deepEqual(original, before, 'editing the duplicate leaves the original draft and saved baseline unchanged');
    assert.equal(elements.get('plan').focused, true);
  });
}

test('duplicates current unsaved edits and generates distinct names for repeated copies', () => {
  const {a, original} = editor('rectangle', false);
  original.data.label = 'Chair'; original.data.notes = 'Latest unsaved note';
  a.duplicate(); assert.equal(a.active().data.label, 'Chair_01'); assert.equal(a.active().data.notes, 'Latest unsaved note');
  a.duplicate(); assert.equal(a.active().data.label, 'Chair_02');
  a.e.objectId = original.id; a.duplicate(); assert.equal(a.active().data.label, 'Chair_03');
  assert.equal(original.revision, 0); assert.equal(original.data.label, 'Chair');
});

test('converts an existing rectangle to a closet in place with reversible metadata-preserving edits', () => {
  const {a, original} = editor(), before = structuredClone(original);
  a.convert('closet');
  assert.equal(a.active(), original);
  assert.equal(original.id, before.id); assert.equal(original.revision, before.revision);
  assert.deepEqual(structuredClone(original.data), {...before.data, shape_type:'closet'});
  assert.deepEqual(structuredClone(original.baseline), before.baseline);
  assert.equal(a.dirty(original), true);
  a.convert('closet'); assert.equal(original.undo.length, 1, 'same classification is a no-op');
  original.data = original.undo.pop(); assert.deepEqual(structuredClone(original.data), before.data);
  a.convert('closet'); a.convert('rectangle');
  assert.deepEqual(structuredClone(original.data), before.data);
});

test('does not convert incompatible objects, stale frames or while saving/drawing', () => {
  for (const type of ['door','window','polygon','wall','open_space','toilet']) {
    const {a, original} = editor(type), before = structuredClone(original);
    a.convert('closet'); assert.deepEqual(original, before);
  }
  for (const block of [a=>a.e.savingAll=true, a=>a.e.saving.add('other'), a=>a.e.mode='draw_rectangle',
    a=>a.e.gesture={}, a=>a.active().data.frame.trace_sha256='stale']) {
    const {a, original} = editor(); block(a); const before=structuredClone(original);
    a.convert('closet'); assert.deepEqual(original, before);
  }
});

test('copy names respect case-insensitive floor uniqueness and the 100-character limit', () => {
  const {a, original} = editor();
  a.e.drafts.set('furnishing:other', {kind: 'furnishing', id: 'other', data: {...original.data, label: 'desk_02'}});
  a.duplicate(); assert.equal(a.active().data.label, 'Desk_03');
  a.active().data.label = 'A'.repeat(100);
  a.duplicate(); assert.equal(a.active().data.label.length, 100);
  a.duplicate(); assert.equal(a.active().data.label.length, 100);
  assert.ok(a.active().data.label.endsWith('_02'));
});

for (const [label, change] of [
  ['camera selection', a => {a.e.activeKind = 'camera'; a.e.photoId = null;}],
  ['no selection', a => {a.e.objectId = null;}],
  ['removed object', a => {a.active().data = null;}],
  ['different floor', a => {a.active().data.floor_key = 'floor2';}],
  ['stale reference', a => {a.active().data.frame.trace_sha256 = 'old';}],
  ['drawing tool', a => {a.e.mode = 'draw_rectangle';}],
  ['pan mode', a => {a.e.mode = 'pan';}],
  ['pointer gesture', a => {a.e.gesture = {type: 'object'};}],
  ['unfinished polygon', a => {a.e.polygon = [[1, 2]];}],
  ['save all in progress', a => {a.e.savingAll = true;}],
  ['individual save in progress', a => {a.e.saving.add('furnishing:other');}]
]) {
  test(`does not duplicate during ${label}`, () => {
    const {a} = editor(); change(a);
    const count = a.e.drafts.size, id = a.e.objectId;
    a.duplicate(); assert.equal(a.e.drafts.size, count); assert.equal(a.e.objectId, id);
  });
}
