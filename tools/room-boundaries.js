'use strict';
const boundaryEditor = {initialized: false, drafts: new Map(), saving: false};
const boundaryDraftKey = reference => reference?.layout_id ? reference.key+'/'+reference.layout_id : reference?.key;
const boundaryDraft = () => boundaryEditor.drafts.get(boundaryDraftKey(floor));

function boundaryStatus(text) { $('boundary-status').textContent = text; }
function syncBoundaryControls() {
  if (!floor || !boundaryEditor.initialized) return;
  const draft = boundaryDraft(), physical = entity?.entity_type === 'physical_space';
  const enabled = !!floor.boundary_edits && floor.extraction_enabled;
  const label = $('boundary-room').value;
  $('boundary-room').replaceChildren(new Option('Unassigned / no room group', ''));
  for (const name of Object.keys(floor.labels || {}).sort()) {
    const id = `${floor.floor_id}-${name}`, title = state.room_names?.names[id]?.name;
    $('boundary-room').append(new Option(title ? `${id} · ${title}` : id, name));
  }
  $('boundary-room').value = draft ? label : entity?.logical_room_id?.slice(floor.floor_id.length + 1) || '';
  $('boundary-target').textContent = draft ? 'New physical space (stable ID assigned on save)' : physical
    ? `${entity.entity_id} (original source label: ${entity.source_label || 'unlabelled'})` : 'Select a physical space on the plan to assign it.';
  $('boundary-start').disabled = !enabled || !!draft || boundaryEditor.saving;
  $('boundary-finish').disabled = !draft?.drawing || draft.points.length < 3 || boundaryEditor.saving;
  $('boundary-cancel').disabled = !draft || boundaryEditor.saving;
  $('boundary-save').disabled = !draft || draft.drawing || boundaryEditor.saving;
  $('boundary-assign').disabled = !enabled || !physical || !!draft || boundaryEditor.saving;
  $('boundary-reload').disabled = boundaryEditor.saving;
  renderBoundaryDraft();
}

function renderBoundaryDraft() {
  const layer = $('boundary-draft-layer'); layer.replaceChildren();
  const draft = boundaryDraft();
  if (!draft?.points.length) return;
  const path = document.createElementNS(NS, 'path');
  path.setAttribute('d', 'M' + draft.points.map(p => p.join(',')).join('L') + (draft.drawing ? '' : 'Z'));
  path.setAttribute('fill', draft.drawing ? 'none' : '#efb64544'); path.setAttribute('stroke', '#b86c00');
  path.setAttribute('stroke-width', '3'); path.setAttribute('vector-effect', 'non-scaling-stroke');
  layer.append(path);
  for (const point of draft.points) {
    const dot = document.createElementNS(NS, 'circle');
    dot.setAttribute('cx', point[0]); dot.setAttribute('cy', point[1]); dot.setAttribute('r', Math.max(3, box[2] / 220));
    dot.setAttribute('fill', '#ffce60'); dot.setAttribute('stroke', '#462900'); layer.append(dot);
  }
}

function finishBoundary() {
  const draft = boundaryDraft();
  if (!draft?.drawing || draft.points.length < 3) return;
  draft.drawing = false; syncBoundaryControls();
  boundaryStatus('Boundary ready. Choose its room group, record reviewer, evidence and a note, then Save new boundary.');
}

