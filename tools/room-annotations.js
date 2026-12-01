'use strict';
const annotationEditor = {
  initialized: false, records: new Map(), drafts: new Map(), saving: new Set(),
  photoId: null, objectId: null, activeKind: null, mode: 'select', gesture: null,
  polygon: [], hover: null, visiblePhotos: [], photoQueue: [], lastFloor: null
};
const annotationKey = (kind, id) => kind + ':' + id;
const cloneAnnotation = value => value == null ? null : structuredClone(value);
const annotationSignature = value => JSON.stringify(value);

function annotationDraft(kind, id) {
  const key = annotationKey(kind, id);
  if (!annotationEditor.drafts.has(key)) {
    const record = annotationEditor.records.get(key);
    const data = record && !record.deleted ? cloneAnnotation(record.data) : null;
    annotationEditor.drafts.set(key, {kind, id, data, baseline: cloneAnnotation(data), revision: record?.revision || 0, undo: []});
  }
  return annotationEditor.drafts.get(key);
}
function activeAnnotation() {
  const e = annotationEditor, id = e.activeKind === 'camera' ? e.photoId : e.objectId;
  return id ? annotationDraft(e.activeKind, id) : null;
}
function annotationDirty(draft) { return annotationSignature(draft.data) !== annotationSignature(draft.baseline); }
function rememberAnnotation(draft) {
  draft.undo.push(cloneAnnotation(draft.data));
  if (draft.undo.length > 60) draft.undo.shift();
}
function annotationFrame() { return {frame_sha256: floor.trace_sha256, floor_key: floor.key}; }
function freshAnnotation(data) {
  return data && (data.frame?.trace_sha256 || data.frame_sha256) === state.floors.find(f => f.key === data.floor_key)?.trace_sha256;
}
function annotationSvg(tag, attrs, parent) {
  const element = document.createElementNS(NS, tag);
  for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, value);
  parent.append(element); return element;
}
function editableObjects() {
  const ids = new Set([...annotationEditor.records.values()].filter(r => r.kind === 'furnishing').map(r => r.annotation_id));
  for (const d of annotationEditor.drafts.values()) if (d.kind === 'furnishing') ids.add(d.id);
  return [...ids].map(id => annotationDraft('furnishing', id)).filter(d => d.data?.floor_key === floor.key);
}
function isOpening(data) { return data && ['door', 'window'].includes(data.shape_type); }
function openingGeometry(data) {
  const [a, b] = data.points_px, width = Math.hypot(b[0] - a[0], b[1] - a[1]);
  if (width < .001) return null;
  const u = [(b[0] - a[0]) / width, (b[1] - a[1]) / width], n = [u[1], -u[0]];
  const middle = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
  const side = data.swing_side === 'out' ? -1 : 1;
  const leaves = [];
  if (data.shape_type === 'door') {
    const paired = data.door_leaves === 2;
    for (const hingeSide of paired ? ['left', 'right'] : [data.hinge_side || 'left']) {
      const hinge = hingeSide === 'left' ? a : b, closed = paired ? middle : hingeSide === 'left' ? b : a;
      const radius = paired ? width / 2 : width;
      const open = [hinge[0] + side * n[0] * radius, hinge[1] + side * n[1] * radius];
      const sweep = (hingeSide === 'left') === (side === 1) ? 0 : 1;
      leaves.push({hinge, closed, open, radius, sweep,
        leaf: `M${hinge.join(' ')}L${open.join(' ')}`,
        arc: `M${closed.join(' ')}A${radius} ${radius} 0 0 ${sweep} ${open.join(' ')}`});
    }
  }
  return {a, b, width, u, n, middle, leaves};
}
function drawOpeningSymbol(data, group, unit, selected = false) {
  const geometry = openingGeometry(data); if (!geometry) return;
  const {a, b, n} = geometry, door = data.shape_type === 'door';
  const color = selected ? '#9a4e00' : door ? '#202b37' : '#1763a0';
  const style = {fill: 'none', stroke: color, 'stroke-width': selected ? 2.5 : 2, 'vector-effect': 'non-scaling-stroke', 'stroke-linecap': 'round'};
  if (door) style['stroke-dasharray'] = '7 5';
  const path = (d, className) => {
    annotationSvg('path', {d, fill: 'none', stroke: 'transparent', 'stroke-width': 14, 'vector-effect': 'non-scaling-stroke', 'pointer-events': 'stroke', class: 'opening-hit'}, group);
    annotationSvg('path', {...style, d, class: className}, group);
  };
  path(`M${a.join(' ')}L${b.join(' ')}`, 'opening-base');
  if (door) for (const leaf of geometry.leaves) { path(leaf.leaf, 'door-leaf'); path(leaf.arc, 'door-arc'); }
  else {
    for (const offset of [-2.5, 2.5]) path(`M${a[0] + n[0] * offset * unit} ${a[1] + n[1] * offset * unit}L${b[0] + n[0] * offset * unit} ${b[1] + n[1] * offset * unit}`, 'window-line');
    for (const p of [a, b]) path(`M${p[0] - n[0] * 7 * unit} ${p[1] - n[1] * 7 * unit}L${p[0] + n[0] * 7 * unit} ${p[1] + n[1] * 7 * unit}`, 'window-jamb');
  }
  if (selected) for (const [index, point] of [a, b].entries()) {
    const label = annotationSvg('text', {x: point[0] - n[0] * 14 * unit, y: point[1] - n[1] * 14 * unit, 'font-size': 12 * unit, fill: '#182b39', stroke: '#ffffff', 'stroke-width': unit, 'paint-order': 'stroke', 'text-anchor': 'middle', 'pointer-events': 'none'}, group);
    label.textContent = index === 0 ? 'A' : 'B';
  }
}
function rotatedObjectPoints(points, angle) {
  const center = points.reduce((a, p) => [a[0] + p[0] / points.length, a[1] + p[1] / points.length], [0, 0]);
  const rad = angle * Math.PI / 180;
  return points.map(p => { const x = p[0] - center[0], y = p[1] - center[1]; return [center[0] + x * Math.cos(rad) - y * Math.sin(rad), center[1] + x * Math.sin(rad) + y * Math.cos(rad)]; });
}
function renderAnnotationOverlays() {
  if (!annotationEditor.initialized || !floor || !box) return;
  const layer = $('annotation-layer'); layer.replaceChildren();
  const e = annotationEditor, matrix = $('plan').getScreenCTM();
  const unit = matrix ? 1 / Math.hypot(matrix.a, matrix.b) : 1;
  const radius = 6 * unit;
  if ($('show-furnishings').checked) {
    for (const draft of editableObjects()) {
      const d = draft.data, selected = e.activeKind === 'furnishing' && e.objectId === draft.id;
      const group = annotationSvg('g', {'data-object-id': draft.id, 'data-shape-type': d.shape_type, class: 'furnishing-mark' + (selected ? ' active-mark' : '')}, layer);
      if (isOpening(d)) drawOpeningSymbol(d, group, unit, selected);
      else annotationSvg('polygon', {points: d.points_px.map(p => p.join(',')).join(' '), fill: '#aa82ff22', stroke: '#8152c7', 'stroke-width': selected ? 3 : 2, 'vector-effect': 'non-scaling-stroke'}, group);
      const center = d.points_px.reduce((a, p) => [a[0] + p[0] / d.points_px.length, a[1] + p[1] / d.points_px.length], [0, 0]);
      const opening = isOpening(d) ? openingGeometry(d) : null;
      const label = annotationSvg('text', {x: center[0] - (opening ? opening.n[0] * 30 * unit : 0), y: center[1] - (opening ? opening.n[1] * 30 * unit : 0), 'font-size': 13 * unit, fill: '#23163d', stroke: '#ffffff', 'stroke-width': 1.5 * unit, 'paint-order': 'stroke', 'text-anchor': 'middle', 'pointer-events': 'none'}, group);
      label.textContent = d.label;
      if (selected && e.mode !== 'pan') d.points_px.forEach((p, index) => annotationSvg('circle', {cx: p[0], cy: p[1], r: radius, fill: '#ffffff', stroke: '#8152c7', 'stroke-width': 2, 'vector-effect': 'non-scaling-stroke', 'data-vertex': index, 'data-object-id': draft.id}, group));
    }
  }
  const cameraIds = new Set([...e.records.values()].filter(r => r.kind === 'camera').map(r => r.annotation_id));
  for (const d of e.drafts.values()) if (d.kind === 'camera') cameraIds.add(d.id);
  const cameras = [...cameraIds].map(id => annotationDraft('camera', id)).filter(d => d.data?.floor_key === floor.key && (d.id === e.photoId || $('show-cameras').checked));
  cameras.sort((a, b) => Number(a.id === e.photoId) - Number(b.id === e.photoId));
  for (const draft of cameras) {
    const d = draft.data, selected = draft.id === e.photoId, half = d.fov_deg * Math.PI / 360, length = d.cone_length_px;
    const group = annotationSvg('g', {'data-camera-id': draft.id, class: 'camera-mark', transform: `translate(${d.x_px} ${d.y_px}) rotate(${d.heading_deg})`, opacity: selected ? 1 : .45}, layer);
    const color = selected ? '#e08b0b' : '#455e75';
    annotationSvg('path', {class: 'camera-cone', d: `M0 0L${-Math.sin(half) * length} ${-Math.cos(half) * length}L${Math.sin(half) * length} ${-Math.cos(half) * length}Z`, fill: 'none', stroke: color, 'stroke-width': 2, 'vector-effect': 'non-scaling-stroke', 'pointer-events': 'none'}, group);
    annotationSvg('path', {d: `M0 0V${-length * .8}M${-radius} ${-length * .8 + radius * 2}L0 ${-length * .8}L${radius} ${-length * .8 + radius * 2}`, fill: 'none', stroke: color, 'stroke-width': 3, 'vector-effect': 'non-scaling-stroke', 'pointer-events': 'none'}, group);
    annotationSvg('circle', {r: radius * 2.4, fill: 'transparent', 'data-camera-id': draft.id}, group);
    annotationSvg('circle', {r: radius, fill: '#182b39', stroke: color, 'stroke-width': 2, 'vector-effect': 'non-scaling-stroke', 'data-camera-id': draft.id}, group);
  }
  if (e.polygon.length || e.gesture?.type === 'rectangle') {
    let points = e.polygon;
    if (e.gesture?.type === 'rectangle') {
      const a = e.gesture.start, b = e.hover || a;
      points = [[a.x, a.y], [b.x, a.y], [b.x, b.y], [a.x, b.y], [a.x, a.y]];
    } else if (e.hover) points = [...points, [e.hover.x, e.hover.y]];
    annotationSvg('polyline', {points: points.map(p => p.join(',')).join(' '), fill: 'none', stroke: '#8152c7', 'stroke-dasharray': '6 4', 'stroke-width': 2, 'vector-effect': 'non-scaling-stroke', 'pointer-events': 'none'}, layer);
  }
  if (e.gesture?.type === 'opening' && e.hover) {
    const group = annotationSvg('g', {class: 'opening-preview', 'pointer-events': 'none', opacity: .7}, layer);
    drawOpeningSymbol({shape_type: e.gesture.shapeType, points_px: [[e.gesture.start.x, e.gesture.start.y], [e.hover.x, e.hover.y]], hinge_side: 'left', swing_side: 'in', door_leaves: 1}, group, unit);
  }
}

