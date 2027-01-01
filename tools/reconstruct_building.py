"""Build a local, read-only structural study from current saved plan evidence."""
import argparse
import json
import math
from pathlib import Path
import re
import sqlite3

from shapely.affinity import scale
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.ops import unary_union

import rooms
from room_geometry import compose, point, transform
from reconstruct_benchtops import benchtop_feature, build_benchtops
from reconstruct_room import (
    FT, WALL_TYPES, court_roof, digest, door_leaves, json_bytes, read_annotations, read_json, relative_url,
    serialize_fixture_parts, serialize_polygons, source_path,
)

ROOT = Path(__file__).resolve().parents[1]
# Lower-level walls stay below a sunken entry landing and below its threshold out to the street, this far beyond the landing.
ENTRY_THRESHOLD_REACH_M = 1.0
# Near a stair or a well, walls rise to the floor above's surface; near a grand-stair well, to their full height.
STAIR_SHAFT_MARGIN_M = 0.4


def ring_segments(geometry):
    for p in ([geometry] if geometry.geom_type == 'Polygon' else geometry.geoms):
        for ring in [p.exterior, *p.interiors]:
            pts = list(ring.coords)
            for a, b in zip(pts, pts[1:]):
                if math.dist(a, b) > .025:
                    yield LineString([a, b])


def major_axis(polygon):
    pts = list(polygon.minimum_rotated_rectangle.exterior.coords)
    a, b = max(zip(pts, pts[1:]), key=lambda ab: math.dist(*ab))
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    c = polygon.centroid
    return LineString([(c.x - dx / 2, c.y - dy / 2), (c.x + dx / 2, c.y + dy / 2)]), polygon.area / length


def candidate_opening(line, hosts, tolerance, angle_deg):
    """Find compatible wall directions; no architectural verification is inferred."""
    if line.length <= .01:
        return [], None
    a, b = line.coords
    u = (b[0] - a[0], b[1] - a[1])
    hits = []
    for host in hosts:
        axis = host['line']; c, d = axis.coords
        if axis.length <= .01:
            continue
        v = (d[0] - c[0], d[1] - c[1])
        cosine = abs(u[0] * v[0] + u[1] * v[1]) / (line.length * axis.length)
        if cosine < math.cos(math.radians(angle_deg)):
            continue
        # Infinite-axis distance avoids accepting the end of a perpendicular wall.
        offset = abs(v[0] * (line.centroid.y - c[1]) - v[1] * (line.centroid.x - c[0])) / axis.length
        if offset <= tolerance + host['thickness'] / 2 and line.distance(axis) <= tolerance + host['thickness'] / 2:
            hits.append({**host, 'offset': offset})
    if not hits:
        return [], None
    depth = max(h['offset'] + h['thickness'] / 2 for h in hits) + .03
    return [h['id'] for h in hits], line.buffer(depth, cap_style='flat')


def layers(walls, openings, height):
    breaks = sorted({0, height, *[v for o in openings if o['cut'] is not None for v in [o['bottom'], o['top']]]})
    output = []
    for low, high in zip(breaks, breaks[1:]):
        if low >= height or high <= low:
            continue
        cuts = [o['cut'] for o in openings if o['cut'] is not None and low >= o['bottom'] - 1e-8 and high <= o['top'] + 1e-8]
        output.append({'bottom_m': low, 'top_m': high, 'geometry': walls.difference(unary_union(cuts))})
    return output


def closet_shell(annotation, wall_height):
    """A hollow shell inside the saved outer footprint; dimensions are estimates."""
    polygon = annotation['g']
    points = list(polygon.exterior.coords)
    shortest = min(math.dist(a, b) for a, b in zip(points, points[1:]))
    panel = min(.06, shortest / 4)
    height = min(2.4, wall_height)
    center = polygon.buffer(-panel / 2, join_style=2)
    hosts = [{'id': f"{annotation['id']}:panel-{n}", 'line': edge, 'thickness': panel,
              'closet_id': annotation['id']}
             for n, edge in enumerate(ring_segments(center))]
    return {'id': annotation['id'], 'height': height, 'panel': panel, 'g': polygon,
            'shell': polygon.difference(polygon.buffer(-panel, join_style=2)), 'hosts': hosts}


def closet_door_host(line, hosts, tolerance, angle):
    """Propose one nearby panel, requiring the entire door span to fit its edge."""
    hits = []
    for host in hosts:
        ids, _ = candidate_opening(line, [host], tolerance, angle)
        if not ids:
            continue
        axis = host['line']
        distances = [axis.project(Point(p)) for p in line.coords]
        # project() clamps to the segment; check the unbounded coordinates too.
        a, b = axis.coords
        u = ((b[0] - a[0]) / axis.length, (b[1] - a[1]) / axis.length)
        along = [sum((p[i] - a[i]) * u[i] for i in (0, 1)) for p in line.coords]
        if min(along) < -.03 or max(along) > axis.length + .03:
            continue
        projected = LineString([axis.interpolate(v) for v in distances])
        if projected.length <= .01:
            continue
        hits.append((line.distance(axis), host, projected))
    hits.sort(key=lambda hit: (hit[0], hit[1]['id']))
    if not hits:
        return None, None, False
    if len(hits) > 1 and hits[1][0] - hits[0][0] < .02:
        return None, None, True
    return hits[0][1], hits[0][2], False


def stair_core(geometry, fraction):
    """An explicit preview hypothesis, retaining the surrounding landing ring."""
    return geometry.intersection(scale(geometry, xfact=fraction, yfact=fraction, origin='centroid'))


def capture(root, config, database):
    floor_config = root / 'house-plan/_spatial-reference/floors.json'
    floors = read_json(floor_config)['floors']
    paths = [floor_config, root / 'house-plan/_reconstruction/building.json', root / 'house-plan/_room-names.json',
             root / 'house-plan/_room-evidence/vertical-dimensions.json']
    schedule_path = config.get('elevation_schedule')
    if schedule_path:
        paths.append(root / schedule_path)
    paths.extend(root / p for p in config.get('spiral_reconstruction', {}).get('source_pages', []))
    service = config.get('service_reconstruction', {})
    paths.extend(root / p for p in service.get('source_paths', []))
    paths.extend(root / s['path'] for s in config.get('exterior_facade', {}).get('sources', []))
    mechanical = config.get('subcellar_mechanical')
    if mechanical:
        paths.append(root / mechanical['trace'])
        if mechanical.get('warp'):
            paths.append(root / mechanical['warp'])
    if service.get('source_photo_directory'):
        paths.extend(sorted((root / service['source_photo_directory']).glob('*.png')))
    for study in config.get('level_studies', {}).values():
        paths.extend(root / p for p in study.get('evidence_paths', []))
    for f in floors:
        paths += [root / f['svg'], root / f['trace_image'], root / f"house-plan/_spatial-reference/{f['key']}-spaces.json"]
        paths += [root / f"house-plan/{directory}/{f['key']}.json" for directory in ['_room-boundaries', '_room-corrections']]
        if f.get('room_layout'):
            paths.append(root / f['room_layout'])
    hashes = {p.relative_to(root).as_posix(): digest(p.read_bytes()) for p in paths if p.exists()}
    annotations = read_annotations(database)
    # Reuse the same SQLite transaction for the detailed rooms and every level.
    from reconstruct_floor1 import capture_floor
    detailed = capture_floor(root, database, annotations)
    detailed.pop('annotations')
    from reconstruct_floor2 import capture_floor as capture_floor2
    second = capture_floor2(root, database, annotations, grand_study=detailed['studies']['d'])
    second.pop('annotations')
    from reconstruct_floor3 import capture_floor as capture_floor3
    third = capture_floor3(root, database, annotations)
    third.pop('annotations')
    from reconstruct_floor4 import capture_floor as capture_floor4
    fourth = capture_floor4(root, database, annotations)
    fourth.pop('annotations')
    from reconstruct_floor5 import capture_floor as capture_floor5
    fifth = capture_floor5(root, database, annotations)
    fifth.pop('annotations')
    from reconstruct_floor6 import capture_floor as capture_floor6
    sixth = capture_floor6(root, database, annotations)
    sixth.pop('annotations')
    from reconstruct_floor7 import capture_floor as capture_floor7
    seventh = capture_floor7(root, database, annotations)
    seventh.pop('annotations')
    for study in [detailed, second, third, fourth, fifth, sixth, seventh]:
        for name, checksum in {**study['configuration_checksums'], **study['reference_files']}.items():
            if name in hashes and hashes[name] != checksum:
                raise ValueError('Plan inputs changed during capture; run again after the save completes')
            hashes[name] = checksum
    names = read_json(root / 'house-plan/_room-names.json')['names']
    captured = []
    for f in floors:
        spaces, basis, dimensions = rooms.load_spaces(root, f)
        entry = {'config': f, 'basis': basis, 'dimensions_px': dimensions}
        if f.get('room_layout'):
            layout = read_json(root / f['room_layout'])
            entry['layout_openings'] = layout_openings(layout)
            entry['layout_fixtures'] = layout_fixtures(layout)
        captured.append({**entry, 'spaces': [
            {'id': s['space_id'], 'label': names.get(s['space_id'], {}).get('name') or s.get('source_description') or s['space_id'],
             'room_label': s.get('room_label', s.get('source_label')), 'classification': s.get('spatial_classification', 'unknown'),
             'authored': bool(s.get('authored_boundary')), 'corrected': bool(s.get('correction')),
             'geometry': mapping(s['geometry'])} for s in spaces]})
    vertical = read_json(root / 'house-plan/_room-evidence/vertical-dimensions.json')
    schedule = read_json(root / schedule_path) if schedule_path else None
    if any(digest(source_path(root, p).read_bytes()) != h for p, h in hashes.items()):
        raise ValueError('Plan inputs changed during capture; run again after the save completes')
    photo_path = root / 'house-plan/_room-extracts/photographs.json'
    photos = {p['image_id']: p['source_path'] for p in read_json(photo_path)['photographs']}
    return {'schema_version': '1.10.0', 'config': config, 'floors': captured,
            'floor1_study': detailed, 'floor2_study': second, 'floor3_study': third,
            'floor4_study': fourth, 'floor5_study': fifth, 'floor6_study': sixth, 'floor7_study': seventh,
            'annotations': {k: annotations[k] for k in ['schema_version', 'cameras', 'furnishings']},
            'vertical_evidence': vertical, 'elevation_schedule': schedule,
            'subcellar_mechanical': read_json(root / mechanical['trace']) if mechanical else None,
            'subcellar_mechanical_warp': (read_json(root / mechanical['warp'])['forward']
                                          if mechanical and mechanical.get('warp') else None),
            'source_checksums': hashes, 'photos': photos}


