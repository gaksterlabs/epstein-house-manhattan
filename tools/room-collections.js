'use strict';
let photoCollection = null;

function initializeThumbnailSize() {
  const slider = $('thumbnail-size'), output = $('thumbnail-size-value');
  const key = '9e71-thumbnail-size';
  const apply = () => {
    const size = Number(slider.value);
    $('reference-panel').style.setProperty('--thumbnail-size', size + 'px');
    output.value = size + ' px';
    slider.setAttribute('aria-valuetext', size + ' pixels');
  };
  try {
    const saved = Number(localStorage.getItem(key));
    if (Number.isFinite(saved) && saved >= 100 && saved <= 600) slider.value = String(saved);
  } catch {}
  apply();
  slider.addEventListener('input', () => {
    apply();
    try { localStorage.setItem(key, slider.value); } catch {}
  });
}

function photoCollections() { return state.photo_collections?.collections || []; }
function initializePhotoCollections() {
  const select = $('collection');
  select.replaceChildren(new Option('Selected room / space', ''));
  for (const c of photoCollections()) select.append(new Option(`${c.label} · ${c.photograph_ids.length} refs`, c.collection_id));
  select.onchange = () => selectPhotoCollection(select.value);
  $('folder-filter').onchange = renderGallery;
}
function clearPhotoCollection() {
  photoCollection = null;
  $('collection').value = '';
  $('collection-panel').hidden = true;
  $('entity-panel').hidden = false;
  $('plan-scope').textContent = '';
  const params = new URLSearchParams(location.search);
  params.delete('collection');
  history.replaceState(null, '', '?' + params.toString());
}
function selectPhotoCollection(id) {
  const collection = photoCollections().find(c => c.collection_id === id);
  if (!collection) {
    clearPhotoCollection();
    if (!$('room').value) $('room').selectedIndex = 0;
    selectRoom();
    history.replaceState(null, '', '?floor=' + encodeURIComponent(floor.key));
    return;
  }
  photoCollection = collection;
  $('collection').value = id;
  $('room').value = '';
  entity = null;
  syncCoveringControls();
  geometry = null;
  $('vertices').replaceChildren();
  $('edit').checked = false;
  $('entity-panel').hidden = true;
  $('collection-panel').hidden = false;
  $('collection-title').textContent = collection.label;
  $('collection-levels').textContent = 'Associated levels: ' + (collection.level_ids.join(' ↔ ') || 'unresolved');
  $('collection-notes').replaceChildren(...collection.notes.map(text => {
    const li = document.createElement('li'); li.textContent = text; return li;
  }));
  if (collection.kind === 'connection' && !collection.photograph_ids.length && collection.parent_id) {
    const li = document.createElement('li');
    li.textContent = 'No photographs are specifically assigned to this connection. Open the parent stair system below for its broader photographic references.';
    $('collection-notes').append(li);
  }
  const linked = new Set(collection.space_ids);
  for (const p of $('overlays').children) p.classList.toggle('selected', linked.has(p.dataset.id));
  const onPlan = floor.entities.filter(e => linked.has(e.entity_id));
  $('plan-scope').textContent = `${floor.floor_id} reference plan: ${onPlan.length ? onPlan.map(e => e.entity_id).join(', ') + ' highlighted.' : 'no mapped shape for this collection on this plan.'} Photo membership does not locate the camera.`;
  const links = $('collection-links'); links.replaceChildren();
  const button = (label, action) => {
    const b = document.createElement('button'); b.type = 'button'; b.textContent = label;
    b.onclick = action; links.append(b);
  };
  for (const fid of collection.level_ids) {
    const level = state.photo_collections.levels.find(l => l.level_id === fid);
    if (level) {
      const p = document.createElement('p');
      p.className = 'notice'; p.textContent = `${level.label}: footprint, elevation and alignment unresolved.`;
      links.append(p);
    }
  }
  for (const sid of collection.space_ids) {
    const target = state.floors.find(f => f.entities.some(e => e.entity_id === sid));
    if (target) button('View ' + sid, () => { $('floor').value = target.key; selectFloor(); selectSpace(sid); });
  }
  for (const c of photoCollections().filter(c => c.parent_id === id || c.collection_id === collection.parent_id)) {
    button(`${c.label} (${c.photograph_ids.length} refs)`, () => selectPhotoCollection(c.collection_id));
  }
  if (collection.kind === 'level_context') {
    for (const c of photoCollections().filter(c => c.kind === 'connection' && c.level_ids.some(l => collection.level_ids.includes(l)))) {
      button(`${c.label} (${c.photograph_ids.length} refs)`, () => selectPhotoCollection(c.collection_id));
    }
  }
  // Child service connections retain access to the owner's unregistered cellar annotation.
  const annotated = collection.owner_annotation ? collection : photoCollections().find(c => c.collection_id === collection.parent_id && c.owner_annotation);
  const annotation = annotated?.owner_annotation;
  $('owner-annotation').hidden = !annotation;
  $('owner-annotation-image').removeAttribute('src');
  if (annotation) {
    $('owner-annotation-image').src = url(annotation.path);
    $('owner-annotation-link').href = url(annotation.path);
  }
  history.replaceState(null, '', '?floor=' + encodeURIComponent(floor.key) + '&collection=' + encodeURIComponent(id));
  renderGallery();
  message(`${collection.label} · ${collection.photograph_ids.length} photographic references · no additional geometry inferred`);
}