async function commitBoundary(operation) {
  if (boundaryEditor.saving) return;
  const reference = floor, draft = boundaryDraft(), selected = entity?.entity_id;
  if (operation === 'add' && (!draft || draft.drawing)) return;
  if (operation === 'assign' && entity?.entity_type !== 'physical_space') return;
  if (!validateRequiredReviewFields(['boundary-reviewer', 'boundary-evidence', 'boundary-notes'])) {
    boundaryStatus('Complete the required fields highlighted in red: reviewer, evidence reference and note.'); return;
  }
  const fields = {reviewer: $('boundary-reviewer').value.trim(), notes: $('boundary-notes').value.trim(), evidence: $('boundary-evidence').value.trim()};
  const body = {operation, floor: reference.key, layout_id: reference.layout_id, expected_revision: reference.boundary_edits.revision,
    basis_sha256: reference.boundary_edits.basis_sha256, room_label: $('boundary-room').value || null, ...fields};
  if (operation === 'add') body.geometry_px = {type: 'Polygon', coordinates: [[...draft.points, draft.points[0]]]};
  else body.space_id = selected;
  boundaryEditor.saving = true; syncBoundaryControls();
  let saved;
  try {
    saved = await post('/api/boundaries/save', body);
    if (operation === 'add') boundaryEditor.drafts.delete(boundaryDraftKey(reference));
    reference.boundary_edits.revision = saved.revision;
    boundaryStatus(`Saved ${saved.space_id}. Regenerating ${reference.floor_id} extracts.`);
    await post('/api/regenerate', {floor: reference.key, layout_id: reference.layout_id});
    const currentFloor = floor.key;
    await load(currentFloor);
    if (boundaryDraftKey(floor) === boundaryDraftKey(reference)) { $('room').value = saved.space_id; selectRoom(); }
    boundaryStatus(`Saved ${saved.space_id}. Existing IDs and annotations preserved. Previous assignments remain in authored history.`);
  } catch (error) {
    boundaryStatus(saved ? `Saved ${saved.space_id}; extracts need regeneration: ${error.message}. Use Regenerate selected floor to retry.` : error.message);
  } finally { boundaryEditor.saving = false; syncBoundaryControls(); }
}

function initializeBoundaryEditor() {
  if (boundaryEditor.initialized) return;
  boundaryEditor.initialized = true;
  $('boundary-start').onclick = () => {
    if (!floor.boundary_edits || boundaryDraft()) return;
    // Keep camera/object drafts; only leave their active drawing tools.
    if (annotationEditor.polygon?.length || annotationEditor.gesture || drag) {
      boundaryStatus('Finish or cancel the current annotation gesture first.'); return;
    }
    annotationEditor.mode = 'pan';
    if (floorCoverings.mode) finishFlooringMode();
    $('edit').checked = false; vertices();
    boundaryEditor.drafts.set(boundaryDraftKey(floor), {points: [], drawing: true});
    syncBoundaryControls(); $('plan').focus({preventScroll: true});
    boundaryStatus('Click each corner of the missed area, then Finish boundary or Enter. Backspace removes the last corner; Escape cancels.');
  };
  $('boundary-finish').onclick = finishBoundary;
  $('boundary-cancel').onclick = () => { boundaryEditor.drafts.delete(boundaryDraftKey(floor)); syncBoundaryControls(); boundaryStatus('Unsaved boundary cancelled. Saved spaces unchanged.'); };
  $('boundary-save').onclick = () => commitBoundary('add');
  $('boundary-assign').onclick = () => commitBoundary('assign');
  $('boundary-reload').onclick = async () => { try { await load(floor.key); boundaryStatus('Reloaded saved boundaries; unsaved boundary and annotation drafts retained.'); } catch (error) { boundaryStatus(error.message); } };
  const intercept = event => {
    if (!boundaryDraft()?.drawing) return;
    event.stopImmediatePropagation(); event.preventDefault();
    if (event.type !== 'pointerdown' || event.button !== 0) return;
    if ($('floor-image').dataset.loadedFloor !== floor.key) { boundaryStatus('Wait for the reference image to load.'); return; }
    const point = svgPoint(event), [w,h] = floor.dimensions_px;
    if (point.x < 0 || point.y < 0 || point.x > w || point.y > h) { boundaryStatus('Choose corners inside the source plan image.'); return; }
    boundaryDraft().points.push([Math.round(point.x * 100) / 100, Math.round(point.y * 100) / 100]);
    syncBoundaryControls(); $('plan').focus({preventScroll: true});
  };
  for (const type of ['pointerdown','pointermove','pointerup','pointercancel']) $('viewport').addEventListener(type, intercept, true);
  document.addEventListener('keydown', event => {
    if (!boundaryDraft()?.drawing || event.target.closest('input,textarea,select,[contenteditable="true"]')) return;
    if (event.key === 'Escape') $('boundary-cancel').click();
    else if (event.key === 'Enter') finishBoundary();
    else if (event.key === 'Backspace') { boundaryDraft().points.pop(); syncBoundaryControls(); }
    // Keep drawing keys from operating on the selected photograph or furnishing.
    event.stopImmediatePropagation();
    if (event.key !== 'Tab') event.preventDefault();
  }, true);
  window.addEventListener('beforeunload', event => {
    if (boundaryEditor.drafts.size) { event.preventDefault(); event.returnValue = ''; }
  });
}