def study_registration(study, trace_hash):
    """A preview-only adapter; never replace the editor's native frame."""
    if study.get('trace_sha256') != trace_hash:
        raise ValueError('Stale building-study registration frame')
    matrix = study['source_to_building']
    if (len(matrix) != 6 or not all(math.isfinite(v) for v in matrix)
            or abs(matrix[0] * matrix[3] - matrix[1] * matrix[2]) < 1e-12):
        raise ValueError('Invalid building-study registration')
    checks = [{**c, 'residual_m': math.dist(point(matrix, c['source_px']), c['building_m'])}
              for c in study.get('landmarks', [])]
    return matrix, {'status': study['status'], 'method': study['method'],
                    'source_to_building': matrix, 'landmarks': checks,
                    'notes': study.get('notes', [])}


def layout_openings(layout):
    """Doors, windows and open passages of a reconstructed room layout, in trace pixels.

    A floor whose rooms come from a layout file (floors.json room_layout) takes its openings
    from the same file, so the rooms are not sealed. Saved door objects still add cuts.
    """
    frame = layout['trace_frame']
    (ox, oy), (sx, sy) = frame['origin_px'], frame['px_per_ft']
    to_px = lambda x, y: [round(ox + sx * x, 3), round(oy + sy * y, 3)]
    result = []
    street = layout['interior_ft'][1]
    for item in layout['doors']:
        x1, y1, x2, y2 = item['at']
        if item['kind'] != 'window' and y1 == y2 == street:
            continue  # Street doors sit above the floor; building.json street_doors models them.
        kind = {'window': 'window', 'opening': 'open_space'}.get(item['kind'], 'door')
        if kind == 'open_space':
            area = LineString([(x1, y1), (x2, y2)]).buffer(0.7, cap_style='flat')
            points = [to_px(x, y) for x, y in list(area.exterior.coords)[:-1]]
        else:
            points = [to_px(x1, y1), to_px(x2, y2)]
        result.append({'id': f"LAYOUT-{item['id']}", 'label': item['id'], 'type': kind, 'points_px': points,
                       'notes': item.get('note', ''), 'confidence': item.get('confidence', 'unknown')})
    return result


FT_M = 0.3048
STEEL, STEEL_TOP, WHITE, WHITE_TOP, KICK, BURNERS = '#aeb5b8', '#d9dee0', '#efefea', '#f7f7f3', '#34383a', '#2b2e30'


def layout_fixtures(layout):
    """Kitchen fit-out items of a room layout (fixtures with a kitchen_no key) as rough 3D boxes in trace pixels.

    Each item gives plan parts with a bottom, a top and a colour. Sizes come from photo measurement;
    heights are from the layout (height_ft, bottom_ft) and are partly assumed.
    """
    frame = layout['trace_frame']
    (ox, oy), (sx, sy) = frame['origin_px'], frame['px_per_ft']
    to_px = lambda x, y: [round(ox + sx * x, 3), round(oy + sy * y, 3)]
    rect_px = lambda x0, y0, x1, y1: [to_px(x0, y0), to_px(x1, y0), to_px(x1, y1), to_px(x0, y1)]
    result = []
    for item in layout['fixtures']:
        if 'kitchen_no' not in item or item.get('plan_only'):
            continue
        x0, y0, x1, y1 = item['rect']
        kind, white = item['kind'], item.get('finish') == 'white'
        top, bottom = item['height_ft'] * FT_M, item.get('bottom_ft', 0) * FT_M
        inset = 0.15  # ft: toe-kick and table-leg inset
        parts = []
        if kind == 'counter':
            parts += [(rect_px(x0 + inset, y0 + inset, x1 - inset, y1 - inset), 0, .1, KICK),
                      (rect_px(x0, y0, x1, y1), .1, top - .04, WHITE if white else STEEL),
                      (rect_px(x0, y0, x1, y1), top - .04, top, WHITE_TOP if white else STEEL_TOP)]
        elif kind == 'table':
            leg = .15
            for lx, ly in ((x0 + inset, y0 + inset), (x1 - inset - leg, y0 + inset),
                           (x0 + inset, y1 - inset - leg), (x1 - inset - leg, y1 - inset - leg)):
                parts.append((rect_px(lx, ly, lx + leg, ly + leg), 0, top - .04, STEEL))
            parts.append((rect_px(x0, y0, x1, y1), top - .04, top, STEEL_TOP))
        else:
            colour = WHITE if white else STEEL
            parts.append((rect_px(x0, y0, x1, y1), bottom, top, colour))
            if item['id'] in ('K-08', 'K-09'):  # range and char-broiler: dark cooking surface
                parts.append((rect_px(x0 + .2, y0 + .2, x1 - .2, y1 - .2), top, top + .02, BURNERS))
        result.append({'id': f"LAYOUT-{item['id']}", 'label': item['name'], 'type': 'kitchen_fixture',
                       'points_px': rect_px(x0, y0, x1, y1),
                       'parts': [{'points_px': pts, 'bottom_m': round(b, 3), 'top_m': round(t, 3), 'color': c}
                                 for pts, b, t, c in parts],
                       'notes': ' '.join(filter(None, [f"Kitchen item {item['kitchen_no']}." if item['kitchen_no'] else '',
                                                       f"Measured size {item['size_in']} in." if item.get('size_in') else '',
                                                       item.get('note', ''),
                                                       'Rough box from the room layout; photo measurement, about 7% scale uncertainty.'])),
                       'confidence': item.get('confidence', 'unknown')})
    return result


