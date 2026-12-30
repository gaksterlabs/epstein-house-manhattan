"""Turn a red wall markup plan into wall footprints for the 3D previews.

The owner paints every physical wall red on a v2 plan (1,600 x 2,800 px, the
same frame as the master plan). Gaps in red are openings. Two marker styles say
which gaps are doors and windows (--markers):

- white-lines (Floor 3, red painted over the scan): a white line across a gap
  marks an opening. On the street or rear face it is a window, anywhere else a
  door.
- door-symbols (Floor 2 on, drawn on the guides template): a green door symbol
  at a gap marks a door. Every gap in the street and rear walls is a window.

Other gaps are open passages.

Red walls replace the walls built from Wall and Wall polygon annotations and
from the room outlines. Saved annotations are not changed.

Corrections to the markup live in the spec's "corrections" list and survive
re-extraction. An "open_door" correction cuts a door gap through red wall along
its line_px (normally a saved door's points) and keeps a door head above it.

Extract once, then review the JSON and its preview:

    python tools/red_walls.py floor3 house-plan/_base-floorplans-v2/9E71-3rd-redwall-guides.png
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

import cv2
import numpy as np
from shapely import make_valid, set_precision
from shapely.affinity import affine_transform
from shapely.geometry import LineString, Polygon, box, mapping, shape
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
FRAME = (1600, 2800)
FOOTPRINT = {'left': 199.5, 'right': 1399.5, 'rear': 391.5, 'street': 2603.5}
SCHEMA = '1.0.0'
FT = 0.3048
PARAMETERS = {
    'red_hue_max': 10, 'red_hue_min_wrap': 170, 'red_saturation_min': 110, 'red_value_min': 60,
    'open_kernel_px': 5, 'min_wall_area_px': 400, 'max_filled_hole_px': 250,
    'white_min': 235, 'white_min_length_px': 25, 'marker_merge_px': 8, 'marker_join_gap_px': 4,
    'jamb_search_px': 30, 'jamb_window_px': 6, 'max_door_depth_px': 18, 'max_window_depth_px': 26, 'window_face_distance_px': 45,
    'simplify_px': 0.75,
    'green_hue': [40, 85], 'green_saturation_min': 100, 'green_value_min': 100, 'symbol_join_px': 7,
    'symbol_min_px': 30, 'symbol_pad_px': 12, 'face_band_px': 90, 'face_row_red_min': .4,
    'face_pier_red_min': .5, 'window_width_px': [24, 300],
    # Per-floor options. A set-back floor gives its own face lines; a null face has no windows.
    'face_rear_px': FOOTPRINT['rear'], 'face_street_px': FOOTPRINT['street'],
    # Boxes [x0, y0, x1, y1] where paint over dark hatching keeps the base value cutoff.
    'dim_paint_zones_px': [],
    # Also read white lines as openings: windows near a face or inside a window zone, else doors.
    # Face-band gaps are then not searched, and lines longer than max_marker_px are guide lines.
    'white_line_openings': False, 'window_zones_px': [], 'max_marker_px': 400,
    # With white lines on, still read face-band gaps as windows (for faces without white lines).
    'face_windows_with_lines': False,
    # Outline fixes for a plan whose outer walls are slightly off. Erase boxes [x0, y0, x1, y1]
    # first, then move the paint inside each box [x0, y0, x1, y1, dx, dy]. Interior paint stays.
    'clear_zones_px': [], 'shift_zones_px': [],
    # More window faces, such as light court walls: [axis, edge_px, step, lo_px, hi_px]. A face
    # scans from edge_px into the wall (step +1 or -1); axis 'h' runs along x, 'v' along y.
    'window_faces_px': [],
    # Boxes [x0, y0, x1, y1] with no doors, such as the edge of a green room highlight across an
    # open passage, or white lining lines in wall recesses. A green symbol or a white door line whose
    # centre falls inside is ignored. White window lines still count.
    'passage_zones_px': [],
}
MARKER_STYLES = ('white-lines', 'door-symbols')
# Template drawings use lighter, flatter colours than paint over a scan.
STYLE_PARAMETERS = {'white-lines': {},
                    'door-symbols': {'red_saturation_min': 100, 'green_saturation_min': 60,
                                     'symbol_max_fill': .3, 'max_door_width_px': 240, 'max_gap_depth_px': 120, 'max_face_red': .5}}


def path(level):
    return ROOT / f'house-plan/_reconstruction/{level}-redwalls.json'


def red_mask(image, p=PARAMETERS):
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    value_min = np.full(v.shape, p['red_value_min'], np.int16)
    for x0, y0, x1, y1 in p['dim_paint_zones_px']:
        value_min[y0:y1, x0:x1] = PARAMETERS['red_value_min']
    mask = (((h < p['red_hue_max']) | (h > p['red_hue_min_wrap'])) & (s > p['red_saturation_min'])
            & (v > value_min)).astype(np.uint8)
    k = p['open_kernel_px']
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    # Drop specks from reddish pen strokes; fill pinholes left by ink under the paint.
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    keep = np.zeros(n, bool)
    keep[1:] = stats[1:, cv2.CC_STAT_AREA] >= p['min_wall_area_px']
    mask = keep[labels].astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(1 - mask, 4)
    small = np.zeros(n, bool)
    small[1:] = stats[1:, cv2.CC_STAT_AREA] <= p['max_filled_hole_px']
    mask[small[labels]] = 1
    return mask


def polygons(mask, p=PARAMETERS):
    contours, hierarchy = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    shapes = []
    for i, c in enumerate(contours):
        if hierarchy[0][i][3] != -1 or len(c) < 3:
            continue
        holes = []
        child = hierarchy[0][i][2]
        while child != -1:
            if len(contours[child]) >= 3:
                holes.append(contours[child][:, 0, :].tolist())
            child = hierarchy[0][child][0]
        shapes.append(make_valid(Polygon(c[:, 0, :].tolist(), holes)))
    # Contours run through pixel centres. Grow by half a pixel to the painted edge.
    merged = unary_union(shapes).buffer(.5, join_style='mitre').simplify(p['simplify_px'])
    return [g for g in getattr(merged, 'geoms', [merged]) if g.geom_type == 'Polygon' and g.area > 0]


def markers(image, p=PARAMETERS):
    """White opening markers as merged segments [(axis, across, lo, hi)]."""
    white = (image >= p['white_min']).all(axis=2).astype(np.uint8)
    inside = np.zeros_like(white)
    inside[int(FOOTPRINT['rear']) - 10:int(FOOTPRINT['street']) + 11,
           int(FOOTPRINT['left']) - 10:int(FOOTPRINT['right']) + 11] = 1
    n, labels, stats, _ = cv2.connectedComponentsWithStats(white & inside, 8)
    pieces = []
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if max(w, h) < p['white_min_length_px'] or max(w, h) < 4 * min(w, h):
            continue
        ys, xs = np.nonzero(labels[y:y + h, x:x + w] == i)
        if w >= h:
            pieces.append(['h', float(np.mean(ys + y)), float(x), float(x + w)])
        else:
            pieces.append(['v', float(np.mean(xs + x)), float(y), float(y + h)])
    # Windows are drawn as two parallel lines; long doors may be drawn in pieces.
    pieces.sort()
    merged = []
    for piece in pieces:
        for m in merged:
            if (m[0] == piece[0] and abs(m[1] - piece[1]) <= p['marker_merge_px']
                    and piece[2] <= m[3] + p['marker_join_gap_px'] and piece[3] >= m[2] - p['marker_join_gap_px']):
                m[1] = (m[1] + piece[1]) / 2
                m[2], m[3] = min(m[2], piece[2]), max(m[3], piece[3])
                break
        else:
            merged.append(list(piece))
    return merged


def symbol_markers(image, mask, p=PARAMETERS):
    """Pseudo markers across the red gap at each green door symbol."""
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    green = ((h >= p['green_hue'][0]) & (h <= p['green_hue'][1]) & (s > p['green_saturation_min'])
             & (v > p['green_value_min'])).astype(np.uint8)
    k = p['symbol_join_px']
    joined = cv2.dilate(green, np.ones((k, k), np.uint8))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(joined, 8)
    found = []
    for i in range(1, n):
        x, y, w, hgt, _ = stats[i]
        count = green[labels == i].sum()
        # Door symbols are thin leaves and arcs. Filled green areas are room highlights.
        if count < p['symbol_min_px'] or count > p.get('symbol_max_fill', 1) * w * hgt:
            continue
        pad = p['symbol_pad_px']
        x0, y0 = max(x - pad, 0), max(y - pad, 0)
        x1, y1 = min(x + w + pad, mask.shape[1]), min(y + hgt + pad, mask.shape[0])
        window = mask[y0:y1, x0:x1]
        symbol = (labels[y0:y1, x0:x1] == i).astype(np.uint8)
        best = None
        for axis, kernel in (('h', (x1 - x0, 1)), ('v', (1, y1 - y0))):
            # Pad with empty margins: the default border fills any gap that touches the window edge.
            kh, kw = kernel[1], kernel[0]
            padded = cv2.copyMakeBorder(window, kh, kh, kw, kw, cv2.BORDER_CONSTANT, value=0)
            closed = cv2.morphologyEx(padded, cv2.MORPH_CLOSE, np.ones(kernel[::-1], np.uint8))[kh:-kh, kw:-kw]
            gaps = (closed & (1 - window)).astype(np.uint8)
            m, glabels, gstats, _ = cv2.connectedComponentsWithStats(gaps, 8)
            for j in range(1, m):
                touch = int((symbol[glabels == j]).sum())
                width = gstats[j][2] if axis == 'h' else gstats[j][3]
                if width > p.get('max_door_width_px', 10 ** 6):
                    continue
                if touch and (best is None or (touch, gstats[j][4]) > best[0]):
                    # Centre on the rows or columns that span the full gap; thin slivers beside it widen the box.
                    gap = glabels == j
                    depth = gap.sum(axis=1 if axis == 'h' else 0)
                    core = np.nonzero(depth >= depth.max() / 2)[0]
                    # A gap deeper than any wall is a room, such as a hatched elevator car.
                    if core.max() + 1 - core.min() > p.get('max_gap_depth_px', 10 ** 6):
                        continue
                    span = np.nonzero(gap[core].any(axis=0) if axis == 'h' else gap[:, core].any(axis=1))[0]
                    a0, a1 = float(core.min()), float(core.max() + 1)
                    # A door opens to a room on both faces. Red on a face makes the gap a notch, such as
                    # the strip between an elevator car and the wall behind it.
                    lo, hi = span.min(), span.max() + 1
                    faces = ([mask[y0 + int(a), x0 + lo:x0 + hi] for a in (a0 - 1, a1) if 0 <= y0 + a < mask.shape[0]]
                             if axis == 'h' else
                             [mask[y0 + lo:y0 + hi, x0 + int(a)] for a in (a0 - 1, a1) if 0 <= x0 + a < mask.shape[1]])
                    if any(face.mean() > p.get('max_face_red', 1) for face in faces):
                        continue
                    marker = ([axis, y0 + (a0 + a1) / 2, float(x0 + span.min()), float(x0 + span.max() + 1)] if axis == 'h'
                              else [axis, x0 + (a0 + a1) / 2, float(y0 + span.min()), float(y0 + span.max() + 1)])
                    best = ((touch, gstats[j][4]), marker)
        if best:
            found.append(best[1])
    return found


def edit_mask(mask, p=PARAMETERS):
    """Apply the outline fixes: erase zones, then shift zones."""
    mask = mask.copy()
    for x0, y0, x1, y1 in p['clear_zones_px']:
        mask[y0:y1, x0:x1] = 0
    for x0, y0, x1, y1, dx, dy in p['shift_zones_px']:
        piece = mask[y0:y1, x0:x1].copy()
        mask[y0:y1, x0:x1] = 0
        h, w = mask.shape
        ty0, tx0 = max(0, y0 + dy), max(0, x0 + dx)
        ty1, tx1 = min(h, y1 + dy), min(w, x1 + dx)
        mask[ty0:ty1, tx0:tx1] |= piece[ty0 - y0 - dy:ty1 - y0 - dy, tx0 - x0 - dx:tx1 - x0 - dx]
    return mask


def face_windows(mask, p=PARAMETERS):
    """Every gap between piers of the street and rear walls, and of any extra window face."""
    left, right = int(math.ceil(FOOTPRINT['left'])), int(FOOTPRINT['right'])
    faces = [('rear', 'h', p['face_rear_px'], 1, left, right), ('street', 'h', p['face_street_px'], -1, left, right)]
    faces += [(f'face-{n + 1}', *f) for n, f in enumerate(p['window_faces_px'])]
    windows = []
    for face, axis, edge, step, lo_px, hi_px in faces:
        if edge is None:
            continue
        grid = mask if axis == 'h' else mask.T
        lo_px, hi_px = int(lo_px), int(hi_px)
        start = int(round(edge)) - 4 * step
        rows = []
        for n in range(p['face_band_px']):
            y = start + n * step
            fraction = grid[y, lo_px:hi_px].mean()
            if fraction >= p['face_row_red_min']:
                rows.append(y)
            elif rows:
                break
        if not rows:
            continue
        band = grid[min(rows):max(rows) + 1, lo_px:hi_px]
        pier = band.mean(axis=0) >= p['face_pier_red_min']
        x = 0
        while x < len(pier):
            if pier[x]:
                x += 1
                continue
            end = x
            while end < len(pier) and not pier[end]:
                end += 1
            lo, hi = p['window_width_px']
            if x > 0 and end < len(pier) and lo <= end - x <= hi:
                a0, a1, c0, c1 = lo_px + x - 1, lo_px + end + 1, min(rows), max(rows) + 1
                windows.append((face, box(a0, c0, a1, c1) if axis == 'h' else box(c0, a0, c1, a1)))
            x = end
    return windows


def _red(mask, x, y):
    xi, yi = int(round(x)), int(round(y))
    return 0 <= xi < mask.shape[1] and 0 <= yi < mask.shape[0] and mask[yi, xi]


def opening_fill(mask, marker, p=PARAMETERS):
    """The gap between the two red jambs of a marker, or a reason it has none."""
    axis, across, lo, hi = marker
    pt = (lambda a, c: (a, c)) if axis == 'h' else (lambda a, c: (c, a))
    offsets = range(-p['jamb_window_px'], p['jamb_window_px'] + 1)
    mid, half = (lo + hi) / 2, (hi - lo) / 2
    jambs = []
    for sign in (-1, 1):
        found = None
        for t in range(int(half * .5), int(half + p['jamb_search_px'])):
            hits = [o for o in offsets if _red(mask, *pt(mid + sign * t, across + o))]
            if hits:
                found = (mid + sign * t, hits)
                break
        if found is None:
            return None, 'no red jamb at one end'
        jambs.append(found)
    # Wall thickness: the red run across the wall, measured just inside each jamb.
    extents = []
    for (along, _), sign in zip(jambs, (-1, 1)):
        a = along + sign * 3
        if not _red(mask, *pt(a, across)):
            near = [o for o in offsets if _red(mask, *pt(a, across + o))]
            if not near:
                continue
            start = across + min(near, key=abs)
        else:
            start = across
        low = high = start
        while _red(mask, *pt(a, low - 1)) and start - low < 120:
            low -= 1
        while _red(mask, *pt(a, high + 1)) and high - start < 120:
            high += 1
        extents.append((low, high + 1))
    if not extents:
        return None, 'no wall thickness at the jambs'
    # A jamb may be the end of a perpendicular wall. Keep only the depth both jambs share,
    # within the deepest wall face plausible for this marker.
    if kind(marker, p) == 'window':
        # Exterior piers either side of a window can differ; span the deeper one.
        depth = p['max_window_depth_px']
        c0, c1 = min(e[0] for e in extents), max(e[1] for e in extents)
    else:
        depth = p['max_door_depth_px']
        c0, c1 = max(e[0] for e in extents), min(e[1] for e in extents)
    c0, c1 = max(c0, across - depth), min(c1, across + depth)
    if c1 - c0 < 2:
        return None, 'jambs share no wall depth'
    a0, a1 = jambs[0][0] - 1, jambs[1][0] + 1
    rect = box(a0, c0, a1, c1) if axis == 'h' else box(c0, a0, c1, a1)
    return rect, None


def kind(marker, p=PARAMETERS):
    axis, across = marker[0], marker[1]
    faces = [e for e in (p['face_rear_px'], p['face_street_px']) if e is not None]
    if axis == 'h' and faces and min(abs(across - e) for e in faces) <= p['window_face_distance_px']:
        return 'window'
    # A window zone holds the walls of a light court, whose white lines are windows.
    x, y = ((marker[2] + marker[3]) / 2, across) if axis == 'h' else (across, (marker[2] + marker[3]) / 2)
    if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in p['window_zones_px']):
        return 'window'
    return 'door'


def in_passage_zone(marker, p):
    axis, across, lo, hi = marker
    x, y = ((lo + hi) / 2, across) if axis == 'h' else (across, (lo + hi) / 2)
    return any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in p['passage_zones_px'])


def rounded(geometry):
    # Snap to a 0.1 px grid with shapely so the stored polygons stay valid.
    snapped = set_precision(geometry, .1)
    return json.loads(json.dumps(mapping(snapped)), parse_float=lambda v: round(float(v), 1))


def apply_corrections(walls, openings, corrections, p=PARAMETERS):
    merged = unary_union(walls)
    for c in corrections:
        if c['action'] == 'add_wall':
            # A wall the plan leaves unpainted. List it before any door corrections that cut through it.
            merged = merged.union(LineString(c['line_px']).buffer(c['depth_px'] / 2, cap_style='flat'))
            continue
        if c['action'] == 'add_door':
            # A marked gap the symbol search cannot read, such as a door through a curved wall.
            fill = LineString(c['line_px']).buffer(c['depth_px'] / 2, cap_style='flat').difference(merged)
            if fill.area <= 0:
                raise ValueError(f"Correction {c['id']} no longer crosses an open gap")
            openings.append({'id': c['id'], 'kind': 'door', 'line_px': c['line_px'],
                             'correction': True, 'fill_px': rounded(fill)})
            continue
        if c['action'] != 'open_door':
            raise ValueError(f"Unknown red wall correction: {c['id']}")
        # depth_px spans a wall thicker than two door depths; give the full wall thickness.
        half = c.get('depth_px', 2 * p['max_door_depth_px']) / 2
        cut = LineString(c['line_px']).buffer(half, cap_style='flat').intersection(merged)
        if cut.area <= 0:
            raise ValueError(f"Correction {c['id']} no longer crosses a red wall")
        merged = merged.difference(cut)
        openings.append({'id': c['id'], 'kind': 'door', 'line_px': c['line_px'],
                         'correction': True, 'fill_px': rounded(cut)})
    return [g for g in getattr(merged, 'geoms', [merged]) if g.geom_type == 'Polygon' and g.area > 0]


def extract(level, image_path, root=ROOT, corrections=(), style='door-symbols', overrides=None):
    data = (root / image_path).read_bytes()
    image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if image is None or (image.shape[1], image.shape[0]) != FRAME:
        raise ValueError(f'Red wall plan must be a {FRAME[0]} x {FRAME[1]} px v2 plan')
    if style not in MARKER_STYLES:
        raise ValueError(f'Unknown marker style: {style}')
    overrides = dict(overrides or {})
    unknown = set(overrides) - set(PARAMETERS) - set(STYLE_PARAMETERS[style])
    if unknown:
        raise ValueError(f'Unknown red wall parameters: {sorted(unknown)}')
    p = {**PARAMETERS, **STYLE_PARAMETERS[style], **overrides}
    mask = edit_mask(red_mask(image, p), p)
    walls = polygons(mask, p)
    openings, skipped = [], []
    found = symbol_markers(image, mask, p) if style == 'door-symbols' else markers(image, p)
    found = [m for m in found if not in_passage_zone(m, p)]
    for n, marker in enumerate(found):
        axis, across, lo, hi = marker
        line = [[lo, across], [hi, across]] if axis == 'h' else [[across, lo], [across, hi]]
        fill, reason = opening_fill(mask, marker, p)
        record = {'id': f'{level}-red-opening-{n + 1:02d}', 'kind': 'door' if style == 'door-symbols' else kind(marker, p),
                  'line_px': [[round(v, 1) for v in pt] for pt in line]}
        if fill is None:
            skipped.append({**record, 'reason': reason})
        else:
            openings.append({**record, 'fill_px': rounded(fill)})
    if style == 'door-symbols':
        # A face gap with a door symbol, such as the front door, is a door, not a window.
        doors = unary_union([shape(o['fill_px']) for o in openings])
        if p['white_line_openings']:
            # White lines mark windows and most doors. A green highlight beside a window is not a door,
            # and a symbol door is kept only where no white line marks the same symbol.
            lines = []
            for n, marker in enumerate(m for m in markers(image, p) if m[3] - m[2] <= p['max_marker_px']):
                if kind(marker, p) == 'door' and in_passage_zone(marker, p):
                    continue
                fill, reason = opening_fill(mask, marker, p)
                axis, across, lo, hi = marker
                record = {'id': f'{level}-red-line-{n + 1:02d}', 'kind': kind(marker, p),
                          'line_px': [[round(v, 1) for v in pt] for pt in
                                      ([[lo, across], [hi, across]] if axis == 'h' else [[across, lo], [across, hi]])]}
                if fill is None:
                    skipped.append({**record, 'reason': reason})
                else:
                    lines.append((record, fill))
            near = 2 * p['symbol_pad_px']
            openings = [o for o in openings if not any(shape(o['fill_px']).distance(f) <= near for _, f in lines)]
            openings += [{**r, 'fill_px': rounded(f)} for r, f in lines if r['kind'] == 'door']
            windows = [f for r, f in lines if r['kind'] == 'window']
            if p['face_windows_with_lines']:
                taken = unary_union([shape(o['fill_px']) for o in openings] + [f for _, f in lines])
                windows += [f for _, f in face_windows(mask, p) if f.intersection(taken).area <= 0]
        else:
            windows = [fill for _, fill in face_windows(mask, p) if fill.intersection(doors).area <= 0]
        # A window line runs along its wall: across the gap's longer side.
        openings[:0] = [{'id': f'{level}-red-window-{n + 1:02d}', 'kind': 'window',
                         'line_px': ([[round(x0, 1), round((y0 + y1) / 2, 1)], [round(x1, 1), round((y0 + y1) / 2, 1)]]
                                     if x1 - x0 >= y1 - y0 else
                                     [[round((x0 + x1) / 2, 1), round(y0, 1)], [round((x0 + x1) / 2, 1), round(y1, 1)]]),
                         'fill_px': rounded(fill)}
                        for n, fill in enumerate(windows) for x0, y0, x1, y1 in [fill.bounds]]
    walls = apply_corrections(walls, openings, corrections, p)
    # A correction replaces whatever the automatic search read at the same gap.
    fixed = unary_union([shape(o['fill_px']) for o in openings if o.get('correction')])
    openings = [o for o in openings if o.get('correction') or shape(o['fill_px']).intersection(fixed).area <= 0]
    return {'schema_version': SCHEMA, 'kind': 'red-wall-markup', 'level': level,
            'source_image': image_path.replace('\\', '/'), 'source_sha256': hashlib.sha256(data).hexdigest(),
            'frame_px': list(FRAME), 'marker_style': style, 'parameter_overrides': overrides, 'parameters': p,
            'policy': 'Red markup replaces wall annotations and room-outline walls in the 3D previews. '
                      'Doors and windows close their marked gaps above the door head and below the sill and above the window head.',
            'walls_px': [rounded(g) for g in walls],
            'openings': openings, 'skipped_markers': skipped, 'corrections': list(corrections)}


def preview(spec, root, output):
    image = cv2.imread(str(root / spec['source_image']))
    canvas = (image * .35 + 255 * .65).astype(np.uint8)
    draw = lambda g, colour: cv2.fillPoly(canvas, [np.int32(np.round(r.coords)) for r in (g.exterior, *g.interiors)], colour)
    for g in spec['walls_px']:
        draw(shape(g), (40, 40, 200))
    for op in spec['openings']:
        draw(shape(op['fill_px']), (200, 140, 0) if op['kind'] == 'window' else (0, 170, 0))
    for op in spec['skipped_markers']:
        a, b = np.int32(np.round(op['line_px']))
        cv2.line(canvas, tuple(a), tuple(b), (255, 0, 255), 3)
    cv2.imwrite(str(output), canvas)


def load(root, level):
    """The checked red wall spec for a level, or None when the level has none."""
    file = root / f'house-plan/_reconstruction/{level}-redwalls.json'
    if not file.exists():
        return None
    spec = json.loads(file.read_text(encoding='utf-8'))
    if spec.get('schema_version') != SCHEMA or spec.get('kind') != 'red-wall-markup' or spec.get('level') != level:
        raise ValueError(f'Unsupported red wall spec: {file.name}')
    if hashlib.sha256((root / spec['source_image']).read_bytes()).hexdigest() != spec['source_sha256']:
        raise ValueError(f'{spec["source_image"]} changed; run tools/red_walls.py {level} again')
    return spec


def _feet(matrix):
    """Map pixels to feet with a project matrix (SVG order [a, b, c, d, e, f], pixels to metres)."""
    a, b, c, d, e, f = (v / FT for v in matrix)
    return lambda g: affine_transform(g, [a, c, b, d, e, f])


def door_heads(spec, matrix, openings, default):
    """Head height for each door gap: the tallest saved opening inside it, else the floor's door height."""
    to_ft = _feet(matrix)
    heads = []
    for o in spec['openings']:
        if o['kind'] != 'door':
            heads.append(None)
            continue
        fill = to_ft(shape(o['fill_px']))
        inside = [op['top_m'] for op in openings or [] if not op.get('plan_only') and op.get('type') in ('door', 'open_space')
                  and len(op.get('points_ft', [])) >= 2 and fill.intersection(LineString(op['points_ft'])).length > .1]
        heads.append(max([default, *inside]))
    return heads


