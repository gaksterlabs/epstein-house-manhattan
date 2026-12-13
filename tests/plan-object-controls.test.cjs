const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname, '../tools/room-annotations.js'), 'utf8');
const markups = fs.readFileSync(path.join(__dirname, '../tools/plan-markups.js'), 'utf8');

function editor(shape = 'wall', stored = null) {
  const elements = new Map(), writes = [], floor = {key:'floor1', trace_sha256:'current'};
  const $ = id => {
    if (!elements.has(id)) elements.set(id, {checked:true, value:'', dataset:{loadedFloor:'floor1'}, textContent:'',
      focus() {}, replaceChildren() {}, setPointerCapture() {}, hasPointerCapture() {return false;}});
    return elements.get(id);
  };
  const context = vm.createContext({structuredClone, floor, state:{floors:[floor]}, $, Option:class {}, planRotation:0,
    svgPoint:e=>({x:e.x || 0, y:e.y || 0}), localStorage:{getItem() {if (stored instanceof Error) throw stored; return stored;},
      setItem(k,v) {if (stored instanceof Error) throw stored; writes.push([k,v]);}}});
  vm.runInContext(source + '\n' + markups + '\nsyncAnnotationUI=()=>{};renderAnnotationOverlays=()=>{};globalThis.api={e:annotationEditor,active:activeAnnotation,align:alignmentKeyDown,heading:objectHeading,down:annotationPointerDown,move:annotationPointerMove,up:annotationPointerUp,style:objectFootprintStyle,initialize:initializeWallAppearance,visibility:objectVisibilityControl,m:markupEditor,markupDraft};', context);
  const a = context.api, data = {floor_key:'floor1', frame_sha256:'current', shape_type:shape,
    points_px:['door','window'].includes(shape) ? [[10,20],[90,20]] : [[10,20],[90,20],[90,60],[10,60]], heading_deg:23};
  a.e.initialized = true; a.e.activeKind = shape === 'camera' ? 'camera' : 'furnishing';
  a.e.objectId = 'obj'; a.e.photoId = 'photo'; a.e.mode = shape === 'camera' ? 'camera' : 'object';
  a.e.drafts.set(a.e.activeKind + ':' + (shape === 'camera' ? 'photo' : 'obj'), {kind:a.e.activeKind, id:shape==='camera'?'photo':'obj', data, baseline:structuredClone(data), undo:[], revision:0});
  const event = (extra={}) => ({target:$('plan'), code:'Numpad8', key:'8', altKey:true, pointerId:1, button:0,
    preventDefault() {this.prevented=true;}, stopImmediatePropagation() {this.stopped=true;}, ...extra});
  return {a, $, context, event, writes};
}
const near = (a,b) => assert.ok(Math.abs(a-b)<1e-7, `${a} ≈ ${b}`);
const normalize = a => (a%360+360)%360;
const directions = [[8,0],[9,45],[6,90],[3,135],[2,180],[1,225],[4,270],[7,315]];

for (const shape of ['camera','wall','door','window','rectangle','polygon','open_space','toilet','sink','bidet','stairs','closet']) test(`${shape}: all eight directions preserve centre/size and support undo on a rotated plan`, () => {
  const {a,context,event} = editor(shape), draft=a.active(), original=structuredClone(draft.data);
  vm.runInContext('planRotation=37', context);
  for (const [number,heading] of directions) {
    a.align(event({code:'Numpad'+number}));
    near(normalize((shape==='camera'?draft.data.heading_deg:a.heading(draft.data))+37),heading);
    if (shape==='camera') continue;
    const points=draft.data.points_px, center = ps => ps.reduce((c,p)=>[c[0]+p[0]/ps.length,c[1]+p[1]/ps.length],[0,0]);
    center(points).forEach((v,i)=>near(v,center(original.points_px)[i]));
    points.forEach((p,i)=>points.forEach((q,j)=>near(Math.hypot(p[0]-q[0],p[1]-q[1]), Math.hypot(original.points_px[i][0]-original.points_px[j][0],original.points_px[i][1]-original.points_px[j][1]))));
  }
  const count=draft.undo.length; a.align(event({code:'Numpad7'}));
  assert.equal(draft.undo.length,count,'same direction creates no redundant undo');
  while(draft.undo.length) draft.data=draft.undo.pop();
  assert.deepEqual(structuredClone(draft.data),original);
});

test('Num Lock navigation key names work; top-row digits and Numpad5 do not align', () => {
  const {a,event}=editor();
  const before=structuredClone(a.active().data);
  for (const extra of [{code:'Digit8'}, {code:'Numpad5'}, {altKey:false}, {ctrlKey:true}, {metaKey:true}, {shiftKey:true}, {isComposing:true}, {defaultPrevented:true}, {repeat:true}, {target:{tagName:'INPUT'}}]) a.align(event(extra));
  assert.deepEqual(structuredClone(a.active().data),before);
  a.align(event({key:'ArrowUp'})); near(normalize(a.heading(a.active().data)),0);
});

