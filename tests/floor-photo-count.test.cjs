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
  vm.runInContext(source + '\nglobalThis.api={e:annotationEditor,count:countUnpositionedFloorPhotos,toggle:togglePhotoRelevance,inventory:remainingPhotoInventory,groups:remainingPhotoGroups};', context);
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

test('inventory accounts for unmapped floors, shared references and irrelevant photos without double counting', () => {
  const a = editor();
  a.context.state.floors = [{floor_id: 'F1'}, {floor_id: 'F2'}];
  a.context.state.photographs.push({image_id: 'unknown', candidate_floor: 'MEZZANINE'}, {image_id: 'a', candidate_floor: 'F1'});
  let rows = a.inventory();
  assert.deepEqual(Array.from(rows.floor, p => p.image_id), ['a', 'b']);
  assert.deepEqual(Array.from(rows.outside, p => p.image_id), ['shared', 'unknown']);
  camera(a, 'shared', {floor_key: 'floor2'});
  a.e.photoRelevance.set('a', {irrelevant: true});
  rows = a.inventory();
  assert.deepEqual(Array.from(rows.floor, p => p.image_id), ['b']);
  assert.deepEqual(Array.from(rows.outside, p => p.image_id), ['unknown']);
  assert.deepEqual(Array.from(rows.irrelevant, p => p.image_id), ['a']);
});

test('groups retain general, shared and missing-room photos and repeat only the badge across room components', () => {
  const a = editor();
  a.context.floor.entities = [
    {entity_id: 'F1-A', entity_type: 'logical_room'},
    {entity_id: 'F1-A-01', logical_room_id: 'F1-A', entity_type: 'physical_space'},
    {entity_id: 'F1-A-02', logical_room_id: 'F1-A', entity_type: 'physical_space'}
  ];
  a.context.displayedRoomName = () => 'Library';
  a.context.state.photo_collections = {collections: [{collection_id: 'STAIRS', label: 'Shared stairs'}]};
  const photos = [
    {image_id: 'a', associations: [{room_id: 'F1-A'}, {room_id: 'F1-A'}]},
    {image_id: 'b', candidate_floor: 'F1'},
    {image_id: 'c', associations: [{room_id: 'F1-MISSING'}]},
    {image_id: 'd', collection_memberships: [{collection_id: 'STAIRS', space_ids: ['F1-A-01']}]}
  ];
  const groups = a.groups(photos);
  assert.equal(groups.flatMap(g => g.photos).length, 4, 'every photograph occurs in exactly one review group');
  assert.deepEqual(Array.from(groups.find(g => g.label.startsWith('F1-A')).spaceIds), ['F1-A-01', 'F1-A-02']);
  assert.equal(groups.find(g => g.label.includes('General')).spaceIds.size, 0);
  assert.equal(groups.find(g => g.label.includes('MISSING')).spaceIds.size, 0);
  assert.deepEqual(Array.from(groups.find(g => g.label === 'Shared stairs').spaceIds), ['F1-A-01']);
});

test('irrelevant photos are excluded, and restoring relevance respects existing cameras', () => {
  const a = editor();
  a.e.photoRelevance.set('a', {irrelevant: true, revision: 1});
  assert.equal(a.count(), 1);
  a.e.photoRelevance.set('a', {irrelevant: false, revision: 2});
  assert.equal(a.count(), 2);
  camera(a, 'a', {floor_key: 'floor2', x_px: 0, y_px: 0});
  a.e.photoRelevance.set('a', {irrelevant: true});
  assert.equal(a.count(), 1);
  a.e.photoRelevance.set('a', {irrelevant: false});
  assert.equal(a.count(), 1, 'restored photo already has a camera');
  a.e.photoRelevance.set('c', {irrelevant: true});
  assert.equal(a.count(), 1, 'another floor remains independent');
});

test('toggle saves separately and updates counts only after persistence succeeds', async () => {
  const a = editor();
  let finish, sent;
  a.context.post = async (route, body) => {
    sent = {route, ...body};
    return new Promise(resolve => { finish = resolve; });
  };
  const pending = a.toggle('a');
  assert.equal(a.count(), 2, 'in-flight request does not change the count');
  assert.equal(sent.route, '/api/editor/photo-relevance');
  assert.equal(sent.expected_revision, 0);
  assert.equal(sent.irrelevant, true);
  await a.toggle('a'); // Repeated click while saving is ignored.
  finish({saved: {image_id: 'a', irrelevant: true, revision: 1}});
  await pending;
  assert.equal(a.count(), 1);
  a.context.post = async (route, body) => {
    assert.equal(body.expected_revision, 1);
    assert.equal(body.irrelevant, false);
    throw Error('conflict: reload saved annotations');
  };
  await a.toggle('a');
  assert.equal(a.count(), 1, 'failed restore retains the saved exclusion');
  assert.match(a.e.relevanceStatus, /not saved.*conflict/);
  assert.equal(a.e.relevanceSaving.size, 0);
  assert.equal(a.e.drafts.size, 0, 'does not create or replace camera drafts');
});