def wall_layers(spec, matrix, estimates, clip=None, openings=None):
    """Wall layers in feet. matrix maps plan pixels to building metres.

    Red is full height. Door gaps keep wall above their head; window gaps below the sill and above the head.
    """
    to_ft = _feet(matrix)
    top, sill, head = (estimates[k] for k in ('wall_height_m', 'window_sill_m', 'window_head_m'))
    solids = [(to_ft(unary_union([shape(g) for g in spec['walls_px']])), 0, top)]
    for o, door_head in zip(spec['openings'], door_heads(spec, matrix, openings, estimates['door_height_m'])):
        fill = to_ft(shape(o['fill_px']))
        if o['kind'] == 'door':
            solids.append((fill, min(door_head, top), top))
        else:
            solids += [(fill, 0, sill), (fill, head, top)]
    heights = sorted({h for _, low, high in solids for h in (low, high)})
    layers = []
    for low, high in zip(heights, heights[1:]):
        g = unary_union([g for g, a, b in solids if a <= low and b >= high])
        if clip is not None:
            g = g.intersection(clip)
        if not g.is_empty:
            layers.append({'bottom_m': low, 'top_m': high, 'kind': 'red markup', 'geometry': g})
    return layers


def opening_conflicts(spec, matrix, openings, estimates, tolerance_ft=.1):
    """Saved openings that overlap red wall within their own height band, with the overlap in feet."""
    layers = wall_layers(spec, matrix, estimates, openings=openings)
    conflicts = []
    for op in openings:
        # Door and window lines run along their wall. Open-space lines run across their passage,
        # so any overlap there means red wall blocks the passage.
        if op.get('plan_only') or len(op.get('points_ft', [])) < 2:
            continue
        line = LineString(op['points_ft'])
        low, high = op.get('bottom_m', 0), op.get('top_m', estimates['door_height_m'])
        overlap = max((l['geometry'].intersection(line).length for l in layers
                       if l['bottom_m'] < high and l['top_m'] > low), default=0)
        if overlap >= tolerance_ft:
            conflicts.append({'id': op['id'], 'label': op['label'], 'type': op.get('type'),
                              'overlap_ft': round(overlap, 2), 'length_ft': round(line.length, 2)})
    return conflicts


