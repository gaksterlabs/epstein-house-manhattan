'use strict';

const roomNames = {drafts: new Map(), saving: false};
const savedRoomName = id => state.room_names.names[id]?.name ?? '';
const ownRoomName = id => roomNames.drafts.get(id)?.name ?? savedRoomName(id);
const displayedRoomName = room => ownRoomName(room.entity_id).trim() || room.room_name || ownRoomName(room.logical_room_id).trim();

function renderRoomOptions(selectedId) {
  const labelCounts = new Map();
  const options = floor.entities.map(room => {
    const name = savedRoomName(room.entity_id) || savedRoomName(room.logical_room_id) || room.room_name || room.entity_id;
    let scope = 'space';
    if (room.entity_type === 'logical_room') scope = 'group';
    else if (room.logical_room_id) scope += ` → ${room.logical_room_id}`;
    const option = new Option(`${name} · ${scope}`, room.entity_id);
    labelCounts.set(option.text, (labelCounts.get(option.text) || 0) + 1);
    return option;
  });
  for (const option of options) {
    if (labelCounts.get(option.text) > 1) option.text += ` · ${option.value}`;
  }
  const select = $('room');
  select.replaceChildren(...options);
  if (options.some(option => option.value === selectedId)) select.value = selectedId;
}

function syncRoomNameControls() {
  const enabled = !!entity && !!state.room_names;
  $('room-name').disabled = !enabled || roomNames.saving;
  $('room-name-save').disabled = !enabled || roomNames.saving || !roomNames.drafts.has(entity?.entity_id);
  $('room-name-reload').disabled = !enabled || roomNames.saving;
  $('room-name').value = enabled ? ownRoomName(entity.entity_id) : '';
  $('room-name-status').textContent = roomNames.saving ? 'Saving room name…' : roomNames.drafts.has(entity?.entity_id) ? 'Unsaved room name.' : '';
}

async function saveRoomName() {
  const target = entity, draft = roomNames.drafts.get(target?.entity_id);
  if (!draft || roomNames.saving) return;
  roomNames.saving = true; syncRoomNameControls();
  try {
    const result = await post('/api/room-names/save', {floor: floor.key, layout_id: floor.layout_id, entity_id: target.entity_id,
      name: draft.name, expected_revision: draft.revision});
    state.room_names.names[target.entity_id] = result.saved;
    roomNames.drafts.delete(target.entity_id);
    renderRoomOptions($('room').value);
    roomNames.saving = false; syncRoomNameControls(); renderRoomLabels();
    $('room-name-status').textContent = `Saved room name for ${target.entity_id}.`;
  } catch (error) {
    roomNames.saving = false; syncRoomNameControls();
    $('room-name-status').textContent = `${target.entity_id}: ${error.message} Your draft is retained.`;
  }
}

async function reloadRoomName() {
  const id = entity?.entity_id;
  if (!id || roomNames.saving) return;
  roomNames.saving = true; syncRoomNameControls();
  let error;
  try {
    const response = await fetch('/api/state'), fresh = await response.json();
    if (!response.ok) throw Error(fresh.error);
    state.room_names = fresh.room_names;
    roomNames.drafts.delete(id);
    renderRoomOptions($('room').value);
  } catch (failure) { error = failure; }
  roomNames.saving = false; syncRoomNameControls(); renderRoomLabels();
  if (error) $('room-name-status').textContent = error.message + ' Your draft is retained.';
}

function roomNameLines(name) {
  const words = name.match(/\S{1,20}/gu) || [], lines = [];
  for (const word of words) {
    if (lines.length && lines.at(-1).length + word.length < 20) lines[lines.length - 1] += ' ' + word;
    else lines.push(word);
  }
  return lines;
}

// Find a central interior point with room for a label, respecting concavities/holes.
function roomLabelPosition(rings) {
  const outer = rings[0], xs = outer.map(p => p[0]), ys = outer.map(p => p[1]);
  const bounds = [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
  function distance(x, y) {
    let inside = false, nearest = Infinity;
    for (const ring of rings) for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const [ax, ay] = ring[j], [bx, by] = ring[i];
      if ((ay > y) !== (by > y) && x < (bx - ax) * (y - ay) / (by - ay) + ax) inside = !inside;
      const dx = bx - ax, dy = by - ay, length = dx * dx + dy * dy;
      const t = length ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / length)) : 0;
      nearest = Math.min(nearest, Math.hypot(x - ax - t * dx, y - ay - t * dy));
    }
    return inside ? nearest : -nearest;
  }
  let best = {x: (bounds[0] + bounds[2]) / 2, y: (bounds[1] + bounds[3]) / 2, radius: -Infinity};
  const consider = (x, y) => { const radius = distance(x, y); if (radius > best.radius) best = {x, y, radius}; };
  consider(best.x, best.y);
  let dx = (bounds[2] - bounds[0]) / 12, dy = (bounds[3] - bounds[1]) / 12;
  for (let i = 0; i < 12; i++) for (let j = 0; j < 12; j++) consider(bounds[0] + (i + .5) * dx, bounds[1] + (j + .5) * dy);
  for (let step = 0; step < 9; step++) {
    dx /= 2; dy /= 2;
    const centre = best;
    for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) consider(centre.x + i * dx, centre.y + j * dy);
  }
  return best;
}

