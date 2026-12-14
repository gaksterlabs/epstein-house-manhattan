"""Build a local, read-only structural study from current saved plan evidence."""
import argparse
import json
import math
from pathlib import Path
import re
import sqlite3

from shapely.affinity import scale
from shapely.geometry import LineString, Point, Polygon, mapping, shape
from shapely.ops import unary_union

import rooms
from room_geometry import compose, point, transform
from reconstruct_room import digest, door_leaves, json_bytes, read_annotations, read_json, relative_url, serialize_polygons

ROOT = Path(__file__).resolve().parents[1]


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
    for study in config.get('level_studies', {}).values():
        paths.extend(root / p for p in study.get('evidence_paths', []))
    for f in floors:
        paths += [root / f['svg'], root / f['trace_image'], root / f"house-plan/_spatial-reference/{f['key']}-spaces.json"]
        paths += [root / f"house-plan/{directory}/{f['key']}.json" for directory in ['_room-boundaries', '_room-corrections']]
    hashes = {p.relative_to(root).as_posix(): digest(p.read_bytes()) for p in paths if p.exists()}
    annotations = read_annotations(database)
    names = read_json(root / 'house-plan/_room-names.json')['names']
    captured = []
    for f in floors:
        spaces, basis, dimensions = rooms.load_spaces(root, f)
        captured.append({'config': f, 'basis': basis, 'dimensions_px': dimensions, 'spaces': [
            {'id': s['space_id'], 'label': names.get(s['space_id'], {}).get('name') or s.get('source_description') or s['space_id'],
             'room_label': s.get('room_label', s.get('source_label')), 'classification': s.get('spatial_classification', 'unknown'),
             'authored': bool(s.get('authored_boundary')), 'corrected': bool(s.get('correction')),
             'geometry': mapping(s['geometry'])} for s in spaces]})
    vertical = read_json(root / 'house-plan/_room-evidence/vertical-dimensions.json')
    schedule = read_json(root / schedule_path) if schedule_path else None
    if any(digest((root / p).read_bytes()) != h for p, h in hashes.items()):
        raise ValueError('Plan inputs changed during capture; run again after the save completes')
    photo_path = root / 'house-plan/_room-extracts/photographs.json'
    photos = {p['image_id']: p['source_path'] for p in read_json(photo_path)['photographs']}
    return {'schema_version': '1.1.0' if schedule_path else '1.0.0', 'config': config, 'floors': captured,
            'annotations': {k: annotations[k] for k in ['schema_version', 'cameras', 'furnishings']},
            'vertical_evidence': vertical, 'elevation_schedule': schedule,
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


def floor_scene(entry, records, cameras, config, elevation, trace_hash):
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
        a = {'id': r['annotation_id'], 'object_id': d.get('object_id', ''), 'label': d['label'], 'type': kind,
             'points': pts, 'points_px': d['points_px'], 'notes': d.get('notes', ''), 'confidence': d.get('confidence', 'unknown'),
             'photo_ids': d.get('photo_ids', []), 'revision': r['revision'], 'g': geom}
        annotations.append(a)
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
    hosts = []
    for s in spaces:
        if not study.get('infer_walls', True) or s['classification'] in ('exterior', 'open_to_below', 'elevator_shaft'):
            continue
        for n, line in enumerate(ring_segments(s['g'])):
            hosts.append({'id': f"{s['id']}:edge-{n}", 'line': line, 'thickness': thickness})
    # Near authored wall rectangles, replace approximate boundary walls, rather than doubling them.
    authored = [a for a in annotations if a['type'] == 'wall']
    inferred = unary_union([h['line'].buffer(thickness / 2, cap_style='square') for h in hosts])
    if authored:
        inferred = inferred.difference(unary_union([a['g'].buffer(.10) for a in authored]))
    for a in authored:
        axis, width = major_axis(a['g'])
        hosts.append({'id': a['id'], 'line': axis, 'thickness': width})
    walls = unary_union([inferred, *[a['g'] for a in authored]])
    closets = [closet_shell(a, height) for a in annotations if a['type'] == 'closet']
    closet_hosts = [host for closet in closets for host in closet['hosts']]
    cuts = []
    for a in annotations:
        if a['type'] not in ('door', 'window', 'open_space'):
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
    for run in study.get('parapets', []):
        axis = transform(LineString(run['points_px']), matrix)
        bottom = run.get('elevation_offset_m', 0)
        result['walls'].append({'bottom_m': bottom, 'top_m': bottom + run.get('height_m', 1.05),
                               'kind': 'estimated parapet', 'polygons': serialize_polygons(
                                   axis.buffer(run.get('thickness_m', .18) / 2, cap_style='square'))})
    voids = []
    # Frozen JSON uses sorted keys. Keep union order and emitted arrays identical
    # when replaying it instead of relying on the live config's insertion order.
    for system_id, system in sorted(config['stairs'].items()):
        sid = system['spaces'].get(f['key']); s = next((s for s in spaces if s['id'] == sid), None)
        if not s:
            continue
        core = stair_core(s['g'], config['stair_core_scale'])
        has_cut = f['key'] in system['opening_floors']
        if has_cut:
            voids.append(core)
        result['stairs'].append({'system': system_id, 'label': system['label'], 'space_id': sid, 'color': system['color'],
                                 'point': list(core.centroid.coords)[0], 'opening': has_cut,
                                 'elevation_offset_m': s.get('surface_elevation_m', 0),
                                 'polygons': serialize_polygons(core), 'status': 'estimated inner core; perimeter retained'})
    for s in spaces:
        if s['classification'] == 'open_to_below' or s['id'] in config['candidate_void_spaces'].get(f['key'], []):
            voids.append(s['g'] if s['classification'] == 'open_to_below' else stair_core(s['g'], config['stair_core_scale']))
        if s['classification'] == 'elevator_shaft' or s['id'] in study.get('shaft_void_spaces', []):
            voids.append(s['g'].buffer(-.08))
    void = unary_union(voids)
    # Close only narrow untraced wall strips; do not fill large unclassified gaps or courtyards.
    slab = region.buffer(thickness).buffer(-thickness).difference(void)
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


def build(bundle):
    if bundle['schema_version'] not in ('1.0.0', '1.1.0') or bundle['config']['schema_version'] not in ('1.0.0', '1.1.0'):
        raise ValueError('Unsupported building snapshot/configuration')
    cfg = bundle['config']
    if not 0 < cfg['stair_core_scale'] < 1 or not 0 < cfg['window_sill_m'] < cfg['window_head_m'] <= cfg['wall_height_m'] or not 0 < cfg['door_height_m'] <= cfg['wall_height_m']:
        raise ValueError('Invalid preview dimension settings')
    elevations = {v['candidate_project_floor_key']: v['elevation_m'] for v in bundle['vertical_evidence']['candidate_building_elevations']['values']}
    if cfg.get('elevation_schedule'):
        schedule = bundle['elevation_schedule']
        datum = schedule['datum']['ground_elevation_inches']
        levels = {v['level_id']: (v['elevation_inches'] - datum) * .0254 for v in schedule['levels']}
        elevations = {key: levels[level] for key, level in cfg['elevation_level_ids'].items()}
    floors = [floor_scene(f, bundle['annotations']['furnishings'], bundle['annotations']['cameras'], cfg,
                          elevations.get(f['config']['key']), bundle['source_checksums'][f['config']['trace_image']]) for f in bundle['floors']]
    return {'schema_version': '1.1.0', 'units': 'metres on registered floors; native pixels on plan-only floors',
            'floors': floors, 'notes': cfg['notes'], 'photos': bundle['photos'],
            'vertical_basis': 'Drawing-derived candidate elevations; ground main finish = 0. Active adapters unchanged.'}


def write(root, output, bundle, scene):
    output.mkdir(parents=True, exist_ok=True)
    snapshot_bytes = json_bytes(bundle); token = digest(snapshot_bytes)
    snapshots = output / 'snapshots'; snapshots.mkdir(exist_ok=True)
    (snapshots / f'{token}.json').write_bytes(snapshot_bytes)
    (output / 'scene.json').write_bytes(json_bytes(scene))
    report = {'snapshot_sha256': token, 'snapshot_path': f'snapshots/{token}.json',
              'scene_sha256': digest(json_bytes(scene)),
              'floors': [{k: f[k] for k in ('key', 'metric', 'elevation_m', 'registration', 'warnings', 'counts') if k in f} for f in scene['floors']],
              'opening_review': {f['key']: f['openings'] for f in scene['floors'] if f['metric']},
              'source_checksums': bundle['source_checksums'],
              'build_sources': {p: digest((root / p).read_bytes()) for p in ['tools/reconstruct_building.py', 'tools/building-preview.html', 'tools/building-preview.js']}}
    (output / 'report.json').write_bytes(json_bytes(report))
    display = json.loads(json.dumps(scene))
    for f in display['floors']:
        f['trace_url'] = relative_url(root / f['trace_path'], output)
    display['photos'] = {i: relative_url(root / p, output) for i, p in display['photos'].items()}
    display['snapshot_sha256'] = token
    scripts = re.findall(r'<script[^>]*>(.*?)</script>', (root / '3d-models/9E71_3d_viewer_offline.html').read_text(encoding='utf-8'), re.S)
    if len(scripts) != 3 or 'THREE' not in scripts[0] or 'OrbitControls' not in scripts[1]:
        raise ValueError('Embedded viewer libraries not found')
    template = (root / 'tools/building-preview.html').read_text(encoding='utf-8')
    page = template.replace('/* LIBRARIES */', scripts[0] + '\n' + scripts[1]).replace('/* BUILDING_DATA */',
        'const BUILDING_STUDY = ' + json.dumps(display, ensure_ascii=False, allow_nan=False).replace('<', '\\u003c') + ';').replace(
        '/* CLIENT */', (root / 'tools/building-preview.js').read_text(encoding='utf-8'))
    (output / 'index.html').write_bytes(page.encode('utf-8'))
    (output / 'README.md').write_bytes(('# Building structural preview\n\n[Open preview](index.html) | [Build report](report.json)\n\n'
        f"{sum(f['metric'] for f in scene['floors'])} levels in the estimated structural model. See report.json for registration discrepancies.\n\n"
        'Door/passages and stair cavities are reconstruction candidates. No constrained walkthrough.\n\n'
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
        print(json.dumps({'preview': str(output / 'index.html'), 'snapshot': report['snapshot_sha256'],
                          'floors': [{k: f[k] for k in ('key', 'metric', 'elevation_m', 'counts') if k in f}
                                     for f in report['floors']]}, indent=2))
    except (ValueError, OSError, KeyError, sqlite3.Error) as exc:
        parser.exit(1, f'Building reconstruction failed: {exc}\n')


if __name__ == '__main__':
    main()