def floor_scene(entry, records, cameras, config, elevation, trace_hash, *, plan_reference_spaces=(),
                plan_only_openings=(), parapets=(), thresholds_px=()):
    f = entry['config']; study = config.get('level_studies', {}).get(f['key'], {})
    metric = f['source_to_floor'] is not None and f['floor_to_building'] is not None and elevation is not None
    matrix = compose(f['floor_to_building'], f['source_to_floor']) if metric else [1, 0, 0, 1, 0, 0]
    registration = None
    if study:
        matrix, registration = study_registration(study, trace_hash)
        metric = elevation is not None
        if not metric:
            matrix = [1, 0, 0, 1, 0, 0]
    source_spaces = [dict(s) for s in entry['spaces']]
    existing_ids = {s['id'] for s in source_spaces}
    for s in study.get('preview_spaces', []):
        if s['id'] in existing_ids:
            raise ValueError(f"Duplicate preview space: {s['id']}")
        geometry = Polygon(s['points_px'])
        if geometry.is_empty or not geometry.is_valid:
            raise ValueError(f"Invalid preview space: {s['id']}")
        source_spaces.append({k: v for k, v in s.items() if k != 'points_px'} | {
            'geometry': mapping(geometry), 'authored': False, 'corrected': False, 'preview_only': True})
        existing_ids.add(s['id'])
    for s in source_spaces:
        s.update(study.get('space_settings', {}).get(s['id'], {}))
        if s['id'] in plan_reference_spaces:
            s.update(model_role='plan_reference',
                     interpretation_note='Saved plan outline with unresolved floor coverage.')
        if s['id'] in config.get('service_reconstruction', {}).get('roof_reference_spaces', {}).get(f['key'], []):
            s.update(classification='exterior', model_role='roof_reference',
                     interpretation_note='Shed roof beside the service stairs, identified on EFTA00025136; flat reference surface only, roof pitch/elevation unmeasured.')
    spaces = [{**s, 'g': transform(shape(s['geometry']), matrix)} for s in source_spaces]
    features, annotations, warnings = [], [], list(study.get('notes', []))
    if registration:
        warnings.extend(f"{c['label']}: {c['residual_m']:.2f} m landmark discrepancy; registration is provisional."
                        for c in registration['landmarks'] if c['residual_m'] > study.get('landmark_tolerance_m', 1))
    for r in records:
        if r['deleted'] or r['data']['floor_key'] != f['key']:
            continue
        d = r['data']; frame = d['frame']
        if (frame['trace_sha256'] != trace_hash or frame['trace_image'] != f['trace_image']
                or frame['dimensions_px'] != entry['dimensions_px'] or frame['coordinate_frame'] != 'native_trace_pixels'):
            raise ValueError(f"Stale annotation frame: {r['annotation_id']}")
        pts = [point(matrix, p) for p in d['points_px']]
        kind = d['shape_type']
        geom = LineString(pts) if kind in ('door', 'window') else Polygon(pts)
        if not geom.is_valid or geom.is_empty:
            raise ValueError(f"Invalid annotation geometry: {r['annotation_id']}")
        a = {**benchtop_feature(r['annotation_id'], d, geom), 'object_id': d.get('object_id', ''),
             'points': pts, 'points_px': d['points_px'], 'notes': d.get('notes', ''), 'confidence': d.get('confidence', 'unknown'),
             'photo_ids': d.get('photo_ids', []), 'revision': r['revision']}
        annotations.append(a)
    for o in entry.get('layout_openings', []):
        pts = [point(matrix, p) for p in o['points_px']]
        geom = LineString(pts) if o['type'] in ('door', 'window') else Polygon(pts)
        annotations.append({**o, 'g': geom, 'object_id': '', 'points': pts, 'photo_ids': [], 'revision': 0,
                            'source': 'room_layout'})
    for o in entry.get('layout_fixtures', []):
        pts = [point(matrix, p) for p in o['points_px']]
        parts = [{k: v for k, v in part.items() if k != 'points_px'} |
                 {'polygons': serialize_polygons(Polygon([point(matrix, q) for q in part['points_px']]))}
                 for part in o['parts']]
        annotations.append({k: v for k, v in o.items() if k != 'parts'} | {
            'g': Polygon(pts), 'object_id': '', 'points': pts, 'photo_ids': [], 'revision': 0,
            'source': 'room_layout', 'fixture_parts': parts})
    region = unary_union([s['g'] for s in spaces])
    w, h = entry['dimensions_px']
    bounds = region.bounds if not region.is_empty else transform(
        Polygon([(0, 0), (w, 0), (w, h), (0, h)]), matrix).bounds
    result = {'key': f['key'], 'label': f['floor_id'], 'metric': metric, 'elevation_m': elevation,
              'display_rotation_clockwise_deg': f.get('display_rotation_clockwise_deg', 0),
              'registration': registration,
              'bounds': list(bounds), 'trace_path': f.get('editor_image', f['trace_image']),
              'dimensions_px': entry['dimensions_px'], 'spaces': [], 'objects': [], 'openings': [], 'stairs': [],
              'walls': [], 'floor': [], 'cameras': [], 'closets': [], 'warnings': warnings}
    for s in spaces:
        result['spaces'].append({k: v for k, v in s.items() if k not in ('g', 'geometry')} | {
            'polygons': serialize_polygons(s['g']), 'source_polygons': serialize_polygons(shape(s['geometry']))})
    for a in annotations:
        features.append({k: v for k, v in a.items() if k != 'g'})
    result['objects'] = features
    for r in cameras:
        if r['deleted'] or r['data']['floor_key'] != f['key']:
            continue
        d = r['data']
        if d['frame']['trace_sha256'] != trace_hash:
            raise ValueError(f"Stale camera frame: {r['annotation_id']}")
        result['cameras'].append({'id': r['annotation_id'], 'point': point(matrix, [d['x_px'], d['y_px']]),
                                  'heading_deg': d['heading_deg']})
    if not metric:
        result['floor'] = serialize_polygons(region)
        warnings.append('Plan only: metric scale, building alignment and elevation remain unresolved.')
        return result
    thickness, height = config['wall_thickness_m'], config['wall_height_m']
    benchtops, benchtop_warnings = build_benchtops(annotations, height)
    warnings.extend(benchtop_warnings)
    for feature in features:
        if feature['id'] in benchtops:
            fitted = benchtops[feature['id']]
            feature.update(fitted, fixture_parts=serialize_fixture_parts(fitted['fixture_parts']))
    from spiral_stairs import layout, enclosure_hosts
    spiral_spec = config.get('spiral_reconstruction')
    spiral_layout = layout(spiral_spec, f['key'])
    segment_ids = set(spiral_spec['levels'][f['key']]['segment_space_ids']) if spiral_layout else set()
    for space in result['spaces']:
        if space['id'] in segment_ids:
            space['model_role'] = 'photo_mapping_sector'
    hosts = []
    for s in spaces:
        if (s['id'] in segment_ids or s['id'] in plan_reference_spaces or not study.get('infer_walls', True)
                or s['classification'] in ('exterior', 'open_to_below', 'elevator_shaft')):
            continue
        for n, line in enumerate(ring_segments(s['g'])):
            hosts.append({'id': f"{s['id']}:edge-{n}", 'line': line, 'thickness': thickness})
    # Authored footprints replace nearby inferred boundary walls.
    authored = [a for a in annotations if a['type'] in WALL_TYPES]
    inferred = unary_union([h['line'].buffer(thickness / 2, cap_style='square') for h in hosts])
    if spiral_layout:
        # The old whole-stair boundary and sector edges are evidence regions.
        # Replace inferred walls within this system with one open-access perimeter.
        inferred = inferred.difference(spiral_layout['envelope'].buffer(thickness * 1.5))
        hosts = [h for h in hosts if not spiral_layout['envelope'].buffer(thickness).covers(h['line'])]
        perimeter = enclosure_hosts(spiral_spec, f['key'], thickness)
        hosts.extend(perimeter)
        inferred = inferred.union(unary_union([h['line'].buffer(thickness / 2, cap_style='flat') for h in perimeter]))
    if authored:
        inferred = inferred.difference(unary_union([a['g'].buffer(.10) for a in authored]))
    for a in authored:
        if a['type'] == 'wall_polygon':
            # A multi-sided footprint has no single reliable axis for opening projection.
            continue
        axis, width = major_axis(a['g'])
        hosts.append({'id': a['id'], 'line': axis, 'thickness': width})
    walls = unary_union([inferred, *[a['g'] for a in authored]])
    closets = [closet_shell(a, height) for a in annotations if a['type'] == 'closet']
    closet_hosts = [host for closet in closets for host in closet['hosts']]
    cuts = []
    for a in annotations:
        if a['type'] not in ('door', 'window', 'open_space'):
            continue
        if a['id'] in plan_only_openings:
            result['openings'].append({'id': a['id'], 'type': a['type'], 'label': a['label'],
                                       'points': a['points'], 'host_ids': [], 'status': 'plan evidence only',
                                       'bottom_m': 0, 'top_m': 0, 'closet_id': None, 'removed_wall_area_m2': 0})
            continue
        closet_host, projected, ambiguous = (closet_door_host(a['g'], closet_hosts,
            config['opening_tolerance_m'], config['opening_angle_deg'])
            if a['type'] == 'door' else (None, None, False))
        if a['type'] == 'open_space':
            host_ids, cut = [], a['g']
            low, high = 0, height
            status = 'candidate passage'
        elif ambiguous:
            host_ids, cut = [], None
            low, high = 0, config['door_height_m']
            status = 'unresolved closet association'
        else:
            host_ids, cut = candidate_opening(a['g'], [*hosts, *([closet_host] if closet_host else [])], config['opening_tolerance_m'], config['opening_angle_deg'])
            low, high = (0, config['door_height_m']) if a['type'] == 'door' else (config['window_sill_m'], config['window_head_m'])
            status = 'candidate closet cut' if closet_host else 'candidate cut' if cut is not None else 'unresolved wall association'
        removed_area = walls.intersection(cut).area if cut is not None else 0
        if closet_host:
            closet = next(c for c in closets if c['id'] == closet_host['closet_id'])
            closet_cut = projected.buffer(closet['panel'] / 2 + .005, cap_style='flat')
            removed_area += closet['shell'].intersection(closet_cut).area
        if cut is not None and removed_area < 1e-8:
            status = 'already clear passage' if a['type'] == 'open_space' else 'already clear candidate'
        cuts.append({'id': a['id'], 'cut': cut, 'bottom': low, 'top': high,
                     'closet_cut': closet_cut if closet_host else None,
                     'closet_id': closet_host['closet_id'] if closet_host else None})
        result['openings'].append({'id': a['id'], 'type': a['type'], 'label': a['label'], 'points': a['points'],
                                   'host_ids': host_ids, 'status': status, 'bottom_m': low, 'top_m': high,
                                   'closet_id': closet_host['closet_id'] if closet_host else None,
                                   'removed_wall_area_m2': removed_area})
        if closet_host:
            source = next(r['data'] for r in records if r['annotation_id'] == a['id'])
            swing = source.get('swing_side', 'in')
            if matrix[0] * matrix[3] - matrix[1] * matrix[2] < 0:
                # Native image Y usually points down; metric Y points up.
                swing = 'out' if swing == 'in' else 'in'
            leaves = door_leaves({'hinge_side': source.get('hinge_side', 'left'),
                                  'swing_side': swing,
                                  'door_leaves': source.get('door_leaves', 1)}, projected, 75, .035)
            closet.setdefault('doors', []).append({'id': a['id'], 'bottom_m': .02,
                'top_m': min(high, closet['height'] - closet['panel']),
                'polygons': serialize_polygons(unary_union(leaves))})
    for closet in closets:
        own_cuts = [{**cut, 'cut': cut['closet_cut'], 'top': min(cut['top'], closet['height'] - closet['panel'])}
                    for cut in cuts if cut['closet_id'] == closet['id']]
        result['closets'].append({'id': closet['id'], 'height_m': closet['height'],
            'panel_thickness_m': closet['panel'], 'door_pose_deg': 75,
            'walls': [{'bottom_m': layer['bottom_m'], 'top_m': layer['top_m'],
                       'polygons': serialize_polygons(layer['geometry'])}
                      for layer in layers(closet['shell'], own_cuts, closet['height'])],
            'roof': {'bottom_m': closet['height'] - closet['panel'], 'top_m': closet['height'],
                     'polygons': serialize_polygons(closet['g'])}, 'doors': closet.get('doors', [])})
        if not own_cuts:
            warnings.append(f"{closet['id']}: no door associated with closet perimeter; review opening markers.")
    wall_layers = layers(walls, cuts, height)
    result['walls'] = [{'bottom_m': x['bottom_m'], 'top_m': x['top_m'], 'polygons': serialize_polygons(x['geometry'])}
                       for x in wall_layers if not x['geometry'].is_empty]
    for run in [*study.get('parapets', []), *parapets]:
        axis = transform(LineString(run['points_px']), matrix)
        bottom = run.get('elevation_offset_m', 0)
        result['walls'].append({'bottom_m': bottom, 'top_m': bottom + run.get('height_m', 1.05),
                               'kind': 'estimated parapet', **({'color': run['color']} if 'color' in run else {}),
                               'polygons': serialize_polygons(
                                   axis.buffer(run.get('thickness_m', .18) / 2, cap_style='square'))})
    voids = []
    # Frozen JSON uses sorted keys. Keep union order and emitted arrays identical
    # when replaying it instead of relying on the live config's insertion order.
    for system_id, system in sorted(config['stairs'].items()):
        sid = system['spaces'].get(f['key']); s = next((s for s in spaces if s['id'] == sid), None)
        if not s:
            continue
        core = stair_core(s['g'], config['stair_core_scale'])
        if system_id == 'spiral' and spiral_layout:
            core = spiral_layout['opening']
        has_cut = f['key'] in system['opening_floors'] or (system_id == 'spiral' and spiral_layout is not None
                                                          and not core.is_empty)
        if has_cut:
            voids.append(core)
        result['stairs'].append({'system': system_id, 'label': system['label'], 'space_id': sid, 'color': system['color'],
                                 'point': spiral_spec['center_m'] if system_id == 'spiral' and spiral_layout else list(core.centroid.coords)[0], 'opening': has_cut,
                                 'elevation_offset_m': s.get('surface_elevation_m', 0),
                                 'polygons': serialize_polygons(core), 'status': 'drawing-led stair route; floor landing retained' if system_id == 'spiral' and spiral_layout else 'estimated inner core; perimeter retained'})
    for s in spaces:
        if s['classification'] == 'open_to_below' or s['id'] in config['candidate_void_spaces'].get(f['key'], []):
            voids.append(s['g'] if s['classification'] == 'open_to_below' else stair_core(s['g'], config['stair_core_scale']))
        if s['classification'] == 'elevator_shaft' or s['id'] in study.get('shaft_void_spaces', []):
            voids.append(s['g'].buffer(-.08))
    void = unary_union(voids)
    # Close only narrow untraced wall strips; do not fill large unclassified gaps or courtyards.
    if plan_reference_spaces:
        reference = unary_union([s['g'] for s in spaces if s['id'] in plan_reference_spaces])
        region = region.difference(reference)
    slab = region.buffer(thickness).buffer(-thickness).difference(void)
    if thresholds_px:
        thresholds = [transform(Polygon(points), matrix) for points in thresholds_px]
        if any(not part.is_valid or part.area <= 0 or not part.intersects(region) for part in thresholds):
            raise ValueError('Invalid floor threshold footprint')
        slab = slab.union(unary_union(thresholds)).difference(void)
    if plan_reference_spaces:
        slab = slab.difference(reference)
    if spiral_layout:
        slab = slab.union(spiral_layout['envelope']).difference(void)
    result['floor'] = serialize_polygons(slab)
    if any(s.get('surface_elevation_m', 0) for s in spaces):
        # A roof plan contains surfaces at several heights. Never place every roof
        # patch at the roof datum or cover an explicitly open-to-below region.
        offsets = sorted({s.get('surface_elevation_m', 0) for s in spaces})
        result['slabs'] = [{'bottom_m': offset - config['slab_thickness_m'], 'top_m': offset,
                           'polygons': serialize_polygons(unary_union([
                               s['g'] for s in spaces if s.get('surface_elevation_m', 0) == offset]).intersection(slab))}
                          for offset in offsets]
    for source, displayed in zip(spaces, result['spaces']):
        displayed['surface_polygons'] = serialize_polygons(source['g'].intersection(slab))
    result['voids'] = serialize_polygons(void)
    result['wall_height_m'] = height
    result['vertical_bounds_m'] = [min([0, *[s.get('surface_elevation_m', 0) for s in spaces]]) - config['slab_thickness_m'],
                                   max([height, *[w['top_m'] for w in result['walls']]])]
    result['slab_thickness_m'] = config['slab_thickness_m']
    result['counts'] = {'spaces': len(spaces), 'added': sum(s['authored'] for s in spaces),
                        'walls': len(authored), 'closets': len(closets), 'openings': len(result['openings']),
                        'unresolved': sum(o['status'].startswith('unresolved') for o in result['openings']),
                        'wall_cuts': sum(o['removed_wall_area_m2'] > 1e-8 for o in result['openings']),
                        'already_clear': sum(o['status'].startswith('already clear') for o in result['openings']),
                        'stair_cavities': sum(s['opening'] for s in result['stairs'])}
    return result