function syncAnnotationUI() {
  const e = annotationEditor;
  if (!e.initialized) return;
  const draft = activeAnnotation(), d = draft?.data;
  const opened = !!(e.photoId || e.objectId || e.mode.startsWith('draw'));
  document.body.dataset.annotationEditor = opened ? 'open' : 'closed';
  document.body.dataset.annotationMode = e.mode;
  $('annotation-editor').hidden = !opened;
  $('selected-photo-wrap').hidden = !e.photoId;
  $('camera-controls').hidden = e.activeKind !== 'camera';
  $('object-controls').hidden = e.activeKind !== 'furnishing';
  $('camera-place').disabled = !e.photoId;
  $('camera-aim').disabled = !(e.photoId && annotationDraft('camera', e.photoId).data?.floor_key === floor.key);
  $('finish-object').disabled = e.polygon.length < 3;
  $('annotation-save').disabled = !draft || !d || e.saving.has(annotationKey(draft.kind, draft.id));
  $('annotation-save-next').disabled = !d || e.activeKind !== 'camera';
  $('annotation-undo').disabled = !draft?.undo.length;
  $('annotation-remove').disabled = !draft?.revision || !draft.baseline;
  $('annotation-next').disabled = !e.photoId || e.photoQueue.indexOf(e.photoId) >= e.photoQueue.length - 1;
  $('annotation-queue').textContent = e.photoId ? `Photo ${e.photoQueue.indexOf(e.photoId) + 1} of ${e.photoQueue.length} · queue retained while changing the plan` : '';
  $('annotation-link-photo').disabled = !d || !e.photoId;
  $('annotation-unlink-photo').disabled = !d?.photo_ids?.includes(e.photoId);
  const dirty = [...e.drafts.values()].filter(annotationDirty).length;
  $('annotation-drafts').textContent = dirty ? `${dirty} unsaved ${dirty === 1 ? 'draft' : 'drafts'}` : 'No unsaved edits';
  if (draft) {
    const outdated = d && !freshAnnotation(d);
    $('annotation-status').textContent = outdated ? 'Reference image changed. Re-place/redraw against the current plan before saving.' :
      annotationDirty(draft) ? 'Unsaved changes' : draft.revision ? `Saved · revision ${draft.revision}${d ? '' : ' · removed (history retained)'}` : 'No saved placement yet';
    $('annotation-confidence').value = d?.confidence || 'possible';
    if (document.activeElement !== $('annotation-notes')) $('annotation-notes').value = d?.notes || '';
    if (document.activeElement !== $('annotation-author')) $('annotation-author').value = d?.annotator || '';
  } else $('annotation-status').textContent = 'Select a photograph or draw an object.';
  if (e.activeKind === 'camera') {
    $('camera-description').textContent = d ? `${d.frame?.floor_id || state.floors.find(f => f.key === d.floor_key)?.floor_id} · (${d.x_px.toFixed(1)}, ${d.y_px.toFixed(1)}) px · plan heading ${d.heading_deg.toFixed(1)}° clockwise from top` : 'Click Place camera, then click its position anywhere on the plan.';
    $('camera-fov').value = d?.fov_deg || 60;
    $('camera-fov-value').textContent = (d?.fov_deg || 60).toFixed(0) + '° · illustrative';
    $('camera-length').value = d?.cone_length_px || 240;
    $('camera-view-placement').disabled = !d;
    const select = $('camera-space'); select.replaceChildren(new Option('Unresolved / outside mapped spaces', ''));
    const cameraFloor = state.floors.find(f => f.key === d?.floor_key) || floor;
    for (const space of cameraFloor.entities.filter(r => r.entity_type === 'physical_space')) select.append(new Option(space.entity_id, space.entity_id));
    select.value = d?.camera_space_id || '';
  }
  if (e.activeKind === 'furnishing') {
    if (document.activeElement !== $('object-name')) $('object-name').value = d?.label || '';
    $('object-photo-links').textContent = d?.photo_ids?.length ? 'Supporting photographs: ' + d.photo_ids.join('; ') : 'No supporting photographs linked yet.';
  }
  $('opening-controls').hidden = e.activeKind !== 'furnishing' || !isOpening(d);
  $('door-controls').hidden = d?.shape_type !== 'door';
  if (isOpening(d)) {
    const width = openingGeometry(d).width;
    if (document.activeElement !== $('opening-width')) $('opening-width').value = width.toFixed(1);
    $('opening-description').textContent = d.shape_type === 'window' ? 'Window span: drag A/B to resize; rotate with arrows or the buttons below.' :
      `${d.door_leaves === 2 ? 'Double door · outer hinges' : 'Single door · hinge ' + (d.hinge_side === 'right' ? 'right (B)' : 'left (A)')} · swing ${d.swing_side === 'out' ? 'Out' : 'In'}. In is the plan-left side of A → B; this does not identify a room interior.`;
    if (d.shape_type === 'door') { $('door-leaves').value = d.door_leaves || 1; $('door-flip-hinge').disabled = d.door_leaves === 2; }
  }
  const objects = $('object-list'), selected = e.objectId;
  objects.replaceChildren(new Option('Select an object on this plan', ''));
  for (const object of editableObjects()) objects.append(new Option(object.data.label + (annotationDirty(object) ? ' *' : ''), object.id));
  objects.value = e.activeKind === 'furnishing' ? selected || '' : '';
  $('camera-space').disabled = e.activeKind !== 'camera' || !d;
  $('annotation-help').textContent = e.mode === 'place_camera' ? 'Click the camera position anywhere on the plan. This is independent of the photograph’s room folder.' :
    e.mode === 'aim_camera' ? 'Click a landmark to aim, or use left/right arrows to rotate (Shift = fine). W/A/S/D nudges the camera.' :
    e.mode === 'draw_rectangle' ? 'Drag opposite corners of a furnishing footprint.' :
    e.mode === 'draw_door' ? 'Drag along the closed door opening from A to B. Resize, rotate and flip its swing after placement.' :
    e.mode === 'draw_window' ? 'Drag from A to B along the window opening. Endpoints resize the span.' :
    e.mode === 'draw_polygon' ? 'Click footprint corners; Enter or Finish polygon closes it. Escape cancels.' :
    e.activeKind ? 'Focus the plan: ←/→ rotate 5° (Shift: 1°), W/A/S/D move 2 px (Shift: 10 px). Enter saves; Escape cancels the current gesture. Drag points to adjust.' : 'Choose a photograph to place its camera, or draw a furnishing footprint.';
  for (const figure of $('gallery').querySelectorAll('figure[data-image-id]')) {
    const p = annotationDraft('camera', figure.dataset.imageId), button = figure.querySelector('.annotate-photo');
    figure.classList.toggle('selected-photo', e.photoId === p.id);
    if (button) button.textContent = annotationDirty(p) ? 'Unsaved camera draft' : p.data ? 'Edit saved camera' : 'Place camera';
  }
  renderAnnotationOverlays();
}

