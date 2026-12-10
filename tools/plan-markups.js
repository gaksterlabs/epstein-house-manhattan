'use strict';
// Research graphics share the durable draft/save pipeline, but no architectural selection or membership.
const MARKUP_TYPES = ['arrow', 'text', 'callout', 'line', 'rectangle', 'ellipse'];
const MARKUP_DEFAULTS = {color: '#e84c3d', stroke_width: 3, dash: 'solid', font_size: 24,
  bold: false, background: null, fill: null, opacity: 1, arrowhead: 'filled'};
const markupEditor = {initialized: false, selected: null, tool: 'select', gesture: null,
  undo: [], redo: [], style: {...MARKUP_DEFAULTS}, status: ''};
const markupActive = () => annotationEditor.mode === 'markup';
const markupDraft = () => markupEditor.selected ? annotationDraft('markup', markupEditor.selected) : null;
const markupEditable = () => markupActive() && $('show-markups').checked && !$('lock-markups').checked;
const markupBusy = () => annotationEditor.savingAll || annotationEditor.saving.size > 0;
const markupBox = d => { const [a, b] = d.points_px; return {x:a[0], y:a[1], w:b[0]-a[0], h:b[1]-a[1], cx:(a[0]+b[0])/2, cy:(a[1]+b[1])/2}; };
const markupLinear = d => ['arrow', 'line'].includes(d.shape_type);
function markupRotate(point, center, degrees) {
  const angle = degrees * Math.PI / 180, c = Math.cos(angle), s = Math.sin(angle);
  return [center[0] + (point[0]-center[0])*c - (point[1]-center[1])*s,
    center[1] + (point[0]-center[0])*s + (point[1]-center[1])*c];
}
function markupCorners(d) {
  const b = markupBox(d);
  return [[b.x,b.y],[b.x+b.w,b.y],[b.x+b.w,b.y+b.h],[b.x,b.y+b.h]]
    .map(p => markupRotate(p, [b.cx,b.cy], d.rotation_deg));
}
function markupMoved(d, dx, dy, target = true) {
  const result = cloneAnnotation(d);
  result.points_px = d.points_px.map(p => [p[0]+dx,p[1]+dy]);
  if (target && d.target_px) result.target_px = [d.target_px[0]+dx,d.target_px[1]+dy];
  return result;
}
function markupRemember(draft, before) {
  if (annotationSignature(before) === annotationSignature(draft.data)) return;
  markupEditor.undo.push({id:draft.id, before:cloneAnnotation(before), after:cloneAnnotation(draft.data)});
  if (markupEditor.undo.length > 100) markupEditor.undo.shift();
  markupEditor.redo = [];
}
function markupChange(change) {
  const draft = markupDraft();
  if (!draft?.data || !markupEditable() || markupBusy() || markupEditor.gesture) return;
  markupEditor.status = '';
  const before = cloneAnnotation(draft.data); change(draft.data); markupRemember(draft, before); syncAnnotationUI();
}
function markupUndo(redo = false) {
  if (!markupEditable() || markupBusy() || markupEditor.gesture) return;
  const from = redo ? markupEditor.redo : markupEditor.undo, to = redo ? markupEditor.undo : markupEditor.redo;
  const change = from.pop(); if (!change) return;
  markupEditor.status = '';
  const draft = annotationDraft('markup', change.id);
  draft.data = cloneAnnotation(redo ? change.after : change.before); to.push(change);
  markupEditor.selected = change.id; syncAnnotationUI();
}
function markupCancel() {
  const m = markupEditor, g = m.gesture; m.gesture = null;
  if (g?.draft) g.draft.data = cloneAnnotation(g.original);
  if (g && $('plan').hasPointerCapture(g.pointerId)) $('plan').releasePointerCapture(g.pointerId);
  if (!g && m.tool === 'select') m.selected = null;
  m.tool = 'select'; syncAnnotationUI();
}
function markupFloorChanged() {
  if (!markupEditor.initialized) return;
  markupCancel(); markupEditor.selected = null; markupEditor.undo = []; markupEditor.redo = [];
}
function markupSelectTool(tool) {
  if (annotationEditor.gesture || drag || markupBusy() || floorCoverings.gesture || boundaryDraft()?.drawing) {
    markupEditor.status = 'Finish or cancel the current drawing before choosing an annotation tool.'; syncMarkupUI(); return;
  }
  if (floorCoverings.mode) finishFlooringMode();
  if (tool !== 'select' && markupActive() && markupDraft()?.data) {
    markupEditor.style = cloneAnnotation(markupDraft().data.style);
    try { localStorage.setItem('9e71-markup-style',JSON.stringify(markupEditor.style)); } catch {}
  }
  markupCancel();
  annotationEditor.mode = 'markup'; annotationEditor.polygon = []; annotationEditor.hover = null;
  annotationEditor.activeKind = null; // Architectural hotkeys and paste cannot change underlying objects.
  markupEditor.tool = tool; markupEditor.status = '';
  if (tool !== 'select') { markupEditor.selected = null; $('show-markups').checked = true; }
  $('markup-properties').open = true; syncAnnotationUI(); $('plan').focus({preventScroll:true});
}
function markupCreate(type, a, b) {
  const style = cloneAnnotation(markupEditor.style), text = ['text','callout'].includes(type);
  const points = type === 'text' || type === 'callout' ? [[a.x,a.y],[a.x+260,a.y+Math.max(70,style.font_size*2.6)]] :
    ['rectangle','ellipse'].includes(type) ? [[Math.min(a.x,b.x),Math.min(a.y,b.y)],[Math.max(a.x,b.x),Math.max(a.y,b.y)]] : [[a.x,a.y],[b.x,b.y]];
  return {...annotationFrame(), shape_type:type, points_px:points, target_px:[b.x,b.y], rotation_deg:0,
    text:text ? 'Annotation' : '', notes:'', efta_refs:[], style};
}
function markupNew(data) {
  const id = 'MARK-' + crypto.randomUUID().replaceAll('-','').toUpperCase();
  const draft = annotationDraft('markup', id); draft.data = data; markupRemember(draft, null);
  markupEditor.selected = id; markupEditor.tool = 'select'; markupEditor.status = ''; $('markup-properties').open = true;
  syncAnnotationUI(); return draft;
}
function markupDuplicate() {
  if (!markupEditable() || markupBusy() || !markupDraft()?.data) return;
  markupNew(markupMoved(markupDraft().data, 24, 24));
}
function markupDelete() { const draft = markupDraft();
  if (!draft?.data || !markupEditable() || markupBusy() || markupEditor.gesture) return;
  markupEditor.status = '';
  const before = draft.data; draft.data = null; markupRemember(draft,before); syncAnnotationUI();
}
function reloadMarkupBaseline(saved) {
  const draft = markupDraft(); if (!draft) return;
  const dirty = annotationDirty(draft), record = (saved.markups || []).find(r=>r.annotation_id===draft.id);
  draft.revision = record?.revision || 0; draft.baseline = record && !record.deleted ? cloneAnnotation(record.data) : null;
  if (!dirty) draft.data = cloneAnnotation(draft.baseline);
}
function markupTextLines(d) {
  const b = markupBox(d), size = d.style.font_size, max = Math.max(1, Math.floor((b.w-12)/(size*.6)));
  return d.text.split('\n').flatMap(line => {
    const lines = []; let rest = line;
    while (rest.length > max) {
      const space = rest.lastIndexOf(' ',max), end = space > 0 ? space : max;
      lines.push(rest.slice(0,end)); rest = rest.slice(end + (space > 0 ? 1 : 0));
    }
    return [...lines,rest];
  });
}
function markupFitText(d) {
  if (!['text','callout'].includes(d.shape_type)) return;
  const b = markupBox(d), height = markupTextLines(d).length * d.style.font_size * 1.25 + 12;
  d.points_px[1][1] = b.y + Math.max(b.h,height);
}
function markupArrow(parent, a, b, style) {
  const width = style.stroke_width, dash = style.dash === 'dashed' ? `${width*4} ${width*3}` : style.dash === 'dotted' ? `0 ${width*2.5}` : '';
  const attrs = {fill:'none',stroke:style.color,'stroke-width':width,'stroke-linecap':'round','stroke-dasharray':dash};
  annotationSvg('path', {...attrs,d:`M${a}L${b}`},parent);
  if (style.arrowhead === 'none') return;
  const angle = Math.atan2(b[1]-a[1],b[0]-a[0]), len = Math.max(12,width*4);
  const left = [b[0]-len*Math.cos(angle-.45),b[1]-len*Math.sin(angle-.45)], right = [b[0]-len*Math.cos(angle+.45),b[1]-len*Math.sin(angle+.45)];
  annotationSvg('path', {...attrs,'stroke-dasharray':'', fill:style.arrowhead === 'filled' ? style.color : 'none',
    d:`M${left}L${b}L${right}${style.arrowhead === 'filled'?'Z':''}`},parent);
}
function markupRenderObject(d, id, parent, selected) {
  const b = markupBox(d), s = d.style, linear = markupLinear(d), text = ['text','callout'].includes(d.shape_type);
  const outer = annotationSvg('g', {'data-markup-id':id,class:'markup-object'}, parent);
  annotationSvg('title',{},outer).textContent = d.text || `${d.shape_type} annotation`;
  const visual = annotationSvg('g',{opacity:s.opacity,'pointer-events':'none'},outer);
  const dash = s.dash === 'dashed' ? `${s.stroke_width*4} ${s.stroke_width*3}` : s.dash === 'dotted' ? `0 ${s.stroke_width*2.5}` : '';
  const attrs = {stroke:s.color,'stroke-width':s.stroke_width,'stroke-dasharray':dash,'stroke-linecap':'round',fill:s.fill || 'none'};
  const center = [b.cx,b.cy];
  if (linear) {
    markupArrow(visual,...d.points_px,{...s,arrowhead:d.shape_type === 'line' ? 'none' : s.arrowhead});
    annotationSvg('path',{d:`M${d.points_px[0]}L${d.points_px[1]}`,stroke:'transparent','stroke-width':Math.max(s.stroke_width,14),fill:'none','pointer-events':'stroke','vector-effect':'non-scaling-stroke'},outer);
  } else {
    if (d.shape_type === 'callout') {
      const a = markupRotate([b.cx,b.cy+b.h/2],center,d.rotation_deg);
      markupArrow(visual,a,d.target_px,s);
      annotationSvg('path',{d:`M${a}L${d.target_px}`,stroke:'transparent','stroke-width':14,fill:'none','pointer-events':'stroke','vector-effect':'non-scaling-stroke','data-markup-handle':'leader'},outer);
    }
    const transformed = annotationSvg('g',{transform:`rotate(${d.rotation_deg} ${b.cx} ${b.cy})`},visual);
    if (d.shape_type === 'ellipse') annotationSvg('ellipse',{...attrs,cx:b.cx,cy:b.cy,rx:b.w/2,ry:b.h/2},transformed);
    else annotationSvg('rect',{...attrs,x:b.x,y:b.y,width:b.w,height:b.h,fill:text ? s.background || 'none' : attrs.fill,stroke:text ? 'none' : s.color},transformed);
    if (text) {
      const t = annotationSvg('text',{x:b.x+6,y:b.y+6+s.font_size,fill:s.color,'font-family':'monospace','font-size':s.font_size,'font-weight':s.bold?'bold':'normal','xml:space':'preserve'},transformed);
      markupTextLines(d).forEach((line,i) => { annotationSvg('tspan',{x:b.x+6,dy:i ? s.font_size*1.25 : 0},t).textContent = line; });
    }
    annotationSvg(d.shape_type === 'ellipse' ? 'ellipse' : 'rect',{
      ...(d.shape_type === 'ellipse' ? {cx:b.cx,cy:b.cy,rx:b.w/2,ry:b.h/2} : {x:b.x,y:b.y,width:b.w,height:b.h}),
      transform:`rotate(${d.rotation_deg} ${b.cx} ${b.cy})`,fill:'transparent',stroke:'transparent','stroke-width':10,'pointer-events':'all'},outer);
  }
  if (!selected) return;
  const handles = linear ? d.points_px : markupCorners(d);
  if (!linear) annotationSvg('polygon',{points:handles.map(p=>p.join(',')).join(' '),fill:'none',stroke:'#006cff','stroke-width':1,'stroke-dasharray':'4 3','vector-effect':'non-scaling-stroke','pointer-events':'none'},outer);
  const unit = 1/Math.hypot(planContent.getScreenCTM().a,planContent.getScreenCTM().b);
  const handle = (p,name) => annotationSvg('circle',{cx:p[0],cy:p[1],r:6*unit,fill:'#fff',stroke:'#006cff','stroke-width':2,'vector-effect':'non-scaling-stroke','data-markup-handle':name,class:'markup-handle'},outer);
  handles.forEach((p,i)=>handle(p,String(i)));
  if (d.shape_type === 'callout') handle(d.target_px,'target');
  if (!linear) {
    const top = markupRotate([b.cx,b.y],center,d.rotation_deg), p = markupRotate([b.cx,b.y-28*unit],center,d.rotation_deg);
    annotationSvg('path',{d:`M${top}L${p}`,stroke:'#006cff','stroke-width':1,'vector-effect':'non-scaling-stroke','pointer-events':'none'},outer); handle(p,'rotate');
  }
}
function renderMarkups() {
  if (!markupEditor.initialized || !floor || !box) return;
  let layer = $('markups-layer');
  if (!layer) layer = annotationSvg('g',{id:'markups-layer'},planContent);
  layer.replaceChildren(); layer.style.display = $('show-markups').checked ? '' : 'none';
  layer.style.pointerEvents = markupEditable() ? 'auto' : 'none';
  layer.classList.toggle('markup-passive',!markupEditable());
  const ids = new Set([...annotationEditor.records.values()].filter(r=>r.kind==='markup').map(r=>r.annotation_id));
  for (const d of annotationEditor.drafts.values()) if (d.kind === 'markup') ids.add(d.id);
  for (const id of ids) {
    const d = annotationDraft('markup',id).data;
    if (d?.floor_key === floor.key && freshAnnotation(d)) markupRenderObject(d,id,layer,markupEditable() && markupEditor.selected === id);
  }
  const g = markupEditor.gesture;
  if (g?.type === 'create') markupRenderObject(markupCreate(g.tool,g.start,g.end),'preview',layer,false);
}
function syncMarkupUI() {
  if (!markupEditor.initialized || !floor) return;
  const m = markupEditor, draft = markupDraft(), d = draft?.data, active = markupActive();
  const editable = markupEditable() && !markupBusy(), s = d?.style || m.style;
  for (const type of ['select',...MARKUP_TYPES]) $('markup-'+type).setAttribute('aria-pressed',String(active && m.tool===type));
  $('markup-fields').disabled = !editable;
  $('markup-text-field').hidden = !d || !['text','callout'].includes(d.shape_type);
  for (const key of ['color','stroke_width','dash','font_size','bold','opacity','arrowhead','background','fill']) {
    const input = $('markup-'+key);
    if (key === 'bold') input.checked = s.bold;
    else if (document.activeElement !== input) input.value = s[key] ?? '#ffffff';
  }
  for (const key of ['background','fill']) $('markup-'+key+'-enabled').checked = !!s[key];
  for (const [id,value] of [['content',d?.text || ''],['notes',d?.notes || ''],['refs',(d?.efta_refs || []).join('\n')],['rotation',d?.rotation_deg || 0]])
    if (document.activeElement !== $('markup-'+id)) $('markup-'+id).value = value;
  for (const id of ['duplicate','delete','save']) $('markup-'+id).disabled = !editable || !d || !!m.gesture;
  $('markup-undo').disabled = !editable || !m.undo.length || !!m.gesture;
  $('markup-redo').disabled = !editable || !m.redo.length || !!m.gesture;
  $('markup-save').disabled = !editable || !!m.gesture || !draft || !annotationDirty(draft);
  $('markup-reload').disabled = !editable || !!m.gesture || !draft;
  $('markup-status').textContent = m.status || (draft && annotationDirty(draft) ? d ? 'Unsaved annotation' : 'Deletion pending — save annotation or Save all annotations.' : d ? `Saved · revision ${draft.revision}` : active ? 'Choose a drawing tool or select an annotation.' : 'Choose Select to edit annotations.');
  renderMarkups();
}
function markupStop(event) { event.preventDefault(); event.stopImmediatePropagation(); }
function markupPointerDown(event) {
  if (event.button !== 0 || !markupActive()) return;
  markupStop(event);
  if (markupBusy() || markupEditor.gesture || $('floor-image').dataset.loadedFloor !== floor.key) return;
  const m = markupEditor, p = svgPoint(event), hit = event.target.closest('[data-markup-id]');
  m.status = '';
  if (!markupEditable()) {
    m.gesture = {type:'pan',start:viewPoint(event),pointerId:event.pointerId};
  } else if (m.tool !== 'select') {
    m.gesture = {type:'create',tool:m.tool,start:p,end:p,pointerId:event.pointerId};
  } else if (hit) {
    m.selected = hit.dataset.markupId; const draft = markupDraft();
    if (!freshAnnotation(draft.data)) return;
    const handle = event.target.getAttribute('data-markup-handle');
    m.gesture = {type:'edit',draft,original:cloneAnnotation(draft.data),handle,start:p,
      clientStart:[event.clientX,event.clientY],pointerId:event.pointerId};
    $('markup-properties').open = true;
  } else {
    m.selected = null; m.gesture = {type:'pan',start:viewPoint(event),pointerId:event.pointerId};
  }
  $('plan').focus({preventScroll:true}); $('plan').setPointerCapture(event.pointerId); syncAnnotationUI();
}
function markupPointerMove(event) {
  const g = markupEditor.gesture; if (!g || g.pointerId !== event.pointerId) return;
  markupStop(event); const p = svgPoint(event);
  if (g.type === 'create') g.end = p;
  else if (g.type === 'pan') {
    const v = viewPoint(event); box[0] += g.start.x-v.x; box[1] += g.start.y-v.y; setBox();
  } else {
    const o = g.original, b = markupBox(o), h = g.handle, center = [b.cx,b.cy]; let d = cloneAnnotation(o);
    if (h === 'target') d.target_px = [p.x,p.y];
    else if (h === 'rotate') {
      d.rotation_deg = (Math.atan2(p.y-b.cy,p.x-b.cx)*180/Math.PI+90+360)%360;
    } else if (h !== null && h !== 'leader' && markupLinear(o)) {
      d.points_px[Number(h)] = [p.x,p.y];
      if (Math.hypot(d.points_px[0][0]-d.points_px[1][0],d.points_px[0][1]-d.points_px[1][1]) < 2) return;
    } else if (h !== null && h !== 'leader') {
      const index = Number(h), fixed = markupCorners(o)[(index+2)%4], q = markupRotate([p.x,p.y],fixed,-o.rotation_deg);
      const sx = [0,3].includes(index) ? -1 : 1, sy = index < 2 ? -1 : 1;
      const w = Math.max(2,(q[0]-fixed[0])*sx), height = Math.max(2,(q[1]-fixed[1])*sy);
      const c = markupRotate([fixed[0]+sx*w/2,fixed[1]+sy*height/2],fixed,o.rotation_deg);
      d.points_px = [[c[0]-w/2,c[1]-height/2],[c[0]+w/2,c[1]+height/2]];
    } else d = markupMoved(o,p.x-g.start.x,p.y-g.start.y,o.shape_type !== 'callout' || h === 'leader');
    g.draft.data = d;
  }
  syncAnnotationUI();
}
function markupPointerUp(event, cancel = false) {
  const m = markupEditor, g = m.gesture; if (!g || g.pointerId !== event.pointerId) return;
  markupStop(event); m.gesture = null;
  let editText = false;
  if (!cancel && g.type === 'edit' && g.handle === null && Math.hypot(event.clientX-g.clientStart[0],event.clientY-g.clientStart[1]) < 5) {
    const previous = m.lastClick;
    editText = previous?.id === g.draft.id && event.timeStamp-previous.time < 500 &&
      Math.hypot(event.clientX-previous.x,event.clientY-previous.y) < 5;
    m.lastClick = {id:g.draft.id,time:event.timeStamp,x:event.clientX,y:event.clientY};
  } else m.lastClick = null;
  if (cancel) { if (g.draft) g.draft.data = g.original; }
  else if (g.type === 'edit') markupRemember(g.draft,g.original);
  else if (g.type === 'create') {
    const a = g.start, b = svgPoint(event), text = g.tool === 'text';
    const valid = text || (['rectangle','ellipse'].includes(g.tool) ? Math.abs(b.x-a.x)>=2 && Math.abs(b.y-a.y)>=2 : Math.hypot(b.x-a.x,b.y-a.y)>=2);
    if (valid) { markupNew(markupCreate(g.tool,a,b)); if (text || g.tool === 'callout') { $('markup-content').focus({preventScroll:true}); $('markup-content').select(); } }
  }
  if ($('plan').hasPointerCapture(event.pointerId)) $('plan').releasePointerCapture(event.pointerId);
  syncAnnotationUI();
  if (editText && ['text','callout'].includes(g.draft.data.shape_type)) {
    $('markup-properties').open = true; $('markup-content').focus({preventScroll:true}); $('markup-content').select();
  }
}
function markupKeyDown(event) {
  if (!markupActive() || event.isComposing || event.altKey) return;
  const typing = event.target.closest?.('input,textarea,select,[contenteditable]');
  if (event.key === 'Escape') { markupStop(event); markupCancel(); $('plan').focus({preventScroll:true}); return; }
  if (typing) return;
  if (markupEditor.gesture) { markupStop(event); return; }
  const key = event.key.toLowerCase(), mod = event.ctrlKey || event.metaKey;
  if (mod && ['z','y','d','s'].includes(key) || key === 'delete' || key === 'backspace' || key.startsWith('arrow')) {
    markupStop(event); if (event.repeat || !markupEditable() || markupBusy()) return;
    if (mod && key === 's') { void saveAllEditorAnnotations(); return; }
    if (mod && (key === 'z' || key === 'y')) { markupUndo(key==='y' || event.shiftKey); return; }
    if (mod && key === 'd') { markupDuplicate(); return; }
    if (key === 'delete' || key === 'backspace') { markupDelete(); return; }
    const step = event.shiftKey ? 10 : 2, v = planSourceVector(key==='arrowleft'?-step:key==='arrowright'?step:0,key==='arrowup'?-step:key==='arrowdown'?step:0);
    markupChange(d => Object.assign(d,markupMoved(d,v.x,v.y,d.shape_type!=='callout')));
  } else if (mod && key === 'enter' || !mod && ['w','a','s','d','enter'].includes(key)) markupStop(event);
}
function initializeMarkups() {
  if (markupEditor.initialized) return; markupEditor.initialized = true;
  document.querySelector('.plan-visibility').append($('show-markups').parentElement);
  try {
    const saved = JSON.parse(localStorage.getItem('9e71-markup-style') || 'null');
    if (saved && typeof saved === 'object') for (const key of Object.keys(MARKUP_DEFAULTS)) {
      const value = saved[key];
      if (['color','fill','background'].includes(key)) { if ((key!=='color' && value===null) || /^#[a-f0-9]{6}$/i.test(value)) markupEditor.style[key]=value; }
      else if (['dash','arrowhead'].includes(key)) { if ((key==='dash'?['solid','dashed','dotted']:['filled','open','none']).includes(value)) markupEditor.style[key]=value; }
      else if (key==='bold') { if (typeof value==='boolean') markupEditor.style[key]=value; }
      else { const limits = {stroke_width:[.1,100],font_size:[4,500],opacity:[0,1]}[key]; if (typeof value==='number' && value>=limits[0] && value<=limits[1]) markupEditor.style[key]=value; }
    }
  } catch { /* A disabled preference store does not prevent editing or saving. */ }
  for (const type of ['select',...MARKUP_TYPES]) $('markup-'+type).onclick = ()=>markupSelectTool(type);
  for (const id of ['show-markups','lock-markups']) $(id).onchange = ()=> {
    const selected = markupEditor.selected; markupCancel(); markupEditor.selected = selected; syncAnnotationUI();
  };
  for (const key of Object.keys(MARKUP_DEFAULTS)) {
    const update = () => {
      if (!markupEditable() || markupBusy()) return;
      const input = $('markup-'+key), optional = ['fill','background'].includes(key);
      if (!input.validity.valid) return;
      const value = optional ? $('markup-'+key+'-enabled').checked ? input.value : null :
        key==='bold' ? input.checked : ['stroke_width','font_size','opacity'].includes(key) ? input.valueAsNumber : input.value;
      markupEditor.style = {...(markupDraft()?.data?.style || markupEditor.style),[key]:value};
      try { localStorage.setItem('9e71-markup-style',JSON.stringify(markupEditor.style)); } catch {}
      markupChange(d=>{d.style[key]=value;markupFitText(d);}); syncAnnotationUI();
    };
    $('markup-'+key).onchange = update;
    if (['fill','background'].includes(key)) $('markup-'+key+'-enabled').onchange = update;
  }
  for (const [field,property] of [['content','text'],['notes','notes'],['refs','efta_refs']]) {
    const input = $('markup-'+field);
    input.oninput = ()=>markupChange(d=>{d[property]=property==='efta_refs'?input.value.split('\n').map(s=>s.trim()).filter(Boolean):input.value;markupFitText(d);});
  }
  $('markup-rotation').onchange = ()=> {
    const input = $('markup-rotation'); if (!input.validity.valid || input.value==='') return;
    markupChange(d=>{ if (markupLinear(d)) { const b=markupBox(d);d.points_px=d.points_px.map(p=>markupRotate(p,[b.cx,b.cy],input.valueAsNumber-d.rotation_deg)); } d.rotation_deg=input.valueAsNumber; });
  };
  $('markup-duplicate').onclick = markupDuplicate; $('markup-delete').onclick = markupDelete;
  $('markup-undo').onclick = ()=>markupUndo(); $('markup-redo').onclick = ()=>markupUndo(true);
  $('markup-save').onclick = async()=> {
    const d = markupDraft(); if (!d || !annotationDirty(d) || markupBusy() || !markupEditable() || markupEditor.gesture) return;
    try { const result = await commitEditorDraft(d); markupEditor.status = 'Annotation saved.' + (result.warnings || []).join(' '); }
    catch(error) { markupEditor.status = 'Not saved: '+error.message; }
    syncAnnotationUI();
  };
  $('markup-reload').onclick = async()=> {
    if (markupBusy() || !markupEditable() || markupEditor.gesture) return;
    try {
      const response = await fetch('/api/editor'), saved = await response.json(); if (!response.ok) throw Error(saved.error);
      reloadMarkupBaseline(saved); initializeAnnotationEditor(saved);
      markupEditor.status = 'Saved revision reloaded; any differing draft is retained. Inspect it before saving.';
    } catch(error) { markupEditor.status = 'Reload failed: '+error.message; }
    syncAnnotationUI();
  };
  const plan = $('plan');
  // Register before the camera/object capture handlers so markup editing is exclusive.
  plan.addEventListener('pointerdown',markupPointerDown,true); plan.addEventListener('pointermove',markupPointerMove,true);
  plan.addEventListener('pointerup',event=>markupPointerUp(event),true);
  for (const type of ['pointercancel','lostpointercapture']) plan.addEventListener(type,event=>markupPointerUp(event,true),true);
  plan.addEventListener('dblclick',event=>{
    if (!markupEditable() || markupBusy()) return;
    markupStop(event);
    // Pointer capture and SVG rerendering can retarget the synthesized dblclick to the plan.
    const hit = event.target.closest('[data-markup-id]') || document.elementFromPoint(event.clientX,event.clientY)?.closest('[data-markup-id]');
    if (!hit) return;
    markupEditor.selected = hit.dataset.markupId; syncAnnotationUI();
    if (['text','callout'].includes(markupDraft()?.data?.shape_type)) { $('markup-properties').open=true;$('markup-content').focus({preventScroll:true});$('markup-content').select(); }
  },true);
  document.addEventListener('keydown',markupKeyDown,true);
}