def apply(scene, spec, matrix, clip_margin_ft=None):
    """Replace a preview scene's walls with the red markup. Returns saved openings that overlap red walls.

    With clip_margin_ft, only red walls within that distance of the scene's room outline stay
    (room studies). Estimated parapets are kept.
    """
    from reconstruct_room import serialize_polygons
    clip = clip_px = None
    if clip_margin_ft is not None:
        clip = unary_union([Polygon(p['e'], p['h']) for p in scene['room']]).buffer(clip_margin_ft, join_style='mitre')
        room_px = unary_union([Polygon(p['e'], p['h']) for p in scene['room_px']])
        clip_px = room_px.buffer(clip_margin_ft * 24, join_style='mitre')
    layers = wall_layers(spec, matrix, scene['display_estimates'], clip, scene['openings'])
    parapets = [w for w in scene['walls'] if w.get('kind') == 'estimated parapet']
    scene['walls'] = [{'bottom_m': l['bottom_m'], 'top_m': l['top_m'], 'kind': l['kind'],
                       'polygons': serialize_polygons(l['geometry'])} for l in layers] + parapets
    footprint = unary_union([shape(g) for g in spec['walls_px']])
    scene['wall_footprints_px'] = serialize_polygons(footprint if clip_px is None else footprint.intersection(clip_px))
    scene['wall_source'] = {'kind': 'red markup', 'image': spec['source_image'], 'sha256': spec['source_sha256']}
    return opening_conflicts(spec, matrix, scene['openings'], scene['display_estimates'])


