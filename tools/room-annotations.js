'use strict';
const annotationEditor = {
  initialized: false, records: new Map(), drafts: new Map(), saving: new Set(),
  referenceView: 'thumbnails', objectIndexSort: 'name', objectIndexDescending: false,
  savingAll: false, saveAllStatus: '', saveAllErrors: [],
  referenceImports: new Set(), referenceErrors: new Map(),
  photoRelevance: new Map(), relevanceSaving: new Set(), relevanceStatus: '',
  remainingScope: 'floor', remainingGroup: '', remainingSignature: '',
  photoId: null, objectId: null, activeKind: null, mode: 'select', gesture: null,
  polygon: [], hover: null, visiblePhotos: [], photoQueue: [], lastFloor: null, measure: null
};
const annotationKey = (kind, id) => kind + ':' + id;
const cloneAnnotation = value => value == null ? null : structuredClone(value);
const annotationSignature = value => JSON.stringify(value);
const publicObjectId = (id, data) => annotationEditor.records.get(annotationKey('furnishing', id))?.data?.object_id || data?.object_id || '';
const OBJECT_INDEX_SORT_KEYS = ['floor', 'name', 'room', 'notes', 'objectId', 'efta', 'auctionRef'];
const OBJECT_LABEL_COLLATOR = new Intl.Collator(undefined, {numeric: true, sensitivity: 'base'});
const PLAN_SYMBOLS = {toilet: 'Toilet', sink: 'Sink', bidet: 'Bidet', stairs: 'Stairs', closet: 'Closet', benchtop: 'Benchtop'};
const FURNISHING_FOOTPRINT_LABELS = {
  curtain: 'Curtain', lamp: 'Lamp', table: 'Table', side_table: 'Side-table',
  picture_painting: 'Picture/Painting', shower_bath: 'Shower/Bath',
  chair_single: 'Chair-Single', chair_couch: 'Chair-Couch', sculpture: 'Sculpture',
  cabinet: 'Cabinet', bed: 'Bed', telephone: 'Telephone', fireplace: 'Fireplace', mirror: 'Mirror'
};
const FOOTPRINT_TYPE_LABELS = {
  rectangle: 'Furnishing rectangle', closet: 'Closet / built-in cupboard', benchtop: 'Benchtop',
  ...FURNISHING_FOOTPRINT_LABELS
};
const WALL_TYPES = new Set(['wall', 'wall_polygon']);
const ARCH_OBJECT_TYPES = new Set([...WALL_TYPES, 'door', 'window']);
const isArchitecturalObject = data => ARCH_OBJECT_TYPES.has(data?.shape_type);
const usesArchitectureLayer = data => isArchitecturalObject(data) || data?.shape_type === 'open_space';
const objectVisibilityControl = data => $(usesArchitectureLayer(data) ? 'show-architecture' : 'show-furnishings');
const WALL_APPEARANCE_DEFAULTS = {color: '#808080', outline: '#3f3f3f', opacity: 40};
const OBJECT_REFERENCE_IMAGE_TYPES = ['image/png', 'image/jpeg', 'image/webp'];
let wallAppearance = {...WALL_APPEARANCE_DEFAULTS};
const NUMPAD_HEADINGS = {Numpad8: 0, Numpad9: 45, Numpad6: 90, Numpad3: 135,
  Numpad2: 180, Numpad1: 225, Numpad4: 270, Numpad7: 315};