function renderRoomLabels(editedId, editedGeometry) {
  const layer = $('room-labels-layer'); layer.replaceChildren();
  const showLabels = $('show-room-labels').checked, showIds = $('show-space-ids').checked;
  if (!(showLabels || showIds) || !floor) return;
  for (const room of floor.entities.filter(r => r.entity_type === 'physical_space')) {
    const label = showLabels ? room.logical_room_id?.slice(floor.floor_id.length + 1) || '' : '';
    const name = showLabels ? displayedRoomName(room) : '';
    if (!label && !name && !showIds) continue;
    const geometry = room.entity_id === editedId ? editedGeometry : room.geometry_px;
    const polygons = geometry.type === 'Polygon' ? [geometry.coordinates] : geometry.coordinates;
    for (const rings of polygons) {
      const point = roomLabelPosition(rings);
      if (!(point.radius > 0)) continue;
      const text = document.createElementNS(NS, 'text');
      text.textContent = label; text.dataset.spaceId = room.entity_id;
      text.setAttribute('text-anchor', 'middle');
      text.setAttribute('class', 'room-label'); text.setAttribute('font-size', '100');
      text.setAttribute('aria-label', `${room.entity_id}: ${[label, name].filter(Boolean).join(', ')}`);
      layer.append(text);
      for (const line of roomNameLines(name)) {
        const subtitle = document.createElementNS(NS, 'tspan');
        subtitle.textContent = line; subtitle.setAttribute('class', 'room-name-label');
        subtitle.setAttribute('x', '0'); subtitle.setAttribute('dy', label || text.childNodes.length ? '36' : '0');
        subtitle.setAttribute('font-size', '28'); text.append(subtitle);
        if (subtitle.getComputedTextLength() > 260) {
          subtitle.setAttribute('textLength', '260'); subtitle.setAttribute('lengthAdjust', 'spacingAndGlyphs');
        }
      }
      if (showIds) {
        const id = document.createElementNS(NS, 'tspan');
        id.textContent = room.entity_id; id.setAttribute('class', 'room-id-label');
        id.setAttribute('x', '0'); id.setAttribute('dy', label || text.childNodes.length ? '32' : '0');
        id.setAttribute('font-size', '24'); text.append(id);
      }
      // Fit the actual glyph box inside the central clear area, including double letters.
      const glyph = text.getBBox(), diagonal = Math.hypot(glyph.width, glyph.height);
      const scale = Math.min((floor.dimensions_px?.[0] || 1344) / 1344 * 1.4, point.radius * 1.7 / (diagonal || 1));
      text.setAttribute('transform', `translate(${point.x} ${point.y}) scale(${scale}) translate(${-glyph.x - glyph.width / 2} ${-glyph.y - glyph.height / 2})`);
    }
  }
}

function initializeRoomLabels() {
  const toggle = $('show-room-labels');
  if (toggle.dataset.initialized) return;
  toggle.dataset.initialized = 'true';
  $('room-name').oninput = () => {
    if (!entity) return;
    const id = entity.entity_id, previous = roomNames.drafts.get(id);
    roomNames.drafts.set(id, {name: $('room-name').value,
      revision: previous?.revision ?? state.room_names.names[id]?.revision ?? 0});
    $('room-name-save').disabled = false;
    $('room-name-status').textContent = 'Unsaved room name.';
    renderRoomLabels();
  };
  $('room-name-save').onclick = saveRoomName;
  $('room-name-reload').onclick = reloadRoomName;
  try { toggle.checked = localStorage.getItem('9e71-room-labels') === 'true'; } catch {}
  const ids = $('show-space-ids');
  try { ids.checked = localStorage.getItem('9e71-space-ids') === 'true'; } catch {}
  ids.onchange = () => {
    try { localStorage.setItem('9e71-space-ids', String(ids.checked)); } catch {}
    renderRoomLabels();
  };
  toggle.onchange = () => {
    try { localStorage.setItem('9e71-room-labels', String(toggle.checked)); } catch {}
    renderRoomLabels();
  };
}