NOTE = ('Walls follow the owner\'s red wall markup plan. They replace walls built from Wall annotations and room '
        'outlines. Marked doors keep wall above the door head; windows keep wall below the sill and above the head. '
        'Door leaves still come from the saved door objects.')
ROOM_CLIP_FT = 1.0


def capture_spec(root, level, references):
    """Load a level's red wall spec and pin it and its plan in a capture's reference checksums."""
    from reconstruct_room import digest
    spec = load(root, level)
    if spec:
        for name in (f'house-plan/_reconstruction/{level}-redwalls.json', spec['source_image']):
            references[name] = digest((root / name).read_bytes())
    return spec


def apply_floor(bundle, level, scene, report, scenes, reports):
    """Red markup supersedes Wall annotations and room-outline walls in a floor's room and overview previews."""
    from reconstruct_room import Adapter
    spec = bundle['red_walls']
    # Floor 1 snapshots predate template_code; its builder also defaults to room D.
    item = bundle['studies'][bundle.get('template_code', 'd')]
    matrix = Adapter(item['floor'], item['building']).matrix
    superseded = sorted(r['annotation_id'] for r in bundle['annotations']['furnishings']
                        if not r['deleted'] and r['data']['floor_key'] == level
                        and r['data']['shape_type'] in ('wall', 'wall_polygon'))
    for code, room in scenes.items():
        conflicts = apply(room, spec, matrix, ROOM_CLIP_FT)
        room['notes'] = [*room['notes'], NOTE]
        reports[code]['warnings'] += [f"{c['label']}: overlaps a red wall by {c['overlap_ft']} ft" for c in conflicts]
    conflicts = apply(scene, spec, matrix)
    scene['notes'] = [*scene['notes'], NOTE]
    report['warnings'] += [f"Red walls: {c['label']} overlaps a red wall by {c['overlap_ft']} ft" for c in conflicts]
    report['red_walls'] = {'image': spec['source_image'], 'sha256': spec['source_sha256'],
                           'marker_style': spec.get('marker_style', 'white-lines'),
                           'wall_polygons': len(spec['walls_px']),
                           'doors': sum(o['kind'] == 'door' for o in spec['openings']),
                           'windows': sum(o['kind'] == 'window' for o in spec['openings']),
                           'corrections': spec.get('corrections', []),
                           'unbounded_markers': [{'id': o['id'], 'line_px': o['line_px'], 'reason': o['reason']}
                                                 for o in spec['skipped_markers']],
                           'openings_overlapping_red_walls': conflicts,
                           'superseded_wall_annotations': superseded}
    report['geometry_policy'] = NOTE


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('level', help='Floor key, for example floor3')
    parser.add_argument('image', help='Red wall plan, relative to the project folder')
    parser.add_argument('--preview', type=Path, help='Also write a review image here')
    parser.add_argument('--markers', choices=MARKER_STYLES,
                        help='Marker style. Default: the existing spec\'s style, else door-symbols')
    parser.add_argument('--set', action='append', default=[], metavar='NAME=VALUE',
                        help='Override one parameter for this floor, for example red_value_min=175. Kept on re-extraction')
    args = parser.parse_args()
    out = path(args.level)
    old = json.loads(out.read_text(encoding='utf-8')) if out.exists() else {}
    # Specs written before marker styles existed used white lines.
    style = args.markers or old.get('marker_style', 'white-lines' if old else 'door-symbols')
    overrides = dict(old.get('parameter_overrides', {}))
    for item in args.set:
        name, _, value = item.partition('=')
        overrides[name] = json.loads(value)
    spec = extract(args.level, args.image, corrections=old.get('corrections', []), style=style, overrides=overrides)
    out.write_text(json.dumps(spec, indent=1) + '\n', encoding='utf-8', newline='\n')
    if args.preview:
        preview(spec, ROOT, args.preview)
    print(json.dumps({'spec': str(out.relative_to(ROOT)), 'wall_polygons': len(spec['walls_px']),
                      'doors': sum(o['kind'] == 'door' for o in spec['openings']),
                      'windows': sum(o['kind'] == 'window' for o in spec['openings']),
                      'skipped_markers': [(o['id'], o['line_px'], o['reason']) for o in spec['skipped_markers']]}, indent=1))


if __name__ == '__main__':
    raise SystemExit(main())
