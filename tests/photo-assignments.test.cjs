const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname, '../tools/photo-assignments.js'), 'utf8');

function editor(post) {
  const context = vm.createContext({
    state: {photographs: [{image_id:'photo',candidate_floor:'F1',associations:[{room_id:'F1-A'}]}],
      floors: [{key:'floor1',floor_id:'F1',entities:[
        {entity_id:'F1-A',entity_type:'logical_room',logical_room_id:'F1-A'},
        {entity_id:'F1-A-01',entity_type:'physical_space',logical_room_id:'F1-A'},
        {entity_id:'F1-UNLABELLED-001',entity_type:'physical_space',logical_room_id:null}]}],
      photo_collections:{collections:[]},photo_assignments:{}},
    annotationEditor:{photoId:'photo',photoQueue:['photo','next'],drafts:new Map([['camera:photo',{data:{notes:'Unsaved'}}]])},
    floor:{key:'floor1'},photoCollection:null,post,
    $:()=>({}),initializePhotoCollections:()=>{},renderGallery:()=>{},syncAnnotationUI:()=>{},
    selectEditorPhoto(id){context.annotationEditor.photoId=id;}
  });
  vm.runInContext(source+'\nsyncPhotoAssignmentControls=()=>{};globalThis.api={a:photoAssignments,targets:photoAssignmentTargets,draft:photoAssignmentDraft,apply:applyPhotoAssignments,save:savePhotoAssignment};', context);
  return {context,...context.api};
}
const plain = value => JSON.parse(JSON.stringify(value));
const result = () => ({photographs:[{image_id:'photo',candidate_floor:'F1',associations:[{room_id:'F1-UNLABELLED-001'}]}],
  photo_collections:{collections:[]},photo_assignments:{photo:{revision:1,can_undo:true}}});

test('destinations group lettered components and include unlettered spaces; drafts default to the assigned floor',()=>{
  const e=editor();
  assert.deepEqual(Array.from(e.targets(e.context.state.floors[0]),r=>r.entity_id),['F1-A','F1-UNLABELLED-001']);
  assert.deepEqual(plain(e.draft(e.context.state.photographs[0])),{floor:'floor1',entity_id:'F1-A'});
  e.a.drafts.get('photo').entity_id='F1-UNLABELLED-001';
  assert.equal(e.draft(e.context.state.photographs[0]).entity_id,'F1-UNLABELLED-001');
});

test('successful assignment refreshes room indexes and advances without changing annotation drafts',async()=>{
  let request;
  const e=editor(async(route,body)=>{request={route,body};return result();});
  e.a.drafts.set('photo',{floor:'floor1',entity_id:'F1-UNLABELLED-001'});
  const drafts=e.context.annotationEditor.drafts, draft=drafts.get('camera:photo');
  await e.save('save',true);
  assert.equal(request.route,'/api/photo-assignments/save');
  assert.deepEqual(plain(request.body),{image_id:'photo',floor:'floor1',entity_id:'F1-UNLABELLED-001',expected_revision:0});
  assert.deepEqual(plain(e.context.state.floors[0].entities.map(r=>r.photograph_ids)),[[],[],['photo']]);
  assert.equal(e.context.annotationEditor.drafts,drafts);
  assert.equal(drafts.get('camera:photo'),draft);
  assert.equal(e.context.annotationEditor.photoId,'next');
  assert.deepEqual(Array.from(e.context.annotationEditor.photoQueue),['photo','next']);
});

test('failure keeps catalogue, destination and selected image; pending requests reject repeat clicks',async()=>{
  let reject, calls=0;
  const e=editor(()=>{calls++;return new Promise((_,fail)=>{reject=fail;});});
  const photos=e.context.state.photographs;
  const pending=e.save('save',true);
  await e.save('save',true);
  assert.equal(calls,1);
  reject(Error('Revision conflict'));
  await pending;
  assert.equal(e.context.state.photographs,photos);
  assert.equal(e.context.annotationEditor.photoId,'photo');
  assert.equal(e.a.drafts.get('photo').entity_id,'F1-A');
  assert.match(e.a.messages.get('photo'),/Revision conflict/);
  assert.equal(e.a.saving,false);
});

test('completion never advances a different photo selected during the request',async()=>{
  let resolve;
  const e=editor(()=>new Promise(done=>{resolve=done;}));
  const pending=e.save('save',true);
  e.context.annotationEditor.photoId='another';
  resolve(result());await pending;
  assert.equal(e.context.annotationEditor.photoId,'another');
});