function fitSelectedPhoto() {
  const image = $('selected-photo'), viewport = image.parentElement;
  if (!image.naturalWidth || !viewport.clientWidth) return;
  const fit = Math.min((viewport.clientWidth - 2) / image.naturalWidth, (viewport.clientHeight - 2) / image.naturalHeight);
  image.style.width = Math.max(1, image.naturalWidth * fit * Number($('photo-zoom').value) / 100) + 'px';
}
function selectEditorPhoto(id, scroll = true, keepQueue = false) {
  const photo = state.photographs.find(p => p.image_id === id);
  if (!photo) return;
  const e = annotationEditor;
  if (!keepQueue) e.photoQueue = e.visiblePhotos.includes(id) ? [...e.visiblePhotos] : state.photographs.filter(p => p.original_folder === photo.original_folder).map(p => p.image_id).sort();
  e.photoId = id; e.activeKind = 'camera'; e.mode = annotationDraft('camera', id).data ? 'camera' : 'select';
  e.gesture = null; e.polygon = [];
  $('selected-photo-title').textContent = photo.source_filename;
  $('selected-photo').src = url(photo.source_path); $('selected-photo').alt = photo.source_filename;
  $('selected-photo-link').href = url(photo.source_path);
  $('photo-zoom').value = 100;
  $('annotation-editor').scrollTop = 0;
  const params = new URLSearchParams(location.search); params.set('photo', id);
  history.replaceState(null, '', '?' + params.toString());
  $('annotation-history').replaceChildren(new Option('Choose saved revision', ''));
  syncAnnotationUI();
  fitSelectedPhoto();
  if (scroll) $('plan-panel').scrollIntoView({block: 'start', behavior: 'instant'});
}
function decorateAnnotationGallery(photos) {
  if (!annotationEditor.initialized) return;
  annotationEditor.visiblePhotos = photos.map(p => p.image_id);
  const figures = [...$('gallery').children];
  photos.forEach((photo, index) => {
    const figure = figures[index]; figure.dataset.imageId = photo.image_id;
    const link = figure.querySelector('a');
    link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault(); selectEditorPhoto(photo.image_id);
    });
    const button = document.createElement('button'); button.type = 'button'; button.className = 'annotate-photo';
    button.onclick = () => selectEditorPhoto(photo.image_id); figure.insertBefore(button, figure.firstChild);
  });
  syncAnnotationUI();
}
function annotationFloorChanged() {
  const e = annotationEditor;
  if (!e.initialized) return;
  if (e.lastFloor !== floor.key) {
    e.lastFloor = floor.key; e.gesture = null; e.polygon = []; e.mode = e.photoId ? 'camera' : 'select';
    if (e.activeKind === 'furnishing' && activeAnnotation()?.data?.floor_key !== floor.key) {
      e.objectId = null; e.activeKind = e.photoId ? 'camera' : null;
    }
    $('annotation-history').replaceChildren(new Option('Choose saved revision', ''));
  }
  if (e.photoId) {
    const params = new URLSearchParams(location.search); params.set('photo', e.photoId);
    history.replaceState(null, '', '?' + params.toString());
  }
  syncAnnotationUI();
}
function selectEditorObject(id) {
  if (!id) return;
  annotationEditor.objectId = id; annotationEditor.activeKind = 'furnishing'; annotationEditor.mode = 'object';
  annotationEditor.polygon = [];
  $('show-furnishings').checked = true;
  $('annotation-history').replaceChildren(new Option('Choose saved revision', ''));
  syncAnnotationUI();
}
function newEditorObject(points, shapeType) {
  const e = annotationEditor, names = new Set(editableObjects().map(d => d.data.label.toLowerCase()));
  const prefix = shapeType === 'door' ? 'Door' : shapeType === 'window' ? 'Window' : 'Sofa';
  let index = 1; while (names.has((prefix + '_' + String(index).padStart(2, '0')).toLowerCase())) index++;
  const id = 'OBJ-' + crypto.randomUUID().replaceAll('-', '').slice(0, 12).toUpperCase();
  const draft = annotationDraft('furnishing', id); rememberAnnotation(draft);
  draft.data = {...annotationFrame(), label: prefix + '_' + String(index).padStart(2, '0'), points_px: points,
    shape_type: shapeType, photo_ids: e.photoId ? [e.photoId] : [], confidence: 'possible', notes: '', annotator: ''};
  if (shapeType === 'door') Object.assign(draft.data, {hinge_side: 'left', swing_side: 'in', door_leaves: 1});
  $('show-furnishings').checked = true;
  e.objectId = id; e.activeKind = 'furnishing'; e.mode = 'object'; e.polygon = []; e.hover = null;
  syncAnnotationUI();
}
function finishEditorPolygon() {
  if (annotationEditor.polygon.length >= 3) newEditorObject(cloneAnnotation(annotationEditor.polygon), 'polygon');
}
function nextEditorPhoto() {
  const e = annotationEditor, index = e.photoQueue.indexOf(e.photoId);
  const id = e.photoQueue[index < 0 ? 0 : index + 1];
  if (id) selectEditorPhoto(id, false, true); else $('annotation-status').textContent = 'Saved · end of the current photo queue.';
}
async function saveEditorAnnotation(next = false) {
  const draft = activeAnnotation();
  if (!draft?.data) { $('annotation-status').textContent = 'Place the camera or draw an object first.'; return; }
  const key = annotationKey(draft.kind, draft.id);
  if (annotationEditor.saving.has(key)) return;
  const data = cloneAnnotation(draft.data), signature = annotationSignature(data);
  data.frame_sha256 = data.frame?.trace_sha256 || data.frame_sha256;
  annotationEditor.saving.add(key); syncAnnotationUI(); $('annotation-status').textContent = 'Saving to project database…';
  let succeeded = false;
  try {
    const result = await post('/api/editor/save', {kind: draft.kind, annotation_id: draft.id, expected_revision: draft.revision, data});
    annotationEditor.records.set(key, result.saved); draft.revision = result.saved.revision;
    if (annotationSignature(draft.data) === signature) { draft.data = cloneAnnotation(result.saved.data); draft.undo = []; }
    draft.baseline = cloneAnnotation(result.saved.data); succeeded = true;
    syncAnnotationUI();
    if (result.warnings.length) $('annotation-status').textContent += ' · ' + result.warnings.join(' ');
    if (next && annotationEditor.photoId === draft.id && !annotationDirty(draft)) nextEditorPhoto();
  } catch (error) { $('annotation-status').textContent = 'Not saved: ' + error.message; }
  finally { annotationEditor.saving.delete(key); $('annotation-save').disabled = !activeAnnotation()?.data; }
  return succeeded;
}
async function removeEditorAnnotation() {
  const draft = activeAnnotation(); if (!draft?.revision || !draft.baseline) return;
  try {
    const result = await post('/api/editor/delete', {kind: draft.kind, annotation_id: draft.id, expected_revision: draft.revision});
    rememberAnnotation(draft); draft.data = null; draft.baseline = null; draft.revision = result.saved.revision;
    annotationEditor.records.set(annotationKey(draft.kind, draft.id), result.saved); syncAnnotationUI();
  } catch (error) { $('annotation-status').textContent = 'Not removed: ' + error.message; }
}
async function loadEditorHistory() {
  const draft = activeAnnotation(); if (!draft) return;
  const key = annotationKey(draft.kind, draft.id);
  try {
    const response = await fetch('/api/editor/history?kind=' + draft.kind + '&id=' + encodeURIComponent(draft.id));
    const result = await response.json(); if (!response.ok) throw Error(result.error);
    if (key !== annotationKey(activeAnnotation()?.kind, activeAnnotation()?.id)) return;
    $('annotation-history').replaceChildren(new Option('Choose saved revision', ''));
    for (const r of result.history) {
      const when = new Date(r.updated_at).toLocaleString('en-AU', {timeZone: 'Australia/Brisbane', hour12: false});
      $('annotation-history').append(new Option(`Revision ${r.revision} · ${r.operation} · ${when} AEST${r.deleted ? ' · removed' : ''}`, r.revision));
    }
  } catch (error) { $('annotation-status').textContent = error.message; }
}
async function restoreEditorHistory() {
  const draft = activeAnnotation(), revision = Number($('annotation-history').value);
  if (!draft || !revision) return;
  if (annotationDirty(draft)) { $('annotation-status').textContent = 'Save or undo your draft before restoring a saved revision.'; return; }
  try {
    const result = await post('/api/editor/restore', {kind: draft.kind, annotation_id: draft.id, expected_revision: draft.revision, target_revision: revision});
    annotationEditor.records.set(annotationKey(draft.kind, draft.id), result.saved);
    draft.data = result.saved.deleted ? null : cloneAnnotation(result.saved.data); draft.baseline = cloneAnnotation(draft.data);
    draft.revision = result.saved.revision; draft.undo = []; syncAnnotationUI();
  } catch (error) { $('annotation-status').textContent = 'Not restored: ' + error.message; }
}