const CONVERTIBLE_FOOTPRINTS = new Set(Object.keys(FOOTPRINT_TYPE_LABELS));
const RECTANGLE_TYPES = new Set(['wall', 'open_space', ...Object.keys(PLAN_SYMBOLS), ...CONVERTIBLE_FOOTPRINTS]);
const POLYGON_CONVERSION = {polygon: 'wall_polygon', wall_polygon: 'polygon'};
const BENCHTOP_ITEM_TYPES = new Set(['rectangle', 'polygon', ...Object.keys(FURNISHING_FOOTPRINT_LABELS)]);
const DRAW_TOOLS = {'draw-door': 'door', 'draw-window': 'window', 'draw-wall': 'wall', 'draw-open-space': 'open_space', 'draw-rectangle': 'rectangle', 'draw-polygon': 'polygon', 'draw-toilet': 'toilet', 'draw-sink': 'sink', 'draw-bidet': 'bidet', 'draw-stairs': 'stairs', 'draw-closet': 'closet', 'draw-benchtop': 'benchtop'};
const REFERENCE_VIEWS = ['photo', 'thumbnails', 'objects', 'remaining'];
const TOOLBAR_SHORTCUTS = [
  {key: 'c', label: 'C', id: 'camera-place'}, {key: 'g', label: 'G', id: 'camera-aim'},
  {key: '1', label: '1', id: 'draw-door'}, {key: '2', label: '2', id: 'draw-window'},
  {key: '3', label: '3', id: 'draw-wall'}, {key: '4', label: '4', id: 'draw-toilet'},
  {key: '5', label: '5', id: 'draw-sink'}, {key: '6', label: '6', id: 'draw-bidet'},
  {key: '7', label: '7', id: 'draw-stairs'}, {key: '8', label: '8', id: 'draw-rectangle'},
  {key: '9', label: '9', id: 'draw-polygon'}, {key: 'v', label: 'V', id: 'editor-pan'},
  {key: '0', label: '0', id: 'draw-open-space'},
  {key: 'k', label: 'K', id: 'draw-benchtop'},
  {key: 'm', label: 'M', id: 'measure-tape'},
  {key: 'f', label: 'F', id: 'fit'},
  {key: 'p', label: 'P', id: 'toggle-reference-panel', name: 'Toggle reference panel'},
  {key: 'u', label: 'U', id: 'toggle-plan-controls', name: 'Toggle top toolbars'},
  {key: 'l', label: 'L', id: 'toggle-plan-support', name: 'Toggle bottom panel'},
  {key: '=', aliases: ['+'], label: '+ / =', aria: '= plus', id: 'zoom-in'},
  {key: '-', label: '−', id: 'zoom-out'},
  {key: 'b', label: 'B', id: 'boundaries', name: 'Toggle boundaries'},
  {key: 'h', label: 'H', id: 'show-cameras', name: 'Toggle other cameras'},
  {key: 'o', label: 'O', id: 'show-furnishings', name: 'Toggle plan objects'},
  {key: 't', label: 'T', id: 'show-floor-coverings', name: 'Toggle floor coverings'},
  {key: '[', label: '[', id: 'annotation-previous'}, {key: ']', label: ']', id: 'annotation-next'},
  {key: 'e', label: 'E', id: 'object-open-photo', name: 'Open selected object photo'},
  {key: 'mod+s', label: 'Ctrl / Cmd + S', aria: 'Control+s Meta+s', id: 'annotation-save'},
  {key: 'mod+shift+s', label: 'Ctrl / Cmd + Shift + S', aria: 'Control+Shift+s Meta+Shift+s', id: 'annotation-save-all'},
  {key: 'mod+enter', label: 'Ctrl / Cmd + Enter', aria: 'Control+Enter Meta+Enter', id: 'annotation-save-next'},
  {key: 'mod+z', label: 'Ctrl / Cmd + Z', aria: 'Control+z Meta+z', id: 'annotation-undo'},
  {key: 'mod+d', label: 'Ctrl / Cmd + D', aria: 'Control+d Meta+d', id: 'object-duplicate'},
  {key: '?', label: '?', id: 'show-shortcuts'}
];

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
  if (!['camera', 'furnishing'].includes(annotationEditor.activeKind)) return null;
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
function renderObjectPicker() {
  const picker = $('object-list');
  const objects = editableObjects().sort((a, b) => OBJECT_LABEL_COLLATOR.compare(a.data.label, b.data.label));
  picker.replaceChildren(new Option('Select an object on this plan', ''));
  for (const object of objects) picker.append(new Option(object.data.label + (annotationDirty(object) ? ' *' : ''), object.id));
  picker.value = annotationEditor.activeKind === 'furnishing' ? annotationEditor.objectId || '' : '';
}
// Room membership is a viewing aid derived from the footprint centre, never a saved assignment.
function objectIndexSpaces(data, targetFloor) {
  if (!freshAnnotation(data) || !data.points_px?.length) return [];
  const point = data.points_px.reduce((p, q) => [p[0] + q[0] / data.points_px.length, p[1] + q[1] / data.points_px.length], [0, 0]);
  const inRing = ring => {
    let inside = false;
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const a = ring[j], b = ring[i], dx = b[0] - a[0], dy = b[1] - a[1];
      const t = Math.max(0, Math.min(1, ((point[0] - a[0]) * dx + (point[1] - a[1]) * dy) / (dx * dx + dy * dy || 1)));
      if (Math.hypot(point[0] - a[0] - t * dx, point[1] - a[1] - t * dy) < .01) return true;
      if ((a[1] > point[1]) !== (b[1] > point[1]) && point[0] < dx * (point[1] - a[1]) / dy + a[0]) inside = !inside;
    }
    return inside;
  };
  return targetFloor.entities.filter(r => r.entity_type === 'physical_space' &&
    (r.geometry_px.type === 'Polygon' ? [r.geometry_px.coordinates] : r.geometry_px.coordinates)
      .some(rings => inRing(rings[0]) && !rings.slice(1).some(inRing)));
}
function objectIndexRows() {
  const e = annotationEditor, objects = new Map();
  for (const r of e.records.values()) if (r.kind === 'furnishing' && !r.deleted) objects.set(r.annotation_id, r.data);
  for (const d of e.drafts.values()) if (d.kind === 'furnishing') {
    if (d.data) objects.set(d.id, d.data); else objects.delete(d.id);
  }
  return [...objects].filter(([, data]) => !usesArchitectureLayer(data)).map(([id, data]) => {
    const targetFloor = viewedFloor(state.floors.find(f => f.key === data.floor_key));
    const spaces = targetFloor ? objectIndexSpaces(data, targetFloor) : [];
    const room = spaces.map(r => {
      const name = displayedRoomName(r);
      return (r.logical_room_id || r.entity_id) + (name ? ' · ' + name : '');
    }).filter((label, i, labels) => labels.indexOf(label) === i).join('; ');
    const eftaNumbers = [...new Set((data.photo_ids || []).map(photoId => {
      const match = photoId.match(/^EFTA(\d+)(?:-|$)/i);
      return match ? match[1].replace(/^0+(?=\d)/, '') : null;
    }).filter(value => value !== null))].sort((a, b) => a.localeCompare(b, undefined, {numeric: true}));
    return {id, data, spaces, efta: eftaNumbers.join('; '), auctionRef: data.auction_ref || '', floor: targetFloor?.floor_id || data.floor_key,
      floorOrder: data.floor_key === 'cellar' ? 0 : Number(data.floor_key.replace('floor', '')) || 99,
      objectId: publicObjectId(id, data), name: data.label || 'Unnamed object', notes: data.notes || '', room: room || (freshAnnotation(data) ? 'Outside mapped rooms' : 'Reference changed — room unresolved')};
  });
}
function filteredObjectIndexRows() {
  const e = annotationEditor, query = $('object-index-search').value.trim().toLowerCase();
  const compare = (a, b) => String(a).localeCompare(String(b), undefined, {numeric: true, sensitivity: 'base'});
  return objectIndexRows().filter(r => [r.floor, r.objectId, r.name, r.room, r.notes, r.efta, r.auctionRef, ...(r.data.photo_ids || [])].some(value => value.toLowerCase().includes(query)))
    .sort((a, b) => {
      const result = e.objectIndexSort === 'floor' ? a.floorOrder - b.floorOrder || compare(a.floor, b.floor) : compare(a[e.objectIndexSort], b[e.objectIndexSort]);
      return (e.objectIndexDescending ? -result : result) || a.floorOrder - b.floorOrder || compare(a.name, b.name) || compare(a.id, b.id);
    });
}
function appendObjectIndexNotes(cell, notes) {
  const opening = {')': '(', ']': '[', '}': '{'};
  let end = 0;
  for (const match of notes.matchAll(/(?<![\w/])https:\/\/[^\s<>"'\\]+/gi)) {
    let url = match[0].replace(/[.,;:!?]+$/, '');
    while (opening[url.at(-1)] && url.split(url.at(-1)).length > url.split(opening[url.at(-1)]).length) {
      url = url.slice(0, -1).replace(/[.,;:!?]+$/, '');
    }
    try {
      new URL(url);
    } catch {
      continue;
    }
    const link = document.createElement('a');
    link.href = url;
    link.textContent = url;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    cell.append(notes.slice(end, match.index), link);
    end = match.index + url.length;
  }
  cell.append(notes.slice(end));
}
function renderObjectIndex() {
  const rows = filteredObjectIndexRows(), body = $('object-index-body');
  const scroll = $('object-index-scroll'), top = scroll.scrollTop, left = scroll.scrollLeft;
  body.replaceChildren();
  for (const row of rows) {
    const tr = document.createElement('tr'); tr.dataset.objectId = row.id;
    const selected = annotationEditor.activeKind === 'furnishing' && annotationEditor.objectId === row.id;
    tr.classList.toggle('selected-object', selected); tr.setAttribute('aria-selected', String(selected));
    for (const value of [row.floor, row.name, row.room]) {
      const td = document.createElement('td'); td.textContent = value; tr.append(td);
    }
    const notes = document.createElement('td'); appendObjectIndexNotes(notes, row.notes); tr.append(notes);
    const identity = document.createElement('td'); identity.textContent = row.objectId || 'On first save'; tr.append(identity);
    const reference = document.createElement('td');
    if (row.data.reference_image_id) {
      const preview = document.createElement('button'), img = document.createElement('img');
      preview.type = 'button'; preview.className = 'object-reference-thumbnail';
      preview.setAttribute('aria-label', `Enlarge reference for ${row.objectId || row.name}`);
      img.src = objectReferenceUrl(row.data.reference_image_id, true); img.alt = `Reference for ${row.name}`; img.loading = 'lazy';
      preview.append(img); preview.onclick = () => openObjectReference(row.data); reference.append(preview);
    } else reference.textContent = '—';
    tr.append(reference);
    const efta = document.createElement('td'); efta.textContent = row.efta || '—'; tr.append(efta);
    const auctionRef = document.createElement('td'); auctionRef.textContent = row.auctionRef; tr.append(auctionRef);
    const td = document.createElement('td'), button = document.createElement('button');
    button.type = 'button'; button.textContent = 'Go to';
    button.setAttribute('aria-label', `Go to ${row.name} on ${row.floor}`);
    button.disabled = !state.floors.some(f => f.key === row.data.floor_key);
    button.onclick = () => goToIndexedObject(row.id); td.append(button); tr.append(td); body.append(tr);
  }
  $('object-index-count').textContent = `${rows.length} ${rows.length === 1 ? 'object' : 'objects'} · all floors`;
  $('object-index-empty').hidden = rows.length > 0;
  scroll.scrollTop = top; scroll.scrollLeft = left;
  for (const key of OBJECT_INDEX_SORT_KEYS) {
    const button = $('object-index-sort-' + key), active = annotationEditor.objectIndexSort === key;
    button.parentElement.setAttribute('aria-sort', active ? annotationEditor.objectIndexDescending ? 'descending' : 'ascending' : 'none');
    button.querySelector('span').textContent = active ? annotationEditor.objectIndexDescending ? ' ▼' : ' ▲' : ' ↕';
  }
}
function objectReferenceUrl(id, thumbnail = false) {
  return '/api/editor/reference-images/' + encodeURIComponent(id) + (thumbnail ? '/thumbnail' : '');
}
function openObjectReference(data) {
  if (!data?.reference_image_id) return;
  $('object-reference-title').textContent = `${data.object_id || 'Unsaved object'} · ${data.label}`;
  $('object-reference-large').src = objectReferenceUrl(data.reference_image_id);
  $('object-reference-large').alt = `Reference for ${data.label}`;
  $('object-reference-original').href = objectReferenceUrl(data.reference_image_id);
  $('object-reference-dialog').showModal();
}
async function readObjectReferenceClipboardImage() {
  try {
    for (const item of await navigator.clipboard.read()) {
      const type = item.types.find(type => OBJECT_REFERENCE_IMAGE_TYPES.includes(type));
      if (type) return await item.getType(type);
    }
  } catch {
    throw Error('Clipboard access unavailable. Use the paste field.');
  }
  throw Error('Copy a PNG, JPEG or WebP image, then try again.');
}
async function importObjectReference(getImage, draft = activeAnnotation()) {
  const e = annotationEditor;
  if (draft?.kind !== 'furnishing' || !draft.data || e.referenceImports.has(draft.id)) return;
  e.referenceImports.add(draft.id); e.referenceErrors.delete(draft.id); syncAnnotationUI();
  try {
    const file = await getImage();
    if (!OBJECT_REFERENCE_IMAGE_TYPES.includes(file.type) || file.size > 16 * 1024 * 1024) throw Error('Choose a PNG, JPEG or WebP image up to 16 MiB.');
    const image_base64 = await new Promise((resolve, reject) => {
      const reader = new FileReader(); reader.onload = () => resolve(reader.result.split(',')[1]);
      reader.onerror = () => reject(Error('Could not read the image.')); reader.readAsDataURL(file);
    });
    const result = await post('/api/editor/reference-images/import', {image_base64});
    if (draft.data) { rememberAnnotation(draft); draft.data.reference_image_id = result.image_id; }
  } catch (error) { e.referenceErrors.set(draft.id, error.message); }
  finally { e.referenceImports.delete(draft.id); syncAnnotationUI(); }
}
function initializeObjectReferences() {
  const area = $('object-notes-reference');
  const auctionRef = $('object-auction-ref');
  const pasteTarget = $('object-reference-paste-target');
  const focusPasteTarget = () => {
    const draft = activeAnnotation();
    if (draft?.kind !== 'furnishing' || !draft.data || annotationEditor.referenceImports.has(draft.id)) return;
    annotationEditor.referenceErrors.delete(draft.id);
    pasteTarget.value = ''; pasteTarget.focus();
    $('object-reference-status').textContent = '';
  };
  // Firefox can target the document selection instead of a focused button.
  // Capture the event using editor focus as well as its target, before floor coverings.
  document.addEventListener('paste', event => {
    if (event.defaultPrevented || (!area.contains(event.target) && !area.contains(document.activeElement))) return;
    if (event.target === auctionRef || document.activeElement === auctionRef) return;
    const draft = activeAnnotation();
    if (draft?.kind !== 'furnishing' || !draft.data) return;
    const clipboard = event.clipboardData;
    const image = [...(clipboard?.items || [])].find(item => item.kind === 'file' && item.type.startsWith('image/'))?.getAsFile()
      || [...(clipboard?.files || [])].find(file => file.type.startsWith('image/'));
    if (!image) return; // Keep ordinary text pastes in Object notes native.
    event.preventDefault(); event.stopPropagation(); pasteTarget.value = '';
    void importObjectReference(() => image, draft);
  }, true);
  const pasteFromClipboard = () => importObjectReference(readObjectReferenceClipboardImage);
  $('object-reference-preview').onclick = () => {
    const data = activeAnnotation()?.data;
    if (data?.reference_image_id) openObjectReference(data); else void pasteFromClipboard();
  };
  $('object-reference-preview').addEventListener('keydown', event => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'v') focusPasteTarget();
  });
  $('object-reference-remove').onclick = () => {
    const draft = activeAnnotation(); if (!draft?.data?.reference_image_id) return;
    rememberAnnotation(draft); delete draft.data.reference_image_id; annotationEditor.referenceErrors.delete(draft.id); syncAnnotationUI();
  };
  $('object-reference-close').onclick = () => $('object-reference-dialog').close();
  $('object-reference-dialog').addEventListener('close', () => $('object-reference-large').removeAttribute('src'));
  $('object-id-copy').onclick = async () => {
    try { const draft = activeAnnotation(); await navigator.clipboard.writeText(publicObjectId(draft?.id, draft?.data)); }
    catch { $('object-public-id').focus(); $('object-public-id').select(); }
  };
  window.addEventListener('beforeunload', event => { if (annotationEditor.referenceImports.size) { event.preventDefault(); event.returnValue = ''; } });
}
function linkedObjectPhoto(data) {
  return data?.photo_ids?.find(id => state.photographs.some(photo => photo.image_id === id));
}
function openSelectedObjectPhoto() {
  const draft = activeAnnotation();
  if (draft?.kind !== 'furnishing') return;
  const photo = linkedObjectPhoto(draft.data);
  if (!photo) return;
  selectEditorPhoto(photo, false);
  selectEditorObject(draft.id, 'photo');
}
function goToIndexedObject(id) {
  const row = objectIndexRows().find(r => r.id === id);
  if (!row || !state.floors.some(f => f.key === row.data.floor_key)) return;
  if (floor.key !== row.data.floor_key) { $('floor').value = row.data.floor_key; selectFloor(); }
  selectSpace(row.spaces[0]?.entity_id || '');
  const photo = linkedObjectPhoto(row.data);
  if (photo) selectEditorPhoto(photo, false);
  else {
    annotationEditor.photoId = null;
    const params = new URLSearchParams(location.search); params.delete('photo'); history.replaceState(null, '', '?' + params.toString());
  }
  annotationEditor.gesture = null;
  selectEditorObject(id, 'photo');
  if (freshAnnotation(row.data) && row.data.points_px?.length) {
    const xs = row.data.points_px.map(p => p[0]), ys = row.data.points_px.map(p => p[1]);
    const padding = Math.max(120, (floor.dimensions_px?.[0] || 1600) * .15);
    box = planDisplayBounds([Math.min(...xs) - padding, Math.min(...ys) - padding, Math.max(...xs) - Math.min(...xs) + padding * 2, Math.max(...ys) - Math.min(...ys) + padding * 2]);
    setBox();
  }
  fitSelectedPhoto();
  if (matchMedia('(max-width:900px)').matches) $('reference-panel').scrollIntoView({block: 'start', behavior: 'instant'});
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
function drawPlanSymbol(data, group, selected = false) {
  const [a, b, , d] = data.points_px;
  // Draw in a 100 × 100 local frame; the saved rectangle supplies size and rotation.
  annotationSvg('polygon', {points: data.points_px.map(p => p.join(',')).join(' '), fill: 'transparent', stroke: selected ? '#9a4e00' : 'none', 'stroke-width': 1, 'stroke-dasharray': '4 3', 'vector-effect': 'non-scaling-stroke', class: 'symbol-hit'}, group);
  const symbol = annotationSvg('g', {class: 'plan-symbol', 'data-symbol-type': data.shape_type, transform: `matrix(${(b[0]-a[0])/100} ${(b[1]-a[1])/100} ${(d[0]-a[0])/100} ${(d[1]-a[1])/100} ${a[0]} ${a[1]})`}, group);
  annotationSvg('title', {}, symbol).textContent = PLAN_SYMBOLS[data.shape_type];
  const stroke = selected ? '#9a4e00' : '#284b57', fill = '#edf4f499';
  const path = (d, filled = false) => annotationSvg('path', {d, fill: filled ? fill : 'none', stroke, 'stroke-width': 1.8, 'vector-effect': 'non-scaling-stroke', 'stroke-linecap': 'round', 'stroke-linejoin': 'round'}, symbol);
  if (data.shape_type === 'toilet') {
    path('M15 3H85V28H15Z', true);
    path('M25 28H75V65C75 107 25 107 25 65Z', true);
    path('M34 39H66V66C66 94 34 94 34 66Z');
    path('M62 15H75');
  } else if (data.shape_type === 'sink') {
    path('M18 5H82Q95 5 95 18V82Q95 95 82 95H18Q5 95 5 82V18Q5 5 18 5Z', true);
    path('M25 27H75Q82 27 82 36V68Q82 80 70 80H30Q18 80 18 68V36Q18 27 25 27Z');
    path('M50 11V37M39 16H61M47 58H53M50 55V61');
  } else if (data.shape_type === 'bidet') {
    path('M28 5H72Q86 5 86 24V62C86 108 14 108 14 62V24Q14 5 28 5Z', true);
    path('M31 34H69Q76 34 76 46V64C76 96 24 96 24 64V46Q24 34 31 34Z');
    path('M50 12V37M37 20H43M57 20H63M47 64H53M50 61V67');
  } else if (data.shape_type === 'stairs') {
    path('M8 5H92V95H8Z', true);
    for (let y = 15; y < 95; y += 10) path(`M8 ${y}H92`);
    path('M50 87V16M39 29L50 16L61 29');
  } else if (data.shape_type === 'closet') {
    path('M0 0H100V100H0Z');
    path('M5 5H95V95H5Z');
    path('M25 50H75M35 45V55M50 45V55M65 45V55');
  } else if (data.shape_type === 'benchtop') {
    path('M0 0H100V100H0Z', true);
    path('M6 15H94V85H6ZM6 15L0 0M94 15L100 0M6 85L0 100M94 85L100 100');
    if (data.upper_cupboards) path('M15 43H85M15 57H85');
  }
}
function rotatedObjectPoints(points, angle) {
  const center = points.reduce((a, p) => [a[0] + p[0] / points.length, a[1] + p[1] / points.length], [0, 0]);
  const rad = angle * Math.PI / 180;
  return points.map(p => { const x = p[0] - center[0], y = p[1] - center[1]; return [center[0] + x * Math.cos(rad) - y * Math.sin(rad), center[1] + x * Math.sin(rad) + y * Math.cos(rad)]; });
}
function objectFootprintStyle(type, hasAuctionRef = false) {
  if (WALL_TYPES.has(type)) return {fill: wallAppearance.color + Math.round(wallAppearance.opacity * 255 / 100).toString(16).padStart(2, '0'),
    stroke: wallAppearance.outline, 'stroke-opacity': wallAppearance.opacity / 100, 'stroke-dasharray': 'none'};
  if (type === 'open_space') return {fill: '#ffffffd9', stroke: '#007f86', 'stroke-dasharray': '6 4'};
  return {fill: hasAuctionRef ? '#4ade8022' : '#aa82ff22', stroke: '#8152c7', 'stroke-dasharray': 'none'};
}
function initializeWallAppearance() {
  $('show-plan-object-settings').onclick = () => $('plan-object-settings').showModal();
  $('close-plan-object-settings').onclick = () => $('plan-object-settings').close();
  try {
    const saved = JSON.parse(localStorage.getItem('9e71-wall-appearance') || 'null');
    if (saved && typeof saved === 'object') {
      for (const key of ['color', 'outline']) if (typeof saved[key] === 'string' && /^#[a-f0-9]{6}$/i.test(saved[key])) wallAppearance[key] = saved[key];
      if (typeof saved.opacity === 'number' && Number.isFinite(saved.opacity) && saved.opacity >= 0 && saved.opacity <= 100) wallAppearance.opacity = saved.opacity;
    }
  } catch { /* Preferences are optional when browser storage is unavailable. */ }
  const sync = () => {
    $('wall-color').value = wallAppearance.color; $('wall-outline').value = wallAppearance.outline;
    $('wall-opacity').value = wallAppearance.opacity; $('wall-opacity-value').textContent = wallAppearance.opacity + '%';
  };
  const update = () => {
    sync();
    try { localStorage.setItem('9e71-wall-appearance', JSON.stringify(wallAppearance)); } catch {}
    renderAnnotationOverlays();
  };
  for (const [id, key] of [['wall-color', 'color'], ['wall-outline', 'outline'], ['wall-opacity', 'opacity']]) $(id).oninput = () => {
    const input = $(id), value = key === 'opacity' ? input.valueAsNumber : input.value;
    if (key === 'opacity' ? !Number.isFinite(value) || value < 0 || value > 100 : !/^#[a-f0-9]{6}$/i.test(value)) return;
    wallAppearance[key] = value; update();
  };
  $('wall-appearance-reset').onclick = () => { wallAppearance = {...WALL_APPEARANCE_DEFAULTS}; update(); };
  sync();
}
// Heading is clockwise from screen-up. Spans use A→B; symbols/furniture use local up.
function objectHeading(data) {
  const [a, b] = data.points_px;
  if (Math.hypot(b[0] - a[0], b[1] - a[1]) < .001) return null;
  return Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI + (isArchitecturalObject(data) ? 90 : 0);
}
// Plan pixels → building metres, with the matrix the 3D build uses for this floor.
function planMetric(targetFloor = floor) {
  const metric = targetFloor?.plan_metric, m = metric?.source_to_building;
  return Array.isArray(m) && m.length === 6 && m.every(Number.isFinite) ? metric : null;
}
function planDistanceMm(p, q, metric = planMetric()) {
  if (!metric) return null;
  const [a, b, c, d] = metric.source_to_building, dx = q[0] - p[0], dy = q[1] - p[1];
  return Math.hypot(a * dx + c * dy, b * dx + d * dy) * 1000;
}
const formatMm = mm => Math.round(mm).toLocaleString('en-AU') + ' mm';
const hasRectangleFootprint = data => RECTANGLE_TYPES.has(data?.shape_type) && data.points_px?.length === 4;
function objectSizeMm(data) {
  if (!hasRectangleFootprint(data) || !planMetric()) return null;
  const [a, b, , d] = data.points_px;
  return {width: planDistanceMm(a, b), depth: planDistanceMm(a, d)};
}
// Keep the centre and corner order, so the 3D facing is unchanged.
function resizeObjectMm(draft, axis, mm) {
  const size = objectSizeMm(draft?.data);
  if (!size || !Number.isFinite(mm) || mm < 10) return false;
  const [a, b, , d] = draft.data.points_px;
  const center = draft.data.points_px.reduce((s, p) => [s[0] + p[0] / 4, s[1] + p[1] / 4], [0, 0]);
  const fu = axis === 'width' ? mm / size.width : 1, fv = axis === 'depth' ? mm / size.depth : 1;
  const u = [(b[0] - a[0]) * fu, (b[1] - a[1]) * fu], v = [(d[0] - a[0]) * fv, (d[1] - a[1]) * fv];
  const start = [center[0] - (u[0] + v[0]) / 2, center[1] - (u[1] + v[1]) / 2];
  rememberAnnotation(draft);
  draft.data.points_px = [start, [start[0] + u[0], start[1] + u[1]], [start[0] + u[0] + v[0], start[1] + u[1] + v[1]], [start[0] + v[0], start[1] + v[1]]];
  return true;
}
// Front side of each 3D style, read from the builders. Keep in step with
// tools/reconstruction-furnishings.js (render) and tools/reconstruction-geometry.js (objectMesh).
// Styles the detailed builder handles when the room config has a presentation block:
const DETAILED_FURNISHING_STYLES = new Set(['bed', 'massage-table', 'wardrobe', 'steam-room', 'round-seat', 'ottoman', 'candelabrum', 'vanity', 'bench',
  'dining-table', 'dining-chair', 'bar-stool', 'counter', 'pantry-unit', 'fridge', 'double-oven', 'range-hood', 'lantern', 'clothes-rack', 'ladder',
  'mirror', 'framed-art', 'fireplace', 'floor-lamp', 'vase', 'gong', 'water-cooler', 'bin', 'appliance', 'clock', 'sink', 'side-table', 'bookcase',
  'grand-piano', 'column', 'range', 'canopy', 'canopy-cord', 'chandelier', 'pleated-curtain', 'powder-vanity', 'exercise-bike', 'cross-trainer',
  'strength-trainer', 'exercise-bench', 'weight-rack', 'punching-bag', 'exercise-mats', 'exercise-ball', 'fitness-rings', 'pedestal-fan',
  'mirror-panel', 'tv', 'bathtub', 'bidet', 'plotter', 'printer', 'desktop-computer', 'ductwork', 'luggage', 'storage-box', 'dishwasher',
  'microwave', 'air-conditioner', 'radiator', 'binder-shelf', 'book-stack', 'display-model', 'cat-post', 'cat-tunnel', 'kitchen-base',
  'kitchen-upper', 'air-handler', 'pipe-bank', 'flat-file', 'rolled-carpets', 'daybed', 'color-desk', 'speaker', 'panel-bank', 'glass-case',
  'book-stand', 'planter', 'tree-planter', 'outdoor-table', 'trolley', 'garden-bags', 'extinguishers', 'checked-rug']);
// Detailed frame: x runs from corner A along its longer side, z along its shorter side.
// Value = the side the object faces (bed: away from the headboard; cupboards: their doors).
const DETAILED_FRONTS = {
  bed: '-x', 'steam-room': '-x', 'exercise-bike': '+x', 'cross-trainer': '+x', bathtub: '+x', bidet: '+x',
  'grand-piano': '-z', plotter: '-z', printer: '-z', 'desktop-computer': '-z', 'color-desk': '-z',
  ...Object.fromEntries(['wardrobe', 'dining-chair', 'bar-stool', 'pantry-unit', 'fridge', 'double-oven', 'range-hood', 'bookcase', 'range',
    'powder-vanity', 'sink', 'mirror', 'framed-art', 'fireplace', 'clothes-rack', 'luggage', 'kitchen-base', 'kitchen-upper', 'dishwasher',
    'microwave', 'air-conditioner', 'radiator', 'binder-shelf', 'flat-file', 'speaker', 'panel-bank', 'appliance'].map(style => [style, '+z']))
};
// Generic builder: 'ab' frame is x = A→B, z = A→D; 'north' is fixed to building +y.
const GENERIC_FRONTS = {toilet: {frame: 'ab', side: '+z'}, sink: {frame: 'ab', side: '+z'}, armchair: {frame: 'ab', side: '+z'},
  sofa: {frame: 'long', side: '+z'}, chair: {frame: 'north'}};
function objectFront(draft) {
  const d = draft?.data, role = state?.object_display_roles?.[draft?.id];
  if (!role) return {status: 'unstyled'};
  const spec = role.detailed && DETAILED_FURNISHING_STYLES.has(role.style)
    ? DETAILED_FRONTS[role.style] && {frame: 'long', side: DETAILED_FRONTS[role.style]} : GENERIC_FRONTS[role.style];
  if (!spec || !(d?.points_px?.length >= 4)) return {status: 'none', style: role.style};
  const pts = d.points_px, a = pts[0], length = q => planMetric() ? planDistanceMm(a, q) : Math.hypot(q[0] - a[0], q[1] - a[1]);
  let b = pts[1], dd = pts[3], dir;
  if (spec.frame === 'long' && length(dd) > length(b)) [b, dd] = [dd, b];
  if (spec.frame === 'north') {
    const m = planMetric()?.source_to_building, det = m && m[0] * m[3] - m[2] * m[1];
    dir = m && Math.abs(det) > 1e-12 ? [-m[2] / det, m[0] / det] : [0, -1];
  } else {
    const axis = spec.side.endsWith('x') ? b : dd, sign = spec.side.startsWith('-') ? -1 : 1;
    dir = [(axis[0] - a[0]) * sign, (axis[1] - a[1]) * sign];
  }
  const len = Math.hypot(dir[0], dir[1]);
  return len > 1e-9 ? {status: 'front', style: role.style, dir: [dir[0] / len, dir[1] / len]} : {status: 'none', style: role.style};
}
function drawFrontArrow(layer, d, front, unit, selected) {
  const center = d.points_px.reduce((s, p) => [s[0] + p[0] / d.points_px.length, s[1] + p[1] / d.points_px.length], [0, 0]);
  const reach = Math.max(...d.points_px.map(p => (p[0] - center[0]) * front.dir[0] + (p[1] - center[1]) * front.dir[1]));
  const [u, v] = front.dir, n = [-v, u], head = Math.min(12 * unit, reach * .5), color = selected ? '#1d4ed8' : '#2563ebcc';
  const tip = [center[0] + u * reach * .92, center[1] + v * reach * .92], tail = [center[0] - u * reach * .35, center[1] - v * reach * .35];
  const group = annotationSvg('g', {class: 'front-arrow', 'pointer-events': 'none'}, layer);
  annotationSvg('path', {d: `M${tail[0]} ${tail[1]}L${tip[0] - u * head * .6} ${tip[1] - v * head * .6}`, fill: 'none', stroke: color, 'stroke-width': selected ? 3 : 2, 'vector-effect': 'non-scaling-stroke', 'stroke-linecap': 'round'}, group);
  annotationSvg('path', {d: `M${tip[0]} ${tip[1]}L${tip[0] - u * head + n[0] * head * .55} ${tip[1] - v * head + n[1] * head * .55}L${tip[0] - u * head - n[0] * head * .55} ${tip[1] - v * head - n[1] * head * .55}Z`, fill: color, stroke: '#ffffff', 'stroke-width': 1, 'vector-effect': 'non-scaling-stroke'}, group);
}
function drawDimension(layer, p, q, away, text, unit, color = '#1d5b2a') {
  // Offset the dimension line outside the footprint, away from its centre.
  const len = Math.hypot(q[0] - p[0], q[1] - p[1]); if (len < .001) return;
  const t = [(q[0] - p[0]) / len, (q[1] - p[1]) / len];
  let n = [-t[1], t[0]];
  const mid = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2];
  if (away && (mid[0] - away[0]) * n[0] + (mid[1] - away[1]) * n[1] < 0) n = [-n[0], -n[1]];
  const gap = away ? 18 * unit : 0, tick = 6 * unit, head = 7 * unit;
  const a = [p[0] + n[0] * gap, p[1] + n[1] * gap], b = [q[0] + n[0] * gap, q[1] + n[1] * gap];
  const group = annotationSvg('g', {class: 'plan-dimension', 'pointer-events': 'none'}, layer);
  const line = d => annotationSvg('path', {d, fill: 'none', stroke: color, 'stroke-width': 1.6, 'vector-effect': 'non-scaling-stroke', 'stroke-linecap': 'round'}, group);
  if (away) for (const [o, e] of [[p, a], [q, b]]) line(`M${o[0] + n[0] * 3 * unit} ${o[1] + n[1] * 3 * unit}L${e[0] + n[0] * tick} ${e[1] + n[1] * tick}`);
  line(`M${a[0]} ${a[1]}L${b[0]} ${b[1]}`);
  const arrow = (tip, dir) => line(`M${tip[0] + (dir[0] * head - n[0] * head * .45)} ${tip[1] + (dir[1] * head - n[1] * head * .45)}L${tip[0]} ${tip[1]}L${tip[0] + (dir[0] * head + n[0] * head * .45)} ${tip[1] + (dir[1] * head + n[1] * head * .45)}`);
  if (len > head * 3) { arrow(a, t); arrow(b, [-t[0], -t[1]]); }
  let angle = Math.atan2(t[1], t[0]) * 180 / Math.PI + planRotation;
  angle = ((angle % 360) + 540) % 360 - 180;
  const flip = angle > 90 || angle < -90 ? 180 : 0;
  const transform = `translate(${(a[0] + b[0]) / 2} ${(a[1] + b[1]) / 2}) rotate(${Math.atan2(t[1], t[0]) * 180 / Math.PI + flip})`;
  const backing = annotationSvg('rect', {transform, fill: '#ffffff', stroke: color, 'stroke-width': 1, 'vector-effect': 'non-scaling-stroke', rx: 2 * unit}, group);
  const label = annotationSvg('text', {x: 0, y: 0, 'font-size': 13 * unit, 'font-weight': 600, fill: color, 'text-anchor': 'middle', 'dominant-baseline': 'central', transform}, group);
  label.textContent = text;
  const box = label.getBBox(), pad = 3 * unit;
  for (const [key, value] of Object.entries({x: box.x - pad, y: box.y - pad / 2, width: box.width + pad * 2, height: box.height + pad})) backing.setAttribute(key, value);
}
function alignmentKeyDown(event) {
  const e = annotationEditor, heading = NUMPAD_HEADINGS[event.code];
  if (heading === undefined || !event.altKey || event.ctrlKey || event.metaKey || event.shiftKey ||
      event.defaultPrevented || event.isComposing || event.target !== $('plan') || !e.initialized) return;
  // Consume only Alt+physical-numpad directions, even when Num Lock yields navigation keys.
  event.preventDefault(); event.stopImmediatePropagation();
  if (event.repeat || e.gesture || e.polygon.length || e.savingAll || e.saving.size ||
      (typeof drag !== 'undefined' && drag) || (typeof floorCoverings !== 'undefined' && floorCoverings.mode)) return;
  const normalize = angle => (angle % 360 + 360) % 360;
  const target = normalize(heading - planRotation);
  if (typeof markupActive === 'function' && markupActive()) {
    const draft = markupDraft();
    if (!draft?.data || draft.data.floor_key !== floor.key || !freshAnnotation(draft.data) || !markupEditable() || markupEditor.gesture || markupEditor.tool !== 'select') return;
    const data = draft.data, current = markupLinear(data) ? objectHeading({...data, shape_type: 'door'}) : data.rotation_deg;
    if (current === null) return;
    const delta = normalize(target - current + 180) - 180;
    if (Math.abs(delta) < .000001) return;
    markupChange(d => {
      if (markupLinear(d)) d.points_px = rotatedObjectPoints(d.points_px, delta);
      d.rotation_deg = normalize(d.rotation_deg + delta);
    });
    return;
  }
  const draft = activeAnnotation(), data = draft?.data;
  if (!data || data.floor_key !== floor.key || !freshAnnotation(data) || !['object', 'camera', 'aim_camera'].includes(e.mode)) return;
  if (draft.kind === 'furnishing' && !objectVisibilityControl(data).checked || draft.kind === 'camera' && !e.photoId) return;
  const current = draft.kind === 'camera' ? data.heading_deg : objectHeading(data);
  if (current === null) return;
  const delta = normalize(target - current + 180) - 180;
  if (Math.abs(delta) < .000001) return;
  rememberAnnotation(draft);
  if (draft.kind === 'camera') { data.heading_deg = target; e.mode = 'camera'; }
  else data.points_px = rotatedObjectPoints(data.points_px, delta);
  syncAnnotationUI();
}
function renderAnnotationOverlays() {
  if (!annotationEditor.initialized || !floor || !box) return;
  const layer = $('annotation-layer'); layer.replaceChildren();
  const e = annotationEditor, matrix = $('plan').getScreenCTM();
  const unit = matrix ? 1 / Math.hypot(matrix.a, matrix.b) : 1;
  const radius = 6 * unit;
  {
    // Open spaces overlay walls; door/window symbols and furnishings stay above both.
    const order = {wall: 0, wall_polygon: 0, open_space: 1, closet: 1.5, benchtop: 1.5};
    let selectedFootprint = null;
    for (const draft of editableObjects().sort((a, b) => (order[a.data.shape_type] ?? 2) - (order[b.data.shape_type] ?? 2))) {
      const d = draft.data, selected = e.activeKind === 'furnishing' && e.objectId === draft.id;
      if (!objectVisibilityControl(d).checked) continue;
      const hasAuctionRef = Boolean(d.auction_ref?.trim());
      const style = objectFootprintStyle(d.shape_type, hasAuctionRef);
      const group = annotationSvg('g', {'data-object-id': draft.id, 'data-shape-type': d.shape_type,
        'data-has-auction-ref': hasAuctionRef,
        'data-missing-reference-image': !usesArchitectureLayer(d) && !d.reference_image_id,
        'data-locked': String(isArchitecturalObject(d)), class: 'furnishing-mark' + (selected ? ' active-mark' : '')}, layer);
      if (isArchitecturalObject(d)) annotationSvg('title', {}, group).textContent = 'Locked · hold Ctrl to move or resize; drag without Ctrl to pan.';
      if (Object.hasOwn(FURNISHING_FOOTPRINT_LABELS, d.shape_type)) annotationSvg('title', {}, group).textContent = FURNISHING_FOOTPRINT_LABELS[d.shape_type];
      if (isOpening(d)) drawOpeningSymbol(d, group, unit, selected);
      else if (PLAN_SYMBOLS[d.shape_type]) drawPlanSymbol(d, group, selected);
      else annotationSvg('polygon', {points: d.points_px.map(p => p.join(',')).join(' '), ...style, 'stroke-width': selected ? 3 : 2, 'vector-effect': 'non-scaling-stroke'}, group);
      const center = d.points_px.reduce((a, p) => [a[0] + p[0] / d.points_px.length, a[1] + p[1] / d.points_px.length], [0, 0]);
      const opening = isOpening(d) ? openingGeometry(d) : null;
      const label = annotationSvg('text', {x: center[0] - (opening ? opening.n[0] * 30 * unit : 0), y: center[1] - (opening ? opening.n[1] * 30 * unit : 0), 'font-size': 13 * unit, fill: '#23163d', stroke: '#ffffff', 'stroke-width': 1.5 * unit, 'paint-order': 'stroke', 'text-anchor': 'middle', 'pointer-events': 'none'}, group);
      label.textContent = d.label;
      if (selected) selectedFootprint = {d, center};
      if (selected || $('show-object-fronts').checked) {
        const front = objectFront(draft);
        if (front.status === 'front') drawFrontArrow(layer, d, front, unit, selected);
      }
      if (selected && e.mode !== 'pan') d.points_px.forEach((p, index) => annotationSvg('circle', {cx: p[0], cy: p[1], r: radius, fill: '#ffffff', stroke: style.stroke, 'stroke-width': 2, 'vector-effect': 'non-scaling-stroke', 'data-vertex': index, 'data-object-id': draft.id}, group));
    }
    // Dimensions go above every object label.
    if (selectedFootprint) {
      const {d, center} = selectedFootprint, size = objectSizeMm(d);
      if (size) {
        const [a, b, , dd] = d.points_px;
        drawDimension(layer, a, b, center, formatMm(size.width), unit);
        drawDimension(layer, a, dd, center, formatMm(size.depth), unit);
      } else if (isOpening(d) && planMetric()) drawDimension(layer, d.points_px[0], d.points_px[1], null, formatMm(planDistanceMm(d.points_px[0], d.points_px[1])), unit);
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
    const wall = e.gesture?.shapeType === 'wall';
    const openSpace = e.gesture?.shapeType === 'open_space', style = objectFootprintStyle(e.gesture?.shapeType);
    if (PLAN_SYMBOLS[e.gesture?.shapeType]) {
      const preview = annotationSvg('g', {opacity: .7, 'pointer-events': 'none', class: 'symbol-preview'}, layer);
      drawPlanSymbol({shape_type: e.gesture.shapeType, points_px: points.slice(0, 4)}, preview);
    } else annotationSvg('polyline', {...style, points: points.map(p => p.join(',')).join(' '), fill: wall || openSpace ? style.fill : 'none', 'stroke-dasharray': '6 4', 'stroke-width': 2, 'vector-effect': 'non-scaling-stroke', 'pointer-events': 'none'}, layer);
  }
  if (e.measure) {
    const {start, end} = e.measure, mm = planDistanceMm(start, end);
    const group = annotationSvg('g', {class: 'tape-measure', 'pointer-events': 'none'}, layer);
    for (const q of [start, end]) annotationSvg('circle', {cx: q[0], cy: q[1], r: radius * .6, fill: '#c2410c', stroke: '#ffffff', 'stroke-width': 1.5, 'vector-effect': 'non-scaling-stroke'}, group);
    if (Math.hypot(end[0] - start[0], end[1] - start[1]) > .001)
      drawDimension(group, start, end, null, mm === null ? 'No metric scale for this floor' : formatMm(mm), unit, '#c2410c');
  }
  if (e.gesture?.type === 'opening' && e.hover) {
    const group = annotationSvg('g', {class: 'opening-preview', 'pointer-events': 'none', opacity: .7}, layer);
    drawOpeningSymbol({shape_type: e.gesture.shapeType, points_px: [[e.gesture.start.x, e.gesture.start.y], [e.hover.x, e.hover.y]], hinge_side: 'left', swing_side: 'in', door_leaves: 1}, group, unit);
  }
}

function photoIsIrrelevant(id) {
  return annotationEditor.photoRelevance.get(id)?.irrelevant === true;
}
function syncPhotoRelevanceButton(button, id) {
  const irrelevant = photoIsIrrelevant(id);
  button.textContent = irrelevant ? 'Mark relevant' : 'Mark irrelevant';
  button.title = irrelevant ? 'Include this photo in the remaining-to-place count' : 'Exclude this photo from the remaining-to-place count';
  button.setAttribute('aria-pressed', String(irrelevant));
  button.disabled = !id || annotationEditor.relevanceSaving.has(id);
}
async function togglePhotoRelevance(id) {
  const e = annotationEditor;
  if (!id || e.relevanceSaving.has(id)) return;
  const previous = e.photoRelevance.get(id);
  e.relevanceSaving.add(id); e.relevanceStatus = 'Saving photo relevance…'; syncAnnotationUI();
  try {
    const result = await post('/api/editor/photo-relevance', {
      image_id: id, irrelevant: !photoIsIrrelevant(id), expected_revision: previous?.revision || 0
    });
    e.photoRelevance.set(id, result.saved);
    e.relevanceStatus = `${id}: ${result.saved.irrelevant ? 'Marked irrelevant; excluded from remaining photos to place.' : 'Marked relevant; included when no camera is placed.'}`;
    if (result.warnings?.length) e.relevanceStatus += ' ' + result.warnings.join(' ');
  } catch (error) {
    e.relevanceStatus = 'Photo relevance not saved: ' + error.message;
  } finally {
    e.relevanceSaving.delete(id); syncAnnotationUI();
  }
}

function photoHasCamera(id) {
  const e = annotationEditor;
  const key = annotationKey('camera', id), record = e.records.get(key);
  return !!(e.drafts.has(key) ? e.drafts.get(key).data : record && !record.deleted ? record.data : null);
}
function remainingPhotoInventory() {
  const unique = [...new Map(state.photographs.map(p => [p.image_id, p])).values()];
  const floors = new Set((state.floors || [floor]).map(f => f.floor_id));
  const relevant = unique.filter(p => !photoIsIrrelevant(p.image_id) && !photoHasCamera(p.image_id));
  return {
    floor: relevant.filter(p => p.candidate_floor === floor.floor_id),
    outside: relevant.filter(p => !floors.has(p.candidate_floor)),
    irrelevant: unique.filter(p => photoIsIrrelevant(p.image_id))
  };
}
function countUnpositionedFloorPhotos() {
  return remainingPhotoInventory().floor.length;
}

function remainingPhotoGroups(photos) {
  const groups = new Map(), collections = state.photo_collections?.collections || [];
  for (const photo of photos) {
    const roomIds = [...new Set((photo.associations || []).map(a => a.room_id).filter(Boolean))].sort();
    const memberships = photo.collection_memberships || [];
    const spaceIds = new Set(memberships.flatMap(m => m.space_ids || []));
    const spaces = floor.entities.filter(r => r.entity_type === 'physical_space' &&
      (roomIds.includes(r.logical_room_id) || roomIds.includes(r.entity_id) || spaceIds.has(r.entity_id)));
    const roomLabels = roomIds.map(id => {
      const room = floor.entities.find(r => r.entity_id === id) || spaces.find(r => r.logical_room_id === id);
      const name = room && displayedRoomName(room);
      return id + (name ? ' · ' + name : '');
    });
    const collectionLabels = [...new Set(memberships.map(m =>
      collections.find(c => c.collection_id === m.collection_id)?.label || m.collection_id).filter(Boolean))].sort();
    const label = roomLabels.join(' / ') || collectionLabels.join(' / ') ||
      `${photo.candidate_floor || 'No floor'} · General / room unresolved`;
    const key = JSON.stringify([roomIds, roomIds.length ? [] : collectionLabels, roomIds.length || collectionLabels.length ? '' : photo.candidate_floor]);
    if (!groups.has(key)) groups.set(key, {key, label, photos: [], spaceIds: new Set()});
    const group = groups.get(key); group.photos.push(photo);
    for (const space of spaces) group.spaceIds.add(space.entity_id);
  }
  return [...groups.values()].sort((a, b) => a.label.localeCompare(b.label, undefined, {numeric: true}));
}
function openRemainingPhotos(group = '') {
  const e = annotationEditor;
  e.referenceView = 'remaining'; e.remainingScope = 'floor'; e.remainingGroup = group;
  $('remaining-scope').value = 'floor'; $('show-remaining-photos').checked = true;
  syncAnnotationUI();
}
function openRemainingPhoto(id, ids) {
  selectEditorPhoto(id);
  annotationEditor.photoQueue = ids;
  syncAnnotationUI();
}
function renderRemainingPhotos() {
  const e = annotationEditor, inventory = remainingPhotoInventory();
  const floorGroups = remainingPhotoGroups(inventory.floor);
  const layer = $('remaining-photos-layer'); layer.replaceChildren();
  if ($('show-remaining-photos').checked) {
    const unit = (floor.dimensions_px?.[0] || 1600) / 1600;
    for (const space of floor.entities.filter(r => r.entity_type === 'physical_space')) {
      const ids = new Set(floorGroups.filter(g => g.spaceIds.has(space.entity_id)).flatMap(g => g.photos.map(p => p.image_id)));
      if (!ids.size) continue;
      annotationSvg('path', {d: pathData(space.geometry_px), 'fill-rule': 'evenodd', class: 'remaining-room'}, layer);
      const polygons = space.geometry_px.type === 'Polygon' ? [space.geometry_px.coordinates] : space.geometry_px.coordinates;
      const point = polygons.map(roomLabelPosition).sort((a, b) => b.radius - a.radius)[0];
      if (!(point?.radius > 0)) continue;
      const badge = annotationSvg('g', {transform: `translate(${point.x} ${point.y}) scale(${unit})`}, layer);
      annotationSvg('title', {}, badge).textContent = `${space.entity_id}: ${ids.size} photos remaining in its associated room/collections; camera locations unresolved`;
      annotationSvg('rect', {x: -58, y: -23, width: 116, height: 46, rx: 12, class: 'remaining-badge'}, badge);
      annotationSvg('text', {'text-anchor': 'middle', y: 10, class: 'remaining-badge-text'}, badge).textContent = `${ids.size} left`;
    }
  }
  if (e.referenceView !== 'remaining') return;
  const groups = e.remainingScope === 'floor' ? floorGroups : remainingPhotoGroups(inventory[e.remainingScope]);
  if (!groups.some(g => g.key === e.remainingGroup)) e.remainingGroup = '';
  const photos = groups.filter(g => !e.remainingGroup || g.key === e.remainingGroup).flatMap(g => g.photos);
  const unmapped = new Set(floorGroups.filter(g => !g.spaceIds.size).flatMap(g => g.photos.map(p => p.image_id))).size;
  $('remaining-summary').textContent = `${floor.floor_id}: ${inventory.floor.length} remaining · ${unmapped} without a mapped room/space. Outside floor counts: ${inventory.outside.length} remaining. Marked irrelevant: ${inventory.irrelevant.length} across the project.`;
  // Keep controls, scroll position and focus stable during pointer moves or unrelated edits.
  const signature = JSON.stringify([floor.key, e.remainingScope, e.remainingGroup,
    groups.map(g => [g.key, g.label, [...g.spaceIds], g.photos.map(p => [p.image_id, p.missing_source])]), [...e.relevanceSaving]]);
  if (signature === e.remainingSignature) return;
  e.remainingSignature = signature;
  $('remaining-scope').value = e.remainingScope;
  const controls = $('remaining-groups'); controls.replaceChildren();
  for (const group of [{key: '', label: 'All', photos: inventory[e.remainingScope]}, ...groups]) {
    const button = document.createElement('button'); button.type = 'button';
    button.textContent = `${group.label} (${group.photos.length})`;
    button.setAttribute('aria-pressed', String(e.remainingGroup === group.key));
    button.onclick = () => { e.remainingGroup = group.key; syncAnnotationUI(); };
    controls.append(button);
  }
  const gallery = $('remaining-gallery'); gallery.replaceChildren();
  if (!photos.length) {
    const empty = document.createElement('p'); empty.className = 'muted';
    empty.textContent = e.remainingScope === 'irrelevant' ? 'No photographs marked irrelevant.' : 'No remaining photographs in this scope.';
    gallery.append(empty);
  }
  const ids = photos.map(p => p.image_id);
  for (const group of groups.filter(g => !e.remainingGroup || g.key === e.remainingGroup)) for (const photo of group.photos) {
    const figure = document.createElement('figure'); figure.dataset.imageId = photo.image_id;
    const open = document.createElement('button'); open.type = 'button'; open.className = 'remaining-open';
    open.title = 'Review ' + photo.image_id;
    const image = new Image(); image.loading = 'lazy'; image.src = url(photo.source_path); image.alt = photo.source_filename;
    open.append(image); open.onclick = () => openRemainingPhoto(photo.image_id, ids);
    const caption = document.createElement('figcaption');
    caption.textContent = `${photo.image_id}\n${group.label}\n${group.spaceIds.size ? 'Associated room/space on this plan' : 'No mapped room/space on this plan'}\n${photo.original_folder || ''}${photo.missing_source ? '\nSource image missing' : ''}`;
    const relevance = document.createElement('button'); relevance.type = 'button'; relevance.className = 'photo-relevance';
    syncPhotoRelevanceButton(relevance, photo.image_id);
    relevance.onclick = () => togglePhotoRelevance(photo.image_id);
    figure.append(open, caption, relevance); gallery.append(figure);
  }
}

function syncAnnotationUI() {
  if (typeof syncMarkupUI === 'function') syncMarkupUI();
  const e = annotationEditor;
  if (!e.initialized) return;
  if (typeof syncPhotoAssignmentControls === 'function') syncPhotoAssignmentControls();
  syncPhotoRelevanceButton($('photo-relevance'), e.photoId);
  $('photo-relevance-status').textContent = e.relevanceStatus;
  if (floor) {
    const count = countUnpositionedFloorPhotos();
    $('unpositioned-photo-count').textContent = `${count} ${count === 1 ? 'photo' : 'photos'} without camera position`;
    renderRemainingPhotos();
  }
  const draft = activeAnnotation(), d = draft?.data;
  const opened = e.referenceView === 'photo';
  document.body.dataset.annotationEditor = opened ? 'open' : 'closed';
  $('reference-photo').setAttribute('aria-pressed', String(opened));
  const indexed = e.referenceView === 'objects';
  $('reference-thumbnails').setAttribute('aria-pressed', String(e.referenceView === 'thumbnails'));
  $('reference-objects').setAttribute('aria-pressed', String(indexed));
  $('reference-remaining').setAttribute('aria-pressed', String(e.referenceView === 'remaining'));
  $('remaining-photos-panel').hidden = e.referenceView !== 'remaining';
  $('gallery-panel').hidden = e.referenceView !== 'thumbnails';
  $('thumbnail-size-controls').hidden = !['thumbnails', 'remaining'].includes(e.referenceView);
  $('object-index-panel').hidden = !indexed;
  if (indexed) renderObjectIndex();
  $('annotation-empty').hidden = !!(e.photoId || e.objectId || e.mode.startsWith('draw'));
  document.body.dataset.annotationMode = e.mode;
  for (const [id, mode] of [['camera-place', 'place_camera'], ['camera-aim', 'aim_camera'], ...Object.entries(DRAW_TOOLS).map(([id, type]) => [id, 'draw_' + type]), ['editor-pan', 'pan'], ['measure-tape', 'measure']]) {
    $(id).setAttribute('aria-pressed', String(e.mode === mode));
  }
  $('annotation-editor').hidden = !opened;
  $('selected-photo-wrap').hidden = !e.photoId;
  $('photo-navigation').hidden = !e.photoId;
  $('annotation-queue').hidden = !e.photoId;
  $('camera-controls').hidden = e.activeKind !== 'camera';
  const objectSelected = e.activeKind === 'furnishing';
  $('annotation-selection-row').hidden = !e.photoId && !objectSelected;
  $('object-name-controls').hidden = !objectSelected;
  $('object-controls').hidden = !objectSelected;
  $('object-link-controls').hidden = !objectSelected;
  $('object-photo-links').hidden = !objectSelected;
  $('object-identity').hidden = !objectSelected;
  const publicId = objectSelected ? publicObjectId(draft?.id, d) : '';
  $('object-public-id').value = objectSelected ? publicId || 'Assigned on first save' : '';
  $('object-id-copy').disabled = !publicId;
  const linkedPhoto = objectSelected && linkedObjectPhoto(d);
  $('object-open-photo').disabled = !linkedPhoto;
  $('object-open-photo').title = linkedPhoto ? 'Open linked photo: ' + linkedPhoto : 'No linked photograph available';
  $('object-notes-reference').hidden = !objectSelected;
  const importingReference = objectSelected && e.referenceImports.has(draft?.id);
  const referenceId = objectSelected && d?.reference_image_id;
  $('object-reference-image').hidden = !referenceId;
  if (referenceId) {
    const src = objectReferenceUrl(referenceId, true);
    if ($('object-reference-image').getAttribute('src') !== src) $('object-reference-image').src = src;
  } else $('object-reference-image').removeAttribute('src');
  $('object-reference-empty').hidden = !!referenceId;
  $('object-reference-preview').disabled = !d || (importingReference && !referenceId);
  $('object-reference-preview').setAttribute('aria-label', referenceId ? 'Enlarge object reference image' : 'Paste an object reference image here');
  $('object-reference-paste-target').disabled = !objectSelected || !d || importingReference;
  $('object-reference-remove').disabled = !referenceId || importingReference;
  $('object-reference-status').textContent = importingReference ? 'Importing image…' : e.referenceErrors.get(draft?.id) || '';
  $('photo-notes-field').hidden = objectSelected;
  $('annotation-details-title').textContent = objectSelected ? 'Object confidence and attribution' : 'Photo notes and confidence';
  for (const [id, property, kind] of [['object-notes', 'notes', 'furnishing'], ['annotation-notes', 'notes', 'camera'], ['object-auction-ref', 'auction_ref', 'furnishing']]) {
    const field = $(id), selected = draft?.kind === kind && !!d;
    const key = selected ? annotationKey(kind, draft.id) : '';
    field.disabled = !selected;
    if (document.activeElement !== field || field.dataset.annotationKey !== key) field.value = selected ? d[property] || '' : '';
    field.dataset.annotationKey = key;
  }
  $('camera-place').disabled = !e.photoId;
  $('camera-aim').disabled = !(e.photoId && annotationDraft('camera', e.photoId).data?.floor_key === floor.key);
  $('finish-object').disabled = e.polygon.length < 3;
  const activeSaving = draft && e.saving.has(annotationKey(draft.kind, draft.id));
  $('annotation-save').disabled = !draft || !d || activeSaving || e.savingAll || importingReference;
  $('annotation-save-next').disabled = !d || e.activeKind !== 'camera' || activeSaving || e.savingAll;
  $('annotation-undo').disabled = !draft?.undo.length;
  $('object-duplicate').disabled = !canDuplicateEditorObject(draft);
  $('annotation-remove').disabled = !draft?.revision || !draft.baseline || activeSaving || e.savingAll;
  $('annotation-reload').disabled = e.savingAll || e.saving.size > 0;
  $('annotation-restore').disabled = e.savingAll || e.saving.size > 0;
  $('annotation-next').disabled = !e.photoId || e.photoQueue.indexOf(e.photoId) >= e.photoQueue.length - 1;
  $('annotation-previous').disabled = e.photoQueue.indexOf(e.photoId) <= 0;
  $('annotation-queue').textContent = e.photoId ? `${e.photoQueue.indexOf(e.photoId) + 1} / ${e.photoQueue.length}` : '';
  $('annotation-link-photo').disabled = !d || !e.photoId;
  $('annotation-unlink-photo').disabled = !d?.photo_ids?.includes(e.photoId);
  const dirty = [...e.drafts.values()].filter(annotationDirty).length;
  $('annotation-drafts').textContent = dirty ? `${dirty} unsaved ${dirty === 1 ? 'draft' : 'drafts'}` : '';
  syncSaveAllAnnotationsUI();
  if (draft) {
    const outdated = d && !freshAnnotation(d);
    $('annotation-status').textContent = outdated ? 'Reference image changed. Re-place/redraw against the current plan before saving.' :
      annotationDirty(draft) ? 'Unsaved changes' : draft.revision ? `Saved · revision ${draft.revision}${d ? '' : ' · removed (history retained)'}` : 'No saved placement yet';
    $('annotation-confidence').value = d?.confidence || 'possible';
    if (document.activeElement !== $('annotation-author')) $('annotation-author').value = d?.annotator || '';
  } else $('annotation-status').textContent = 'Select a photograph or draw an object.';
  if (e.activeKind === 'camera') {
    $('camera-description').textContent = d ? `${d.frame?.floor_id || state.floors.find(f => f.key === d.floor_key)?.floor_id} · (${d.x_px.toFixed(1)}, ${d.y_px.toFixed(1)}) px · plan heading ${d.heading_deg.toFixed(1)}° clockwise from top` : '';
    $('camera-fov').value = d?.fov_deg || 60;
    $('camera-fov-value').textContent = (d?.fov_deg || 60).toFixed(0) + '° · illustrative';
    $('camera-length').value = d?.cone_length_px || 240;
    $('camera-view-placement').disabled = !d;
    const select = $('camera-space'); select.replaceChildren(new Option('Unresolved / outside mapped spaces', ''));
    const sourceFloor = state.floors.find(f => f.key === d?.floor_key);
    const cameraFloor = viewedFloor(sourceFloor) || floor;
    for (const space of cameraFloor.entities.filter(r => r.entity_type === 'physical_space')) select.append(new Option(space.entity_id, space.entity_id));
    if (d?.camera_space_id && ![...select.options].some(option => option.value === d.camera_space_id)) {
      select.append(new Option(d.camera_space_id+' · other plan layer', d.camera_space_id));
    }
    select.value = d?.camera_space_id || '';
  }
  if (e.activeKind === 'furnishing') {
    $('object-type').textContent = 'Type: ' + ({...PLAN_SYMBOLS, wall: 'Wall', wall_polygon: 'Wall polygon', open_space: 'Open space', rectangle: 'Furnishing rectangle', polygon: 'Furnishing polygon', door: 'Door', window: 'Window'}[d?.shape_type] || 'Not placed') + (isArchitecturalObject(d) ? ' · Locked' : '');
    if (document.activeElement !== $('object-name')) $('object-name').value = d?.label || '';
    $('object-photo-links').textContent = d?.photo_ids?.length ? 'Supporting photographs: ' + d.photo_ids.join('; ') : 'No supporting photographs linked yet.';
  }
  const convertible = e.activeKind === 'furnishing' && CONVERTIBLE_FOOTPRINTS.has(d?.shape_type);
  $('object-type').hidden = convertible;
  $('object-footprint-type-field').hidden = !convertible;
  $('object-footprint-type').value = convertible ? d.shape_type : 'rectangle';
  $('object-footprint-type').disabled = !convertible || !canDuplicateEditorObject(draft);
  const polygonConversion = objectSelected && POLYGON_CONVERSION[d?.shape_type];
  $('object-convert-polygon').hidden = !polygonConversion;
  $('object-convert-polygon').disabled = !polygonConversion || !canDuplicateEditorObject(draft);
  if (polygonConversion) $('object-convert-polygon').textContent =
    polygonConversion === 'wall_polygon' ? 'Convert to wall' : 'Convert to furnishing polygon';
  for (const [id, property, available] of [
    ['benchtop-upper', 'upper_cupboards', d?.shape_type === 'benchtop'],
    ['on-benchtop', 'on_benchtop', BENCHTOP_ITEM_TYPES.has(d?.shape_type)]
  ]) {
    $(id + '-field').hidden = !objectSelected || !available;
    $(id).checked = !!d?.[property];
    $(id).disabled = !available || !canDuplicateEditorObject(draft);
  }
  const size = objectSelected ? objectSizeMm(d) : null;
  $('object-size-controls').hidden = !objectSelected || !hasRectangleFootprint(d);
  for (const [id, value] of [['object-width-mm', size?.width], ['object-depth-mm', size?.depth]]) {
    $(id).disabled = !size || !canDuplicateEditorObject(draft);
    if (document.activeElement !== $(id)) $(id).value = size ? Math.round(value) : '';
  }
  $('object-turn').disabled = !hasRectangleFootprint(d) || !canDuplicateEditorObject(draft);
  const metric = planMetric();
  $('object-size-basis').textContent = !hasRectangleFootprint(d) ? '' : metric ?
    `Scale: ${metric.basis} · ${planDistanceMm([0, 0], [1, 0], metric).toFixed(1)} mm per plan pixel` : 'No metric scale for this floor';
  const front = objectSelected ? objectFront(draft) : null;
  $('object-front').hidden = !objectSelected || isArchitecturalObject(d) || d?.shape_type === 'open_space';
  $('object-front').textContent = !front ? '' : front.status === 'front' ? `3D style: ${front.style} · blue arrow = the way it faces in 3D` :
    front.status === 'none' ? `3D style: ${front.style} · no front in 3D` : 'Not in the 3D build: no display role';
  syncMeasureReadout();
  $('opening-controls').hidden = e.activeKind !== 'furnishing' || !isOpening(d);
  $('door-controls').hidden = d?.shape_type !== 'door';
  if (isOpening(d)) {
    const width = openingGeometry(d).width;
    if (document.activeElement !== $('opening-width')) $('opening-width').value = width.toFixed(1);
    $('opening-description').textContent = d.shape_type === 'window' ? '' :
      `${d.door_leaves === 2 ? 'Double door · outer hinges' : 'Single door · hinge ' + (d.hinge_side === 'right' ? 'right (B)' : 'left (A)')} · swing ${d.swing_side === 'out' ? 'Out' : 'In'}`;
    if (d.shape_type === 'door') { $('door-leaves').value = d.door_leaves || 1; $('door-flip-hinge').disabled = d.door_leaves === 2; }
  }
  renderObjectPicker();
  $('camera-space').disabled = e.activeKind !== 'camera' || !d;
  $('annotation-help').textContent = e.mode === 'place_camera' ? 'Click the camera position anywhere on the plan. This is independent of the photograph’s room folder.' :
    e.mode === 'aim_camera' ? 'Click a landmark to aim, or use left/right arrows to rotate. Shift+left/right adjusts the view cone; Shift+up/down adjusts display length. W/A/S/D nudges the camera.' :
    PLAN_SYMBOLS[e.mode.slice(5)] && e.mode.startsWith('draw_') ? `Drag opposite corners of the ${PLAN_SYMBOLS[e.mode.slice(5)].toLowerCase()} footprint. Resize with corner handles; use left/right arrows to rotate.` :
    e.mode === 'draw_rectangle' ? 'Drag opposite corners of a furnishing footprint.' :
    e.mode === 'draw_wall' ? 'Drag opposite corners of a wall rectangle. Resize with corner handles; use left/right arrows to rotate.' :
    e.mode === 'draw_open_space' ? 'Drag opposite corners of an open passage or clear space. The pale dashed rectangle marks an opening over the source plan; link supporting photos and save.' :
    e.mode === 'draw_door' ? 'Drag along the closed door opening from A to B. Resize, rotate and flip its swing after placement.' :
    e.mode === 'draw_window' ? 'Drag from A to B along the window opening. Endpoints resize the span.' :
    e.mode === 'draw_polygon' ? 'Click footprint corners; Enter or Finish polygon closes it. Escape cancels.' :
    e.activeKind ? 'Focus the plan: Alt+Numpad 1–9 (except 5) aligns to screen directions. ←/→ rotate 5°. ' + (e.activeKind === 'camera' ? 'Shift+←/→ adjusts the view cone; Shift+↑/↓ adjusts display length. ' : 'Shift+←/→ rotates 1°. ') + 'W/A/S/D move 2 px (Shift: 10 px). Enter saves; Delete removes saved annotation; Escape cancels the current gesture. ' + (isArchitecturalObject(d) ? 'Locked: hold Ctrl throughout a drag to move or resize. Drag without Ctrl to pan.' : 'Drag points to adjust.') : 'Choose a photograph to place its camera, or draw a furnishing footprint.';
  for (const figure of $('gallery').querySelectorAll('figure[data-image-id]')) {
    const p = annotationDraft('camera', figure.dataset.imageId), button = figure.querySelector('.annotate-photo');
    figure.classList.toggle('selected-photo', e.photoId === p.id);
    const relevanceButton = figure.querySelector('.photo-relevance');
    if (relevanceButton) syncPhotoRelevanceButton(relevanceButton, p.id);
    if (button) setReviewAction(button, annotationDirty(p) ? 'Unsaved camera draft' : p.data ? 'Edit saved camera' : 'Place camera', p.data ? 'camera edit' : 'camera');
  }
  renderAnnotationOverlays();
}

function fitSelectedPhoto() {
  const image = $('selected-photo'), viewport = image.parentElement;
  if (!image.naturalWidth || !viewport.clientWidth) return;
  // Use the space inside the symmetric border before scrollbars take up space.
  const width = viewport.offsetWidth - 2 * viewport.clientLeft;
  const height = viewport.offsetHeight - 2 * viewport.clientTop;
  const fit = Math.min((width - 2) / image.naturalWidth, (height - 2) / image.naturalHeight);
  image.style.width = Math.max(1, image.naturalWidth * fit * Number($('photo-zoom').value) / 100) + 'px';
}
function selectEditorPhoto(id, scroll = true, keepQueue = false) {
  const photo = state.photographs.find(p => p.image_id === id);
  if (!photo) return;
  const e = annotationEditor;
  if (!keepQueue) e.photoQueue = e.visiblePhotos.includes(id) ? [...e.visiblePhotos] : state.photographs.filter(p => p.original_folder === photo.original_folder).map(p => p.image_id).sort();
  e.referenceView = 'photo';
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
  if (scroll && matchMedia('(max-width:900px)').matches) $('reference-panel').scrollIntoView({block: 'start', behavior: 'instant'});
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
    const relevance = document.createElement('button'); relevance.type = 'button'; relevance.className = 'photo-relevance';
    relevance.onclick = () => togglePhotoRelevance(photo.image_id); figure.append(relevance);
  });
  syncAnnotationUI();
}
function annotationFloorChanged() {
  const e = annotationEditor;
  if (!e.initialized) return;
  if (e.lastFloor !== floor.key) {
    markupFloorChanged();
    e.lastFloor = floor.key; e.gesture = null; e.polygon = []; e.measure = null;
    if (e.mode !== 'measure') e.mode = e.photoId ? 'camera' : 'select';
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
function selectEditorObject(id, referenceView = annotationEditor.referenceView) {
  if (!id) return;
  annotationEditor.referenceView = referenceView;
  annotationEditor.objectId = id; annotationEditor.activeKind = 'furnishing'; annotationEditor.mode = 'object';
  annotationEditor.polygon = [];
  objectVisibilityControl(activeAnnotation()?.data).checked = true;
  $('annotation-history').replaceChildren(new Option('Choose saved revision', ''));
  syncAnnotationUI();
  if (referenceView === 'objects') revealSelectedObjectIndex();
}
function revealSelectedObjectIndex() {
  const draft = activeAnnotation();
  if (draft?.kind !== 'furnishing' || !draft.data || usesArchitectureLayer(draft.data)) return;
  if (!filteredObjectIndexRows().some(row => row.id === draft.id)) {
    $('object-index-search').value = ''; renderObjectIndex();
  }
  const row = [...$('object-index-body').children].find(row => row.dataset.objectId === draft.id);
  row?.scrollIntoView({block: 'nearest', inline: 'nearest', behavior: 'instant'});
}
function nextObjectName(prefix) {
  const names = new Set(editableObjects().map(d => d.data.label.toLowerCase()));
  let index = 1, label;
  do {
    const suffix = '_' + String(index++).padStart(2, '0');
    label = prefix.slice(0, 100 - suffix.length) + suffix;
  } while (names.has(label.toLowerCase()));
  return label;
}
function newEditorObject(points, shapeType) {
  const e = annotationEditor;
  e.referenceView = 'photo';
  const prefix = PLAN_SYMBOLS[shapeType] || ({door: 'Door', window: 'Window', wall: 'Wall', open_space: 'OpenSpace'}[shapeType]) || 'Sofa';
  const id = 'OBJ-' + crypto.randomUUID().replaceAll('-', '').slice(0, 12).toUpperCase();
  const draft = annotationDraft('furnishing', id); rememberAnnotation(draft);
  draft.data = {...annotationFrame(), label: nextObjectName(prefix), points_px: points,
    shape_type: shapeType, photo_ids: e.photoId ? [e.photoId] : [], confidence: 'possible', notes: '', annotator: ''};
  if (shapeType === 'door') Object.assign(draft.data, {hinge_side: 'left', swing_side: 'in', door_leaves: 1});
  objectVisibilityControl(draft.data).checked = true;
  e.objectId = id; e.activeKind = 'furnishing'; e.mode = 'object'; e.polygon = []; e.hover = null;
  $('annotation-history').replaceChildren(new Option('Choose saved revision', ''));
  syncAnnotationUI();
}
function canDuplicateEditorObject(draft = activeAnnotation()) {
  const e = annotationEditor;
  return e.initialized && draft?.kind === 'furnishing' && !!draft.data && draft.data.floor_key === floor.key &&
    freshAnnotation(draft.data) && e.mode === 'object' && !e.gesture && !e.polygon.length && !e.savingAll && !e.saving.size;
}
function convertFootprintType(type) {
  const draft = activeAnnotation();
  if (!canDuplicateEditorObject(draft) || !type) return;
  const previous = draft.data.shape_type;
  const polygonConversion = POLYGON_CONVERSION[previous] === type;
  if (previous === type || (!polygonConversion &&
      !(CONVERTIBLE_FOOTPRINTS.has(previous) && CONVERTIBLE_FOOTPRINTS.has(type)))) return;
  rememberAnnotation(draft);
  draft.data.shape_type = type;
  delete draft.data.upper_cupboards;
  if (!BENCHTOP_ITEM_TYPES.has(type)) delete draft.data.on_benchtop;
  if (polygonConversion) objectVisibilityControl(draft.data).checked = true;
  syncAnnotationUI();
}
function duplicateEditorObject() {
  const source = activeAnnotation();
  if (!canDuplicateEditorObject(source)) return;
  const data = cloneAnnotation(source.data);
  delete data.object_id; // A duplicate gets its own permanent ID on its first save.
  const label = nextObjectName(data.label.trim().replace(/_\d+$/, '') || 'Object');
  const id = 'OBJ-' + crypto.randomUUID().replaceAll('-', '').slice(0, 12).toUpperCase();
  const draft = annotationDraft('furnishing', id); rememberAnnotation(draft);
  draft.data = {...data, feature_id: id, label, points_px: data.points_px.map(([x, y]) => [x + 20, y + 20])};
  annotationEditor.hover = null;
  selectEditorObject(id);
  $('plan').focus({preventScroll: true});
}
function finishEditorPolygon() {
  if (annotationEditor.polygon.length >= 3) newEditorObject(cloneAnnotation(annotationEditor.polygon), 'polygon');
}
function previousEditorPhoto() {
  const e = annotationEditor, index = e.photoQueue.indexOf(e.photoId);
  if (index > 0) selectEditorPhoto(e.photoQueue[index - 1], false, true);
}
function nextEditorPhoto() {
  const e = annotationEditor, index = e.photoQueue.indexOf(e.photoId);
  const id = e.photoQueue[index < 0 ? 0 : index + 1];
  if (id) selectEditorPhoto(id, false, true); else $('annotation-status').textContent = 'Saved · end of the current photo queue.';
}
async function saveEditorAnnotation(next = false) {
  if (annotationEditor.savingAll) return false;
  const draft = activeAnnotation();
  if (annotationEditor.referenceImports.has(draft?.id)) return false;
  if (!draft?.data) { $('annotation-status').textContent = 'Place the camera or draw an object first.'; return; }
  const key = annotationKey(draft.kind, draft.id);
  if (annotationEditor.saving.has(key)) return;
  $('annotation-status').textContent = 'Saving to project database…';
  let succeeded = false;
  try {
    const result = await commitEditorDraft(draft); succeeded = true;
    syncAnnotationUI();
    if (result.warnings.length) $('annotation-status').textContent += ' · ' + result.warnings.join(' ');
    if (next && annotationEditor.photoId === draft.id && !annotationDirty(draft)) nextEditorPhoto();
  } catch (error) { $('annotation-status').textContent = 'Not saved: ' + error.message; }
  finally {
    const status = $('annotation-status').textContent;
    syncAnnotationUI(); $('annotation-status').textContent = status;
  }
  return succeeded;
}

async function commitEditorDraft(draft, queued = null) {
  const e = annotationEditor, key = annotationKey(draft.kind, draft.id);
  if (e.saving.has(key)) throw Error('This annotation is already being saved.');
  const data = cloneAnnotation(queued ? queued.data : draft.data);
  const signature = annotationSignature(data), revision = queued ? queued.revision : draft.revision;
  if (data) data.frame_sha256 = data.frame?.trace_sha256 || data.frame_sha256;
  e.saving.add(key); syncAnnotationUI();
  try {
    const result = await post(data ? '/api/editor/save' : '/api/editor/delete', {
      kind: draft.kind, annotation_id: draft.id, expected_revision: revision, ...(data ? {data} : {})
    });
    e.records.set(key, result.saved); draft.revision = result.saved.revision;
    const savedData = result.saved.deleted ? null : result.saved.data;
    if (annotationSignature(draft.data) === signature) { draft.data = cloneAnnotation(savedData); draft.undo = []; }
    else if (draft.kind === 'furnishing' && draft.data && savedData?.object_id) draft.data.object_id = savedData.object_id;
    draft.baseline = cloneAnnotation(savedData);
    return result;
  } finally { e.saving.delete(key); syncAnnotationUI(); }
}

async function saveAllEditorAnnotations() {
  const e = annotationEditor;
  if (e.savingAll || e.saving.size || e.gesture || e.polygon.length || e.referenceImports.size || (typeof markupEditor !== 'undefined' && markupEditor.gesture)) return;
  // Capture the whole queue now. Edits/new annotations made during saving remain drafts.
  const queue = [...e.drafts.values()].filter(annotationDirty).map(draft => ({
    draft, data: cloneAnnotation(draft.data), revision: draft.revision,
    label: draft.kind === 'camera' ? draft.id : draft.data?.label || draft.baseline?.label || draft.id,
    floor: draft.data?.floor_key || draft.baseline?.floor_key || ''
  }));
  if (!queue.length) return;
  e.savingAll = true; e.saveAllErrors = [];
  let saved = 0;
  try {
    for (const [index, item] of queue.entries()) {
      e.saveAllStatus = `Saving annotation ${index + 1} of ${queue.length}…`; syncAnnotationUI();
      try {
        const result = await commitEditorDraft(item.draft, item); saved++;
        for (const warning of result.warnings || []) e.saveAllErrors.push(`${item.label} (${item.floor}): saved, ${warning}`);
      } catch (error) { e.saveAllErrors.push(`${item.label} (${item.floor}): not saved — ${error.message}`); }
    }
  } finally {
    e.savingAll = false;
    const remaining = [...e.drafts.values()].filter(annotationDirty).length;
    e.saveAllStatus = `Saved ${saved} of ${queue.length} annotations. ${remaining ? remaining + ' unsaved ' + (remaining === 1 ? 'draft remains' : 'drafts remain') + '.' : 'All drafts saved.'}`;
    syncAnnotationUI();
  }
  return {saved, total: queue.length};
}
async function removeEditorAnnotation() {
  if (annotationEditor.savingAll) return;
  const draft = activeAnnotation(); if (!draft?.revision || !draft.baseline) return;
  const key = annotationKey(draft.kind, draft.id);
  if (annotationEditor.saving.has(key)) return;
  annotationEditor.saving.add(key); syncAnnotationUI(); $('annotation-status').textContent = 'Removing from project database…';
  let failure;
  try {
    const result = await post('/api/editor/delete', {kind: draft.kind, annotation_id: draft.id, expected_revision: draft.revision});
    rememberAnnotation(draft); draft.data = null; draft.baseline = null; draft.revision = result.saved.revision;
    annotationEditor.records.set(key, result.saved);
  } catch (error) { failure = 'Not removed: ' + error.message; }
  finally {
    annotationEditor.saving.delete(key); syncAnnotationUI();
    if (failure) $('annotation-status').textContent = failure;
  }
}
async function loadEditorHistory() {
  const draft = activeAnnotation(); if (!draft) return;
  const key = annotationKey(draft.kind, draft.id);
  $('annotation-history').replaceChildren(new Option('Choose saved revision', ''));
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
  if (annotationEditor.savingAll || annotationEditor.saving.size) return;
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

function syncMeasureReadout() {
  const e = annotationEditor, readout = $('measure-readout');
  readout.hidden = e.mode !== 'measure';
  if (readout.hidden) return;
  const metric = planMetric();
  if (!metric) { readout.textContent = 'Tape measure · no metric scale for this floor'; return; }
  const mm = e.measure ? planDistanceMm(e.measure.start, e.measure.end, metric) : null;
  readout.textContent = (e.measure ? formatMm(mm) + (e.measure.done ? '' : ' · click the second point') : 'Tape measure · click two points') + ' · scale: ' + metric.basis;
}
function measurePoint(event) {
  const p = svgPoint(event), start = annotationEditor.measure?.start;
  if (!event.shiftKey || !start) return [p.x, p.y];
  // Shift keeps the tape level or plumb on screen, whatever the plan rotation.
  const screen = new DOMPoint(p.x - start[0], p.y - start[1]).matrixTransform(new DOMMatrix().rotate(planRotation));
  const v = planSourceVector(Math.abs(screen.x) >= Math.abs(screen.y) ? screen.x : 0, Math.abs(screen.x) >= Math.abs(screen.y) ? 0 : screen.y);
  return [start[0] + v.x, start[1] + v.y];
}
function annotationPointerDown(event) {
  const e = annotationEditor;
  if (event.button !== 0 || !e.initialized) return;
  if ($('floor-image').dataset.loadedFloor !== floor.key) return;
  const point = svgPoint(event), camera = event.target.closest('[data-camera-id]'), object = event.target.closest('[data-object-id]');
  const drawingType = e.mode.startsWith('draw_') ? e.mode.slice(5) : null;
  let handled = true;
  if (e.mode === 'measure') {
    if (e.measure && !e.measure.done) { e.measure.end = measurePoint(event); e.measure.done = true; }
    else {
      const q = [point.x, point.y];
      e.measure = {start: q, end: q, done: false};
      e.gesture = {type: 'measure', pointerId: event.pointerId, client: [event.clientX, event.clientY]};
    }
  } else if (e.mode === 'place_camera' && e.photoId) {
    const draft = annotationDraft('camera', e.photoId); rememberAnnotation(draft);
    draft.data = {...annotationFrame(), image_id: e.photoId, x_px: point.x, y_px: point.y, heading_deg: draft.data?.heading_deg || 0,
      fov_deg: draft.data?.fov_deg || 60, cone_length_px: draft.data?.cone_length_px || 240,
      camera_space_id: null, confidence: draft.data?.confidence || 'possible', notes: draft.data?.notes || '', annotator: draft.data?.annotator || ''};
    e.activeKind = 'camera'; e.mode = 'aim_camera'; e.gesture = {type: 'placed', pointerId: event.pointerId};
  } else if (e.mode === 'aim_camera' && activeAnnotation()?.data?.floor_key === floor.key) {
    const draft = activeAnnotation(); rememberAnnotation(draft);
    draft.data.heading_deg = (Math.atan2(point.x - draft.data.x_px, -(point.y - draft.data.y_px)) * 180 / Math.PI + 360) % 360;
    e.mode = 'camera'; e.gesture = {type: 'aimed', pointerId: event.pointerId};
  } else if (RECTANGLE_TYPES.has(drawingType)) {
    e.gesture = {type: 'rectangle', shapeType: drawingType, pointerId: event.pointerId, start: point}; e.hover = point;
  } else if (e.mode === 'draw_door' || e.mode === 'draw_window') {
    e.gesture = {type: 'opening', shapeType: e.mode === 'draw_door' ? 'door' : 'window', pointerId: event.pointerId, start: point}; e.hover = point;
  } else if (e.mode === 'draw_polygon') {
    e.polygon.push([point.x, point.y]); e.hover = point;
    e.gesture = {type: 'polygon', pointerId: event.pointerId};
  } else if (camera && e.mode !== 'pan') {
    const referenceView = e.referenceView;
    selectEditorPhoto(camera.dataset.cameraId, false, camera.dataset.cameraId === e.photoId);
    e.referenceView = referenceView;
    const draft = activeAnnotation(); rememberAnnotation(draft);
    e.gesture = {type: 'camera', pointerId: event.pointerId, draft, original: cloneAnnotation(draft.data), start: point};
  } else if (object && e.mode !== 'pan') {
    selectEditorObject(object.dataset.objectId, e.referenceView);
    const draft = activeAnnotation();
    if (isArchitecturalObject(draft.data) && !event.ctrlKey) {
      // Leave the event for the plan's ordinary pan handler; selection stays available.
      $('plan').focus({preventScroll: true}); return;
    }
    rememberAnnotation(draft);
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
  if (e.mode === 'measure' && e.measure && !e.measure.done && (!gesture || gesture.type === 'measure')) {
    e.measure.end = measurePoint(event); renderAnnotationOverlays(); syncMeasureReadout();
    if (gesture) event.stopImmediatePropagation();
    return;
  }
  if (!gesture || gesture.pointerId !== event.pointerId) return;
  if (gesture.type === 'object' && isArchitecturalObject(gesture.draft.data) && !event.ctrlKey) {
    annotationPointerUp(event, true); return;
  }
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
    else if (RECTANGLE_TYPES.has(d.shape_type)) {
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
  if (gesture.type === 'object' && isArchitecturalObject(gesture.draft.data) && !event.ctrlKey) cancel = true;
  event.stopImmediatePropagation(); e.gesture = null;
  if (gesture.type === 'measure' && e.measure) {
    // A drag finishes the tape; a click waits for the second point.
    if (Math.hypot(event.clientX - gesture.client[0], event.clientY - gesture.client[1]) >= 4) { e.measure.end = measurePoint(event); e.measure.done = true; }
    else if (cancel) e.measure = null;
  }
  if (cancel && gesture.draft) gesture.draft.data = cloneAnnotation(gesture.original);
  if (!cancel && gesture.type === 'rectangle') {
    const a = gesture.start, b = svgPoint(event);
    if (Math.abs(a.x - b.x) >= 2 && Math.abs(a.y - b.y) >= 2) {
      newEditorObject([[a.x, a.y], [b.x, a.y], [b.x, b.y], [a.x, b.y]], gesture.shapeType);
      if (gesture.shapeType === 'rectangle' || gesture.shapeType === 'open_space') {
        $('object-name').focus({preventScroll: true});
        $('object-name').select();
      }
    }
  }
  if (!cancel && gesture.type === 'opening') {
    const a = gesture.start, b = svgPoint(event);
    if (Math.hypot(a.x - b.x, a.y - b.y) >= 2) newEditorObject([[a.x, a.y], [b.x, b.y]], gesture.shapeType);
  }
  if ($('plan').hasPointerCapture(event.pointerId)) $('plan').releasePointerCapture(event.pointerId);
  syncAnnotationUI();
}
function syncSaveAllAnnotationsUI() {
  const e = annotationEditor;
  const dirty = [...e.drafts.values()].filter(annotationDirty).length;
  for (const id of ['annotation-save-all', 'annotation-save-all-editor']) {
    const button = $(id); if (!button) continue;
    button.disabled = !dirty || e.savingAll || e.saving.size > 0 || !!e.gesture || e.polygon.length > 0 || e.referenceImports.size > 0 || (typeof markupEditor !== 'undefined' && !!markupEditor.gesture);
    const label = e.savingAll ? 'Saving all…' : `Save all annotations${dirty ? ' (' + dirty + ')' : ''}`;
    setReviewAction(button, label, 'save copy');
    if (dirty) button.dataset.count = String(dirty); else delete button.dataset.count;
  }
  $('annotation-save-all-status').textContent = e.saveAllStatus || '';
  const failures = $('annotation-save-all-errors'); failures.replaceChildren();
  for (const message of e.saveAllErrors || []) { const item = document.createElement('li'); item.textContent = message; failures.append(item); }
  failures.hidden = !(e.saveAllErrors?.length);
  if (e.savingAll) for (const id of ['annotation-save','annotation-save-next','annotation-remove','annotation-reload','annotation-restore']) if ($(id)) $(id).disabled = true;
}
function setReferencePanelCollapsed(collapsed, persist = true) {
  const panel = $('reference-panel'), button = $('toggle-reference-panel');
  if (collapsed && panel.contains(document.activeElement)) button.focus({preventScroll: true});
  panel.hidden = collapsed;
  panel.closest('main').classList.toggle('reference-collapsed', collapsed);
  button.setAttribute('aria-expanded', String(!collapsed));
  const label = (collapsed ? 'Show' : 'Hide') + ' reference panel';
  button.setAttribute('aria-label', label);
  button.title = label + ' (P)';
  if (persist) {
    try { localStorage.setItem('9e71-reference-panel-collapsed', String(collapsed)); } catch {}
  }
}
// The canvas keeps its two toggles, so either section can return without its own controls.
const PLAN_SECTIONS = {
  'toggle-plan-controls': {className: 'controls-collapsed', content: 'plan-controls', name: 'top toolbars', key: 'U', storage: '9e71-plan-controls-collapsed'},
  'toggle-plan-support': {className: 'support-collapsed', content: 'plan-support', name: 'bottom panel', key: 'L', storage: '9e71-plan-support-collapsed'}
};
function setPlanSectionCollapsed(id, collapsed, persist = true) {
  const section = PLAN_SECTIONS[id], button = $(id);
  if (collapsed && $(section.content).contains(document.activeElement)) $('plan').focus({preventScroll: true});
  $('plan-panel').classList.toggle(section.className, collapsed);
  button.setAttribute('aria-expanded', String(!collapsed));
  const label = (collapsed ? 'Show ' : 'Hide ') + section.name;
  button.setAttribute('aria-label', label);
  button.title = `${label} (${section.key})`;
  if (persist) {
    try { localStorage.setItem(section.storage, String(collapsed)); } catch {}
  }
}
function toolbarKeyDown(event) {
  const target = event.target, e = annotationEditor;
  if (event.defaultPrevented || event.isComposing || event.altKey || !e.initialized || $('shortcut-dialog').open) return;
  if (!(target instanceof Element) || target.closest('input,textarea,select,[contenteditable]:not([contenteditable="false"])')) return;
  if (!target.closest('#plan-panel,#reference-panel') && target !== document.body) return;
  const modified = event.ctrlKey || event.metaKey;
  const key = (modified ? 'mod+' + (event.shiftKey ? 'shift+' : '') : '') + event.key.toLowerCase();
  if (!event.shiftKey && (key === 'pageup' || key === 'pagedown')) {
    const floorSelect = $('floor'), count = floorSelect.options.length;
    if (floorSelect.selectedIndex < 0 || count < 2 || e.gesture || e.polygon.length || drag ||
        floorCoverings.gesture || markupEditor.gesture || boundaryDraft()?.drawing || document.querySelector('dialog[open]')) return;
    event.preventDefault(); event.stopImmediatePropagation();
    if (event.repeat) return;
    const direction = key === 'pageup' ? 1 : -1;
    floorSelect.selectedIndex = (floorSelect.selectedIndex + direction + count) % count;
    selectFloor();
    $('plan').focus({preventScroll: true});
    return;
  }
  if (key === 'r') {
    if (e.gesture || drag || floorCoverings.gesture || markupEditor.gesture || document.querySelector('dialog[open]')) return;
    event.preventDefault(); event.stopImmediatePropagation();
    if (event.repeat) return;
    const index = REFERENCE_VIEWS.indexOf(e.referenceView), count = REFERENCE_VIEWS.length;
    const direction = event.shiftKey ? -1 : 1;
    $(`reference-${REFERENCE_VIEWS[(index + direction + count) % count]}`).click();
    $('plan').focus({preventScroll: true});
    return;
  }
  const shortcut = TOOLBAR_SHORTCUTS.find(s => s.key === key || s.aliases?.includes(key));
  if (!shortcut || e.gesture) return;
  if ((shortcut.id === 'toggle-reference-panel' || shortcut.id in PLAN_SECTIONS) && (drag || floorCoverings.gesture || markupEditor.gesture || document.querySelector('dialog[open]'))) return;
  if (typeof floorCoverings !== 'undefined' && floorCoverings.mode && (modified || floorCoverings.gesture)) {
    event.preventDefault(); event.stopImmediatePropagation(); return;
  }
  event.preventDefault(); event.stopImmediatePropagation();
  if (event.repeat) return;
  const control = $(shortcut.id);
  const topToolbarCollapsed = $('plan-panel').classList.contains('controls-collapsed') && $('plan-controls').contains(control);
  if (control.disabled || (!topToolbarCollapsed && !control.getClientRects().length)) return;
  // Pressing the active tool's key again must not clear unfinished polygon corners.
  if (control.getAttribute('aria-pressed') !== 'true') control.click();
  if (shortcut.id !== 'show-shortcuts') $('plan').focus({preventScroll: true});
}
function initializeToolbarShortcuts() {
  const list = $('shortcut-list');
  const addRow = (keys, name) => {
    const row = document.createElement('tr'), keyCell = document.createElement('td'), nameCell = document.createElement('td');
    const key = document.createElement('kbd'); key.textContent = keys; keyCell.append(key); nameCell.textContent = name;
    row.append(keyCell, nameCell); list.append(row);
  };
  for (const shortcut of TOOLBAR_SHORTCUTS) {
    const control = $(shortcut.id), name = shortcut.name || control.getAttribute('aria-label') || control.textContent.trim();
    control.title = `${name} (${shortcut.label})`;
    control.setAttribute('aria-keyshortcuts', shortcut.aria || shortcut.key);
    addRow(shortcut.label, name);
  }
  $('floor').title = 'Switch floors with Page Up or Page Down';
  $('floor').setAttribute('aria-keyshortcuts', 'PageUp PageDown');
  addRow('Page Up / Page Down', 'Switch to the floor above / below (wraps at either end)');
  addRow('R', 'Switch to the next reference view');
  addRow('Shift + R', 'Switch to the previous reference view');
  for (const [id, keys] of [['finish-object', 'Enter'], ['annotation-remove', 'Delete']]) {
    $(id).title = ($(id).getAttribute('aria-label') || $(id).textContent.trim()) + ` (${keys} · plan focus)`;
    $(id).setAttribute('aria-keyshortcuts', keys);
  }
  addRow('Enter', 'Finish polygon; otherwise save (and next photo for cameras)');
  addRow('Delete', 'Remove the selected saved annotation on this floor');
  addRow('Esc', 'Cancel the current drawing or gesture');
  addRow('← / →', 'Rotate 5°; Shift: 1° for plan objects');
  addRow('Ctrl + drag', 'Move or resize locked walls, doors and windows; without Ctrl, drag to pan');
  addRow('Alt + Numpad 7 / 8 / 9', 'Align selected object NW / N / NE on screen');
  addRow('Alt + Numpad 4 / 6', 'Align selected object W / E on screen');
  addRow('Alt + Numpad 1 / 2 / 3', 'Align selected object SW / S / SE on screen (Num Lock on or off)');
  addRow('Shift + ← / →', 'Camera: narrow / widen view cone by 5°');
  addRow('Shift + ↑ / ↓', 'Camera: lengthen / shorten display cone by 20 px');
  addRow('W / A / S / D', 'Move 2 px; Shift: 10 px');
  $('show-shortcuts').onclick = () => $('shortcut-dialog').showModal();
  $('close-shortcuts').onclick = () => $('shortcut-dialog').close();
  $('toggle-reference-panel').onclick = () => setReferencePanelCollapsed(!$('reference-panel').hidden);
  let collapsed = false;
  try { collapsed = localStorage.getItem('9e71-reference-panel-collapsed') === 'true'; } catch {}
  setReferencePanelCollapsed(collapsed, false);
  for (const [id, section] of Object.entries(PLAN_SECTIONS)) {
    $(id).onclick = () => setPlanSectionCollapsed(id, !$('plan-panel').classList.contains(section.className));
    let hidden = false;
    try { hidden = localStorage.getItem(section.storage) === 'true'; } catch {}
    setPlanSectionCollapsed(id, hidden, false);
  }
  document.addEventListener('keydown', toolbarKeyDown, true);
  document.addEventListener('keydown', alignmentKeyDown, true);
}
function annotationKeyDown(event) {
  if (event.defaultPrevented || event.isComposing || event.ctrlKey || event.metaKey || event.altKey) return;
  const e = annotationEditor, draft = activeAnnotation();
  if (e.savingAll && ['enter', 'delete'].includes(event.key.toLowerCase())) return;
  if (event.key === 'Escape' && e.mode === 'measure') {
    event.preventDefault(); event.stopImmediatePropagation();
    if (e.measure) e.measure = null; else e.mode = draft?.kind === 'furnishing' ? 'object' : draft ? 'camera' : 'select';
    e.gesture = null; syncAnnotationUI(); return;
  }
  if (event.key === 'Escape' && (e.gesture || e.polygon.length || e.mode.startsWith('draw') || e.mode === 'place_camera' || e.mode === 'aim_camera')) {
    event.preventDefault(); event.stopImmediatePropagation();
    if (e.gesture?.draft) e.gesture.draft.data = cloneAnnotation(e.gesture.original);
    e.gesture = null; e.polygon = []; e.hover = null; e.mode = draft?.kind === 'furnishing' ? 'object' : 'camera'; syncAnnotationUI(); return;
  }
  if (e.mode === 'draw_polygon' && event.key === 'Enter') { event.preventDefault(); event.stopImmediatePropagation(); finishEditorPolygon(); return; }
  if (e.mode.startsWith('draw')) return;
  if (!draft?.data || draft.data.floor_key !== floor.key || e.mode === 'pan') return;
  const key = event.key.toLowerCase();
  if (key === 'delete') {
    if (event.target !== $('plan') || event.ctrlKey || event.metaKey || event.altKey || event.shiftKey || e.gesture) return;
    event.preventDefault(); event.stopImmediatePropagation();
    if (!event.repeat) void removeEditorAnnotation();
    return;
  }
  if (draft.kind === 'camera' && event.shiftKey && ['arrowleft', 'arrowright', 'arrowup', 'arrowdown'].includes(key)) {
    if (e.gesture) return;
    event.preventDefault(); event.stopImmediatePropagation();
    const length = key === 'arrowup' || key === 'arrowdown';
    const control = $(length ? 'camera-length' : 'camera-fov'), property = length ? 'cone_length_px' : 'fov_deg';
    const direction = key === 'arrowup' || key === 'arrowright' ? 1 : -1;
    const value = Math.max(Number(control.min), Math.min(Number(control.max), draft.data[property] + direction * Number(control.step)));
    if (value === draft.data[property]) return;
    rememberAnnotation(draft); draft.data[property] = value; e.mode = 'camera';
    syncAnnotationUI(); return;
  }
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
    const {x: dx, y: dy} = planSourceVector(key === 'a' ? -step : key === 'd' ? step : 0, key === 'w' ? -step : key === 's' ? step : 0);
    if (draft.kind === 'camera') { draft.data.x_px += dx; draft.data.y_px += dy; }
    else draft.data.points_px = draft.data.points_px.map(p => [p[0] + dx, p[1] + dy]);
  }
  syncAnnotationUI();
}

function initializeAnnotationEditor(saved) {
  const e = annotationEditor;
  e.photoRelevance = new Map((saved.photo_relevance || []).map(record => [record.image_id, record]));
  for (const record of [...saved.cameras, ...saved.furnishings, ...(saved.markups || [])]) {
    const key = annotationKey(record.kind, record.annotation_id);
    e.records.set(key, record);
    if (e.drafts.has(key) && !annotationDirty(e.drafts.get(key))) e.drafts.delete(key);
  }
  $('annotation-storage').textContent = saved.database;
  if (e.initialized) { syncAnnotationUI(); return; }
  e.initialized = true;
  initializeMarkups();
  $('photo-relevance').onclick = () => togglePhotoRelevance(e.photoId);
  $('unpositioned-photo-count').onclick = () => openRemainingPhotos();
  $('show-remaining-photos').onchange = () => {
    if ($('show-remaining-photos').checked) openRemainingPhotos(); else syncAnnotationUI();
  };
  $('remaining-scope').onchange = () => {
    e.remainingScope = $('remaining-scope').value; e.remainingGroup = ''; syncAnnotationUI();
  };
  initializeObjectReferences();
  initializeWallAppearance();
  initializeToolbarShortcuts();
  $('plan').addEventListener('pointerdown', annotationPointerDown, true);
  $('plan').addEventListener('pointermove', annotationPointerMove, true);
  $('plan').addEventListener('pointerup', event => annotationPointerUp(event), true);
  for (const type of ['pointercancel', 'lostpointercapture']) $('plan').addEventListener(type, event => annotationPointerUp(event, true), true);
  $('plan').addEventListener('keydown', annotationKeyDown, true);
  $('camera-place').onclick = () => { e.mode = 'place_camera'; e.activeKind = 'camera'; e.polygon = []; syncAnnotationUI(); $('plan').focus({preventScroll: true}); };
  $('camera-aim').onclick = () => { e.activeKind = 'camera'; e.mode = 'aim_camera'; syncAnnotationUI(); $('plan').focus({preventScroll: true}); };
  $('editor-pan').onclick = () => { e.mode = 'pan'; e.polygon = []; syncAnnotationUI(); };
  $('measure-tape').onclick = () => {
    if (e.mode === 'measure') { e.mode = e.activeKind === 'furnishing' ? 'object' : e.activeKind ? 'camera' : 'select'; e.measure = null; }
    else { e.mode = 'measure'; e.polygon = []; }
    syncAnnotationUI(); $('plan').focus({preventScroll: true});
  };
  for (const [id, axis] of [['object-width-mm', 'width'], ['object-depth-mm', 'depth']]) $(id).onchange = () => {
    const draft = activeAnnotation(), mm = Number($(id).value);
    if (!resizeObjectMm(draft, axis, mm)) $('annotation-status').textContent = 'Size must be at least 10 mm; the object was not changed.';
    syncAnnotationUI();
  };
  $('show-object-fronts').onchange = () => renderAnnotationOverlays();
  $('object-turn').onclick = () => {
    const draft = activeAnnotation(); if (!hasRectangleFootprint(draft?.data)) return;
    rememberAnnotation(draft); draft.data.points_px = rotatedObjectPoints(draft.data.points_px, 180); syncAnnotationUI();
  };
  for (const [id, type] of Object.entries(DRAW_TOOLS)) $(id).onclick = () => { e.referenceView = 'photo'; e.mode = 'draw_' + type; e.polygon = []; objectVisibilityControl({shape_type: type}).checked = true; syncAnnotationUI(); $('plan').focus({preventScroll: true}); };
  const footprintType = $('object-footprint-type');
  footprintType.replaceChildren(...Object.entries(FOOTPRINT_TYPE_LABELS)
    .sort(([, a], [, b]) => OBJECT_LABEL_COLLATOR.compare(a, b))
    .map(([type, label]) => new Option(label, type)));
  footprintType.onchange = () => convertFootprintType(footprintType.value);
  $('object-convert-polygon').onclick = () => convertFootprintType(POLYGON_CONVERSION[activeAnnotation()?.data?.shape_type]);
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
  for (const id of ['show-cameras', 'show-architecture', 'show-furnishings']) $(id).onchange = renderAnnotationOverlays;
  $('annotation-save').onclick = () => saveEditorAnnotation(); $('annotation-save-next').onclick = () => saveEditorAnnotation(true);
  for (const id of ['annotation-save-all', 'annotation-save-all-editor']) $(id).onclick = saveAllEditorAnnotations;
  $('annotation-next').onclick = nextEditorPhoto;
  $('annotation-previous').onclick = previousEditorPhoto;
  $('annotation-undo').onclick = () => { const d = activeAnnotation(); if (d?.undo.length) { d.data = d.undo.pop(); syncAnnotationUI(); } };
  $('object-duplicate').onclick = duplicateEditorObject;
  for (const [id, property, types] of [
    ['benchtop-upper', 'upper_cupboards', new Set(['benchtop'])],
    ['on-benchtop', 'on_benchtop', BENCHTOP_ITEM_TYPES]
  ]) $(id).onchange = () => {
    const draft = activeAnnotation();
    if (!canDuplicateEditorObject(draft) || !types.has(draft.data.shape_type)) return;
    rememberAnnotation(draft);
    if ($(id).checked) draft.data[property] = true; else delete draft.data[property];
    syncAnnotationUI();
  };
  $('annotation-remove').onclick = removeEditorAnnotation;
  $('annotation-history-load').onclick = loadEditorHistory; $('annotation-restore').onclick = restoreEditorHistory;
  $('annotation-reload').onclick = async () => {
    if (e.savingAll || e.saving.size) return;
    try { const response = await fetch('/api/editor'); const data = await response.json(); if (!response.ok) throw Error(data.error);
      const d = activeAnnotation(); if (d) { const fresh = [...data.cameras, ...data.furnishings].find(r => r.kind === d.kind && r.annotation_id === d.id); d.revision = fresh?.revision || 0; d.baseline = fresh && !fresh.deleted ? cloneAnnotation(fresh.data) : null; }
      reloadMarkupBaseline(data);
      initializeAnnotationEditor(data); $('annotation-status').textContent += ' · Saved state reloaded; differing draft retained. Inspect before saving.';
    } catch (error) { $('annotation-status').textContent = error.message; }
  };
  $('annotation-backup').onclick = async () => { try { const result = await post('/api/editor/backup', {}); $('annotation-backup-result').textContent = 'Backup saved: ' + result.backup; } catch (error) { $('annotation-backup-result').textContent = 'Backup failed: ' + error.message; } };
  for (const view of REFERENCE_VIEWS) $('reference-' + view).onclick = () => {
    e.referenceView = view; syncAnnotationUI();
    if (view === 'objects') revealSelectedObjectIndex();
    if (view === 'photo') fitSelectedPhoto();
  };
  $('object-index-search').oninput = renderObjectIndex;
  for (const key of OBJECT_INDEX_SORT_KEYS) $('object-index-sort-' + key).onclick = () => {
    e.objectIndexDescending = e.objectIndexSort === key ? !e.objectIndexDescending : false;
    e.objectIndexSort = key; renderObjectIndex();
  };
  $('annotation-close').onclick = () => { e.referenceView = 'thumbnails'; e.photoId = null; e.objectId = null; e.activeKind = null; e.mode = 'select'; e.polygon = []; const params = new URLSearchParams(location.search); params.delete('photo'); history.replaceState(null, '', '?' + params.toString()); syncAnnotationUI(); };
  $('object-list').onchange = () => selectEditorObject($('object-list').value);
  $('object-open-photo').onclick = openSelectedObjectPhoto;
  $('object-name').oninput = () => { const d = activeAnnotation(); if (d?.kind === 'furnishing' && d.data) { d.data.label = $('object-name').value; syncAnnotationUI(); } };
  $('object-name').onfocus = () => { const d = activeAnnotation(); if (d?.data) rememberAnnotation(d); };
  for (const [id, property, kind] of [['annotation-notes', 'notes', 'camera'], ['object-notes', 'notes', 'furnishing'], ['object-auction-ref', 'auction_ref', 'furnishing'], ['annotation-author', 'annotator']]) {
    const field = $(id);
    field.onfocus = () => { const d = activeAnnotation(); if (d?.data && (!kind || d.kind === kind)) rememberAnnotation(d); };
    field.oninput = () => {
      const d = activeAnnotation();
      if (!d?.data || (kind && d.kind !== kind)) return;
      if (property === 'auction_ref' && !field.value) delete d.data[property];
      else d.data[property] = field.value;
      syncAnnotationUI();
    };
  }
  $('annotation-confidence').onchange = () => { const d = activeAnnotation(); if (d?.data) { rememberAnnotation(d); d.data.confidence = $('annotation-confidence').value; syncAnnotationUI(); } };
  for (const [id, property] of [['camera-fov', 'fov_deg'], ['camera-length', 'cone_length_px']]) $(id).onchange = () => { const d = activeAnnotation(); if (d?.kind === 'camera' && d.data) { rememberAnnotation(d); d.data[property] = Number($(id).value); syncAnnotationUI(); } };
  $('camera-space').onchange = () => { const d = activeAnnotation(); if (d?.kind === 'camera' && d.data) { rememberAnnotation(d); d.data.camera_space_id = $('camera-space').value || null; syncAnnotationUI(); } };
  $('camera-view-placement').onclick = () => { const d = annotationDraft('camera', e.photoId); if (d.data) { $('floor').value = d.data.floor_key; selectFloor(); e.activeKind = 'camera'; e.mode = 'camera'; syncAnnotationUI(); } };
  for (const [id, remove] of [['annotation-link-photo', false], ['annotation-unlink-photo', true]]) $(id).onclick = () => { const d = activeAnnotation(); if (d?.kind !== 'furnishing' || !d.data || !e.photoId) return; rememberAnnotation(d); const ids = new Set(d.data.photo_ids); if (remove) ids.delete(e.photoId); else ids.add(e.photoId); d.data.photo_ids = [...ids].sort(); syncAnnotationUI(); };
  const photoImage = $('selected-photo');
  const photoViewport = photoImage.parentElement;
  const photoZoom = $('photo-zoom');
  photoImage.onload = fitSelectedPhoto;
  photoZoom.oninput = fitSelectedPhoto;
  photoViewport.addEventListener('wheel', event => {
    if (!event.deltaY || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    const zoom = photoZoom.value;
    photoZoom.stepUp(event.deltaY < 0 ? 1 : -1);
    if (photoZoom.value === zoom) return;

    const before = photoImage.getBoundingClientRect();
    fitSelectedPhoto();
    if (!before.width || !before.height) return;

    // In the margins, anchor to the closest point on the photo.
    const x = Math.min(before.right, Math.max(before.left, event.clientX));
    const y = Math.min(before.bottom, Math.max(before.top, event.clientY));
    const after = photoImage.getBoundingClientRect();
    photoViewport.scrollBy(
      after.left + (x - before.left) * after.width / before.width - x,
      after.top + (y - before.top) * after.height / before.height - y
    );
  }, {passive: false});
  new ResizeObserver(fitSelectedPhoto).observe(photoViewport);
  window.addEventListener('beforeunload', event => { if ([...e.drafts.values()].some(annotationDirty)) { event.preventDefault(); event.returnValue = ''; } });
}
