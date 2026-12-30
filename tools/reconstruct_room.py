"""Build a local room study from a consistent, read-only annotation snapshot."""
import argparse
from contextlib import closing
import hashlib
import html
import json
import math
import os
from pathlib import Path
import re
import sqlite3
from urllib.parse import quote

from PIL import Image
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.ops import unary_union

from plan_object_types import ANNOTATION_EXPORT_VERSION, PLAN_OBJECT_TYPES
from room_geometry import compose, inverse, point, transform

ROOT = Path(__file__).resolve().parents[1]
FT = 0.3048
ROOT_OFFSET = [-25, 0, 46]
BUILDING_STUDIES = 'house-plan/_reconstruction/building.json'
WALL_TYPES = {'wall', 'wall_polygon'}
ROOM_SHELL_MARGIN_FT = .65


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('utf-8')


def digest(value):
    return hashlib.sha256(value).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def source_path(root, name):
    p = (root / name).resolve()
    if not p.is_relative_to(root.resolve()):
        raise ValueError(f'Source escapes project: {name}')
    if not p.exists() and Path(name).as_posix().startswith('docs/_other-floorplans/'):
        # Historical snapshots retain their original keys and checksums after
        # the owner's source-document reorganisation. No file is substituted
        # without the existing caller's checksum validation.
        moved = (root / 'docs/floorplans/efta-pdf' / p.name).resolve()
        if moved.is_relative_to(root.resolve()) and moved.is_file():
            return moved
    return p