test('alignment leaves hidden/stale objects, other floors, active gestures, drawing/pan modes and busy saves untouched', () => {
  for (const block of [({a})=>a.e.gesture={}, ({a})=>a.e.polygon.push([1,2]), ({a})=>a.e.savingAll=true,
    ({a})=>a.e.saving.add('anything'), ({a})=>a.e.mode='draw_wall', ({a})=>a.e.mode='pan',
    ({a})=>a.active().data.frame_sha256='old', ({a})=>a.active().data.floor_key='floor2', ({$})=>$('show-architecture').checked=false]) {
    const h=editor(); block(h); const before=JSON.stringify(h.a.active().data); h.a.align(h.event()); assert.equal(JSON.stringify(h.a.active().data),before);
  }
});

for (const shape of ['wall','door','window','open_space','rectangle','toilet']) test(`${shape}: lock applies immediately after placement to body and resize handles`, () => {
  for (const vertex of [false,true]) for (const ctrlKey of [false,true]) {
    const {a,event}=editor(shape), draft=a.active(), before=structuredClone(draft.data);
    const object={dataset:{objectId:'obj'}};
    const target={closest:selector=>selector==='[data-object-id]'?object:null, hasAttribute:()=>vertex, dataset:{vertex:'0'}};
    const down=event({target,ctrlKey,altKey:false}); a.down(down);
    const locked=['wall','door','window'].includes(shape);
    assert.equal(!!a.e.gesture,!locked||ctrlKey,'only allowed drags consume the event');
    if (locked&&!ctrlKey) {assert.deepEqual(structuredClone(draft.data),before); assert.equal(draft.undo.length,0); continue;}
    a.move(event({ctrlKey,x:20,y:10}));
    assert.notDeepEqual(structuredClone(draft.data.points_px),before.points_px);
    if (locked) {a.move(event({ctrlKey:false,x:25,y:15}));assert.equal(a.e.gesture,null);assert.deepEqual(structuredClone(draft.data),before,'releasing Ctrl cancels the drag');}
  }
});

test('architectural Ctrl drag is cancelled if Ctrl is released only at pointerup', () => {
  const {a,event}=editor(), before=structuredClone(a.active().data), object={dataset:{objectId:'obj'}};
  a.down(event({ctrlKey:true,target:{closest:s=>s==='[data-object-id]'?object:null,hasAttribute:()=>false}}));
  a.move(event({ctrlKey:true,x:30,y:20}));a.up(event({ctrlKey:false}));
  assert.deepEqual(structuredClone(a.active().data),before);
});

test('architecture and other plan objects use separate visibility controls', () => {
  const {a,$}=editor();
  for(const shape_type of ['wall','door','window','open_space']) assert.equal(a.visibility({shape_type}),$('show-architecture'));
  for(const shape_type of ['rectangle','polygon','toilet','sink','bidet','stairs','closet']) assert.equal(a.visibility({shape_type}),$('show-furnishings'));
});

test('wall preferences load, update globally, and reset without changing authored drafts', () => {
  const {a,$,writes}=editor('wall',JSON.stringify({color:'#123456',outline:'#abcdef',opacity:75})), before=JSON.stringify(a.active());
  a.initialize();assert.deepEqual(structuredClone(a.style('wall')),{fill:'#123456bf',stroke:'#abcdef','stroke-opacity':.75,'stroke-dasharray':'none'});
  $('wall-opacity').valueAsNumber=0; $('wall-opacity').oninput();
  assert.equal(a.style('wall').fill,'#12345600');assert.equal(a.style('wall')['stroke-opacity'],0);
  assert.equal(JSON.parse(writes.at(-1)[1]).opacity,0);
  $('wall-appearance-reset').onclick();assert.equal(a.style('wall').fill,'#80808066');assert.equal($('wall-opacity-value').textContent,'40%');
  assert.equal(JSON.stringify(a.active()),before);
});

test('invalid or unavailable preference storage falls back safely', () => {
  for(const stored of ['{bad','null','[]','42',JSON.stringify({color:'red',outline:'#0000',opacity:'99'}),JSON.stringify({opacity:101}),new Error('disabled')]) {
    const {a,$}=editor('wall',stored);a.initialize();assert.equal(a.style('wall').fill,'#80808066');$('wall-appearance-reset').onclick();
  }
});

for(const shape_type of ['arrow','line','rectangle','ellipse','text','callout']) test(`research ${shape_type} aligns with its own lock and undo history`,()=>{
  const {a,$,event}=editor();a.e.mode='markup';a.e.activeKind=null;a.m.selected='mark';$('lock-markups').checked=false;
  const data={floor_key:'floor1',frame_sha256:'current',shape_type,points_px:[[10,20],[90,60]],rotation_deg:0,target_px:[123,456]};
  a.e.drafts.set('markup:mark',{id:'mark',kind:'markup',data,undo:[]});
  a.align(event({code:'Numpad6'}));
  const draft=a.markupDraft();near(normalize(['line','arrow'].includes(shape_type)?a.heading({...draft.data,shape_type:'door'}):draft.data.rotation_deg),90);
  assert.equal(a.m.undo.length,1);assert.deepEqual(structuredClone(draft.data.target_px),[123,456]);
  const before=JSON.stringify(draft.data);$('lock-markups').checked=true;a.align(event({code:'Numpad2'}));assert.equal(JSON.stringify(draft.data),before);
  $('lock-markups').checked=false;a.m.gesture={};a.align(event({code:'Numpad2'}));assert.equal(JSON.stringify(draft.data),before);
});
