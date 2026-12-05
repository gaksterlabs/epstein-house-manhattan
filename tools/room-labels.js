'use strict';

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
  if (!$('show-room-labels').checked || !floor) return;
  for (const room of floor.entities.filter(r => r.entity_type === 'physical_space' && r.logical_room_id)) {
    const label = room.logical_room_id.slice(floor.floor_id.length + 1);
    const geometry = room.entity_id === editedId ? editedGeometry : room.geometry_px;
    const polygons = geometry.type === 'Polygon' ? [geometry.coordinates] : geometry.coordinates;
    for (const rings of polygons) {
      const point = roomLabelPosition(rings);
      if (!(point.radius > 0)) continue;
      const text = document.createElementNS(NS, 'text');
      text.textContent = label; text.dataset.spaceId = room.entity_id;
      text.setAttribute('class', 'room-label'); text.setAttribute('font-size', '100');
      text.setAttribute('aria-label', `${room.entity_id}: room ${label}`);
      layer.append(text);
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
  try { toggle.checked = localStorage.getItem('9e71-room-labels') === 'true'; } catch {}
  toggle.onchange = () => {
    try { localStorage.setItem('9e71-room-labels', String(toggle.checked)); } catch {}
    renderRoomLabels();
  };
}