function renderPhotoGallery() {
  const rid = entity?.logical_room_id;
  let photos, title, scope;
  if (photoCollection) {
    const ids = new Set(photoCollection.photograph_ids);
    photos = state.photographs.filter(p => ids.has(p.image_id));
    title = photoCollection.label + ' · photographic references';
    scope = 'Owner-associated collection. Stair-system and connection references can span multiple levels; camera location, exact flight and viewing bearing remain unresolved.';
  } else {
    photos = state.photographs.filter(p => p.associations.some(a => a.room_id === rid || a.room_id === entity?.entity_id) ||
      (entity && (p.collection_memberships || []).some(m => m.space_ids.includes(entity.entity_id))));
    const memberships = photos.flatMap(p => p.collection_memberships || []).filter(m => m.space_ids.includes(entity?.entity_id));
    if (memberships.length) {
      title = entity.entity_id + ' · space and shared-circulation references';
      scope = 'Owner-associated space, stair-system or connection references. References to a flight or whole staircase do not assign each photograph to this component or locate its camera.';
    } else if (rid) {
      title = rid + ' · photographic references';
      scope = `Imported photographs are associated with logical group ${rid}; physical component and camera location remain unresolved in those records. Saved camera estimates are recorded separately.`;
    } else if (entity && photos.length) {
      title = entity.entity_id + ' · photographic references';
      scope = 'Owner-associated physical-space references. Camera estimates are recorded separately.';
    } else {
      const general = photoCollections().find(c => c.collection_id === floor.floor_id + '-OTHER');
      const ids = new Set(general?.photograph_ids || []);
      photos = state.photographs.filter(p => ids.has(p.image_id));
      title = floor.floor_id + ' · Other areas / location unresolved';
      scope = `No space-specific photo mapping is established for ${entity?.entity_id || 'this selection'}. Showing general floor references; these photographs are not assigned to the selected shape.`;
    }
  }
  $('gallery-title').textContent = title;
  $('gallery-scope').textContent = scope;
  const folderSelect = $('folder-filter'), previous = folderSelect.value;
  folderSelect.replaceChildren(new Option('All source folders', ''));
  for (const folder of [...new Set(photos.map(p => p.original_folder))].sort()) {
    folderSelect.append(new Option(folder.replace(/^house-plan\//, ''), folder));
  }
  if ([...folderSelect.options].some(o => o.value === previous)) folderSelect.value = previous;
  if (folderSelect.value) photos = photos.filter(p => p.original_folder === folderSelect.value);
  const filter = $('photo-filter').value;
  if (filter === 'sign') photos = photos.filter(p => p.classifications.includes('room_identification_sign'));
  if (filter === 'unclassified') photos = photos.filter(p => p.classifications.includes('unclassified'));
  photos.sort((a, b) => Number(b.sign_room_id === rid && !!rid) - Number(a.sign_room_id === rid && !!rid) || a.image_id.localeCompare(b.image_id));
  $('photo-count').textContent = `${photos.length} references`;
  $('gallery').replaceChildren();
  $('gallery-empty').hidden = photos.length > 0;
  for (const photo of photos) {
    const f = document.createElement('figure'); if (photo.sign_room_id) f.className = 'sign';
    const a = document.createElement('a'); a.href = url(photo.source_path); a.target = '_blank';
    const im = new Image(); im.loading = 'lazy'; im.src = a.href; im.alt = photo.source_filename; a.append(im);
    const cap = document.createElement('figcaption');
    const directions = (photo.collection_memberships || []).filter(m => m.scope === 'connection').map(m => `${m.from_level} → ${m.to_level} (${m.direction_hint}; owner folder context)`);
    cap.textContent = `${photo.source_filename} · ${photo.efta_document_id}\n${photo.original_folder}\n${photo.classifications.join(', ')}\nSign: ${photo.sign_room_id || 'unresolved'} · Camera room: ${photo.camera_room_id || 'unresolved'}\n${directions.length ? directions.join('; ') + '\n' : ''}Confidence: ${photo.confidence} · ${photo.review_status}`;
    cap.style.whiteSpace = 'pre-wrap';
    const details = document.createElement('details'), summary = document.createElement('summary'), pre = document.createElement('pre');
    summary.textContent = 'Association, annotations & provenance'; pre.className = 'photo-meta';
    pre.textContent = JSON.stringify({ source: photo.source_path, associations: photo.associations,
      collection_memberships: photo.collection_memberships || [], observations: photo.observations,
      visible_room_ids: photo.visible_room_ids, annotations: photo.architectural_feature_annotations }, null, 2);
    details.append(summary, pre); f.append(a, cap, details); $('gallery').append(f);
  }
  decorateAnnotationGallery(photos);
}
