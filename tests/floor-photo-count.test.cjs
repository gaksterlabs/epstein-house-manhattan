const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname, '../tools/room-annotations.js'), 'utf8');

function editor() {
  const context = vm.createContext({
    state: {photographs: [
      {image_id: 'a', candidate_floor: 'F1'},
      {image_id: 'b', candidate_floor: 'F1'},
      {image_id: 'c', candidate_floor: 'F2'},
      {image_id: 'shared', candidate_floor: null, collection_memberships: [{space_ids: ['F1-A-01']}]}
    ]},
    floor: {floor_id: 'F1'}
  });
  vm.runInContext(source + '\nglobalThis.api={e:annotationEditor,count:countUnpositionedFloorPhotos};', context);
  return {context, ...context.api};
}
function camera(a, id, data, deleted = false) {
  a.e.records.set('camera:' + id, {kind: 'camera', annotation_id: id, data, deleted});
}

test('counts the whole assigned floor and changes when the selected floor changes', () => {
  const a = editor();
  assert.equal(a.count(), 2);
  a.context.floor = {floor_id: 'F2'};
  assert.equal(a.count(), 1);
  a.context.floor = {floor_id: 'CELLAR'};
  assert.equal(a.count(), 0);
});

test('a position at zero coordinates or on another floor is still assigned', () => {
  const a = editor();
  camera(a, 'a', {floor_key: 'floor1', x_px: 0, y_px: 0});
  camera(a, 'b', {floor_key: 'floor2', x_px: 100, y_px: 200});
  assert.equal(a.count(), 0);
});

test('removed cameras remain unpositioned; object photo links do not place cameras', () => {
  const a = editor();
  camera(a, 'a', {floor_key: 'floor1'}, true);
  a.e.records.set('furnishing:b', {data: {photo_ids: ['a', 'b']}});
  assert.equal(a.count(), 2);
});

test('unsaved placement, undo, removal and restore override saved state', () => {
  const a = editor();
  a.e.drafts.set('camera:a', {data: {floor_key: 'floor2', x_px: 0, y_px: 0}});
  assert.equal(a.count(), 1, 'unsaved placement counts immediately');
  a.e.drafts.get('camera:a').data = null;
  assert.equal(a.count(), 2, 'undoing placement restores the count');
  camera(a, 'a', {floor_key: 'floor1'});
  assert.equal(a.count(), 2, 'explicit absence overrides a saved position');
  a.e.drafts.delete('camera:a');
  assert.equal(a.count(), 1, 'reloading the saved position reduces the count');
  camera(a, 'a', null, true);
  assert.equal(a.count(), 2, 'saved removal restores the count');
  camera(a, 'a', {floor_key: 'floor1'});
  assert.equal(a.count(), 1, 'history restore reduces the count again');
});

test('each photo counts once despite duplicate references and gallery filtering', () => {
  const a = editor();
  a.context.state.photographs.push({image_id: 'a', candidate_floor: 'F1'});
  a.e.visiblePhotos = ['a'];
  a.e.photoQueue = ['a'];
  assert.equal(a.count(), 2);
  camera(a, 'c', {floor_key: 'floor1'});
  assert.equal(a.count(), 2, 'a different floor photo placed here does not change assignments');
});