def metric(values):
    """Room studies already share building XY; only their feet units differ."""
    return [{'e': [[x * FT, y * FT] for x, y in p['e']],
             'h': [[[x * FT, y * FT] for x, y in ring] for ring in p['h']]} for p in values]


def detailed_floor(floor, scene, report):
    """Replace a structural shell in building metres; retain native inspection records."""
    floor['floor'] = metric(scene['room'])
    floor['walls'] = [{**wall, 'polygons': metric(wall['polygons'])} for wall in scene['walls']]
    floor['wall_height_m'] = max(w['top_m'] for w in floor['walls'])
    stair = scene.get('staircase')
    floor['vertical_bounds_m'] = [-floor['slab_thickness_m'], max(
        floor['wall_height_m'], stair['rise_m'] + stair['rail_height_m'] if stair else 0)]
    floor['bounds'] = [v * FT for v in scene['bounds_ft']]
    floor['floor_surfaces'] = [{**surface, 'polygons': metric(surface['polygons'])}
                               for surface in scene['floor_surfaces']]
    slab = unary_union([Polygon(p['e'], p['h']) for p in floor['floor']])
    for space in floor['spaces']:
        space['surface_polygons'] = serialize_polygons(unary_union([
            Polygon(p['e'], p['h']) for p in space['polygons']]).intersection(slab))
    # Detailed hosts include the built-in panels, avoiding a second structural closet.
    floor['closets'] = []
    floor['detail'] = {**scene, 'origin_z_ft': 0, 'root_offset': [0, 0, 0]}
    floor['detail_report'] = report
    floor['warnings'] = list(dict.fromkeys([*floor['warnings'], *report['warnings']]))
    openings = {o['id']: o for o in scene['openings']}
    for opening in floor['openings']:
        detail = openings[opening['id']]
        opening.update(status=detail['unresolved'] or ('plan evidence only' if detail.get('plan_only') else 'detailed room opening'),
                       host_ids=detail['host_id'], bottom_m=detail['bottom_m'], top_m=detail['top_m'])
    floor['counts'].update(detailed_rooms=len(report['rooms']), rendered_objects=len(scene['objects']),
                           unresolved=sum(bool(o['unresolved']) for o in scene['openings']))


def narrow_parts(geom, width):
    """The parts of a shape narrower than width."""
    if geom.is_empty:
        return geom
    core = geom.buffer(-width / 2, join_style=2).buffer(width / 2, join_style=2)
    return geom.difference(core)


