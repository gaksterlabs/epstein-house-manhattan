const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname,'../tools/room-annotations.js'),'utf8');

function editor(post) {
  const context = vm.createContext({structuredClone, post});
  vm.runInContext(source + '\nsyncAnnotationUI=()=>{};globalThis.api={e:annotationEditor,all:saveAllEditorAnnotations,commit:commitEditorDraft,dirty:annotationDirty};',context);
  return context.api;
}
function draft(kind,id,data,revision=0,baseline=null) { return {kind,id,data,revision,baseline,undo:[{old:true}]}; }
function accepted(body,operation='save',warnings=[]) {
  return {saved:{kind:body.kind,annotation_id:body.annotation_id,revision:body.expected_revision+1,
    deleted:operation==='delete',data:operation==='delete'?null:structuredClone(body.data)},warnings};
}
const ready = async()=>{for(let i=0;i<5;i++)await Promise.resolve();};

test('saves changed cameras and objects from different floors, skipping untouched placeholders', async()=>{
  const requests=[],a=editor(async(route,body)=>{requests.push({route,body});return accepted(body);});
  const camera=draft('camera','photo',{floor_key:'floor2',heading_deg:90}),door=draft('furnishing','door',{floor_key:'floor1',label:'Door',frame_sha256:'abc'});
  a.e.drafts.set('camera:photo',camera);a.e.drafts.set('furnishing:door',door);a.e.drafts.set('camera:empty',draft('camera','empty',null));
  const result=await a.all();assert.equal(result.saved,2);assert.equal(requests.length,2);
  assert.equal(requests[0].body.data.floor_key,'floor2');assert.equal(requests[1].body.data.floor_key,'floor1');
  assert.equal(a.dirty(camera),false);assert.equal(a.dirty(door),false);assert.match(a.e.saveAllStatus,/All drafts saved/);
  assert.equal(a.e.savingAll,false);assert.equal(a.e.saving.size,0);
});

test('a revision conflict does not stop other saves or discard the failed draft', async()=>{
  const requests=[],a=editor(async(route,body)=>{requests.push(body.annotation_id);if(body.annotation_id==='bad')throw Error('Changed in another tab');return accepted(body);});
  for(const id of ['first','bad','last'])a.e.drafts.set(id,draft('furnishing',id,{label:id,floor_key:'floor1'}));
  const result=await a.all();assert.equal(result.saved,2);assert.deepEqual(requests,['first','bad','last']);
  assert.equal(a.dirty(a.e.drafts.get('bad')),true);assert.equal(a.e.drafts.get('bad').revision,0);
  assert.equal(a.e.records.has('furnishing:bad'),false);assert.match(a.e.saveAllErrors[0],/bad.*not saved.*another tab/);
  assert.match(a.e.saveAllStatus,/1 unsaved draft remains/);
});

test('edits made during a request remain dirty after its captured value commits', async()=>{
  let release;const a=editor((route,body)=>new Promise(resolve=>{release=()=>resolve(accepted(body));}));
  const d=draft('furnishing','door',{label:'Door',points_px:[[1,2],[3,4]],floor_key:'floor1'});a.e.drafts.set('door',d);
  const run=a.all();await ready();d.data.points_px[0][0]=99;release();await run;
  assert.equal(d.data.points_px[0][0],99);assert.equal(d.baseline.points_px[0][0],1);assert.equal(a.dirty(d),true);
  assert.match(a.e.saveAllStatus,/1 unsaved draft remains/);assert.equal(d.undo.length,1);
});

test('queue snapshots exclude later additions and do not silently save later edits', async()=>{
  let release;const requests=[],a=editor((route,body)=>{requests.push(body);return body.annotation_id==='one'?new Promise(resolve=>{release=()=>resolve(accepted(body));}):Promise.resolve(accepted(body));});
  const one=draft('camera','one',{heading_deg:10}),two=draft('camera','two',{heading_deg:20});
  a.e.drafts.set('one',one);a.e.drafts.set('two',two);
  const run=a.all();await ready();two.data.heading_deg=75;
  const later=draft('camera','later',{heading_deg:90});a.e.drafts.set('later',later);release();await run;
  assert.equal(requests.length,2);assert.equal(requests[1].data.heading_deg,20);assert.equal(two.data.heading_deg,75);
  assert.equal(a.dirty(two),true);assert.equal(a.dirty(later),true);assert.match(a.e.saveAllStatus,/2 unsaved drafts remain/);
});

test('a second save-all and an individual save cannot race an in-flight request', async()=>{
  let release,count=0;const a=editor((route,body)=>{count++;return new Promise(resolve=>{release=()=>resolve(accepted(body));});});
  const d=draft('camera','one',{heading_deg:10});a.e.drafts.set('one',d);
  const run=a.all();await ready();assert.equal(await a.all(),undefined);
  await assert.rejects(a.commit(d),/already being saved/);assert.equal(count,1);release();await run;
});

test('save-all waits for individual saves and unfinished drawing gestures', async()=>{
  let count=0;const a=editor(async(route,body)=>{count++;return accepted(body);});a.e.drafts.set('a',draft('camera','a',{heading_deg:10}));
  a.e.saving.add('camera:other');await a.all();a.e.saving.clear();
  a.e.gesture={type:'rectangle'};await a.all();a.e.gesture=null;
  a.e.polygon=[[0,0]];await a.all();a.e.polygon=[];assert.equal(count,0);
  a.e.referenceImports.add('object');await a.all();a.e.referenceImports.clear();assert.equal(count,0);
  await a.all();assert.equal(count,1);
});

test('first-save permanent ID is retained when the object is edited during saving', async()=>{
  let release;const a=editor((route,body)=>new Promise(resolve=>{release=()=>{const result=accepted(body);result.saved.data.object_id='Object_0042';resolve(result);};}));
  const d=draft('furnishing','statue',{label:'Statue',floor_key:'floor1'});a.e.drafts.set('statue',d);
  const run=a.all();await ready();d.data.label='Terracotta warrior';release();await run;
  assert.equal(d.data.label,'Terracotta warrior');assert.equal(d.data.object_id,'Object_0042');
  assert.equal(d.baseline.object_id,'Object_0042');assert.equal(a.dirty(d),true);
});

test('a draft undone to absence after a concurrent save uses recoverable deletion', async()=>{
  let route,body;const a=editor(async(r,b)=>{route=r;body=b;return accepted(b,'delete');});
  const d=draft('camera','a',null,3,{floor_key:'floor1',heading_deg:10});a.e.drafts.set('a',d);
  await a.all();assert.equal(route,'/api/editor/delete');assert.equal(body.expected_revision,3);
  assert.equal(d.revision,4);assert.equal(a.dirty(d),false);assert.equal(a.e.records.get('camera:a').deleted,true);
});

test('backup/export warnings report committed saves without leaving them dirty', async()=>{
  const a=editor(async(route,body)=>accepted(body,'save',['Snapshot backup needs retry']));
  const d=draft('furnishing','a',{label:'Door',floor_key:'floor1'});a.e.drafts.set('a',d);
  const result=await a.all();assert.equal(result.saved,1);assert.equal(a.dirty(d),false);
  assert.match(a.e.saveAllErrors[0],/Door.*saved, Snapshot backup/);assert.match(a.e.saveAllStatus,/All drafts saved/);
});

test('clean drafts and empty queues never create revisions', async()=>{
  const a=editor(()=>{throw Error('No request expected');});const data={heading_deg:20};
  a.e.drafts.set('a',draft('camera','a',data,2,structuredClone(data)));assert.equal(await a.all(),undefined);
});