function annotationPointerDown(event) {
  const e = annotationEditor;
  if (event.button !== 0 || !e.initialized) return;
  if ($('floor-image').dataset.loadedFloor !== floor.key) return;
  const point = svgPoint(event), camera = event.target.closest('[data-camera-id]'), object = event.target.closest('[data-object-id]');
  let handled = true;
  if (e.mode === 'place_camera' && e.photoId) {
    const draft = annotationDraft('camera', e.photoId); rememberAnnotation(draft);
    draft.data = {...annotationFrame(), image_id: e.photoId, x_px: point.x, y_px: point.y, heading_deg: draft.data?.heading_deg || 0,
      fov_deg: draft.data?.fov_deg || 60, cone_length_px: draft.data?.cone_length_px || 240,
      camera_space_id: null, confidence: draft.data?.confidence || 'possible', notes: draft.data?.notes || '', annotator: draft.data?.annotator || ''};
    e.activeKind = 'camera'; e.mode = 'aim_camera'; e.gesture = {type: 'placed', pointerId: event.pointerId};
  } else if (e.mode === 'aim_camera' && activeAnnotation()?.data?.floor_key === floor.key) {
    const draft = activeAnnotation(); rememberAnnotation(draft);
    draft.data.heading_deg = (Math.atan2(point.x - draft.data.x_px, -(point.y - draft.data.y_px)) * 180 / Math.PI + 360) % 360;
    e.mode = 'camera'; e.gesture = {type: 'aimed', pointerId: event.pointerId};
  } else if (e.mode === 'draw_rectangle') {
    e.gesture = {type: 'rectangle', pointerId: event.pointerId, start: point}; e.hover = point;
  } else if (e.mode === 'draw_door' || e.mode === 'draw_window') {
    e.gesture = {type: 'opening', shapeType: e.mode === 'draw_door' ? 'door' : 'window', pointerId: event.pointerId, start: point}; e.hover = point;
  } else if (e.mode === 'draw_polygon') {
    e.polygon.push([point.x, point.y]); e.hover = point;
    e.gesture = {type: 'polygon', pointerId: event.pointerId};
  } else if (camera && e.mode !== 'pan') {
    selectEditorPhoto(camera.dataset.cameraId, false, camera.dataset.cameraId === e.photoId);
    const draft = activeAnnotation(); rememberAnnotation(draft);
    e.gesture = {type: 'camera', pointerId: event.pointerId, draft, original: cloneAnnotation(draft.data), start: point};
  } else if (object && e.mode !== 'pan') {
    selectEditorObject(object.dataset.objectId);
    const draft = activeAnnotation(); rememberAnnotation(draft);
    e.gesture = {type: 'object', pointerId: event.pointerId, draft, original: cloneAnnotation(draft.data), start: point,
      vertex: event.target.hasAttribute('data-vertex') ? Number(event.target.dataset.vertex) : null};
  } else handled = false;
  if (handled) {
    event.preventDefault(); event.stopImmediatePropagation(); $('plan').focus({preventScroll: true});
    $('plan').setPointerCapture(event.pointerId); syncAnnotationUI();
  }
}
function annotationPointerMove(event) {
  const e = annotationEditor, gesture = e.gesture;
  if (e.mode === 'draw_polygon' && !gesture) { e.hover = svgPoint(event); renderAnnotationOverlays(); }
  if (!gesture || gesture.pointerId !== event.pointerId) return;
  event.stopImmediatePropagation();
  const p = svgPoint(event); e.hover = p;
  if (gesture.type === 'camera') {
    gesture.draft.data.x_px = gesture.original.x_px + p.x - gesture.start.x;
    gesture.draft.data.y_px = gesture.original.y_px + p.y - gesture.start.y;
  } else if (gesture.type === 'object') {
    const d = gesture.draft.data, original = gesture.original.points_px;
    if (gesture.vertex === null) d.points_px = original.map(q => [q[0] + p.x - gesture.start.x, q[1] + p.y - gesture.start.y]);
    else if (isOpening(d)) {
      const i = gesture.vertex, geometry = openingGeometry({...d, points_px: original}), fixed = original[1 - i];
      const distance = (p.x - fixed[0]) * geometry.u[0] + (p.y - fixed[1]) * geometry.u[1];
      const length = i === 0 ? Math.min(-2, distance) : Math.max(2, distance);
      d.points_px = original.map((q, index) => index === i ? [fixed[0] + geometry.u[0] * length, fixed[1] + geometry.u[1] * length] : [...q]);
    }
    else if (d.shape_type === 'rectangle') {
      const i = gesture.vertex, opposite = original[(i + 2) % 4], a = original[i], b = original[(i + 1) % 4], c = original[(i + 3) % 4];
      const unit = q => { const len = Math.hypot(q[0] - a[0], q[1] - a[1]); return [(q[0] - a[0]) / len, (q[1] - a[1]) / len]; };
      const u = unit(b), v = unit(c), delta = [p.x - opposite[0], p.y - opposite[1]];
      let du = delta[0] * u[0] + delta[1] * u[1], dv = delta[0] * v[0] + delta[1] * v[1];
      if (Math.abs(du) < 2) du = (du < 0 ? -1 : 1) * 2; if (Math.abs(dv) < 2) dv = (dv < 0 ? -1 : 1) * 2;
      const points = cloneAnnotation(original);
      points[i] = [opposite[0] + du * u[0] + dv * v[0], opposite[1] + du * u[1] + dv * v[1]];
      points[(i + 1) % 4] = [opposite[0] + dv * v[0], opposite[1] + dv * v[1]];
      points[(i + 3) % 4] = [opposite[0] + du * u[0], opposite[1] + du * u[1]]; d.points_px = points;
    } else d.points_px = original.map((q, i) => i === gesture.vertex ? [p.x, p.y] : [...q]);
  }
  syncAnnotationUI();
}
function annotationPointerUp(event, cancel = false) {
  const e = annotationEditor, gesture = e.gesture;
  if (!gesture || gesture.pointerId !== event.pointerId) return;
  event.stopImmediatePropagation(); e.gesture = null;
  if (cancel && gesture.draft) gesture.draft.data = cloneAnnotation(gesture.original);
  if (!cancel && gesture.type === 'rectangle') {
    const a = gesture.start, b = svgPoint(event);
    if (Math.abs(a.x - b.x) >= 2 && Math.abs(a.y - b.y) >= 2) newEditorObject([[a.x, a.y], [b.x, a.y], [b.x, b.y], [a.x, b.y]], 'rectangle');
  }
  if (!cancel && gesture.type === 'opening') {
    const a = gesture.start, b = svgPoint(event);
    if (Math.hypot(a.x - b.x, a.y - b.y) >= 2) newEditorObject([[a.x, a.y], [b.x, b.y]], gesture.shapeType);
  }
  if ($('plan').hasPointerCapture(event.pointerId)) $('plan').releasePointerCapture(event.pointerId);
  syncAnnotationUI();
}
function annotationKeyDown(event) {
  const e = annotationEditor, draft = activeAnnotation();
  if (event.key === 'Escape' && (e.gesture || e.polygon.length || e.mode.startsWith('draw') || e.mode === 'place_camera' || e.mode === 'aim_camera')) {
    event.preventDefault(); event.stopImmediatePropagation();
    if (e.gesture?.draft) e.gesture.draft.data = cloneAnnotation(e.gesture.original);
    e.gesture = null; e.polygon = []; e.hover = null; e.mode = draft?.kind === 'furnishing' ? 'object' : 'camera'; syncAnnotationUI(); return;
  }
  if (e.mode === 'draw_polygon' && event.key === 'Enter') { event.preventDefault(); event.stopImmediatePropagation(); finishEditorPolygon(); return; }
  if (e.mode.startsWith('draw')) return;
  if (!draft?.data || draft.data.floor_key !== floor.key || e.mode === 'pan') return;
  const key = event.key.toLowerCase();
  if (!['arrowleft', 'arrowright', 'w', 'a', 's', 'd', 'enter'].includes(key)) return;
  event.preventDefault(); event.stopImmediatePropagation();
  if (key === 'enter') { void saveEditorAnnotation(draft.kind === 'camera'); return; }
  rememberAnnotation(draft); e.mode = draft.kind === 'camera' ? 'camera' : 'object';
  const step = event.shiftKey ? 10 : 2;
  if (key.startsWith('arrow')) {
    const angle = (key === 'arrowleft' ? -1 : 1) * (event.shiftKey ? 1 : 5);
    if (draft.kind === 'camera') draft.data.heading_deg = (draft.data.heading_deg + angle + 360) % 360;
    else {
      draft.data.points_px = rotatedObjectPoints(draft.data.points_px, angle);
    }
  } else {
    const dx = key === 'a' ? -step : key === 'd' ? step : 0, dy = key === 'w' ? -step : key === 's' ? step : 0;
    if (draft.kind === 'camera') { draft.data.x_px += dx; draft.data.y_px += dy; }
    else draft.data.points_px = draft.data.points_px.map(p => [p[0] + dx, p[1] + dy]);
  }
  syncAnnotationUI();
}