def connect_grand_stair(floors, detail, min_opening_m=None):
    """Use the room study's actual upper void instead of the schematic inner core.

    The opening is the Room D outline less the landing, which is drawn separately. With
    min_opening_m, strips narrower than that between the two stay floor, not opening.
    """
    upper = next((f for f in floors if f['key'] == 'floor2' and f['metric']), None)
    if upper is None:
        return
    def geometry(values):
        return unary_union([Polygon(p['e'], p['h']) for p in values])
    opening = geometry(metric(detail['staircase']['opening']))
    if min_opening_m:
        opening = opening.difference(narrow_parts(opening, min_opening_m))
    grand = next(s for s in upper['stairs'] if s['system'] == 'grand')
    old_core = geometry(grand['polygons'])
    other_voids = geometry(upper['voids']).difference(old_core)
    void = other_voids.union(opening)
    envelope = geometry(upper['floor']).union(old_core)
    slab = envelope.difference(void)
    upper['floor'] = serialize_polygons(slab)
    upper['voids'] = serialize_polygons(void)
    for space in upper['spaces']:
        space['surface_polygons'] = serialize_polygons(geometry(space['polygons']).intersection(slab))
    for layer in upper.get('slabs', []):
        layer['polygons'] = serialize_polygons(geometry(layer['polygons']).union(old_core).difference(void))
    grand.update(polygons=serialize_polygons(opening), point=list(opening.centroid.coords)[0],
                 status='Room D study upper opening; detailed flights belong to F1')
    upper['warnings'].append('Grand-stair slab opening follows the detailed Room D study; dimensions remain estimated.')


def attach_court_roofs(floors, specs):
    """Place drawing-led court roofs over saved regions. Heights are metres above that floor."""
    for spec in specs or []:
        floor = next((f for f in floors if f['key'] == spec['floor'] and f['metric']), None)
        space = next((s for s in floor['spaces'] if s['id'] == spec['space_id']), None) if floor else None
        if space is None or not space['polygons']:
            continue
        bounds = unary_union([Polygon(p['e'], p['h']) for p in space['polygons']]).bounds
        floor.setdefault('court_roofs', []).append(court_roof(spec, bounds, floor['wall_height_m']))


def attach_street_doors(floors, specs, street):
    """Street doors below the ground floor, placed through their level's registration.

    Plan values are building metres. Heights are metres above that level's floor.
    """
    doors = []
    for spec in specs or []:
        floor = next((f for f in floors if f['key'] == spec['floor'] and f['metric'] and f.get('registration')), None)
        if floor is None or street is None:
            continue
        matrix = floor['registration']['source_to_building']
        a, b = (point(matrix, p) for p in spec['door_px'])
        axis = 0 if abs(b[0] - a[0]) >= abs(b[1] - a[1]) else 1
        sidewalk = street - floor['elevation_m']
        sill = sidewalk - spec['sill_below_street_m']
        if spec['height_m'] <= 0 or spec['sill_below_street_m'] < 0 or sill <= 0 or math.dist(a, b) < .3:
            raise ValueError(f"Invalid street door: {spec['id']}")
        wall = (a[1 - axis] + b[1 - axis]) / 2
        # The street is on the side of the wall away from the middle of the level.
        out = -1 if wall < (floor['bounds'][1 - axis] + floor['bounds'][3 - axis]) / 2 else 1
        record = {'id': spec['id'], 'label': spec['label'], 'type': 'street door', 'status': spec['status'],
                  'notes': ' '.join(spec['notes']), 'sources': spec['sources'], 'photo_ids': spec.get('photo_ids', []),
                  'along': 'xy'[axis], 'door_m': sorted([a[axis], b[axis]]), 'wall_m': wall, 'out': out,
                  'sidewalk_m': sidewalk, 'sill_m': sill, 'height_m': spec['height_m']}
        stair = spec.get('stair')
        if stair:
            def span(rect):
                p, q = point(matrix, rect[:2]), point(matrix, rect[2:])
                return [min(p[0], q[0]), min(p[1], q[1]), max(p[0], q[0]), max(p[1], q[1])]
            platform, flight = span(stair['platform_px']), span(stair['flight_px'])
            centre = (platform[axis] + platform[axis + 2]) / 2
            # The flight ends at the platform; its other end is on the level's floor.
            head, foot = sorted([flight[axis], flight[axis + 2]], key=lambda v: abs(v - centre))
            end = max([platform[axis], platform[axis + 2]], key=lambda v: abs(v - head))
            if stair['risers'] < 2 or stair['rail_height_m'] <= 0 or abs(head - foot) < .5:
                raise ValueError(f"Invalid street door stair: {spec['id']}")
            record['stair'] = {'foot_m': foot, 'head_m': head, 'end_m': end,
                               'side_m': [min(flight[1 - axis], platform[1 - axis]), max(flight[3 - axis], platform[3 - axis])],
                               'risers': stair['risers'], 'rail_height_m': stair['rail_height_m']}
        if spec.get('areaway'):
            if spec['sill_below_street_m'] <= 0 or spec['areaway']['risers'] < 1 or spec['areaway']['depth_m'] <= 0:
                raise ValueError(f"Invalid street door areaway: {spec['id']}")
            record['areaway'] = dict(spec['areaway'])
        floor.setdefault('street_doors', []).append(record)
        doors.append({'center_m': sum(record['door_m']) / 2, 'width_m': record['door_m'][1] - record['door_m'][0],
                      'bottom_m': floor['elevation_m'] + sill, 'top_m': floor['elevation_m'] + sill + spec['height_m'],
                      'label': spec['label']})
    return doors


def clear_entry_pits(floors):
    """Cap the walls of lower levels beneath a sunken entry landing, so that they stay below it."""
    levels = sorted((f for f in floors if f['metric']), key=lambda f: f['elevation_m'])
    for floor in levels:
        for stair in floor.get('detail', {}).get('entry_stairs', []):
            ends, side = sorted([stair['low_m'], stair['head_m']]), stair['side_m']
            pit = (box(side[0], ends[0], side[1], ends[1]) if stair['along'] == 'y'
                   else box(ends[0], side[0], ends[1], side[1])).buffer(stair['wall_m'] / 2, join_style=2)
            # The threshold under the street doors, from the landing out through the front wall, door width only.
            if stair.get('door_m'):
                out = 1 if stair['low_m'] > stair['head_m'] else -1
                reach = sorted([stair['low_m'], stair['low_m'] + out * ENTRY_THRESHOLD_REACH_M])
                door = stair['door_m']
                pit = pit.union(box(door[0], reach[0], door[1], reach[1]) if stair['along'] == 'y'
                                else box(reach[0], door[0], reach[1], door[1]))
            underside = floor['elevation_m'] - stair['drop_m'] - stair['slab_m']
            for lower in levels:
                cap = underside - lower['elevation_m']
                if lower['elevation_m'] >= floor['elevation_m']:
                    continue
                for key in ('walls', 'stacked_wall_infill'):
                    layers = []
                    for wall in lower.get(key, []):
                        footprint = unary_union([Polygon(p['e'], p['h']) for p in wall['polygons']])
                        inside = footprint.intersection(pit)
                        if wall['top_m'] <= cap + 1e-9 or wall.get('kind') or inside.area < 1e-9:
                            layers.append(wall)
                            continue
                        outside = footprint.difference(pit)
                        if outside.area > 1e-9:
                            layers.append({**wall, 'polygons': serialize_polygons(outside)})
                        if wall['bottom_m'] < cap - 1e-9:
                            layers.append({**wall, 'top_m': cap, 'polygons': serialize_polygons(inside)})
                    if key in lower:
                        lower[key] = layers


def cap_storeys(floors):
    """Stop every wall at the floor above, so that no wall shows through it or fills its doorways.

    Walls stop under the slab of the floor above. Within STAIR_SHAFT_MARGIN_M of a stair or a well, they stop
    at the floor above's surface, so shaft walls close the slab edge. Only walls around a grand-stair well
    keep their full height: there the floor above relies on the double-height hall walls.
    """
    levels = sorted((f for f in floors if f['metric']), key=lambda f: f['elevation_m'])
    outline = lambda polygons: unary_union([Polygon(p['e'], p.get('h', [])) for p in polygons or []])
    for floor, upper in zip(levels, levels[1:]):
        storey = upper['elevation_m'] - floor['elevation_m']
        ceiling = storey - upper.get('slab_thickness_m', 0)
        stairs = [s for level in (floor, upper) for s in level.get('stairs', [])]
        wells = unary_union([outline(level.get('voids')) for level in (floor, upper)])
        shafts = unary_union([outline(s.get('polygons')) for s in stairs] + [wells]).buffer(STAIR_SHAFT_MARGIN_M, join_style=2)
        grand = outline(upper.get('voids')).intersection(
            unary_union([outline(s.get('polygons')) for s in stairs if s.get('system') == 'grand']))
        halls = grand.buffer(STAIR_SHAFT_MARGIN_M, join_style=2) if grand.area > 1e-9 else Polygon()
        for key in ('walls', 'stacked_wall_infill'):
            layers = []
            for wall in floor.get(key, []):
                if wall['top_m'] <= ceiling + 1e-9:
                    layers.append(wall)
                    continue
                rest = outline(wall['polygons'])
                for zone, top in ((halls, wall['top_m']), (shafts, min(wall['top_m'], storey)), (None, ceiling)):
                    part = rest if zone is None else rest.intersection(zone)
                    rest = rest.difference(part) if zone is not None else Polygon()
                    if part.area > 1e-9 and wall['bottom_m'] < top - 1e-9:
                        layers.append({**wall, 'top_m': top, 'polygons': serialize_polygons(part)})
            floor[key] = layers


