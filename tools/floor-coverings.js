'use strict';
const COVERING_DEFAULTS = Object.freeze({image_fit: 'stretch', tile_scale: 1, rotation_deg: 0, opacity: 1, offset_x_px: 0, offset_y_px: 0});
const floorCoverings = {assets: {}, records: {}, areaRecords: {}, drafts: new Map(), selectedArea: '', mode: '', gesture: null, importing: false, initialized: false};
const coveringKey = (floorKey, spaceId) => `${floorKey}/${spaceId}`;
const coveringAssetUrl = asset => '/api/floor-coverings/assets/' + asset.path.split('/').pop();
const coveringSignature = data => JSON.stringify(data);
const coveringDirty = draft => coveringSignature(draft.data) !== draft.baseline;
const coveringDraftKey = data => data.area_id ? 'area/' + data.area_id : coveringKey(data.floor_key, data.space_id);

function coveringTarget() {
  if (!entity) return null;
  if (entity.entity_type === 'physical_space') return entity;
  const spaces = floor.entities.filter(r => r.entity_type === 'physical_space' && r.logical_room_id === entity.entity_id);
  return spaces.length === 1 ? spaces[0] : null;
}
function coveringDraft(target = coveringTarget(), areaId = floorCoverings.selectedArea) {
  if (!target) return null;
  const key = areaId ? 'area/' + areaId : coveringKey(floor.key, target.entity_id);
  if (!floorCoverings.drafts.has(key)) {
    const record = areaId ? floorCoverings.areaRecords[areaId] : floorCoverings.records[key];
    if (areaId && (!record || record.deleted || record.floor_key !== floor.key || record.space_id !== target.entity_id)) return null;
    const data = {floor_key: floor.key, space_id: target.entity_id,
      frame_sha256: record?.frame.trace_sha256 || floor.trace_sha256, asset_id: record?.asset_id || null,
      settings: {...COVERING_DEFAULTS, ...record?.settings, image_fit: record ? record.settings?.image_fit ?? 'tile' : COVERING_DEFAULTS.image_fit},
      provenance: structuredClone(record?.provenance || {efta_id: '', source_filename: '', notes: '', confidence: 'speculative'})};
    if (areaId) Object.assign(data, {area_id: areaId, label: record.label, rect_px: structuredClone(record.rect_px), deleted: false});
    floorCoverings.drafts.set(key, {data, baseline: coveringSignature(data), revision: record?.revision || 0,
      referenceHash: floor.trace_sha256, saving: false, reloading: false, error: '', timer: null});
  }
  return floorCoverings.drafts.get(key);
}
function coveringStatus() {
  const draft = coveringDraft(), target = coveringTarget();
  $('covering-status').textContent = floorCoverings.importing ? 'Importing original image…' : !draft
    ? 'Select a physical space. Groups with several components need an individual space.'
    : draft.error || (draft.reloading ? `Reloading ${target.entity_id}…` : draft.data.asset_id && draft.data.frame_sha256 !== floor.trace_sha256 ? 'Reference image changed; this covering is hidden. Review its source frame, then explicitly replace or reuse an image.'
    : draft.saving ? `Saving ${draft.data.label || target.entity_id}…` : coveringDirty(draft) ? `Unsaved floor covering · ${draft.data.label || target.entity_id}`
    : draft.data.asset_id ? `Saved · ${draft.data.label || target.entity_id}` : `No image · ${draft.data.label || target.entity_id}`);
  $('covering-save').disabled = !draft || draft.saving || draft.reloading || !coveringDirty(draft);
}
function syncCoveringControls() {
  if (!floorCoverings.initialized || !floor) return;
  const roomKey = coveringKey(floor.key, coveringTarget()?.entity_id || '');
  if (floorCoverings.roomKey !== roomKey) {
    cancelFlooringGesture(); floorCoverings.mode = ''; floorCoverings.selectedArea = ''; floorCoverings.roomKey = roomKey;
  }
  const target = coveringTarget(), draft = coveringDraft(target), data = draft?.data;
  const select = $('covering-room'); select.replaceChildren(new Option('Choose a physical space…', ''));
  for (const room of floor.entities.filter(r => r.entity_type === 'physical_space')) select.append(new Option(room.entity_id, room.entity_id));
  select.value = target?.entity_id || '';
  const areas = $('covering-area'); areas.replaceChildren(new Option('Whole room covering', ''));
  for (const area of flooringAreas().filter(a => a.space_id === target?.entity_id)) areas.append(new Option(area.label, area.area_id));
  areas.value = floorCoverings.selectedArea;
  $('covering-area-fields').hidden = !data?.area_id;
  $('covering-area-label').value = data?.label || '';
  for (const name of ['x', 'y', 'width', 'height']) $('covering-area-' + name).value = data?.rect_px?.[name] ?? '';
  for (const id of ['covering-area-label', 'covering-area-x', 'covering-area-y', 'covering-area-width', 'covering-area-height', 'covering-delete-area']) $(id).disabled = !data?.area_id || draft?.saving || draft?.reloading || floorCoverings.importing;
  $('covering-draw-area').disabled = !state.floor_covering_areas || !target || !!annotationEditor.gesture || !!annotationEditor.polygon.length || !!drag || floorCoverings.importing;
  $('covering-edit-areas').disabled = !target || !flooringAreas().some(a => a.space_id === target.entity_id);
  $('covering-draw-area').setAttribute('aria-pressed', String(floorCoverings.mode === 'draw'));
  $('covering-edit-areas').setAttribute('aria-pressed', String(floorCoverings.mode === 'edit'));
  $('covering-area-help').textContent = !state.floor_covering_areas ? 'Restart the review server to enable rectangular flooring areas.' : floorCoverings.mode === 'draw' ? 'Drag opposite corners on the plan. Escape cancels.' : floorCoverings.mode === 'edit' ? 'Click a flooring area to select it; drag to move or use its corner handles to resize. Escape finishes editing.' : 'Choose a room, then draw a flooring area for tiles or another material. Images/settings below apply to the selected area.';
  for (const id of ['covering-upload', 'covering-file', 'covering-reuse']) $(id).disabled = !target || floorCoverings.importing || draft?.reloading;
  const asset = floorCoverings.assets[data?.asset_id];
  $('covering-preview').hidden = !asset;
  if (asset) $('covering-preview').src = coveringAssetUrl(asset); else $('covering-preview').removeAttribute('src');
  setReviewAction($('covering-upload'), asset ? 'Replace image…' : 'Upload image…', 'upload');
  for (const name of Object.keys(COVERING_DEFAULTS)) {
    const input = $('covering-' + name); input.disabled = !asset || draft.reloading; input.value = data?.settings[name] ?? COVERING_DEFAULTS[name];
  }
  const stretch = data?.settings.image_fit === 'stretch';
  $('covering-image_fit').disabled ||= !state.floor_covering_stretch;
  $('covering-tile_scale').disabled ||= stretch;
  $('covering-fit-help').textContent = !state.floor_covering_stretch ? 'Restart the review server to enable Stretch.' : stretch
    ? 'One image stretches to the room bounds or flooring rectangle. Rotation and offsets adjust it inside the boundary; tile scale is retained for Tile.'
    : 'Repeat the image at the chosen tile scale.';
  $('covering-opacity-value').textContent = Math.round((data?.settings.opacity ?? 1) * 100) + '%';
  for (const name of ['efta_id', 'source_filename', 'notes', 'confidence']) {
    const input = $('covering-' + name); input.disabled = !asset || draft.reloading; input.value = data?.provenance[name] || (name === 'confidence' ? 'speculative' : '');
  }
  for (const id of ['covering-reset', 'covering-remove']) $(id).disabled = !asset || draft.reloading;
  $('covering-reload').disabled = !target || draft?.saving || draft?.reloading || floorCoverings.importing;
  const reuse = $('covering-reuse'); reuse.replaceChildren(new Option('Reuse a project texture…', ''));
  for (const [id, texture] of Object.entries(floorCoverings.assets)) reuse.append(new Option(`${id.slice(0, 12)} · ${texture.width_px} × ${texture.height_px}`, id));
  coveringStatus();
  renderFlooringHandles();
}
function flooringAreas() {
  const records = new Map(Object.entries(floorCoverings.areaRecords));
  for (const draft of floorCoverings.drafts.values()) if (draft.data.area_id) records.set(draft.data.area_id, draft.data);
  return [...records.values()].filter(a => !a.deleted && a.floor_key === floor?.key);
}
function coveringSvg(tag, attrs, parent) {
  const element = document.createElementNS(NS, tag);
  for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, value);
  parent.append(element); return element;
}
function renderFloorCoverings() {
  if (!floorCoverings.initialized || !floor) return;
  const layer = $('floor-coverings-layer'); layer.replaceChildren();
  layer.style.display = $('show-floor-coverings').checked ? '' : 'none';
  layer.style.opacity = $('floor-coverings-opacity').value;
  const defs = document.createElementNS(NS, 'defs'); layer.append(defs);
  let index = 0;
  const rooms = floor.entities.filter(r => r.entity_type === 'physical_space');
  const draw = (data, room) => {
    const asset = floorCoverings.assets[data?.asset_id];
    const checksum = data?.frame_sha256 || data?.frame.trace_sha256;
    if (!asset || !room || data.deleted || checksum !== floor.trace_sha256) return;
    const s = {...COVERING_DEFAULTS, ...data.settings, image_fit: data.settings?.image_fit ?? 'tile'}, id = 'floor-covering-pattern-' + index++;
    if (s.image_fit === 'stretch') {
      const clip = coveringSvg('clipPath', {id: id + '-clip', clipPathUnits: 'userSpaceOnUse'}, defs);
      coveringSvg('path', {d: pathData(room.geometry_px), 'clip-rule': 'evenodd'}, clip);
      let parent = coveringSvg('g', {'clip-path': `url(#${id}-clip)`, opacity: s.opacity,
        'data-space-id': room.entity_id, ...(data.area_id ? {'data-area-id': data.area_id} : {})}, layer);
      let bounds = data.rect_px;
      if (data.area_id) {
        const areaClip = coveringSvg('clipPath', {id: id + '-area-clip', clipPathUnits: 'userSpaceOnUse'}, defs);
        coveringSvg('rect', bounds, areaClip);
        parent = coveringSvg('g', {'clip-path': `url(#${id}-area-clip)`}, parent);
      } else {
        const polygons = room.geometry_px.type === 'Polygon' ? [room.geometry_px.coordinates] : room.geometry_px.coordinates;
        let left = Infinity, top = Infinity, right = -Infinity, bottom = -Infinity;
        for (const polygon of polygons) for (const ring of polygon) for (const [x, y] of ring) {
          left = Math.min(left, x); top = Math.min(top, y); right = Math.max(right, x); bottom = Math.max(bottom, y);
        }
        bounds = {x: left, y: top, width: right - left, height: bottom - top};
      }
      coveringSvg('image', {href: coveringAssetUrl(asset), ...bounds, preserveAspectRatio: 'none',
        transform: `translate(${s.offset_x_px} ${s.offset_y_px}) rotate(${s.rotation_deg} ${bounds.x + bounds.width / 2} ${bounds.y + bounds.height / 2})`}, parent);
      return;
    }
    const width = asset.width_px * s.tile_scale, height = asset.height_px * s.tile_scale;
    const pattern = coveringSvg('pattern', {id, patternUnits: 'userSpaceOnUse', x: 0, y: 0, width, height,
      patternTransform: `translate(${s.offset_x_px} ${s.offset_y_px}) rotate(${s.rotation_deg})`}, defs);
    coveringSvg('image', {href: coveringAssetUrl(asset), x: 0, y: 0, width, height, preserveAspectRatio: 'none'}, pattern);
    if (data.area_id) {
      const clip = coveringSvg('clipPath', {id: id + '-clip', clipPathUnits: 'userSpaceOnUse'}, defs);
      coveringSvg('path', {d: pathData(room.geometry_px), 'clip-rule': 'evenodd'}, clip);
      coveringSvg('rect', {...data.rect_px, fill: `url(#${id})`, opacity: s.opacity,
        'clip-path': `url(#${id}-clip)`, 'data-area-id': data.area_id, 'data-space-id': room.entity_id}, layer);
      return;
    }
    // A pattern-filled room path clips every ring/component, including holes, without a hit target.
    coveringSvg('path', {d: pathData(room.geometry_px), fill: `url(#${id})`, 'fill-rule': 'evenodd',
      opacity: s.opacity, 'data-space-id': room.entity_id}, layer);
  };
  for (const room of rooms) {
    const key = coveringKey(floor.key, room.entity_id);
    draw(floorCoverings.drafts.get(key)?.data || floorCoverings.records[key], room);
  }
  for (const area of flooringAreas()) draw(area, rooms.find(r => r.entity_id === area.space_id));
  renderFlooringHandles();
}
function coveringChanged(draft) {
  draft.error = '';
  clearTimeout(draft.timer);
  draft.timer = setTimeout(() => saveFloorCovering(draft), 350);
  renderFloorCoverings(); coveringStatus();
}
async function saveFloorCovering(draft = coveringDraft()) {
  if (!draft || draft.saving || draft.reloading || floorCoverings.gesture?.draft === draft || !coveringDirty(draft)) return;
  clearTimeout(draft.timer);
  const data = structuredClone(draft.data), signature = coveringSignature(data);
  draft.saving = true; draft.error = ''; coveringStatus();
  try {
    const result = await post('/api/floor-coverings/' + (data.area_id ? data.deleted ? 'remove' : 'save' : data.asset_id ? 'save' : 'remove'), {...data, expected_revision: draft.revision});
    draft.revision = result.saved.revision; draft.baseline = signature;
    if (data.area_id) floorCoverings.areaRecords[data.area_id] = result.saved;
    else floorCoverings.records[coveringKey(data.floor_key, data.space_id)] = result.saved;
  } catch (error) { draft.error = 'Not saved: ' + error.message; }
  finally {
    draft.saving = false;
    // Edits made during a request keep their newer data and are saved with the committed revision.
    if (!draft.error && coveringDirty(draft)) void saveFloorCovering(draft);
    coveringStatus();
  }
}
async function assignFloorCovering(assetId, draft = coveringDraft(), filename = '') {
  if (!draft) return;
  draft.data.asset_id = assetId;
  draft.data.frame_sha256 = draft.referenceHash;
  if (filename && !draft.data.provenance.source_filename) draft.data.provenance.source_filename = filename.slice(0, 500);
  $('show-floor-coverings').checked = true; coveringLayerChanged();
  coveringChanged(draft); syncCoveringControls();
  await saveFloorCovering(draft);
}
async function importFloorCovering(file) {
  const draft = coveringDraft();
  if (!draft || !file || draft.reloading || floorCoverings.importing) return;
  if (file.size > 16 * 1024 * 1024) { draft.error = 'Choose an image up to 16 MiB.'; coveringStatus(); return; }
  floorCoverings.importing = true; syncCoveringControls();
  try {
    const encoded = await new Promise((resolve, reject) => {
      const reader = new FileReader(); reader.onload = () => resolve(reader.result.split(',')[1]); reader.onerror = () => reject(Error('Could not read image')); reader.readAsDataURL(file);
    });
    const result = await post('/api/floor-coverings/import', {image_base64: encoded});
    floorCoverings.assets[result.asset_id] = result.asset;
    await assignFloorCovering(result.asset_id, draft, file.name === 'image.png' ? '' : file.name);
  } catch (error) { draft.error = 'Image not assigned: ' + error.message; }
  finally { floorCoverings.importing = false; syncCoveringControls(); }
}
function coveringTextTarget(target) {
  return target instanceof Element && !!target.closest('input,textarea,select,[contenteditable]:not([contenteditable="false"])');
}
function coveringLayerChanged() {
  if (!$('show-floor-coverings').checked && floorCoverings.mode) finishFlooringMode();
  renderFloorCoverings();
  $('floor-coverings-opacity-value').textContent = Math.round(+$('floor-coverings-opacity').value * 100) + '%';
  try { localStorage.setItem('9e71-floor-covering-layer', JSON.stringify({visible: $('show-floor-coverings').checked, opacity: +$('floor-coverings-opacity').value})); } catch {}
}
function renderFlooringHandles() {
  const layer = $('flooring-area-handles'); if (!layer) return;
  layer.replaceChildren();
  if (!floorCoverings.mode || !$('show-floor-coverings').checked || !floor) return;
  const unit = (box?.[2] || 1860) / Math.max(1, $('plan').getBoundingClientRect().width);
  const target = coveringTarget();
  for (const area of flooringAreas().filter(a => a.space_id === target?.entity_id && (a.frame_sha256 || a.frame.trace_sha256) === floor.trace_sha256)) {
    const r = area.rect_px, selected = area.area_id === floorCoverings.selectedArea;
    coveringSvg('rect', {...r, fill: 'none', stroke: selected ? '#ed9a16' : '#e5ac56', 'stroke-width': 2,
      'stroke-dasharray': '6 4', 'vector-effect': 'non-scaling-stroke', 'pointer-events':'stroke', 'data-flooring-handle': area.area_id}, layer);
    if (selected) for (const [corner, [x, y]] of [[r.x,r.y],[r.x+r.width,r.y],[r.x+r.width,r.y+r.height],[r.x,r.y+r.height]].entries()) {
      coveringSvg('rect', {x:x-5*unit,y:y-5*unit,width:10*unit,height:10*unit,fill:'#ffcb72',stroke:'#563700',
        'stroke-width':1,'vector-effect':'non-scaling-stroke','pointer-events':'all','data-flooring-corner':corner,'data-flooring-handle':area.area_id},layer);
    }
  }
  const gesture = floorCoverings.gesture;
  if (gesture?.kind === 'draw') coveringSvg('rect', {...flooringRectangle(gesture.start, gesture.point),fill:'#f8bf4933',stroke:'#e59b22','stroke-width':2,'vector-effect':'non-scaling-stroke'},layer);
}
function flooringRectangle(a, b) {
  return {x:Math.min(a.x,b.x),y:Math.min(a.y,b.y),width:Math.abs(a.x-b.x),height:Math.abs(a.y-b.y)};
}
function cancelFlooringGesture() {
  const gesture = floorCoverings.gesture; floorCoverings.gesture = null;
  if (!gesture) return;
  if (gesture.draft) gesture.draft.data.rect_px = gesture.original;
  if ($('plan').hasPointerCapture(gesture.pointerId)) $('plan').releasePointerCapture(gesture.pointerId);
  if (gesture.draft && coveringDirty(gesture.draft)) coveringChanged(gesture.draft);
}
function finishFlooringMode() {
  cancelFlooringGesture(); floorCoverings.mode = ''; syncCoveringControls(); renderFloorCoverings();
}
function newFlooringArea(rectangle) {
  const target = coveringTarget(); if (!target) return;
  const id = 'AREA-' + crypto.randomUUID().replaceAll('-', '').toUpperCase();
  const count = flooringAreas().filter(a => a.space_id === target.entity_id).length + 1;
  floorCoverings.areaRecords[id] = {area_id:id,floor_key:floor.key,space_id:target.entity_id,label:'Flooring area '+count,
    rect_px:rectangle,frame:{trace_sha256:floor.trace_sha256},asset_id:null,settings:{...COVERING_DEFAULTS},
    provenance:{efta_id:'',source_filename:'',notes:'',confidence:'speculative'},revision:0,deleted:false};
  floorCoverings.selectedArea = id; floorCoverings.mode = 'edit';
  const draft = coveringDraft(); draft.baseline = ''; coveringChanged(draft); syncCoveringControls();
}
function deleteFlooringArea() {
  const draft = coveringDraft(); if (!draft?.data.area_id || draft.saving || draft.reloading || floorCoverings.importing) return;
  if (!draft.revision) {
    clearTimeout(draft.timer); floorCoverings.drafts.delete(coveringDraftKey(draft.data));
    delete floorCoverings.areaRecords[draft.data.area_id]; floorCoverings.selectedArea = '';
    syncCoveringControls(); renderFloorCoverings(); return;
  }
  draft.data.deleted = true; coveringChanged(draft); floorCoverings.selectedArea = '';
  syncCoveringControls(); renderFloorCoverings(); void saveFloorCovering(draft);
}
function flooringPointerDown(event) {
  if (!floorCoverings.mode || event.button !== 0 || !$('show-floor-coverings').checked || $('floor-image').dataset.loadedFloor !== floor.key || annotationEditor.gesture || drag) return;
  event.preventDefault(); event.stopImmediatePropagation(); $('plan').focus({preventScroll:true});
  const point = svgPoint(event), target = coveringTarget(); if (!target) return;
  if (floorCoverings.mode === 'draw') floorCoverings.gesture = {kind:'draw',start:point,point,pointerId:event.pointerId};
  else {
    const handle = event.target.closest('[data-flooring-handle]');
    const boundary = [...$('overlays').children].find(p => p.dataset.id === target.entity_id);
    const area = handle ? flooringAreas().find(a => a.area_id === handle.dataset.flooringHandle)
      : [...flooringAreas()].reverse().find(a => a.space_id === target.entity_id && (a.frame_sha256 || a.frame.trace_sha256) === floor.trace_sha256 && point.x >= a.rect_px.x && point.x <= a.rect_px.x+a.rect_px.width && point.y >= a.rect_px.y && point.y <= a.rect_px.y+a.rect_px.height && boundary?.isPointInFill(point));
    if (!area) return;
    floorCoverings.selectedArea = area.area_id; const draft = coveringDraft();
    if (draft.reloading) return;
    clearTimeout(draft.timer);
    floorCoverings.gesture = {kind:'edit',draft,original:structuredClone(draft.data.rect_px),start:point,
      pointerId:event.pointerId,corner:handle?.hasAttribute('data-flooring-corner') ? +handle.dataset.flooringCorner : null};
  }
  $('plan').setPointerCapture(event.pointerId); syncCoveringControls(); renderFloorCoverings();
}
function flooringPointerMove(event) {
  const gesture = floorCoverings.gesture; if (!gesture || gesture.pointerId !== event.pointerId) return;
  event.preventDefault(); event.stopImmediatePropagation(); const point = svgPoint(event);
  if (gesture.kind === 'draw') gesture.point = point;
  else {
    const r = gesture.original;
    const next = gesture.corner === null ? {...r,x:r.x+point.x-gesture.start.x,y:r.y+point.y-gesture.start.y}
      : flooringRectangle([{x:r.x+r.width,y:r.y+r.height},{x:r.x,y:r.y+r.height},{x:r.x,y:r.y},{x:r.x+r.width,y:r.y}][gesture.corner], point);
    if (next.width >= 2 && next.height >= 2) gesture.draft.data.rect_px = next;
  }
  renderFloorCoverings();
}
function flooringPointerUp(event, cancel = false) {
  const gesture = floorCoverings.gesture; if (!gesture || gesture.pointerId !== event.pointerId) return;
  event.preventDefault(); event.stopImmediatePropagation();
  if (cancel) cancelFlooringGesture();
  else {
    floorCoverings.gesture = null;
    if ($('plan').hasPointerCapture(event.pointerId)) $('plan').releasePointerCapture(event.pointerId);
    if (gesture.kind === 'draw') {
      const rectangle = flooringRectangle(gesture.start, svgPoint(event));
      if (rectangle.width >= 2 && rectangle.height >= 2) newFlooringArea(rectangle);
    } else coveringChanged(gesture.draft);
  }
  syncCoveringControls(); renderFloorCoverings();
}
function initializeFlooringAreas() {
  $('covering-area').onchange = () => { cancelFlooringGesture(); floorCoverings.selectedArea = $('covering-area').value; syncCoveringControls(); renderFloorCoverings(); };
  for (const [id, mode] of [['covering-draw-area','draw'],['covering-edit-areas','edit']]) $(id).onclick = () => {
    if (floorCoverings.mode === mode) { finishFlooringMode(); return; }
    cancelFlooringGesture(); floorCoverings.mode = mode; $('show-floor-coverings').checked = true;
    annotationEditor.mode = 'pan'; syncAnnotationUI();
    $('edit').checked = false; vertices(); syncCoveringControls(); renderFloorCoverings(); $('plan').focus({preventScroll:true});
  };
  $('covering-delete-area').onclick = deleteFlooringArea;
  $('covering-area-label').oninput = event => {
    const draft = coveringDraft(); if (draft?.data.area_id && event.target.value.trim()) {
      draft.data.label = event.target.value; $('covering-area').selectedOptions[0].textContent = event.target.value; coveringChanged(draft);
    }
  };
  for (const name of ['x','y','width','height']) $('covering-area-' + name).oninput = event => {
    const draft = coveringDraft(); if (!draft?.data.area_id || !event.target.value || !event.target.checkValidity()) return;
    draft.data.rect_px[name] = +event.target.value; coveringChanged(draft);
  };
  // Capture at the viewport before annotation/room handlers on the SVG canvas.
  $('viewport').addEventListener('pointerdown', flooringPointerDown, true);
  $('viewport').addEventListener('pointermove', flooringPointerMove, true);
  $('viewport').addEventListener('pointerup', event => flooringPointerUp(event), true);
  for (const type of ['pointercancel','lostpointercapture']) $('viewport').addEventListener(type, event => flooringPointerUp(event,true),true);
  $('annotation-tools').addEventListener('click', () => { if (floorCoverings.mode) finishFlooringMode(); },true);
  $('viewport').addEventListener('keydown', event => {
    if (!floorCoverings.mode || coveringTextTarget(event.target)) return;
    if (event.key === 'Escape') { event.preventDefault(); event.stopImmediatePropagation(); finishFlooringMode(); return; }
    if (event.ctrlKey || event.altKey || event.metaKey || floorCoverings.gesture) return;
    const draft = coveringDraft(); if (!draft?.data.area_id) return;
    if (event.key === 'Delete') { event.preventDefault(); event.stopImmediatePropagation(); if (!event.repeat) deleteFlooringArea(); return; }
    const delta = {ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[event.key];
    if (delta) { event.preventDefault(); event.stopImmediatePropagation(); draft.data.rect_px.x+=delta[0]*(event.shiftKey?10:2);draft.data.rect_px.y+=delta[1]*(event.shiftKey?10:2);coveringChanged(draft);syncCoveringControls(); }
  },true);
}
function initializeFloorCoverings(snapshot) {
  floorCoverings.assets = snapshot?.assets || {}; floorCoverings.records = snapshot?.assignments || {};
  floorCoverings.areaRecords = snapshot?.areas || {};
  if (floorCoverings.initialized) return;
  floorCoverings.initialized = true;
  initializeFlooringAreas();
  try {
    const saved = JSON.parse(localStorage.getItem('9e71-floor-covering-layer'));
    if (saved) { $('show-floor-coverings').checked = saved.visible !== false; $('floor-coverings-opacity').value = saved.opacity ?? 1; }
  } catch {}
  $('show-floor-coverings').onchange = coveringLayerChanged;
  $('floor-coverings-opacity').oninput = coveringLayerChanged;
  $('covering-room').onchange = () => { if ($('covering-room').value) selectSpace($('covering-room').value); };
  $('covering-upload').onclick = () => $('covering-file').click();
  $('covering-file').onchange = event => { void importFloorCovering(event.target.files[0]); event.target.value = ''; };
  $('covering-reuse').onchange = () => { if ($('covering-reuse').value) void assignFloorCovering($('covering-reuse').value); };
  $('covering-image_fit').onchange = event => {
    const draft = coveringDraft();
    if (!draft || !state.floor_covering_stretch || !['tile', 'stretch'].includes(event.target.value)) return;
    draft.data.settings.image_fit = event.target.value; coveringChanged(draft); syncCoveringControls();
  };
  for (const name of Object.keys(COVERING_DEFAULTS).filter(name => name !== 'image_fit')) $('covering-' + name).oninput = event => {
    const value = +event.target.value, draft = coveringDraft();
    if (!draft || !event.target.value || !event.target.checkValidity() || !Number.isFinite(value)) return;
    draft.data.settings[name] = value;
    $('covering-opacity-value').textContent = Math.round(draft.data.settings.opacity * 100) + '%';
    coveringChanged(draft);
  };
  for (const name of ['efta_id', 'source_filename', 'notes', 'confidence']) $('covering-' + name).oninput = event => {
    const draft = coveringDraft(); if (!draft) return;
    draft.data.provenance[name] = event.target.value; coveringChanged(draft);
  };
  $('covering-reset').onclick = () => { const draft = coveringDraft(); draft.data.settings = {...COVERING_DEFAULTS}; coveringChanged(draft); syncCoveringControls(); };
  $('covering-remove').onclick = () => { const draft = coveringDraft(); draft.data.asset_id = null; coveringChanged(draft); syncCoveringControls(); void saveFloorCovering(draft); };
  $('covering-save').onclick = () => saveFloorCovering();
  $('covering-reload').onclick = async () => {
    const draft = coveringDraft(); if (!draft || draft.saving || draft.reloading || floorCoverings.importing) return;
    clearTimeout(draft.timer); draft.reloading = true; draft.error = ''; syncCoveringControls();
    try {
      const response = await fetch('/api/floor-coverings'), data = await response.json();
      if (!response.ok) throw Error(data.error);
      floorCoverings.assets = data.assets; floorCoverings.records = data.assignments; floorCoverings.areaRecords = data.areas || {};
      floorCoverings.drafts.delete(coveringDraftKey(draft.data));
      if (draft.data.area_id && floorCoverings.areaRecords[draft.data.area_id]?.deleted) floorCoverings.selectedArea = '';
      syncCoveringControls(); renderFloorCoverings();
    } catch (error) { draft.error = 'Could not reload: ' + error.message; }
    finally { draft.reloading = false; syncCoveringControls(); }
  };
  document.addEventListener('paste', event => {
    if (annotationEditor.mode === 'markup') return;
    // Only deliberate pastes on the plan or covering controls may change flooring.
    // Firefox's event target can follow an old document selection; use current focus.
    const inCoveringArea = element => element instanceof Element && !!element.closest('#viewport,#covering-controls');
    if (!inCoveringArea(document.activeElement) || coveringTextTarget(document.activeElement)) return;
    if (event.defaultPrevented || coveringTextTarget(event.target) || $('shortcut-dialog').open || !coveringTarget() || drag || floorCoverings.gesture || annotationEditor.gesture || annotationEditor.polygon.length) return;
    const item = [...(event.clipboardData?.items || [])].find(item => item.kind === 'file' && item.type.startsWith('image/'));
    if (!item) return; // Leave text and existing clipboard operations alone.
    event.preventDefault(); void importFloorCovering(item.getAsFile());
  });
  for (const id of ['viewport', 'covering-drop']) {
    const element = $(id);
    element.addEventListener('dragover', event => {
      if (coveringTarget() && [...(event.dataTransfer?.items || [])].some(item => item.kind === 'file')) { event.preventDefault(); event.dataTransfer.dropEffect = 'copy'; }
    });
    element.addEventListener('drop', event => {
      if (!event.dataTransfer?.files.length) return;
      event.preventDefault();
      if (annotationEditor.mode === 'markup') return;
      if (coveringTarget() && !drag && !floorCoverings.gesture && !annotationEditor.gesture) void importFloorCovering(event.dataTransfer.files[0]);
    });
  }
  window.addEventListener('beforeunload', event => {
    if (floorCoverings.importing || [...floorCoverings.drafts.values()].some(coveringDirty)) { event.preventDefault(); event.returnValue = ''; }
  });
  $('floor-coverings-opacity-value').textContent = Math.round(+$('floor-coverings-opacity').value * 100) + '%';
}