function initializeAnnotationEditor(saved) {
  const e = annotationEditor;
  for (const record of [...saved.cameras, ...saved.furnishings]) {
    const key = annotationKey(record.kind, record.annotation_id);
    e.records.set(key, record);
    if (e.drafts.has(key) && !annotationDirty(e.drafts.get(key))) e.drafts.delete(key);
  }
  $('annotation-storage').textContent = saved.database;
  if (e.initialized) { syncAnnotationUI(); return; }
  e.initialized = true;
  $('plan').addEventListener('pointerdown', annotationPointerDown, true);
  $('plan').addEventListener('pointermove', annotationPointerMove, true);
  $('plan').addEventListener('pointerup', event => annotationPointerUp(event), true);
  for (const type of ['pointercancel', 'lostpointercapture']) $('plan').addEventListener(type, event => annotationPointerUp(event, true), true);
  $('plan').addEventListener('keydown', annotationKeyDown, true);
  $('camera-place').onclick = () => { e.mode = 'place_camera'; e.activeKind = 'camera'; e.polygon = []; syncAnnotationUI(); $('plan').focus({preventScroll: true}); };
  $('camera-aim').onclick = () => { e.activeKind = 'camera'; e.mode = 'aim_camera'; syncAnnotationUI(); $('plan').focus({preventScroll: true}); };
  $('editor-pan').onclick = () => { e.mode = 'pan'; e.polygon = []; syncAnnotationUI(); };
  for (const [id, mode] of [['draw-rectangle', 'draw_rectangle'], ['draw-polygon', 'draw_polygon'], ['draw-door', 'draw_door'], ['draw-window', 'draw_window']]) $(id).onclick = () => { e.mode = mode; e.polygon = []; $('show-furnishings').checked = true; syncAnnotationUI(); $('plan').focus({preventScroll: true}); };
  $('opening-width').onchange = () => {
    const draft = activeAnnotation(); if (!draft || !isOpening(draft.data)) return;
    const width = Number($('opening-width').value), geometry = openingGeometry(draft.data);
    if (!Number.isFinite(width) || width < 2) { $('opening-width').value = geometry.width.toFixed(1); $('annotation-status').textContent = 'Opening width must be at least 2 pixels; the opening was not changed.'; return; }
    rememberAnnotation(draft);
    draft.data.points_px = [-1, 1].map(side => [geometry.middle[0] + side * geometry.u[0] * width / 2, geometry.middle[1] + side * geometry.u[1] * width / 2]);
    syncAnnotationUI();
  };
  for (const [id, field, first, second] of [['door-flip-swing', 'swing_side', 'in', 'out'], ['door-flip-hinge', 'hinge_side', 'left', 'right']]) $(id).onclick = () => {
    const draft = activeAnnotation(); if (draft?.data?.shape_type !== 'door' || (field === 'hinge_side' && draft.data.door_leaves === 2)) return;
    rememberAnnotation(draft); draft.data[field] = draft.data[field] === first ? second : first; syncAnnotationUI();
  };
  $('door-leaves').onchange = () => { const draft = activeAnnotation(); if (draft?.data?.shape_type === 'door') { rememberAnnotation(draft); draft.data.door_leaves = Number($('door-leaves').value); syncAnnotationUI(); } };
  for (const [id, angle] of [['opening-rotate-left', -5], ['opening-rotate-right', 5]]) $(id).onclick = () => { const draft = activeAnnotation(); if (draft && isOpening(draft.data)) { rememberAnnotation(draft); draft.data.points_px = rotatedObjectPoints(draft.data.points_px, angle); syncAnnotationUI(); } };
  $('finish-object').onclick = finishEditorPolygon;
  $('show-cameras').onchange = renderAnnotationOverlays; $('show-furnishings').onchange = renderAnnotationOverlays;
  $('annotation-save').onclick = () => saveEditorAnnotation(); $('annotation-save-next').onclick = () => saveEditorAnnotation(true);
  $('annotation-next').onclick = nextEditorPhoto;
  $('annotation-undo').onclick = () => { const d = activeAnnotation(); if (d?.undo.length) { d.data = d.undo.pop(); syncAnnotationUI(); } };
  $('annotation-remove').onclick = removeEditorAnnotation;
  $('annotation-history-load').onclick = loadEditorHistory; $('annotation-restore').onclick = restoreEditorHistory;
  $('annotation-reload').onclick = async () => {
    try { const response = await fetch('/api/editor'); const data = await response.json(); if (!response.ok) throw Error(data.error);
      const d = activeAnnotation(); if (d) { const fresh = [...data.cameras, ...data.furnishings].find(r => r.kind === d.kind && r.annotation_id === d.id); d.revision = fresh?.revision || 0; d.baseline = fresh && !fresh.deleted ? cloneAnnotation(fresh.data) : null; }
      initializeAnnotationEditor(data); $('annotation-status').textContent += ' · Saved state reloaded; differing draft retained. Inspect before saving.';
    } catch (error) { $('annotation-status').textContent = error.message; }
  };
  $('annotation-backup').onclick = async () => { try { const result = await post('/api/editor/backup', {}); $('annotation-backup-result').textContent = 'Backup saved: ' + result.backup; } catch (error) { $('annotation-backup-result').textContent = 'Backup failed: ' + error.message; } };
  $('annotation-close').onclick = () => { e.photoId = null; e.objectId = null; e.activeKind = null; e.mode = 'select'; e.polygon = []; const params = new URLSearchParams(location.search); params.delete('photo'); history.replaceState(null, '', '?' + params.toString()); syncAnnotationUI(); };
  $('object-list').onchange = () => selectEditorObject($('object-list').value);
  $('object-name').oninput = () => { const d = activeAnnotation(); if (d?.kind === 'furnishing' && d.data) { d.data.label = $('object-name').value; syncAnnotationUI(); } };
  $('object-name').onfocus = () => { const d = activeAnnotation(); if (d?.data) rememberAnnotation(d); };
  for (const [id, property] of [['annotation-notes', 'notes'], ['annotation-author', 'annotator']]) {
    $(id).onfocus = () => { const d = activeAnnotation(); if (d?.data) rememberAnnotation(d); };
    $(id).oninput = () => { const d = activeAnnotation(); if (d?.data) { d.data[property] = $(id).value; syncAnnotationUI(); } };
  }
  $('annotation-confidence').onchange = () => { const d = activeAnnotation(); if (d?.data) { rememberAnnotation(d); d.data.confidence = $('annotation-confidence').value; syncAnnotationUI(); } };
  for (const [id, property] of [['camera-fov', 'fov_deg'], ['camera-length', 'cone_length_px']]) $(id).onchange = () => { const d = activeAnnotation(); if (d?.kind === 'camera' && d.data) { rememberAnnotation(d); d.data[property] = Number($(id).value); syncAnnotationUI(); } };
  $('camera-space').onchange = () => { const d = activeAnnotation(); if (d?.kind === 'camera' && d.data) { rememberAnnotation(d); d.data.camera_space_id = $('camera-space').value || null; syncAnnotationUI(); } };
  $('camera-view-placement').onclick = () => { const d = annotationDraft('camera', e.photoId); if (d.data) { $('floor').value = d.data.floor_key; selectFloor(); e.activeKind = 'camera'; e.mode = 'camera'; syncAnnotationUI(); } };
  for (const [id, remove] of [['annotation-link-photo', false], ['annotation-unlink-photo', true]]) $(id).onclick = () => { const d = activeAnnotation(); if (d?.kind !== 'furnishing' || !d.data || !e.photoId) return; rememberAnnotation(d); const ids = new Set(d.data.photo_ids); if (remove) ids.delete(e.photoId); else ids.add(e.photoId); d.data.photo_ids = [...ids].sort(); syncAnnotationUI(); };
  $('selected-photo').onload = fitSelectedPhoto;
  $('photo-zoom').oninput = fitSelectedPhoto;
  new ResizeObserver(fitSelectedPhoto).observe($('selected-photo').parentElement);
  window.addEventListener('beforeunload', event => { if ([...e.drafts.values()].some(annotationDirty)) { event.preventDefault(); event.returnValue = ''; } });
}