KEPT_OPEN_CLASSES = ('exterior', 'open_to_below', 'elevator_shaft')


def solid_floors(floors, gap_m, every_level=False):
    """Make red-wall floors one solid slab, open only at marked voids.

    Saved room outlines stop at wall faces, and red walls do not follow them. So the slab had
    holes between rooms, under passages and beside walls. Fill every hole that walls, slab and
    voids enclose, and every gap narrower than 2 * gap_m. Stair, shaft and open-to-below voids
    and exterior spaces stay as they are. With every_level, levels without red walls also get
    their enclosed holes filled, but not their gaps: no walls bound their outer edge.
    """
    def geometry(values):
        return unary_union([Polygon(p['e'], p.get('h', [])) for p in values or []])
    for floor in floors:
        red = bool(floor.get('detail_report', {}).get('red_walls'))
        if not floor['metric'] or floor.get('slabs') or not (red or every_level):
            continue
        slab = geometry(floor['floor'])
        walls = unary_union([geometry(w['polygons']) for w in floor['walls']
                             if w['bottom_m'] <= 1e-6 and w.get('kind') != 'estimated parapet'])
        kept = unary_union([geometry(floor.get('voids')), *[geometry(s['polygons']) for s in floor['spaces']
                                                            if s.get('classification') in KEPT_OPEN_CLASSES]])
        outline = slab.union(walls).union(kept)
        closed = outline.buffer(gap_m, join_style=2).buffer(-gap_m, join_style=2) if red else Polygon()
        enclosed = unary_union([Polygon(p.exterior) for p in getattr(outline, 'geoms', [outline])
                                if p.geom_type == 'Polygon'])
        added = closed.union(enclosed).difference(outline).difference(kept)
        if added.area < 1e-6:
            continue
        slab = slab.union(added)
        floor['floor'] = serialize_polygons(slab)
        floor['filled_floor_gaps_m2'] = round(added.area, 3)
        floor['warnings'].append(f'Floor filled between room outlines ({added.area:.1f} m2); '
                                 'openings come only from stair, shaft and open-to-below voids.')


def floor_gaps(floor, min_opening_m):
    """Openings in a level's floor that are not intended.

    A hole is an area the slab encloses that no void, stair, open space or wall base
    explains. A sliver is a part of a void narrower than min_opening_m that no wall
    covers. Pieces under 0.01 m2 are rounding noise.
    """
    def geometry(values):
        return unary_union([Polygon(p['e'], p.get('h', [])) for p in values or [] if len(p['e']) >= 3]).buffer(0)
    def pieces(geom):
        return [p for p in getattr(geom, 'geoms', [geom]) if p.geom_type == 'Polygon' and p.area >= .01]
    if not floor.get('metric'):
        return []
    slabs = floor.get('slabs')
    slab = unary_union([geometry(s['polygons']) for s in slabs]) if slabs else geometry(floor['floor'])
    voids = geometry(floor.get('voids'))
    walls = unary_union([geometry(w['polygons']) for w in floor.get('walls', []) if w['bottom_m'] <= 1e-6])
    explained = unary_union([voids, walls, *[geometry(s['polygons']) for s in floor.get('stairs', [])],
                             *[geometry(s['polygons']) for s in floor['spaces']
                               if s.get('classification') in KEPT_OPEN_CLASSES]])
    outline = slab.union(voids)
    enclosed = unary_union([Polygon(p.exterior) for p in pieces(outline)])
    gaps = [('hole', p) for p in pieces(enclosed.difference(slab).difference(explained))]
    gaps += [('sliver', p) for p in pieces(narrow_parts(voids, min_opening_m).difference(walls))]
    return [{'kind': kind, 'area_m2': round(p.area, 3), 'bounds_m': [round(c, 2) for c in p.bounds]}
            for kind, p in gaps]


def check_floor_gaps(floors, min_opening_m):
    """Record unintended floor openings on each level, as a count and a warning."""
    for floor in floors:
        gaps = floor_gaps(floor, min_opening_m)
        if not floor.get('metric'):
            continue
        floor.setdefault('counts', {})['floor_gaps'] = len(gaps)
        for gap in gaps:
            floor['warnings'].append(f"Unintended floor {gap['kind']} ({gap['area_m2']} m2) at "
                                     f"{gap['bounds_m']}; mark it as a void or close it.")


def join_floor_walls(floors, minimum_heights):
    """Estimate upper wall bands for the assembled view without stretching room details."""
    levels = sorted((f for f in floors if f['metric']), key=lambda f: f['elevation_m'])
    for floor in levels:
        floor['stacked_wall_infill'] = []
    for floor, upper in zip(levels, levels[1:]):
        ceiling = upper['elevation_m'] - floor['elevation_m'] - upper['slab_thickness_m']
        covered = Polygon()
        for wall in sorted(floor['walls'], key=lambda w: w['top_m'], reverse=True):
            if wall.get('kind') == 'estimated parapet':
                continue
            footprint = unary_union([Polygon(p['e'], p['h']) for p in wall['polygons']])
            # Only walls reaching a room's clear height continue upward. Low
            # built-in panels and parapets keep their authored display heights.
            if minimum_heights[floor['key']] - 1e-8 <= wall['top_m'] < ceiling - 1e-8:
                exposed = footprint.difference(covered)
                if not exposed.is_empty:
                    floor['stacked_wall_infill'].append({'bottom_m': wall['top_m'], 'top_m': ceiling,
                        'polygons': serialize_polygons(exposed)})
            covered = covered.union(footprint)


