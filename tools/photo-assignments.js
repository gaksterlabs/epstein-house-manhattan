'use strict';
const photoAssignments = {drafts: new Map(), messages: new Map(), saving: false, controlsKey: ''};

function photoAssignmentTargets(level) {
  return (level?.entities || []).filter(r => r.entity_type === 'logical_room' || !r.logical_room_id);
}
function photoAssignmentDraft(photo) {
  if (!photoAssignments.drafts.has(photo.image_id)) {
    const level = state.floors.find(f => f.floor_id === photo.candidate_floor) || floor;
    const targets = photoAssignmentTargets(level);
    const target = targets.find(r => photo.associations.some(a => a.room_id === r.entity_id));
    photoAssignments.drafts.set(photo.image_id, {floor: level.key, entity_id: target?.entity_id || ''});
  }
  return photoAssignments.drafts.get(photo.image_id);
}
function syncPhotoAssignmentControls() {
  const photo = state.photographs.find(p => p.image_id === annotationEditor.photoId);
  const available = !!state.photo_assignments;
  $('photo-assignment-controls').hidden = !photo || !available;
  if (!photo || !available) return;
  const draft = photoAssignmentDraft(photo), level = state.floors.find(f => f.key === draft.floor);
  const targets = photoAssignmentTargets(level);
  const labels = targets.map(r => [r.entity_id, displayedRoomName(r)]);
  const key = JSON.stringify([photo.image_id, draft, labels]);
  if (photoAssignments.controlsKey !== key) {
    $('photo-assignment-floor').replaceChildren(...state.floors.filter(f => f.extraction_enabled).map(f => new Option(f.floor_id, f.key)));
    $('photo-assignment-floor').value = draft.floor;
    $('photo-assignment-room').replaceChildren(new Option(targets.length ? 'Choose room…' : 'No rooms drawn on this floor', ''),
      ...labels.map(([id, name]) => new Option(id + (name ? ' · ' + name : ''), id)));
    $('photo-assignment-room').value = draft.entity_id;
    photoAssignments.controlsKey = key;
  }
  $('photo-assignment-current').textContent = 'Assigned: ' + (photo.associations.map(a => a.room_id).filter((v, i, ids) => ids.indexOf(v) === i).join(', ') || photo.candidate_floor || 'Unlocated');
  const disabled = photoAssignments.saving;
  $('photo-assignment-floor').disabled = disabled;
  $('photo-assignment-room').disabled = disabled || !targets.length;
  for (const id of ['photo-assignment-save', 'photo-assignment-next']) $(id).disabled = disabled || !draft.entity_id;
  $('photo-assignment-undo').disabled = disabled || !state.photo_assignments[photo.image_id]?.can_undo;
  $('photo-assignment-reload').disabled = disabled;
  $('photo-assignment-status').textContent = photoAssignments.messages.get(photo.image_id) || '';
}
function applyPhotoAssignments(result) {
  state.photographs = result.photographs;
  state.photo_collections = result.photo_collections;
  state.photo_assignments = result.photo_assignments;
  for (const level of state.floors) for (const room of level.entities) {
    room.photograph_ids = state.photographs.filter(p => p.associations.some(a => a.room_id === room.entity_id || a.room_id === room.logical_room_id) ||
      (p.collection_memberships || []).some(m => m.space_ids.includes(room.entity_id))).map(p => p.image_id);
  }
  const collectionId = photoCollection?.collection_id;
  initializePhotoCollections();
  if (collectionId) {
    photoCollection = photoCollections().find(c => c.collection_id === collectionId);
    $('collection').value = collectionId;
  }
  annotationEditor.remainingSignature = '';
  photoAssignments.controlsKey = '';
  renderGallery();
  syncAnnotationUI();
}
async function savePhotoAssignment(operation = 'save', next = false) {
  const id = annotationEditor.photoId, photo = state.photographs.find(p => p.image_id === id);
  if (!photo || photoAssignments.saving) return;
  const draft = {...photoAssignmentDraft(photo)};
  if (operation === 'save' && !draft.entity_id) return;
  const queue = [...annotationEditor.photoQueue], index = queue.indexOf(id);
  const nextId = index >= 0 ? queue[index + 1] : null;
  photoAssignments.saving = true;
  photoAssignments.messages.set(id, 'Saving assignment…'); syncPhotoAssignmentControls();
  try {
    const result = await post('/api/photo-assignments/' + operation, {image_id: id, ...draft,
      expected_revision: state.photo_assignments[id]?.revision || 0});
    photoAssignments.drafts.delete(id);
    photoAssignments.messages.set(id, operation === 'undo' ? 'Previous assignment restored.' : `Reassigned ${id} to ${draft.entity_id}.`);
    applyPhotoAssignments(result);
    if (next && annotationEditor.photoId === id) {
      if (nextId) { annotationEditor.photoQueue = queue; selectEditorPhoto(nextId, false, true); }
      else photoAssignments.messages.set(id, `Reassigned ${id} to ${draft.entity_id} · end of photo queue.`);
    }
  } catch (error) {
    photoAssignments.messages.set(id, error.message + ' Room choice retained.');
  } finally {
    photoAssignments.saving = false; syncPhotoAssignmentControls();
  }
}
async function reloadPhotoAssignment() {
  const id = annotationEditor.photoId;
  if (!id || photoAssignments.saving) return;
  photoAssignments.saving = true; syncPhotoAssignmentControls();
  try {
    const response = await fetch('/api/state'), result = await response.json();
    if (!response.ok) throw Error(result.error);
    applyPhotoAssignments(result);
    photoAssignments.messages.set(id, 'Saved assignment reloaded. Room choice retained.');
  } catch (error) { photoAssignments.messages.set(id, error.message); }
  finally { photoAssignments.saving = false; syncPhotoAssignmentControls(); }
}
function initializePhotoAssignments() {
  $('photo-assignment-floor').onchange = () => {
    const photo = state.photographs.find(p => p.image_id === annotationEditor.photoId);
    const draft = photoAssignmentDraft(photo); draft.floor = $('photo-assignment-floor').value; draft.entity_id = '';
    syncPhotoAssignmentControls();
  };
  $('photo-assignment-room').onchange = () => {
    const photo = state.photographs.find(p => p.image_id === annotationEditor.photoId);
    photoAssignmentDraft(photo).entity_id = $('photo-assignment-room').value;
    syncPhotoAssignmentControls();
  };
  $('photo-assignment-save').onclick = () => savePhotoAssignment();
  $('photo-assignment-next').onclick = () => savePhotoAssignment('save', true);
  $('photo-assignment-undo').onclick = () => savePhotoAssignment('undo');
  $('photo-assignment-reload').onclick = reloadPhotoAssignment;
}