def read_annotations(database):
    """A single read transaction; deliberately never instantiate the writable store."""
    with closing(sqlite3.connect(database.resolve().as_uri() + '?mode=ro', uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA query_only=ON')
        db.execute('BEGIN')
        version = db.execute('PRAGMA user_version').fetchone()[0]
        if version not in (1, 2, 3, 4, 5):
            raise ValueError('Unsupported annotation database schema')
        object_ids = {r['annotation_id']: f"Object_{r['sequence']:04d}" for r in db.execute('SELECT * FROM object_ids')} if version >= 2 else {}
        def record(r):
            data = json.loads(r['payload'])
            if r['kind'] == 'furnishing' and r['annotation_id'] in object_ids:
                data['object_id'] = object_ids[r['annotation_id']]
            return {'kind': r['kind'], 'annotation_id': r['annotation_id'], 'revision': r['revision'],
                    'deleted': bool(r['deleted']), 'updated_at': r['updated_at'], 'data': data}
        rows = db.execute('SELECT * FROM annotations ORDER BY kind,annotation_id').fetchall()
        history = [{**record(r), 'operation': r['operation']} for r in db.execute('SELECT * FROM revisions ORDER BY event_id')]
        return {'schema_version': {1: '1.4.0', 2: '1.5.0', 3: '1.6.0', 4: '1.9.0', 5: ANNOTATION_EXPORT_VERSION}[version], 'cameras': [record(r) for r in rows if r['kind'] == 'camera'],
                'furnishings': [record(r) for r in rows if r['kind'] == 'furnishing'],
                'markups': [record(r) for r in rows if r['kind'] == 'markup'], 'history': history}


def legacy_model(viewer):
    text = viewer.read_text(encoding='utf-8')
    match = re.search(r'const M = (.*?);\s*/\* WALK_DATA_START', text, re.S)
    if not match:
        raise ValueError('Existing viewer model marker was not found')
    return json.loads(match[1])


def legacy_rebase(root, floor):
    """Map legacy-model plan feet onto a floor's v2 frame, or None.

    The legacy model was fitted to the old, unstraightened trace. Its feet pass
    through the old adapter to old trace pixels, through the stored v2 warp,
    then through the current adapter. Its comparisons then measure the same
    geometry as before the rebase.
    """
    rebase = floor.get('v2_rebase')
    if not rebase or not rebase.get('from_source_to_floor'):
        return None
    from rebase_v2 import load_rebase, map_ring
    mapper = load_rebase(root, rebase['warp'])
    old = inverse(compose(floor['floor_to_building'], rebase['from_source_to_floor']))
    new = compose(floor['floor_to_building'], floor['source_to_floor'])

    def to_px(xy_ft):
        return point(old, [v * FT for v in xy_ft[:2]])

    def to_ft(px):
        return [v / FT for v in point(new, px)]

    def plan(xy_ft):
        return to_ft(mapper.point(to_px(xy_ft))) + list(xy_ft[2:])

    def many(points_ft):
        """Batch form of plan for long point lists."""
        if not points_ft:
            return []
        moved = mapper.points([to_px(p) for p in points_ft])
        return [to_ft(q) + list(p[2:]) for p, q in zip(points_ft, moved)]
    plan.many = many

    def ring(points_ft):
        return [to_ft(p) for p in map_ring(mapper, [to_px(p) for p in points_ft])]
    plan.ring = ring
    return plan


def rebase_legacy_level(level, plan):
    """Copy of a legacy viewer level with its plan polygons rebased (the idealised slab stays).

    These display bands carry many short jogs, so their vertices move one by one.
    """
    ring = plan.many

    def polys(items):
        return [{**p, 'e': ring(p['e']), 'h': [ring(h) for h in p['h']]} for p in items]
    out = dict(level)
    out['bands'] = [{**b, 'p': polys(b['p'])} for b in level.get('bands', [])]
    out['patches'] = [{**b, 'p': polys(b['p'])} for b in level.get('patches', [])]
    out['labels'] = [{**l, 'at': plan(l['at'])} for l in level.get('labels', [])]
    return out


def room_object_selection(config, room, records, floor):
    """Capture authored polygon walls and fitted fixtures near this study."""
    selected = config['object_ids']
    plan_only = set(config.get('plan_only_object_ids', []))
    candidates = {r['annotation_id']: r['data'] for r in records if not r['deleted']
                  and r['data']['floor_key'] == config['floor_key'] and r['annotation_id'] not in plan_only}
    benches = {key: Polygon(d['points_px']) for key, d in candidates.items() if d['shape_type'] == 'benchtop'}
    walls = {key: Polygon(d['points_px']) for key, d in candidates.items() if d['shape_type'] == 'wall_polygon'}
    if not benches and not walls:
        return selected
    region = shape(room['geometry_px'])
    hosts = {key: g for key, g in benches.items() if key in selected or region.covers(g)}
    attached = [key for key, d in candidates.items() if (d['shape_type'] == 'sink' or d.get('on_benchtop'))
                and any(g.covers(Polygon(d['points_px'])) for g in hosts.values())]
    polygon_walls = []
    if walls:
        matrix = compose(floor['floor_to_building'], floor['source_to_floor'])
        shell = transform(region, matrix).buffer(ROOM_SHELL_MARGIN_FT * FT)
        polygon_walls = [key for key, g in walls.items() if shell.intersects(transform(g, matrix))]
    return [*selected, *[key for key in [*hosts, *attached, *polygon_walls] if key not in selected]]


def capture(root, config, database, annotations=None):
    annotations = read_annotations(database) if annotations is None else annotations
    floor = next(f for f in read_json(root / 'house-plan/_spatial-reference/floors.json')['floors']
                 if f['key'] == config['floor_key'])
    native_floor = dict(floor)
    elevation_reference = config.get('elevation_reference')
    if elevation_reference:
        # A room-study adapter is frozen in the snapshot, never saved to editor geometry.
        schedule_bytes = source_path(root, elevation_reference['path']).read_bytes()
        schedule = json.loads(schedule_bytes)
        level = next(v for v in schedule['levels'] if v['level_id'] == elevation_reference['level_id'])
        floor['floor_elevation_m'] = (level['elevation_inches'] - schedule['datum']['ground_elevation_inches']) * .0254
        if not math.isfinite(floor['floor_elevation_m']):
            raise ValueError('Invalid room-study elevation')
    registration = None
    if config.get('building_registration'):
        # A plan with no metric editor frame, such as Floor 7, uses the building study's
        # preview adapter, so the floor page and the building view stay aligned.
        registration = BUILDING_STUDIES, source_path(root, BUILDING_STUDIES).read_bytes()
        study = json.loads(registration[1])['level_studies'][floor['key']]
        if study.get('trace_sha256') != digest(source_path(root, floor['trace_image']).read_bytes()):
            raise ValueError('Stale building-study registration frame')
        floor['source_to_floor'], floor['floor_to_building'] = study['source_to_building'], [1, 0, 0, 1, 0, 0]
    if floor['source_to_floor'] is None or floor['floor_to_building'] is None or floor['floor_elevation_m'] is None:
        raise ValueError('Reconstruction requires an explicit metric/vertical adapter')
    photos = read_json(root / 'house-plan/_room-extracts/photographs.json')['photographs']
    associated = [p for p in photos if any(a.get('room_id') == config['room_id'] for a in p['associations'])]
    viewer = root / '3d-models/9E71_3d_viewer_offline.html'
    # Floors outside the legacy model, such as Floor 7, have no legacy level to compare with.
    legacy_key = config['legacy_level_key']
    level = next(l for l in legacy_model(viewer)['levels'] if l['key'] == legacy_key) if legacy_key else None
    room = read_json(root / f"house-plan/_room-extracts/{config['floor_key']}/{config['room_id']}/room.json")
    references = {name: digest(source_path(root, name).read_bytes()) for name in (floor['trace_image'], floor['svg'])}
    if registration:
        references[registration[0]] = digest(registration[1])
    if elevation_reference:
        references[elevation_reference['path']] = digest(schedule_bytes)
    for name in config.get('reference_files', []):
        references[name] = digest(source_path(root, name).read_bytes())
    if plan_image := config.get('plan_alignment_image'):
        references[plan_image] = digest(source_path(root, plan_image).read_bytes())
    if config.get('space_ids'):
        import rooms
        spaces, _, _ = rooms.load_spaces(root, native_floor)
        chosen = [s for s in spaces if s['space_id'] in config['space_ids']]
        if {s['space_id'] for s in chosen} != set(config['space_ids']):
            raise ValueError('Missing selected current physical space')
        room['geometry_px'] = mapping(unary_union([s['geometry'] for s in chosen]))
        alignment_ids = config.get('alignment_space_ids')
        if alignment_ids:
            if set(alignment_ids) - set(config['space_ids']):
                raise ValueError('Alignment requires selected physical spaces')
            room['alignment_geometry_px'] = mapping(unary_union([s['geometry'] for s in chosen if s['space_id'] in alignment_ids]))
        roofs = config.get('court_roofs', [])
        if {r['space_id'] for r in roofs} - set(config['space_ids']):
            raise ValueError('Court roof requires a selected physical space')
        if roofs:
            room['court_roof_regions_px'] = {r['id']: mapping(next(
                s['geometry'] for s in chosen if s['space_id'] == r['space_id'])) for r in roofs}
        surface_colors = config.get('space_surface_colors', {})
        if set(surface_colors) - set(config['space_ids']):
            raise ValueError('Surface colour requires a selected physical space')
        room['surface_regions_px'] = [{'room_id': s['space_id'], 'geometry': mapping(s['geometry']),
                                       'color': surface_colors[s['space_id']]}
                                      for s in chosen if s['space_id'] in surface_colors]
        for name in [f"house-plan/_spatial-reference/{floor['key']}-spaces.json",
                     f"house-plan/_room-boundaries/{floor['key']}.json",
                     f"house-plan/_room-corrections/{floor['key']}.json"]:
            if (root / name).exists():
                references[name] = digest(source_path(root, name).read_bytes())
    legacy_source = (read_json(root / 'house-plan/9E71_all_floors_geometry.json')['levels'][legacy_key]
                     if legacy_key else {'spaces': []})
    legacy_room = next((p['polygon'] for p in legacy_source['spaces'] if (p.get('zone') or p.get('code')) == config['room_id'].split('-')[-1]), None)
    if config.get('alignment_space_ids') and legacy_key:
        room['legacy_alignment_geometry'] = mapping(unary_union([
            Polygon(p['polygon']) for p in legacy_source['spaces']
            if (p.get('zone') or p.get('code')) == config['room_id'].split('-')[-1]]))
    if level and (rebase_plan := legacy_rebase(root, native_floor)) is not None:
        references[native_floor['v2_rebase']['warp']] = digest(source_path(root, native_floor['v2_rebase']['warp']).read_bytes())
        level = rebase_legacy_level(level, rebase_plan)
        if legacy_room:
            legacy_room = rebase_plan.ring(legacy_room)
        if room.get('legacy_alignment_geometry'):
            legacy = shape(room['legacy_alignment_geometry'])
            parts = getattr(legacy, 'geoms', [legacy])
            room['legacy_alignment_geometry'] = mapping(unary_union([
                Polygon(rebase_plan.ring(list(g.exterior.coords)), [rebase_plan.ring(list(h.coords)) for h in g.interiors])
                for g in parts]))
        config = {**config, 'landmarks': [{**l, 'legacy_xy_ft': rebase_plan(l['legacy_xy_ft'])}
                                          for l in config.get('landmarks', [])]}
    config = {**config, 'object_ids': room_object_selection(config, room, annotations['furnishings'], floor)}
    needed = {i for r in annotations['furnishings'] if r['annotation_id'] in config['object_ids']
              for i in r['data'].get('photo_ids', [])}
    needed.update(i for unit in config.get('fitted_units', []) for i in unit['photo_ids'])
    selected = {p['image_id']: p for p in associated}
    extra = set(config.get('additional_photo_ids', []))
    if extra - {p['image_id'] for p in photos}:
        raise ValueError('Unknown additional reference photograph')
    selected.update({p['image_id']: p for p in photos if p['image_id'] in needed | extra})
    return {'schema_version': '1.0.0', 'annotations': annotations, 'config': config, 'floor': floor,
            'building': read_json(root / 'house-plan/_spatial-reference/building.json'),
            'room': room, 'photos': selected, 'associated_photo_ids': sorted({p['image_id'] for p in associated} | set(config.get('camera_photo_ids', []))),
            'legacy_level': level, 'legacy_room_polygon': legacy_room, 'reference_files': references,
            'viewer_source_sha256': digest(viewer.read_bytes())}


def court_roof(spec, bounds_m, wall_top_m):
    """Display record for a drawing-led court roof. Bounds are plan metres; heights are metres above the floor."""
    x0, y0, x1, y1 = bounds_m
    half = [(x1 - x0) / 2, (y1 - y0) / 2]
    lantern, cap = spec['lantern'], spec['cap']
    heights = [spec['spring_m'], spec['crown_m'], lantern['top_m'], cap['eaves_m'], cap['apex_m']]
    if (heights[0] <= 0 or any(a >= b for a, b in zip(heights, heights[1:])) or lantern['posts'] < 3
            or cap['facets'] < 3 or any(not 0 < l <= c < 2 * h
                                        for l, c, h in zip(lantern['axes_m'], cap['axes_m'], half))):
        raise ValueError(f"Invalid court roof: {spec['id']}")
    return {'id': spec['id'], 'label': spec['label'], 'type': 'court roof', 'status': spec['status'],
            'notes': ' '.join(spec['notes']), 'sources': spec['sources'], 'photo_ids': spec.get('photo_ids', []),
            'space_id': spec['space_id'], 'center_m': [(x0 + x1) / 2, (y0 + y1) / 2], 'half_m': half,
            'wall_top_m': wall_top_m, 'spring_m': spec['spring_m'], 'crown_m': spec['crown_m'],
            'lantern': lantern, 'cap': cap}


def hanging_sculpture(spec, adapter, boundary, photos):
    """Display record for a hung sculpture. The plan point is in native pixels; heights are metres above the floor."""
    if (not boundary.covers(Point(spec['point_px'])) or not 0 < spec['feet_m'] or not 0 < spec['height_m']
            or spec['ceiling_m'] <= spec['feet_m'] + spec['height_m'] or spec['tail_m'] < 0):
        raise ValueError(f"Invalid hanging sculpture: {spec['id']}")
    return {'id': spec['id'], 'label': spec['label'], 'type': 'hanging sculpture', 'status': spec['status'],
            'notes': ' '.join(spec['notes']), 'sources': spec['sources'],
            'photo_ids': [i for i in spec.get('photo_ids', []) if i in photos],
            'point_m': [v * FT for v in adapter.plan(spec['point_px'])],
            **{k: spec[k] for k in ('feet_m', 'height_m', 'ceiling_m', 'tail_m', 'facing_deg', 'colors')}}


def finite(values):
    return all(isinstance(v, (float, int)) and not isinstance(v, bool) and math.isfinite(v) for v in values)


def validate(bundle, root):
    if bundle['schema_version'] != '1.0.0' or bundle['annotations']['schema_version'] not in (
            '1.3.0', '1.4.0', '1.5.0', '1.6.0', '1.7.0', '1.8.0', '1.9.0', '1.10.0', ANNOTATION_EXPORT_VERSION):
        raise ValueError('Unsupported reconstruction or annotation snapshot schema')
    config, floor = bundle['config'], bundle['floor']
    warnings, checked = [], {}
    if config['schema_version'] != '1.0.0' or config['floor_key'] != floor['key']:
        raise ValueError('Unsupported configuration or mismatched reference floor')
    def check(name, expected, optional=False):
        p = source_path(root, name)
        if not p.exists():
            if optional:
                warnings.append(f'Missing source photograph: {name}')
                return False
            raise ValueError(f'Missing reference: {name}')
        actual = checked.setdefault(name, digest(p.read_bytes()))
        if actual != expected:
            raise ValueError(f'Stale source checksum: {name}')
        return True
    for name, checksum in bundle['reference_files'].items():
        check(name, checksum)
    room_source = bundle['room'].get('source')
    if room_source and (room_source['sha256']['trace_image'] != bundle['reference_files'][floor['trace_image']]
                        or room_source['sha256']['geometry_svg'] != bundle['reference_files'][floor['svg']]):
        raise ValueError('Room extraction is stale relative to its trace or SVG; regenerate and capture a new input')
    with Image.open(source_path(root, floor['trace_image'])) as im:
        dimensions = list(im.size)
    if plan_image := config.get('plan_alignment_image'):
        if plan_image not in bundle['reference_files']:
            raise ValueError('Missing plan alignment image checksum')
        with Image.open(source_path(root, plan_image)) as im:
            if list(im.size) != dimensions:
                raise ValueError('Plan alignment image dimensions differ from the trace frame')
    selected_ids = config['object_ids']
    if len(set(selected_ids)) != len(selected_ids):
        raise ValueError('Duplicate selected object ID')
    if set(config.get('plan_only_object_ids', [])) - set(selected_ids):
        raise ValueError('Plan-only objects must be explicitly selected')
    photos = bundle['photos']
    available = {i: check(p['source_path'], p['sha256'], True) for i, p in photos.items()}
    records = {}
    for key, kind in (('cameras', 'camera'), ('furnishings', 'furnishing')):
        for r in bundle['annotations'][key]:
            token = (kind, r['annotation_id'])
            if r['kind'] != kind or token in records:
                raise ValueError('Invalid or duplicate annotation record')
            records[token] = r
    missing = set(selected_ids) - {i for k, i in records if k == 'furnishing'}
    if missing:
        raise ValueError(f'Selected objects missing from snapshot: {sorted(missing)}')
    objects, cameras = [], []
    for r in records.values():
        if r['deleted']:
            if r['annotation_id'] in selected_ids:
                warnings.append(f"Selected annotation was deleted: {r['annotation_id']}")
            continue
        is_object = r['kind'] == 'furnishing'
        if (is_object and r['annotation_id'] not in selected_ids) or (not is_object and r['annotation_id'] not in bundle['associated_photo_ids']):
            continue
        d = r['data']
        if d['floor_key'] != floor['key']:
            warnings.append(f"Different reference floor; not reconstructed: {r['annotation_id']}")
            continue
        frame = d['frame']
        if (frame['trace_image'] != floor['trace_image'] or frame['trace_sha256'] != bundle['reference_files'][floor['trace_image']]
                or frame['dimensions_px'] != dimensions or frame['coordinate_frame'] != 'native_trace_pixels'
                or frame['heading_convention'] != 'clockwise_from_plan_top'):
            raise ValueError(f"Stale or incompatible annotation frame: {r['annotation_id']}")
        if d['confidence'] not in {'unknown', 'possible', 'probable', 'confirmed'} or r['revision'] < 1:
            raise ValueError('Invalid annotation confidence or revision')
        if is_object:
            kind = d['shape_type']
            pts = d['points_px']
            if kind not in PLAN_OBJECT_TYPES or not all(len(p) == 2 and finite(p) for p in pts):
                raise ValueError('Unknown object type or nonfinite footprint')
            if kind in {'door', 'window'}:
                if len(pts) != 2 or math.dist(*pts) < 1:
                    raise ValueError('Invalid opening span')
                if kind == 'door' and (d['door_leaves'] not in (1, 2) or d['hinge_side'] not in ('left', 'right') or d['swing_side'] not in ('in', 'out')):
                    raise ValueError('Invalid door parameters')
            elif not Polygon(pts).is_valid or Polygon(pts).area <= 0:
                raise ValueError('Invalid object polygon')
            sources = {p['image_id']: p['sha256'] for p in d['photo_sources']}
            if set(sources) != set(d['photo_ids']):
                raise ValueError('Inconsistent object evidence links')
            if any(i not in photos or photos[i]['sha256'] != checksum for i, checksum in sources.items()):
                raise ValueError('Stale object evidence checksum')
            objects.append(r)
        else:
            if (r['annotation_id'] not in photos or d['photo_sha256'] != photos[r['annotation_id']]['sha256']
                    or not finite([d['x_px'], d['y_px'], d['heading_deg'], d['fov_deg']])
                    or not 0 <= d['heading_deg'] < 360 or not 15 <= d['fov_deg'] <= 150):
                raise ValueError('Invalid or stale camera annotation')
            cameras.append(r)
    return objects, cameras, available, warnings, checked


class Adapter:
    def __init__(self, floor, building):
        self.matrix = compose(floor['floor_to_building'], floor['source_to_floor'])
        self.to_pixels = inverse(self.matrix)
        self.origin_z = building['legacy_first_floor_z_ft'] + floor['floor_elevation_m'] / FT

    def plan(self, xy):
        return [v / FT for v in point(self.matrix, xy)]

    def pixels(self, xy_ft):
        return point(self.to_pixels, [v * FT for v in xy_ft])

    def viewer(self, xy, height_m=0, world=False):
        x, y = self.plan(xy)
        result = [x, self.origin_z + height_m / FT, -y]
        return [v + shift for v, shift in zip(result, ROOT_OFFSET)] if world else result

    def heading(self, xy, degrees):
        angle = math.radians(degrees)
        a = self.viewer(xy)
        b = self.viewer([xy[0] + math.sin(angle), xy[1] - math.cos(angle)])
        dx, dz = b[0] - a[0], b[2] - a[2]
        length = math.hypot(dx, dz)
        return [dx / length, 0, dz / length]


def polygons(geometry):
    if geometry.is_empty:
        return []
    if geometry.geom_type == 'Polygon':
        return [geometry]
    return [p for g in geometry.geoms for p in polygons(g)] if hasattr(geometry, 'geoms') else []


def serialize_polygons(geometry, adapter=None):
    convert = adapter.plan if adapter else lambda p: list(p)
    return [{'e': [convert(p) for p in list(g.exterior.coords)[:-1]],
             'h': [[convert(p) for p in list(r.coords)[:-1]] for r in g.interiors]} for g in polygons(geometry)]


def serialize_fixture_parts(parts, serialize=serialize_polygons):
    return [{**{k: v for k, v in p.items() if k != 'g'}, 'polygons': serialize(p['g'])} for p in parts]


def fixture_display(parts):
    bottom = min(p['bottom_m'] for p in parts)
    return {'style': 'benchtop_fixture', 'major': True, 'placement': 'floor' if not bottom else 'benchtop',
            'bottom_m': bottom, 'height_m': max(p['top_m'] for p in parts) - bottom}


def line_wall(a, b, thickness):
    line = LineString([a, b])
    return line, line.buffer(thickness / 2, cap_style='square')


def wall_hosts(config, objects, boundary, adapter):
    """Derive explicitly selected wall runs; joins are labelled reconstruction estimates."""
    hosts = {}
    estimates = config['display_estimates']
    scale = math.dist(adapter.plan([0, 0]), adapter.plan([1, 0])) * FT
    def add(hid, label, a, b, thickness, sources, height=None):
        line, polygon = line_wall(a, b, thickness)
        hosts[hid] = {'id': hid, 'label': label, 'line': line, 'polygon': polygon,
                      'thickness_px': thickness, 'source_ids': sources,
                      'height_m': height or estimates['wall_height_m']}
    segments = [(a, b) for p in polygons(boundary) for r in [p.exterior, *p.interiors]
                for a, b in zip(list(r.coords), list(r.coords)[1:])]
    for n, (a, b) in enumerate(segments):
        add(f'perimeter-{n}', 'Room outline perimeter', a, b, estimates['perimeter_thickness_m'] / scale, [config['room_id']])
    for host in config['hosts']:
        if any(i not in objects for i in host['source_ids']):
            continue
        if 'endpoints_px' in host:
            a, b = host['endpoints_px']
            if (not boundary.buffer(1).covers(LineString([a, b])) or math.dist(a, b) < 1
                    or not 0 < host['thickness_m'] <= 1 or not host['source_ids']
                    or any(objects[i]['data']['shape_type'] not in WALL_TYPES | {'door'}
                           for i in host['source_ids'])):
                raise ValueError(f"Invalid explicit partition: {host['id']}")
            add(host['id'], host['label'], a, b, host['thickness_m'] / scale, host['source_ids'])
            continue
        records = [objects[i]['data'] for i in host['source_ids']]
        if any(d['shape_type'] != 'wall' for d in records):
            raise ValueError('Wall host source is not an authored wall')
        pts = [p for d in records for p in d['points_px']]
        vertical = host['axis'] == 'vertical'
        short, long = (0, 1) if vertical else (1, 0)
        # These annotations were drawn as axis-aligned runs. Refuse silent approximation after rotation.
        for d in records:
            edges = [math.dist(d['points_px'][n], d['points_px'][(n + 1) % 4]) for n in range(4)]
            if abs(Polygon(d['points_px']).envelope.area - Polygon(d['points_px']).area) > 0.01 or min(edges) <= 0:
                raise ValueError(f"Rotated wall run requires an explicit reconstruction binding: {host['id']}")
        centers = [sum(p[short] for p in d['points_px']) / 4 for d in records]
        widths = [max(p[short] for p in d['points_px']) - min(p[short] for p in d['points_px']) for d in records]
        mid = sum(centers) / len(centers)
        if (max(centers) - min(centers)) * scale > estimates['binding_tolerance_m']:
            raise ValueError(f"Wall stubs no longer form a common run: {host['id']}")
        lo, hi = min(p[long] for p in pts), max(p[long] for p in pts)
        a, b = ([mid, lo], [mid, hi]) if vertical else ([lo, mid], [hi, mid])
        add(host['id'], host['label'], a, b, sum(widths) / len(widths), host['source_ids'])
    plan_only = set(config.get('plan_only_object_ids', []))
    for aid, record in objects.items():
        data = record['data']
        if data['shape_type'] == 'wall_polygon' and aid not in plan_only:
            hosts[aid] = {'id': aid, 'label': data['label'], 'polygon': Polygon(data['points_px']),
                          'source_ids': [aid], 'height_m': estimates['wall_height_m']}
    for aid, closet in objects.items():
        if aid != config['closet_id'] and closet['data']['shape_type'] != 'closet':
            continue
        prefix = 'closet' if aid == config['closet_id'] else f'closet-{aid}'
        pts = closet['data']['points_px']
        for index, name in enumerate(('back', 'right', 'front', 'left')):
            add(prefix + '-' + name, closet['data']['label'] + ' ' + name, pts[index], pts[(index + 1) % 4],
                estimates['closet_panel_thickness_m'] / scale, [aid], estimates['closet_height_m'])
            hosts[prefix + '-' + name]['closet_id'] = aid
    return hosts


def bind_opening(record, hosts, host_id, tolerance_px):
    d = record['data']
    line = LineString(d['points_px'])
    if isinstance(host_id, list):
        # Reviewed curved perimeter spans retain the owner's straight marker.
        group = [hosts[i] for i in host_id if i in hosts]
        if not group or len(group) != len(set(host_id)):
            return None, 'Missing or duplicate supporting walls'
        if any('line' not in h for h in group):
            return None, 'Polygon wall requires an explicit passage footprint'
        axes = unary_union([h['line'] for h in group])
        offset = max(line.interpolate(t, normalized=True).distance(axes) for t in (0, .25, .5, .75, 1))
        ux, uy = line.coords[-1][0] - line.coords[0][0], line.coords[-1][1] - line.coords[0][1]
        for h in group:
            a, b = h['line'].coords
            cosine = abs(ux * (b[0]-a[0]) + uy * (b[1]-a[1])) / (line.length * h['line'].length)
            if cosine < math.cos(math.radians(30)):
                return None, 'Opening angle differs from the bound curved wall'
        if offset > tolerance_px:
            return None, 'Opening no longer agrees with its bound walls'
        depth = offset + max(h['thickness_px'] for h in group) / 2 + .01
        return {'host_id': host_id, 'line': line, 'offset_px': offset,
                'cut': line.buffer(depth, cap_style='flat')}, None
    host = hosts.get(host_id)
    if host is None:
        return None, 'No explicit supporting wall'
    if 'line' not in host:
        return None, 'Polygon wall requires an explicit passage footprint'
    axis = host['line']
    a, b = (axis.interpolate(axis.project(Point(p))) for p in d['points_px'])
    offset = max(Point(p).distance(q) for p, q in zip(d['points_px'], (a, b)))
    projected = LineString([a, b])
    if projected.length < 1 or offset > tolerance_px:
        return None, 'Opening no longer agrees with its bound wall'
    ux, uy = line.coords[-1][0] - line.coords[0][0], line.coords[-1][1] - line.coords[0][1]
    vx, vy = axis.coords[-1][0] - axis.coords[0][0], axis.coords[-1][1] - axis.coords[0][1]
    if abs(ux * vx + uy * vy) / (line.length * axis.length) < math.cos(math.radians(8)):
        return None, 'Opening angle differs from the bound wall'
    return {'host_id': host_id, 'line': projected, 'offset_px': offset,
            'cut': projected.buffer(host['thickness_px'] / 2 + tolerance_px, cap_style='flat')}, None


def wall_layers(hosts, openings, estimates):
    """Union only the already-cut hosts; no duplicate legacy wall can fill an opening."""
    heights = {0, estimates['wall_height_m'], *[h['height_m'] for h in hosts.values()]}
    for op in openings:
        heights.update([op['bottom_m'], op['top_m']])
    heights = sorted(heights)
    layers = []
    def supports(binding, hid, host):
        ids = binding['host_id'] if isinstance(binding['host_id'], list) else [binding['host_id']]
        ids = [*ids, *binding.get('clearance_host_ids', [])]
        return hid in ids or (host.get('closet_id') and any(
            hosts[i].get('closet_id') == host['closet_id'] for i in ids))
    for low, high in zip(heights, heights[1:]):
        parts = []
        for hid, host in hosts.items():
            if low >= host['height_m']:
                continue
            cuts = [op['binding']['cut'] for op in openings if op['binding'] and
                    supports(op['binding'], hid, host)
                    and low >= op['bottom_m'] - 1e-8 and high <= op['top_m'] + 1e-8]
            parts.append(host['polygon'].difference(unary_union(cuts)) if cuts else host['polygon'])
        layers.append({'bottom_m': low, 'top_m': high, 'geometry': unary_union(parts)})
    return layers


def door_leaves(data, line, angle_deg, thickness_px):
    a, b = [list(p) for p in line.coords]
    length = math.dist(a, b)
    u = [(b[n] - a[n]) / length for n in (0, 1)]
    side = 1 if data['swing_side'] == 'in' else -1
    normal = [side * u[1], -side * u[0]]
    hinges = [(a, 1), (b, -1)] if data['door_leaves'] == 2 else [(a, 1)] if data['hinge_side'] == 'left' else [(b, -1)]
    angle = math.radians(angle_deg)
    radius = length / data['door_leaves']
    return [LineString([hinge, [hinge[n] + radius * (direction * u[n] * math.cos(angle) + normal[n] * math.sin(angle))
                               for n in (0, 1)]]).buffer(thickness_px / 2, cap_style='flat') for hinge, direction in hinges]


def build_scene(bundle, root):
    records, camera_records, available, warnings, checked = validate(bundle, root)
    config, floor = bundle['config'], bundle['floor']
    estimates = config['display_estimates']
    if not all(finite([v]) and (v >= 0 or k == 'camera_pitch_deg') for k, v in estimates.items()):
        raise ValueError('Display estimates must be finite and nonnegative')
    if not -89 < estimates['camera_pitch_deg'] < 89 or not 0 <= estimates['door_pose_deg'] <= 90:
        raise ValueError('Invalid camera pitch or illustrative door pose')
    if not 0 < estimates['window_sill_m'] < estimates['window_head_m'] < estimates['wall_height_m'] or not 0 < estimates['door_height_m'] < estimates['wall_height_m']:
        raise ValueError('Opening heights must fit inside the wall')
    adapter = Adapter(floor, bundle['building'])
    scale = math.dist(adapter.plan([0, 0]), adapter.plan([1, 0])) * FT
    boundary = shape(bundle['room']['geometry_px'])
    source_boundary = boundary
    if config.get('boundary_extensions_px'):
        additions = [Polygon(p) for p in config['boundary_extensions_px']]
        if any(not p.is_valid or p.area <= 0 or not p.intersects(boundary) for p in additions):
            raise ValueError('Invalid or disconnected explicit shell extension')
        boundary = unary_union([boundary, *additions])
    if config.get('boundary_cutouts_px'):
        cutouts = [Polygon(p) for p in config['boundary_cutouts_px']]
        if any(not p.is_valid or p.area <= 0 or not p.intersects(boundary) for p in cutouts):
            raise ValueError('Invalid or disconnected explicit shell cutout')
        boundary = boundary.difference(unary_union(cutouts))
        if boundary.is_empty:
            raise ValueError('Explicit shell cutouts remove the entire room')
    objects = {r['annotation_id']: r for r in records}
    hosts = wall_hosts(config, objects, boundary, adapter)
    openings = []
    for r in records:
        d = r['data']
        if d['shape_type'] == 'open_space' and r['annotation_id'] in config.get('passage_bindings', {}):
            if len(d['points_px']) != 4:
                raise ValueError('Bound passage requires a rectangular footprint')
            host_ids = config['passage_bindings'][r['annotation_id']]
            if not host_ids or any(i not in hosts for i in host_ids):
                raise ValueError('Passage requires explicit existing supporting walls')
            footprint = Polygon(d['points_px'])
            if any(not footprint.intersects(hosts[i]['polygon']) for i in host_ids):
                raise ValueError('Passage no longer intersects its bound walls')
            pts = d['points_px']
            edges = [(pts[i], pts[(i+1) % len(pts)]) for i in range(len(pts))]
            short = min(range(len(edges)), key=lambda i: math.dist(*edges[i]))
            line = LineString([[(a+b)/2 for a,b in zip(*edges[i])] for i in (short, (short+2)%4)])
            clearance = config.get('opening_clearance_hosts', {}).get(r['annotation_id'], [])
            if any(i not in hosts for i in clearance):
                raise ValueError('Passage clearance requires explicit existing hosts')
            openings.append({'record': r, 'binding': {'host_id': host_ids, 'line': line, 'offset_px': 0,
                             'cut': footprint, 'clearance_host_ids': clearance}, 'bottom_m': 0, 'top_m': estimates['door_height_m'],
                             'unresolved': None, 'trims_m': [0, 0]})
            continue
        if d['shape_type'] not in ('door', 'window'):
            continue
        binding, reason = bind_opening(r, hosts, config['opening_bindings'].get(r['annotation_id']), estimates['binding_tolerance_m'] / scale)
        trims = config.get('opening_trims_m', {}).get(r['annotation_id'], [0, 0])
        if not len(trims) == 2 or not finite(trims) or min(trims) < 0:
            raise ValueError('Invalid explicit opening trim')
        if binding and isinstance(binding['host_id'], list) and any(trims):
            raise ValueError('Trims require a single straight supporting wall')
        if binding and any(trims):
            line = binding['line']
            if sum(trims) / scale >= line.length - 1:
                raise ValueError('Explicit opening trims remove the entire span')
            binding['line'] = LineString([line.interpolate(trims[0] / scale), line.interpolate(line.length - trims[1] / scale)])
            binding['cut'] = binding['line'].buffer(hosts[binding['host_id']]['thickness_px'] / 2 + estimates['binding_tolerance_m'] / scale, cap_style='flat')
        if binding and isinstance(binding['host_id'], str) and hosts[binding['host_id']].get('closet_id'):
            binding['cut'] = binding['line'].buffer(hosts[binding['host_id']]['thickness_px'] / 2 + .005 / scale, cap_style='flat')
        if binding:
            clearance = config.get('opening_clearance_hosts', {}).get(r['annotation_id'], [])
            if any(i not in hosts for i in clearance):
                raise ValueError('Opening clearance requires explicit existing hosts')
            binding['clearance_host_ids'] = clearance
        if reason:
            warnings.append(f"{d['label']}: {reason}")
        low, high = (0, estimates['door_height_m']) if d['shape_type'] == 'door' else (estimates['window_sill_m'], estimates['window_head_m'])
        openings.append({'record': r, 'binding': binding, 'bottom_m': low, 'top_m': high, 'unresolved': reason, 'trims_m': trims})
    layers = wall_layers(hosts, openings, estimates)
    for op in openings:
        if op['binding']:
            # Test the opening center against the union, including intersecting other hosts.
            obstruction = any(layer['geometry'].intersection(op['binding']['line']).length > 1e-5
                              for layer in layers if layer['bottom_m'] < op['top_m'] and layer['top_m'] > op['bottom_m'])
            if obstruction:
                op['unresolved'] = 'Another wall obstructs this opening'
                warnings.append(f"{op['record']['data']['label']}: {op['unresolved']}")
    room_plan = unary_union([Polygon(p['e'], p['h']) for p in serialize_polygons(boundary, adapter)])
    legacy_boundary = Polygon(bundle['legacy_room_polygon']) if bundle['legacy_room_polygon'] else None
    if bundle['room'].get('legacy_alignment_geometry'):
        legacy_boundary = shape(bundle['room']['legacy_alignment_geometry'])
    alignment_boundary = shape(bundle['room']['alignment_geometry_px']) if bundle['room'].get('alignment_geometry_px') else source_boundary
    source_plan = unary_union([Polygon(p['e'], p['h']) for p in serialize_polygons(alignment_boundary, adapter)])
    boundary_error_m = source_plan.hausdorff_distance(legacy_boundary) * FT if legacy_boundary else None
    if boundary_error_m is not None and boundary_error_m > .05:
        warnings.append('Room boundary differs from the legacy model by more than 5 cm; inspect alignment')
    landmark_checks = []
    for landmark in config['landmarks']:
        mapped = adapter.plan(landmark['source_px'])
        landmark_checks.append({**landmark, 'mapped_legacy_xy_ft': mapped, 'error_m': math.dist(mapped, landmark['legacy_xy_ft']) * FT})
    if max((r['error_m'] for r in landmark_checks), default=0) > .001:
        raise ValueError('Landmark adapter checks failed; inspect reference transforms before generating geometry')
    from reconstruct_benchtops import benchtop_feature, build_benchtops
    plan_only = set(config.get('plan_only_object_ids', []))
    benchtops, benchtop_warnings = build_benchtops([
        benchtop_feature(r['annotation_id'], r['data'], transform(Polygon(r['data']['points_px']), adapter.matrix))
        for r in records if r['annotation_id'] not in plan_only and
        (r['data']['shape_type'] in ('benchtop', 'sink') or r['data'].get('on_benchtop'))
    ], estimates['wall_height_m'])
    warnings.extend(benchtop_warnings)
    to_feet = [1 / FT, 0, 0, 1 / FT, 0, 0]
    scene_objects = []
    for r in records:
        d, aid = r['data'], r['annotation_id']
        if d['shape_type'] in WALL_TYPES | {'door', 'window', 'open_space'}:
            continue
        if aid in plan_only:
            continue
        if aid in benchtops:
            fixture = benchtops[aid]
            parts = serialize_fixture_parts(fixture['fixture_parts'], lambda g: serialize_polygons(transform(g, to_feet)))
            scene_objects.append({'id': aid, 'label': d['label'], 'type': d['shape_type'], 'confidence': d['confidence'],
                                  'notes': d['notes'], 'photo_ids': d['photo_ids'], 'revision': r['revision'],
                                  **fixture_display(parts),
                                  'points_ft': [adapter.plan(p) for p in d['points_px']],
                                  **fixture, 'fixture_parts': parts})
            continue
        role = config['objects'].get(aid)
        if d['shape_type'] == 'stairs' and aid in config.get('staircase', {}).get('source_ids', []):
            continue  # Detailed connected flights replace schematic stair boxes.
        if aid == config['closet_id'] or d['shape_type'] == 'closet':
            role = {'placement': 'floor', 'style': 'closet', 'bottom_m': 0, 'height_m': estimates['closet_height_m'], 'major': True}
        if not role or role['placement'] not in ('floor', 'wall', 'ceiling'):
            warnings.append(f"No explicit display role; footprint only: {d['label']}")
            continue
        if not finite([role['bottom_m'], role['height_m']]) or role['bottom_m'] < 0 or role['height_m'] <= 0 or role['bottom_m'] + role['height_m'] > estimates['wall_height_m']:
            raise ValueError(f"Invalid vertical display assumption: {d['label']}")
        footprint = Polygon(d['points_px'])
        cutouts = role.get('footprint_cutouts', [])
        if any(i not in objects for i in cutouts):
            raise ValueError('Object cutout requires a selected source footprint')
        if cutouts:
            footprint = footprint.difference(unary_union([Polygon(objects[i]['data']['points_px']) for i in cutouts]))
        scene_objects.append({'id': aid, 'label': d['label'], 'type': d['shape_type'], 'confidence': d['confidence'],
                              'notes': d['notes'], 'photo_ids': d['photo_ids'], 'revision': r['revision'], **role,
                              'points_ft': [adapter.plan(p) for p in d['points_px']],
                              'polygons': serialize_polygons(footprint, adapter)})
    for unit in config.get('fitted_units', []):
        points = unit['points_px']
        bottom, height = unit['bottom_m'], unit['height_m']
        aid = f"{config['room_id']}-{unit['id']}"
        if len(points) != 4 or any(len(p) != 2 or not finite(p) for p in points):
            raise ValueError(f'Invalid footprint for estimated built-in fitting: {aid}')
        footprint = Polygon(points)
        if (not finite([bottom, height]) or not footprint.is_valid or footprint.area <= 0
                or not boundary.covers(footprint)
                or bottom < 0 or height <= 0 or bottom + height > estimates['wall_height_m']
                or not unit['photo_ids'] or set(unit['photo_ids']) - bundle['photos'].keys()
                or any(o['id'] == aid for o in scene_objects)):
            raise ValueError(f'Invalid estimated built-in fitting: {aid}')
        scene_objects.append({
            'id': aid, 'label': unit['label'], 'type': 'fitted_unit', 'confidence': 'possible',
            'notes': unit['notes'], 'photo_ids': unit['photo_ids'], 'revision': None, 'major': True,
            'placement': 'floor' if bottom == 0 else 'wall', 'style': unit['style'],
            'bottom_m': bottom, 'height_m': height, 'points_ft': [adapter.plan(p) for p in points],
            'polygons': serialize_polygons(footprint, adapter),
        })
    scene_openings = []
    for op in openings:
        d = op['record']['data']
        line = op['binding']['line'] if op['binding'] else LineString(d['points_px'])
        leaves = door_leaves(d, line, estimates['door_pose_deg'], .035 / scale) if d['shape_type'] == 'door' else []
        scene_openings.append({'id': op['record']['annotation_id'], 'label': d['label'], 'type': d['shape_type'],
                               'confidence': d['confidence'], 'photo_ids': d['photo_ids'], 'notes': d['notes'],
                               **({'glazed': True} if op['record']['annotation_id'] in config.get('glazed_door_ids', []) else {}),
                               'revision': op['record']['revision'], 'unresolved': op['unresolved'],
                               'host_id': op['binding']['host_id'] if op['binding'] else None,
                               **({'clearance_host_ids': op['binding']['clearance_host_ids']} if op['binding'] and op['binding'].get('clearance_host_ids') else {}),
                               'offset_m': op['binding']['offset_px'] * scale if op['binding'] else None,
                               'trims_m': op['trims_m'],
                               'bottom_m': op['bottom_m'], 'top_m': op['top_m'],
                               'points_ft': [adapter.plan(p) for p in line.coords],
                               'leaves': [p for g in leaves for p in serialize_polygons(g, adapter)]})
    legacy_level = bundle['legacy_level']
    # Without a legacy level, the room's own outline is the supported floor.
    slab = unary_union([Polygon(p['e'], p['h']) for p in legacy_level['slab']]) if legacy_level else room_plan
    camera_data = []
    for r in camera_records:
        d = r['data']; xy = [d['x_px'], d['y_px']]
        pos = Point(xy); plan = Point(adapter.plan(xy))
        reasons = []
        if not slab.buffer(-.6).covers(plan):
            reasons.append('Outside the supported floor area')
        eye = estimates['camera_height_m']
        if any(l['bottom_m'] <= eye <= l['top_m'] and l['geometry'].buffer(.01 / scale).covers(pos) for l in layers):
            reasons.append('Saved viewpoint intersects a reconstructed wall')
        for obj in scene_objects:
            if 'fixture_parts' in obj:
                blocked = any(p['bottom_m'] <= eye <= p['top_m'] and
                              any(Polygon(g['e'], g['h']).covers(plan) for g in p['polygons']) for p in obj['fixture_parts'])
            else:
                blocked = (obj['style'] not in ('closet', 'curtain', 'shower', 'chair', 'shelf')
                           and obj['bottom_m'] <= eye <= obj['bottom_m'] + obj['height_m']
                           and Polygon(obj['points_ft']).covers(plan))
            if blocked:
                reasons.append('Saved viewpoint intersects an estimated object')
                break
        camera_data.append({'id': r['annotation_id'], 'revision': r['revision'], 'confidence': d['confidence'],
                            'notes': d['notes'], 'position': adapter.viewer(xy, eye),
                            'world_position': adapter.viewer(xy, eye, True), 'heading': adapter.heading(xy, d['heading_deg']),
                            'fov_deg': d['fov_deg'], 'outside_room': not boundary.covers(pos), 'warnings': reasons})
    minx, miny, maxx, maxy = room_plan.bounds
    context_slab = slab.intersection(room_plan.buffer(5))
    legacy_flat = unary_union([Polygon(p['e'], p['h']) for b in (legacy_level or {}).get('bands', [])
                               for p in b['p']]).intersection(room_plan.buffer(4))
    legacy_px = transform(legacy_flat, compose(adapter.to_pixels, [FT, 0, 0, FT, 0, 0]))
    title = config.get('title', 'Room ' + config['room_id'].split('-')[-1])
    scene = {'room_id': config['room_id'], 'title': title, 'origin_z_ft': adapter.origin_z, 'root_offset': ROOT_OFFSET,
             'bounds_ft': [minx, miny, maxx, maxy], 'room': serialize_polygons(room_plan),
             'floor': serialize_polygons(context_slab), 'legacy_alignment_px': serialize_polygons(legacy_px),
             'trace_path': config.get('plan_alignment_image', floor['trace_image']),
             'trace_dimensions': bundle['room']['source_image_dimensions_px'],
             'room_px': serialize_polygons(boundary),
             'wall_footprints_px': serialize_polygons(unary_union([h['polygon'] for h in hosts.values()])),
             'annotation_objects': [{'id': r['annotation_id'], 'label': r['data']['label'], 'type': r['data']['shape_type'],
                                     'points_px': r['data']['points_px'], 'points_ft': [adapter.plan(p) for p in r['data']['points_px']],
                                     'revision': r['revision'], 'confidence': r['data']['confidence'],
                                     'photo_ids': r['data']['photo_ids'], 'notes': r['data']['notes']} for r in records],
             'annotation_cameras': [{'id': r['annotation_id'], **{k: r['data'][k] for k in ('x_px', 'y_px', 'heading_deg')}} for r in camera_records],
             'walls': [{'bottom_m': l['bottom_m'], 'top_m': l['top_m'], 'polygons': serialize_polygons(l['geometry'], adapter)} for l in layers],
             'objects': scene_objects, 'openings': scene_openings, 'cameras': camera_data,
             'photo_ids': bundle['associated_photo_ids'], 'photos': {i: {'path': p['source_path'], 'available': available[i]} for i, p in bundle['photos'].items()},
             'display_estimates': estimates, 'notes': config['notes']}
    if config.get('presentation'):
        scene['presentation'] = config['presentation']
    if bundle['room'].get('surface_regions_px'):
        scene['floor_surfaces'] = [{'room_id': s['room_id'], 'polygons': serialize_polygons(shape(s['geometry']), adapter),
                                    'color': s['color']} for s in bundle['room']['surface_regions_px']]
    if config.get('hanging_sculptures'):
        scene['hanging_sculptures'] = [hanging_sculpture(spec, adapter, boundary, scene['photos'])
                                       for spec in config['hanging_sculptures']]
    if bundle['room'].get('court_roof_regions_px'):
        # The roof stands on the saved region; its heights start at this room's floor.
        scene['court_roofs'] = [court_roof(spec, transform(shape(bundle['room']['court_roof_regions_px'][spec['id']]),
                                                           adapter.matrix).bounds, estimates['wall_height_m'])
                                for spec in config['court_roofs']]
    if config.get('elevation_reference'):
        scene['floor_label'] = floor['key'].replace('floor', 'Floor ')
    if config.get('floor_navigation'):
        scene['floor_navigation'] = config['floor_navigation']
    if config.get('boundary_extensions_px') or config.get('boundary_cutouts_px'):
        scene['source_boundary_px'] = serialize_polygons(source_boundary)
    if config.get('initial_photo_id'):
        if config['initial_photo_id'] not in scene['photo_ids'] and config['initial_photo_id'] not in config.get('additional_photo_ids', []):
            raise ValueError('Initial reference must be in the photo gallery')
        scene['initial_photo_id'] = config['initial_photo_id']
    if config.get('additional_photo_ids'):
        scene['photo_ids'] = list(dict.fromkeys([*scene['photo_ids'], *config['additional_photo_ids']]))
    if 'staircase' in config:
        from reconstruction_stairs import build_staircase
        scene['staircase'] = build_staircase(config['staircase'], adapter, boundary, objects)
        scene['photo_ids'] = list(dict.fromkeys([*scene['photo_ids'], *config.get('additional_photo_ids', [])]))
        scene['initial_photo_id'] = config.get('initial_photo_id', scene['photo_ids'][0])
    report = {'room_id': config['room_id'], 'annotation_schema': bundle['annotations']['schema_version'],
              'selected_objects': len(records), 'objects_with_evidence': sum(bool(r['data']['photo_ids']) for r in records),
              'rendered_objects': len(scene_objects), 'cameras': len(camera_records), 'associated_photos': len(bundle['associated_photo_ids']),
              'unplaced_photos': sorted(set(bundle['associated_photo_ids']) - {r['annotation_id'] for r in camera_records}),
              'cameras_outside_room': sum(c['outside_room'] for c in camera_data),
              'viewpoints_with_warnings': sum(bool(c['warnings']) for c in camera_data),
              'openings': [{k: op[k] for k in ('id', 'label', 'type', 'host_id', 'offset_m', 'trims_m', 'unresolved')} for op in scene_openings],
              'wall_hosts': [{'id': h['id'], 'label': h['label'], 'source_ids': h['source_ids']} for h in hosts.values()],
              'alignment': {'legacy_boundary_hausdorff_m': boundary_error_m, 'landmarks': landmark_checks,
                            'meaning': 'Adapter consistency checks; not an independent survey'},
              'selected_records': [{'kind': r['kind'], 'id': r['annotation_id'], 'revision': r['revision']} for r in [*records, *camera_records]],
              'source_checksums': checked, 'warnings': warnings, 'display_estimates': estimates,
              'geometry_policy': f'Generated {title} hosts replace legacy walls in this local preview; no legacy wall solids are added.',
              'navigation_policy': 'Estimated camera viewpoints; no wall collision or constrained circulation.'}
    if 'staircase' in scene:
        report['staircase'] = scene['staircase']['summary']
    return scene, report


def relative_url(path, output):
    return quote(os.path.relpath(path, output).replace('\\', '/'), safe='/.:')


def write_preview(root, output, scene, report, bundle, preview_catalog=None):
    from preview_navigation import STYLE, navigation
    output.mkdir(parents=True, exist_ok=True)
    snapshot_bytes = json_bytes(bundle)
    snapshot_hash = digest(snapshot_bytes)
    snapshots = output / 'snapshots'; snapshots.mkdir(exist_ok=True)
    (snapshots / f'{snapshot_hash}.json').write_bytes(snapshot_bytes)
    viewer = root / '3d-models/9E71_3d_viewer_offline.html'
    if digest(viewer.read_bytes()) != bundle['viewer_source_sha256']:
        raise ValueError('Original viewer changed since this snapshot; capture a new input')
    scripts = re.findall(r'<script[^>]*>(.*?)</script>', viewer.read_text(encoding='utf-8'), re.S)
    if len(scripts) != 3 or 'THREE' not in scripts[0] or 'OrbitControls' not in scripts[1]:
        raise ValueError('Existing embedded Three.js assets were not found')
    # The public build data keeps project-relative paths; only HTML image links depend on output location.
    (output / 'scene.json').write_bytes(json_bytes(scene))
    display = json.loads(json.dumps(scene))
    display['trace_url'] = relative_url(source_path(root, display['trace_path']), output)
    for photo in display['photos'].values():
        photo['url'] = relative_url(source_path(root, photo['path']), output)
    display['snapshot_hash'] = snapshot_hash
    display['report'] = report
    template = (root / 'tools/reconstruction-preview.html').read_text(encoding='utf-8')
    floor_key = bundle.get('config', {}).get('floor_key') or bundle.get('floor_entry', {}).get('config', {}).get('key')
    # Floor coverings are display data, like photo URLs: scene.json and its checksum stay unchanged.
    import floor_materials
    coverings = floor_materials.room_preview(root, bundle, scene, floor_key)
    if coverings:
        display['floor_coverings'] = coverings
        if coverings.get('warning'):
            report['warnings'].append(coverings['warning'])
    walls = {'floors': [{'key': floor_key, 'spaces': display.get('spaces', [])}]}
    floor_materials.wall_preview(root, walls)
    if walls.get('wall_materials'):
        display['wall_materials'] = walls['wall_materials']
    template = template.replace('/* PREVIEW_NAVIGATION_STYLE */', STYLE).replace('<!-- PREVIEW_NAVIGATION -->',
        navigation(output, floor_key, catalog=preview_catalog,
                   expected=[f'{floor_key}-reconstruction'] if scene.get('floor_navigation') else []))
    client = '\n'.join((root / p).read_text(encoding='utf-8') for p in [
        'tools/floor-covering-materials.js', 'tools/reconstruction-geometry.js', 'tools/reconstruction-preview.js'])
    if scene.get('presentation'):
        client = (root / 'tools/reconstruction-furnishings.js').read_text(encoding='utf-8') + '\n' + client
    encoded = json.dumps(display, ensure_ascii=False, allow_nan=False).replace('<', '\\u003c')
    template = template.replace('Room A', html.escape(scene['title'])).replace('A boundary', html.escape(scene['title']) + ' boundary')
    if scene.get('floor_label'):
        template = template.replace('First floor', html.escape(scene['floor_label']))
    page = template.replace('/* EMBEDDED_LIBRARIES */', scripts[0] + '\n' + scripts[1]).replace('/* SCENE_DATA */', 'const ROOM_STUDY = ' + encoded + ';').replace('/* PREVIEW_CLIENT */', client)
    (output / 'index.html').write_text(page, encoding='utf-8')
    build_sources = ['tools/reconstruct_room.py', 'tools/plan_object_types.py', 'tools/reconstruct_benchtops.py', 'tools/reconstruction-preview.html',
                     'tools/reconstruction-preview.js', 'tools/reconstruction-geometry.js', 'tools/preview_navigation.py',
                     'tools/floor_materials.py', 'tools/floor-covering-materials.js']
    if 'staircase' in scene:
        build_sources.append('tools/reconstruction_stairs.py')
    if scene.get('presentation'):
        build_sources.append('tools/reconstruction-furnishings.js')
    report.update({'input_snapshot_sha256': snapshot_hash, 'snapshot_path': f'snapshots/{snapshot_hash}.json',
                   'scene_sha256': digest(json_bytes(scene)),
                   'build_sources': {p: digest((root / p).read_bytes()) for p in build_sources}})
    if coverings and coverings.get('sources'):
        report['floor_covering_sources'] = coverings['sources']
    (output / 'report.json').write_bytes(json_bytes(report))
    missing = '\n'.join(f'- {html.escape(w)}' for w in report['warnings']) or '- None.'
    summary = (f"# {scene['title']} reconstruction build\n\nInput snapshot: `{snapshot_hash}`.\n\n"
               f"{report['selected_objects']} selected plan objects; {report['cameras']} camera estimates; "
               f"{sum(not o['unresolved'] and not o.get('plan_only') for o in report['openings'])}/{len(report['openings'])} supported openings.\n\n"
               f"{report['viewpoints_with_warnings']} viewpoints have placement warnings. Heights and camera perspective remain estimated.\n\n"
               f"[Open preview](index.html) | [Validation report](report.json)\n\n## Build warnings\n\n{missing}\n")
    (output / 'README.md').write_text(summary, encoding='utf-8')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--config', type=Path, default=Path('house-plan/_reconstruction/room-a.json'))
    parser.add_argument('--database', type=Path, help='Read-only annotation database override')
    parser.add_argument('--snapshot', type=Path, help='Rebuild a previously captured reconstruction input JSON')
    parser.add_argument('--output', type=Path, default=Path('.asset-work/room-a-reconstruction'))
    args = parser.parse_args()
    root = args.root.resolve()
    output = args.output.resolve() if args.output.is_absolute() else (root / args.output).resolve()
    # Keep generated media/snapshots out of authored source directories and publication inputs.
    allowed = root / '.asset-work'
    if output == allowed or not output.is_relative_to(allowed):
        parser.error('--output must be a subdirectory of the project .asset-work directory')
    try:
        if args.snapshot:
            bundle = read_json(args.snapshot)
        else:
            config = read_json(source_path(root, str(args.config)))
            database = args.database or root / 'house-plan/_review-data/annotations.sqlite3'
            bundle = capture(root, config, database)
        scene, report = build_scene(bundle, root)
        write_preview(root, output, scene, report, bundle)
        print(json.dumps({'preview': str(output / 'index.html'), 'objects': report['selected_objects'], 'cameras': report['cameras'],
                          'supported_openings': sum(not o['unresolved'] for o in report['openings']),
                          'warnings': report['warnings'], 'snapshot_sha256': report['input_snapshot_sha256']}, indent=2))
    except (OSError, ValueError, KeyError, StopIteration, sqlite3.Error) as exc:
        parser.exit(1, f'Reconstruction failed: {exc}\n')


if __name__ == '__main__':
    main()