def build(bundle, root=ROOT):
    if bundle['schema_version'] not in ('1.0.0', '1.1.0', '1.2.0', '1.3.0', '1.4.0', '1.5.0', '1.6.0', '1.7.0', '1.8.0', '1.9.0', '1.10.0') or bundle['config']['schema_version'] not in ('1.0.0', '1.1.0', '1.2.0', '1.3.0', '1.4.0'):
        raise ValueError('Unsupported building snapshot/configuration')
    if bundle['schema_version'] == '1.2.0' and not bundle.get('floor1_study'):
        raise ValueError('Building snapshot 1.2.0 requires captured floor 1 studies')
    if bundle['schema_version'] == '1.3.0' and not all(bundle.get(k) for k in ['floor1_study', 'floor3_study']):
        raise ValueError('Building snapshot 1.3.0 requires captured floor 1 and floor 3 studies')
    if bundle['schema_version'] == '1.4.0' and (not bundle['config'].get('spiral_reconstruction') or
            not all(bundle.get(k) for k in ['floor1_study', 'floor3_study'])):
        raise ValueError('Building snapshot 1.4.0 requires spiral configuration and captured floor studies')
    cfg = bundle['config']
    if bundle['schema_version'] == '1.5.0' and not cfg.get('service_reconstruction'):
        raise ValueError('Building snapshot 1.5.0 requires service configuration')
    if bundle['schema_version'] == '1.6.0' and not cfg.get('exterior_facade'):
        raise ValueError('Building snapshot 1.6.0 requires exterior facade configuration')
    if bundle['schema_version'] == '1.7.0' and not all(bundle.get(k) for k in ['floor1_study', 'floor2_study', 'floor3_study']):
        raise ValueError('Building snapshot 1.7.0 requires captured Floor 1, 2 and 3 studies')
    if bundle['schema_version'] == '1.8.0' and not all(bundle.get(f'floor{n}_study') for n in range(1, 5)):
        raise ValueError('Building snapshot 1.8.0 requires captured Floor 1 through 4 studies')
    if bundle['schema_version'] == '1.9.0' and not all(bundle.get(f'floor{n}_study') for n in range(1, 6)):
        raise ValueError('Building snapshot 1.9.0 requires captured Floor 1 through 5 studies')
    if bundle['schema_version'] == '1.10.0' and not all(bundle.get(f'floor{n}_study') for n in range(1, 7)):
        raise ValueError('Building snapshot 1.10.0 requires captured Floor 1 through 6 studies')
    if not 0 < cfg['stair_core_scale'] < 1 or not 0 < cfg['window_sill_m'] < cfg['window_head_m'] <= cfg['wall_height_m'] or not 0 < cfg['door_height_m'] <= cfg['wall_height_m']:
        raise ValueError('Invalid preview dimension settings')
    elevations = {v['candidate_project_floor_key']: v['elevation_m'] for v in bundle['vertical_evidence']['candidate_building_elevations']['values']}
    if cfg.get('elevation_schedule'):
        schedule = bundle['elevation_schedule']
        datum = schedule['datum']['ground_elevation_inches']
        levels = {v['level_id']: (v['elevation_inches'] - datum) * .0254 for v in schedule['levels']}
        elevations = {key: levels[level] for key, level in cfg['elevation_level_ids'].items()}
    floors = []
    for entry in bundle['floors']:
        key = entry['config']['key']
        options = bundle.get(f'{key}_study', {}).get('structure_options', {})
        floors.append(floor_scene(entry, bundle['annotations']['furnishings'], bundle['annotations']['cameras'],
                                  cfg, elevations.get(key), bundle['source_checksums'][entry['config']['trace_image']],
                                  **options))
    if bundle.get('floor1_study'):
        from reconstruct_floor1 import assemble_floor
        detail, report, _, _ = assemble_floor(root, {**bundle['floor1_study'], 'annotations': bundle['annotations']})
        detailed_floor(next(f for f in floors if f['key'] == 'floor1'), detail, report)
        connect_grand_stair(floors, detail, cfg.get('min_slab_opening_m'))
    if bundle.get('floor2_study'):
        from reconstruct_floor2 import assemble_floor as assemble_floor2, cut_wall_band
        from reconstruct_floor1 import geometry
        detail, report, _, _ = assemble_floor2(root, {**bundle['floor2_study'], 'annotations': bundle['annotations']})
        second = next(f for f in floors if f['key'] == 'floor2')
        detailed_floor(second, detail, report)
        if landing := detail.get('grand_stair_landing'):
            first = next(f for f in floors if f['key'] == 'floor1')
            passages = geometry(metric(landing['passages']))
            # Above the gallery floor the double-height Room D walls share the Floor 2 doorways.
            level = second['elevation_m'] - first['elevation_m']
            first['walls'] = cut_wall_band(first['walls'], passages, level, level + landing['head_m'])
            second['voids'] = serialize_polygons(geometry(second['voids']).difference(passages))
            grand = next(s for s in second['stairs'] if s['system'] == 'grand')
            grand['polygons'] = serialize_polygons(geometry(grand['polygons']).difference(passages))
    if bundle.get('floor3_study'):
        from reconstruct_floor3 import assemble_floor as assemble_floor3
        detail, report, _, _ = assemble_floor3(root, {**bundle['floor3_study'], 'annotations': bundle['annotations']})
        detailed_floor(next(f for f in floors if f['key'] == 'floor3'), detail, report)
    if bundle.get('floor4_study'):
        from reconstruct_floor4 import assemble_floor as assemble_floor4
        fourth = next(f for f in floors if f['key'] == 'floor4')
        detail, report, _, _ = assemble_floor4(
            root, {**bundle['floor4_study'], 'annotations': bundle['annotations']}, structural=fourth)
        detailed_floor(fourth, detail, report)
    if bundle.get('floor5_study'):
        from reconstruct_floor5 import assemble_floor as assemble_floor5
        fifth = next(f for f in floors if f['key'] == 'floor5')
        detail, report, _, _ = assemble_floor5(
            root, {**bundle['floor5_study'], 'annotations': bundle['annotations']}, structural=fifth)
        detailed_floor(fifth, detail, report)
        if 'geometry_review' in report:
            from floor5_geometry import apply_building_geometry
            apply_building_geometry(fifth, detail, report)
    if bundle.get('floor6_study'):
        from reconstruct_floor6 import assemble_floor as assemble_floor6
        sixth = next(f for f in floors if f['key'] == 'floor6')
        detail, report, _, _ = assemble_floor6(
            root, {**bundle['floor6_study'], 'annotations': bundle['annotations']}, structural=sixth)
        if 'interior_wall_review' in detail:
            sixth['interior_wall_review'] = detail.pop('interior_wall_review')
        detailed_floor(sixth, detail, report)
    if bundle.get('floor7_study'):
        # Optional, so snapshots from before Floor 7 had its own page still replay.
        from reconstruct_floor7 import assemble_floor as assemble_floor7
        seventh = next(f for f in floors if f['key'] == 'floor7')
        detail, report, _, _ = assemble_floor7(
            root, {**bundle['floor7_study'], 'annotations': bundle['annotations']}, structural=seventh)
        detailed_floor(seventh, detail, report)
    from spiral_stairs import attach_stairs
    attach_stairs(floors, cfg.get('spiral_reconstruction'))
    from service_stairs import attach_stairs as attach_service_stairs
    attach_service_stairs(floors, cfg.get('service_reconstruction'))
    if cfg.get('solid_floor_gap_m'):
        solid_floors(floors, cfg['solid_floor_gap_m'], every_level=bool(cfg.get('min_slab_opening_m')))
    minimum_heights = {f['key']: cfg['wall_height_m'] for f in floors}
    for key in ('floor1', 'floor2', 'floor3', 'floor4', 'floor5', 'floor6', 'floor7'):
        study = bundle.get(key + '_study')
        if study:
            minimum_heights[key] = min(cfg['wall_height_m'], *[
                s['config']['display_estimates']['wall_height_m'] for s in study['studies'].values()])
    join_floor_walls(floors, minimum_heights)
    attach_court_roofs(floors, cfg.get('court_roofs'))
    clear_entry_pits(floors)
    cap_storeys(floors)
    if bundle.get('subcellar_mechanical') and cfg.get('subcellar_mechanical'):
        # Traced ducts, piping and plant; plan positions approximate, heights assumed.
        from subcellar_mechanical import building_layer
        level = next((f for f in floors if f['key'] == cfg['subcellar_mechanical']['floor'] and f.get('registration')), None)
        if level:
            level['mechanical'] = building_layer(bundle['subcellar_mechanical'], level['registration']['source_to_building'],
                                                  level['wall_height_m'], bundle.get('subcellar_mechanical_warp'))
            level['counts']['mechanical_runs'] = level['mechanical']['counts']['ducts'] + level['mechanical']['counts']['pipes']
    from building_facade import facade
    street = cfg.get('street_elevation_m')
    entrance = next((-s['drop_m'] for f in floors if f['key'] == 'floor1'
                     for s in f.get('detail', {}).get('entry_stairs', [])), None)
    street_doors = attach_street_doors(floors, cfg.get('street_doors'), street)
    exterior = facade(floors, cfg.get('exterior_facade'), street, entrance, street_doors)
    if cfg.get('min_slab_opening_m'):
        check_floor_gaps(floors, cfg['min_slab_opening_m'])
    version = next((f'1.{minor}.0' for n, minor in ((6, 10), (5, 9), (4, 8), (2, 7))
                    if bundle.get(f'floor{n}_study')), None)
    if version is None:
        version = ('1.6.0' if exterior else '1.5.0' if cfg.get('service_reconstruction') else
                   '1.4.0' if cfg.get('spiral_reconstruction') else '1.3.0' if bundle.get('floor3_study') else
                   '1.2.0' if bundle.get('floor1_study') else '1.1.0')
    return {'schema_version': version, 'units': 'metres on registered floors; native pixels on plan-only floors',
            'exterior_facade': exterior,
            # Sidewalk level relative to the F1 finish, when the configuration records it.
            **({'street_elevation_m': street} if street is not None else {}),
            'floors': floors, 'notes': cfg['notes'], 'photos': bundle['photos'],
            'vertical_basis': 'Drawing-derived candidate elevations; ground main finish = 0. Active adapters unchanged.'}


def door_thresholds(display, reach=.45, margin=.6):
    """Add display-only floor patches under door openings in thick walls.

    Saved room outlines stop at the wall faces, so the slab has a gap in each
    doorway through a thick wall. The walk-through needs a floor there.
    """
    def geometry(values):
        return unary_union([Polygon(p['e'], p['h']) for p in values])
    for floor in display['floors']:
        if not floor.get('metric') or floor.get('slabs') or not floor.get('floor'):
            continue
        zones = []
        for opening in floor['openings']:
            if opening['type'] == 'door' and not opening.get('bottom_m', 0) < 0:
                zones.append(LineString(opening['points']).buffer(margin))
            elif opening['type'] == 'open_space':
                zones.append(Polygon(opening['points']).buffer(margin / 2))
        if not zones:
            continue
        slab = geometry(floor['floor'])
        closed = slab.buffer(reach, join_style=2).buffer(-reach, join_style=2)
        gaps = closed.difference(slab).difference(geometry(floor.get('voids', [])).buffer(.02))
        patch = gaps.intersection(unary_union(zones))
        parts = [g for g in getattr(patch, 'geoms', [patch]) if g.geom_type == 'Polygon' and g.area > .01]
        if parts:
            floor['thresholds'] = serialize_polygons(unary_union(parts))


def write(root, output, bundle, scene, preview_catalog=None):
    from preview_navigation import STYLE, navigation
    if scene.get('focused_stair'):
        scene.pop('exterior_facade', None)
    output.mkdir(parents=True, exist_ok=True)
    snapshot_bytes = json_bytes(bundle); token = digest(snapshot_bytes)
    snapshots = output / 'snapshots'; snapshots.mkdir(exist_ok=True)
    (snapshots / f'{token}.json').write_bytes(snapshot_bytes)
    (output / 'scene.json').write_bytes(json_bytes(scene))
    build_sources = ['tools/reconstruct_building.py', 'tools/plan_object_types.py', 'tools/reconstruct_benchtops.py', 'tools/building-preview.html', 'tools/building-preview.js', 'tools/building-walk.js', 'tools/building-xr.js', 'tools/preview_navigation.py',
                     'tools/building-issues.js', 'tools/spiral_stairs.py', 'tools/service_stairs.py', 'tools/building_facade.py',
                     'tools/subcellar_mechanical.py', 'tools/floor_materials.py', 'tools/floor-covering-materials.js']
    if bundle.get('floor1_study'):
        build_sources += ['tools/reconstruct_floor1.py', 'tools/reconstruct_room.py', 'tools/reconstruction_stairs.py',
                          'tools/reconstruction-furnishings.js', 'tools/reconstruction-geometry.js']
    if bundle.get('floor3_study'):
        build_sources += ['tools/reconstruct_floor3.py']
    if bundle.get('floor2_study'):
        build_sources += ['tools/reconstruct_floor2.py']
    if bundle.get('floor4_study'):
        build_sources += ['tools/reconstruct_floor4.py', 'tools/reconstruct_floor_studies.py']
    if bundle.get('floor5_study'):
        build_sources += ['tools/reconstruct_floor5.py']
        if bundle['floor5_study'].get('reviewed_geometry'):
            from floor5_geometry import SOURCES
            build_sources += SOURCES
    if bundle.get('floor6_study'):
        build_sources += ['tools/reconstruct_floor6.py']
        if bundle['floor6_study'].get('interior_wall_review'):
            build_sources += ['tools/floor6_walls.py']
    if bundle.get('floor7_study'):
        build_sources += ['tools/reconstruct_floor7.py']
    report = {'snapshot_sha256': token, 'snapshot_path': f'snapshots/{token}.json',
              'scene_sha256': digest(json_bytes(scene)),
              'floors': [{k: f[k] for k in ('key', 'metric', 'elevation_m', 'registration', 'warnings', 'counts') if k in f} for f in scene['floors']],
              'opening_review': {f['key']: f['openings'] for f in scene['floors'] if f['metric']},
              'source_checksums': bundle['source_checksums'],
              'room_studies': {f['key']: f['detail_report'] for f in scene['floors'] if f.get('detail')},
              'service_stair_review': {f['key']: f['service_fit'] for f in scene['floors'] if f.get('service_fit')},
              'exterior_facade': {k: v for k, v in scene['exterior_facade'].items() if k not in ('parts', 'floor_parts', 'windows')} if scene.get('exterior_facade') else None,
              'build_sources': {p: digest((root / p).read_bytes()) for p in build_sources}}
    display = json.loads(json.dumps(scene))
    # Floor coverings and door thresholds are display data: scene.json and its checksum stay unchanged.
    import floor_materials
    floor_materials.building_preview(root, display)
    floor_materials.exterior_preview(root, display)
    floor_materials.wall_preview(root, display)
    if not scene.get('focused_stair'):
        door_thresholds(display)
    if display.get('floor_covering_sources'):
        report['floor_covering_sources'] = display['floor_covering_sources']
    if display.get('exterior_material_sources'):
        report['exterior_material_sources'] = display['exterior_material_sources']
    (output / 'report.json').write_bytes(json_bytes(report))
    for f in display['floors']:
        f['trace_url'] = relative_url(root / f['trace_path'], output)
    display['photos'] = {i: relative_url(root / p, output) for i, p in display['photos'].items()}
    display['snapshot_sha256'] = token
    display['review_issues'] = preview_catalog is None and not scene.get('focused_stair')
    if display.get('exterior_facade'):
        for source in display['exterior_facade']['sources']:
            source['url'] = relative_url(root / source['path'], output)
    scripts = re.findall(r'<script[^>]*>(.*?)</script>', (root / '3d-models/9E71_3d_viewer_offline.html').read_text(encoding='utf-8'), re.S)
    if len(scripts) != 3 or 'THREE' not in scripts[0] or 'OrbitControls' not in scripts[1]:
        raise ValueError('Embedded viewer libraries not found')
    template = (root / 'tools/building-preview.html').read_text(encoding='utf-8')
    if scene.get('focused_stair'):
        template = template.replace('id="exploded" checked', 'id="exploded"')
        template = template.replace('The house, taking shape.', 'The bedroom staircase.')
        template = template.replace('Current room boundaries, authored structure and connections between floors.',
                                    'Floors 2–4 · octagonal winding stair · drawing-led reconstruction')
        template = template.replace('Ten levels, Subcellar to Roof.', 'One stair, three floors.')
        template = template.replace('Added-level alignment remains provisional. Source plans retain your saved coordinates.',
                                    'Stacked by default. Separate floors to inspect the two rises and their landings.')
        template = template.replace('<div class="legend">', '<div class="legend" hidden>')
        if scene['focused_stair'] == 'service':
            template = template.replace('The bedroom staircase.', 'The service staircase.')
            template = template.replace('Floors 2–4 · octagonal winding stair · drawing-led reconstruction',
                                        'Four flights on tall storeys · two on shorter storeys · estimated fit')
            template = template.replace('One stair, three floors.', 'One stair, nine levels.')
    template = template.replace('/* PREVIEW_NAVIGATION_STYLE */', STYLE).replace('<!-- PREVIEW_NAVIGATION -->',
        navigation(output, building=not scene.get('focused_stair', False), catalog=preview_catalog, expected=['building-reconstruction', output.name],
                   # Packaged releases stay self-contained; only working builds link to the local editor.
                   editor_url=None if preview_catalog is not None else 'http://127.0.0.1:8765/'))
    client = '\n'.join((root / p).read_text(encoding='utf-8') for p in [
        'tools/floor-covering-materials.js', 'tools/reconstruction-furnishings.js', 'tools/reconstruction-geometry.js', 'tools/building-walk.js', 'tools/building-xr.js', 'tools/building-issues.js', 'tools/building-preview.js'])
    page = template.replace('/* LIBRARIES */', scripts[0] + '\n' + scripts[1]).replace('/* BUILDING_DATA */',
        'const BUILDING_STUDY = ' + json.dumps(display, ensure_ascii=False, allow_nan=False).replace('<', '\\u003c') + ';').replace(
        '/* CLIENT */', client)
    (output / 'index.html').write_bytes(page.encode('utf-8'))
    (output / 'README.md').write_bytes(('# Building structural preview\n\n[Open preview](index.html) | [Build report](report.json)\n\n'
        f"{sum(f['metric'] for f in scene['floors'])} levels in the estimated structural model. See report.json for registration discrepancies.\n\n"
        'Door/passages and stair cavities are reconstruction candidates. Walk stops at walls, rails and ledges.\n\n'
        f'Frozen input: `snapshots/{token}.json`. Rebuild with `--snapshot` to replay this input.\n').encode('utf-8'))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('.asset-work/building-reconstruction'))
    parser.add_argument('--snapshot', type=Path)
    args = parser.parse_args(); output = args.output.resolve()
    if output == ROOT / '.asset-work' or not output.is_relative_to(ROOT / '.asset-work'):
        parser.error('Output must be a subdirectory of .asset-work')
    try:
        bundle = read_json(args.snapshot) if args.snapshot else capture(ROOT, read_json(ROOT / 'house-plan/_reconstruction/building.json'), ROOT / 'house-plan/_review-data/annotations.sqlite3')
        scene = build(bundle); report = write(ROOT, output, bundle, scene)
        spiral_spec = bundle['config'].get('spiral_reconstruction')
        if spiral_spec:
            from spiral_stairs import focused_scene
            write(ROOT, output.parent / 'spiral-stair-reconstruction', bundle, focused_scene(scene, spiral_spec))
        service_spec = bundle['config'].get('service_reconstruction')
        if service_spec:
            from service_stairs import focused_scene as service_scene
            write(ROOT, output.parent / 'service-stair-reconstruction', bundle, service_scene(scene, service_spec))
        if spiral_spec or service_spec:
            if spiral_spec:
                from spiral_stairs import focused_scene
                write(ROOT, output.parent / 'spiral-stair-reconstruction', bundle, focused_scene(scene, spiral_spec))
            # Refresh sibling navigation now that the stair review exists.
            report = write(ROOT, output, bundle, scene)
        print(json.dumps({'preview': str(output / 'index.html'), 'snapshot': report['snapshot_sha256'],
                          'floors': [{k: f[k] for k in ('key', 'metric', 'elevation_m', 'counts') if k in f}
                                     for f in report['floors']]}, indent=2))
        # The preview is still written, so the gaps can be inspected in it.
        gaps = [w for f in scene['floors'] for w in f['warnings'] if w.startswith('Unintended floor ')]
        if gaps:
            parser.exit(1, 'Floor check failed:\n' + '\n'.join(gaps) + '\n')
    except (ValueError, OSError, KeyError, sqlite3.Error) as exc:
        parser.exit(1, f'Building reconstruction failed: {exc}\n')


if __name__ == '__main__':
    main()
