"""Build all nine F1 room studies and a furnished floor overview from one snapshot."""
import argparse
import copy
import json
import math
from pathlib import Path
import sqlite3

from shapely.geometry import LineString, Polygon, box, mapping, shape
from shapely.ops import unary_union

import red_walls
import rooms
from reconstruct_building import floor_scene, major_axis
from reconstruct_room import (Adapter, FT, ROOT, ROOM_SHELL_MARGIN_FT, build_scene, capture, digest, door_leaves, fixture_display, json_bytes,
                              read_annotations, read_json, serialize_polygons, source_path, write_preview)


LABELS = {'a': 'Room A', 'b': 'Room B', 'c': 'C - Powder room',
          'd': 'D - Grand staircase', 'e': 'E - Powder room', 'f': 'F - Dining room',
          'g': 'G - Kitchen', 'h': 'H - Pantry', 'i': 'I - Coat room'}


def navigation():
    return [{'id': 'F1', 'label': 'Floor 1 overview', 'url': '../floor1-reconstruction/index.html'},
            *[{'id': 'F1-' + c.upper(), 'label': label, 'url': f'../room-{c}-reconstruction/index.html'}
              for c, label in LABELS.items()]]


def capture_floor(root, database, annotations=None):
    plan_paths = ['house-plan/_spatial-reference/floors.json', 'house-plan/_spatial-reference/building.json',
                  'house-plan/_room-names.json', 'house-plan/_spatial-reference/floor1-spaces.json',
                  'house-plan/_room-boundaries/floor1.json', 'house-plan/_room-corrections/floor1.json',
                  'house-plan/_reconstruction/building.json', 'house-plan/_reconstruction/floor1.json',
                  *[f'house-plan/_reconstruction/room-{code}.json' for code in LABELS]]
    before = {p: digest((root / p).read_bytes()) for p in plan_paths if (root / p).exists()}
    annotations = read_annotations(database) if annotations is None else annotations
    floor = next(f for f in rooms.config(root)[1] if f['key'] == 'floor1')
    before.update({p: digest((root / p).read_bytes()) for p in [floor['svg'], floor['trace_image']]})
    spaces, _, dimensions = rooms.load_spaces(root, floor)
    names = read_json(root / 'house-plan/_room-names.json')['names']
    entry = {'config': floor, 'dimensions_px': dimensions, 'spaces': [
        {'id': s['space_id'], 'label': names.get(s['space_id'], {}).get('name') or s.get('source_description') or s['space_id'],
         'room_label': s.get('room_label', s.get('source_label')), 'classification': s.get('spatial_classification', 'unknown'),
         'authored': bool(s.get('authored_boundary')), 'corrected': bool(s.get('correction')),
         'geometry': mapping(s['geometry'])} for s in spaces]}
    studies = {}
    for code in LABELS:
        config = read_json(root / f'house-plan/_reconstruction/room-{code}.json')
        config['floor_navigation'] = navigation()
        bundle = capture(root, config, database, annotations)
        bundle.pop('annotations')  # Store the shared transaction once in the floor snapshot.
        studies[code] = bundle
    shared = capture(root, read_json(root / 'house-plan/_reconstruction/floor1.json'), database, annotations)
    shared.pop('annotations')
    references = dict(before)
    for study in [*studies.values(), shared]:
        for name, checksum in study['reference_files'].items():
            if name in references and references[name] != checksum:
                raise ValueError('F1 source evidence changed during capture; rebuild after saving')
            references[name] = checksum
    for name in ['house-plan/_room-names.json', 'house-plan/_spatial-reference/floor1-spaces.json',
                 'house-plan/_room-boundaries/floor1.json', 'house-plan/_room-corrections/floor1.json']:
        if (root / name).exists():
            references[name] = digest((root / name).read_bytes())
    walls = red_walls.capture_spec(root, 'floor1', references)
    if any(digest(source_path(root, p).read_bytes()) != h for p, h in references.items()):
        raise ValueError('F1 source evidence changed during capture; rebuild after saving')
    return {'schema_version': '1.0.0', 'kind': 'floor1-room-studies', 'annotations': annotations,
            'studies': studies, 'floor_entry': entry, 'structural_config': read_json(root / 'house-plan/_reconstruction/building.json'),
            'shared_study': shared, 'red_walls': walls,
            'configuration_checksums': {p:h for p,h in references.items() if p.startswith('house-plan/_reconstruction/')},
            'reference_files': {p:h for p,h in references.items() if not p.startswith('house-plan/_reconstruction/')},
            'viewer_source_sha256': studies['a']['viewer_source_sha256']}


def geometry(values):
    return unary_union([Polygon(p['e'], p['h']) for p in values])


def in_feet(values):
    return [{'e': [[x / FT, y / FT] for x, y in p['e']],
             'h': [[[x / FT, y / FT] for x, y in r] for r in p['h']]} for p in values]


def combined_scene(bundle, studies, reports, shared=None, *, structural=None):
    """Retain the shared-space shell, replacing room areas with their detailed studies."""
    entry = bundle['floor_entry']
    preserve_voids = structural is not None
    if structural is None:
        structural = floor_scene(entry, bundle['annotations']['furnishings'], bundle['annotations']['cameras'],
                                 bundle['structural_config'], 0, bundle['reference_files'][entry['config']['trace_image']])
    outline = geometry(in_feet(structural['floor']))
    region = unary_union([geometry(s['room']) for s in studies.values()])
    # The original F1 building floor already distinguishes the elevator shaft.
    outline = outline.union(region)
    mask = region.buffer(ROOM_SHELL_MARGIN_FT)
    corridor_bounds = bundle.get('shared_study', {}).get('config', {}).get('service_corridor_extension_m')
    if corridor_bounds:
        # The kitchen study supplies this corridor wall. Clear the duplicate shell wall
        # and finish the corridor floor up to the kitchen wall.
        corridor_extension = box(*(value / FT for value in corridor_bounds))
        outline = outline.union(corridor_extension)
        mask = mask.union(corridor_extension)
    shaft = unary_union([geometry(in_feet(s['polygons'])) for s in structural['spaces'] if s['classification'] == 'elevator_shaft'])
    outline = outline.difference(shaft.buffer(-.25))
    if preserve_voids:
        outline = outline.difference(geometry(in_feet(structural['voids'])))
    # A replacement area may extend past the footprints captured by the room studies.
    polygon_walls = [obj for obj in structural['objects'] if obj['type'] == 'wall_polygon']
    room_hosts = {host['id'] for report in reports.values() for host in report.get('wall_hosts', [])}
    shared_walls = [Polygon([(x / FT, y / FT) for x, y in obj['points']])
                    for obj in polygon_walls if obj['id'] not in room_hosts]
    if shared_walls:
        mask = mask.difference(unary_union(shared_walls))
    wall_inputs, parapets = [], []
    for layer in structural['walls']:
        if layer.get('kind') == 'estimated parapet':
            parapets.append({**layer, 'polygons': in_feet(layer['polygons'])})
        else:
            wall_inputs.append({**layer, 'g': geometry(in_feet(layer['polygons'])).difference(mask)})
    for scene in studies.values():
        wall_inputs += [{**w, 'g': geometry(w['polygons'])} for w in scene['walls']]
    heights = sorted({v for w in wall_inputs for v in (w['bottom_m'], w['top_m'])})
    walls = [{'bottom_m': lo, 'top_m': hi, 'polygons': serialize_polygons(unary_union([
        w['g'] for w in wall_inputs if w['bottom_m'] <= lo + 1e-8 and w['top_m'] >= hi - 1e-8]))}
             for lo, hi in zip(heights, heights[1:])]
    walls.extend(parapets)
    def unique(key):
        return list({o['id']: o for s in [*studies.values(), *([shared] if shared else [])] for o in s[key]}.values())
    components = [*studies.values(), *([shared] if shared else [])]
    floor_id = bundle.get('floor_id', 'F1')
    title = bundle.get('title', 'Floor 1')
    template_code = bundle.get('template_code', 'd')
    template = copy.deepcopy(studies[template_code])
    minx, miny, maxx, maxy = outline.bounds
    template.update(room_id=floor_id, title=title, bounds_ft=[minx, miny, maxx, maxy],
                    room=serialize_polygons(outline), floor=serialize_polygons(outline),
                    room_px=serialize_polygons(unary_union([shape(s['geometry']) for s in entry['spaces']])),
                    walls=walls, objects=unique('objects'), openings=unique('openings'), cameras=unique('cameras'),
                    annotation_objects=unique('annotation_objects'), annotation_cameras=unique('annotation_cameras'),
                    photos={i: p for s in components for i, p in s['photos'].items()},
                    photo_ids=list(dict.fromkeys(i for s in components for i in s['photo_ids'])),
                    hall_bounds_ft=studies[template_code]['bounds_ft'], floor_navigation=studies[template_code].get('floor_navigation', navigation()),
                    presentation={'subtitle': 'All rooms and shared spaces', 'floor': 'none', 'floor_color': '#c5c0af',
                                  'wall_color': '#e5e2d7', 'wood_color': '#68462c', 'door_color': '#b0a48a'},
                    floor_surfaces=[{'room_id': surface['room_id'], 'polygons': serialize_polygons(geometry(surface['polygons']).intersection(outline)),
                                     'color': surface['color']}
                                    for s in studies.values() for surface in s.get('floor_surfaces', [
                                        {'room_id': s['room_id'], 'polygons': s['room'],
                                         'color': s.get('presentation', {}).get('floor_color', '#c7c2af')}])],
                    spaces=[{**s, 'polygons': in_feet(s['polygons'])} for s in structural['spaces']],
                    notes=['Nine room studies share one frozen annotation transaction. Shared corridors, vestibules, service areas and lift regions follow current saved boundaries.',
                           'Use the room links for larger views, room-specific materials and supporting photographs. Floor 2 landing toggles the grand-stair gallery.',
                           'Shared-space walls, clear heights, fittings and detailed material shapes are preview estimates. Door/window spans retain their saved sources.',
                           'The service stair remains a structural reference region; its detailed flights and constrained walking are not reconstructed here. The entrance steps and street landing follow the Despont sections; their plan extent, lining walls and handrails are estimates.',
                           'The coat-room outline follows its authored correction and differs from the older legacy model. The grand stair uses its separate drawing/photo interpretation.'])
    # Display features belong to their rooms; the overview shows all of them.
    for key in ('court_roofs', 'hanging_sculptures'):
        template.pop(key, None)
        features = [r for s in studies.values() for r in s.get(key, [])]
        if features:
            template[key] = features
    if bundle.get('notes'):
        template['notes'] = bundle['notes']
    template['floor_label'] = title
    # Add shared-space markers for inspection without inventing solid furnishings.
    existing = {o['id'] for o in template['annotation_objects']}
    template['annotation_objects'] += [
        {'id': o['id'], 'label': o['label'], 'type': o['type'], 'points_px': o['points_px'],
         'points_ft': [[x / FT, y / FT] for x, y in o['points']], 'revision': o['revision'],
         'confidence': o['confidence'], 'photo_ids': [i for i in o['photo_ids'] if i in template['photos']], 'notes': o['notes']}
        for o in structural['objects'] if o['id'] not in existing]
    # Resolve fittings against all benchtops on the floor, including those outside a configured room study.
    fitted = {o['id']: o for o in structural['objects'] if 'fixture_parts' in o}
    template['objects'] = [o for o in template['objects'] if o['id'] not in fitted and 'fixture_parts' not in o]
    for marker in template['annotation_objects']:
        if marker['id'] in fitted:
            obj = fitted[marker['id']]
            parts = [{**p, 'polygons': in_feet(p['polygons'])} for p in obj['fixture_parts']]
            template['objects'].append({**marker, **fixture_display(parts), 'fixture_parts': parts,
                                        **({'benchtop_id': obj['benchtop_id']} if 'benchtop_id' in obj else {})})
    adapter = Adapter(bundle['studies'][template_code]['floor'], bundle['studies'][template_code]['building'])
    pixel_scale = math.dist(adapter.plan([0, 0]), adapter.plan([1, 0])) * FT
    records = {r['annotation_id']: r for r in bundle['annotations']['furnishings'] if not r['deleted']}
    known_openings = {o['id'] for o in template['openings']}
    dedicated_markers = {o['id'] for s in studies.values() for o in s['annotation_objects']}
    shared_openings = []
    for opening in structural['openings']:
        if opening['id'] in known_openings:
            continue
        record = records[opening['id']]
        d = record['data']
        line = (major_axis(Polygon(d['points_px']))[0] if d['shape_type'] == 'open_space'
                else LineString(d['points_px']))
        leaves = door_leaves(d, line, 75, .035 / pixel_scale) if d['shape_type'] == 'door' else []
        unresolved = opening['status'] if opening['status'].startswith('unresolved') else None
        plan_only = opening['id'] in dedicated_markers
        shared_openings.append({**opening, 'confidence': d['confidence'], 'revision': record['revision'],
            'plan_only': plan_only,
            'photo_ids': [i for i in d['photo_ids'] if i in template['photos']],
            'host_id': opening['host_ids'], 'offset_m': 0, 'unresolved': unresolved, 'trims_m': [0, 0],
            'notes': ('Plan evidence only; the dedicated room determines the shell and opening.' if plan_only
                      else 'Shared-space structural candidate; saved span is unprojected.') + ' ' + d['notes'],
            'points_ft': [adapter.plan(p) for p in line.coords],
            'leaves': [p for leaf in leaves for p in serialize_polygons(leaf, adapter)]})
    template['openings'] += shared_openings
    plan_references = {s['id'] for s in structural['spaces'] if s.get('model_role') == 'plan_reference'}
    footprints = [shape(s['geometry']).boundary.buffer(7) for s in entry['spaces'] if s['id'] not in plan_references]
    footprints.extend(Polygon(obj['points_px']) for obj in polygon_walls)
    template['wall_footprints_px'] = serialize_polygons(unary_union(footprints))
    warnings = [f"Room {code.upper()}: {warning}" for code, report in reports.items() for warning in report['warnings']]
    warnings += [f"Shared opening {o['label']}: {o['unresolved']}" for o in shared_openings if o['unresolved']]
    report = {'room_id': floor_id, 'selected_objects': len(template['annotation_objects']), 'rendered_objects': len(template['objects']),
              'cameras': len(template['cameras']), 'viewpoints_with_warnings': sum(bool(c['warnings']) for c in template['cameras']),
              'associated_photos': len(template['photo_ids']), 'openings': template['openings'],
              'source_checksums': {p: h for r in reports.values() for p, h in r['source_checksums'].items()},
              'warnings': warnings, 'spaces': len(structural['spaces']), 'rooms': list(studies),
              'shared_openings': shared_openings,
              'shared_space_policy': 'Current saved regions with estimated structural shell; individual room hosts replace their old shell areas.'}
    return template, report


def apply_entry_stairs(scene, specs):
    """Sink an entry landing and its steps below the floor. Saved regions and annotations stay unchanged."""
    records = []
    for spec in specs or []:
        hall = next((s for s in scene['spaces'] if s['id'] == spec['space_id']), None)
        stair = next((o for o in scene['annotation_objects'] if o['id'] == spec['stair_object_id']), None)
        doors = [o for o in scene['openings'] if o['id'] in spec['street_door_ids']]
        if hall is None or stair is None or len(doors) != len(spec['street_door_ids']):
            raise ValueError(f"Entry stair evidence is missing: {spec['id']}")
        if not 0 < spec['drop_m'] or spec['risers'] < 2 or not 0 < spec['rail_height_m']:
            raise ValueError(f"Invalid entry stair: {spec['id']}")
        region, steps = geometry(hall['polygons']).bounds, Polygon(stair['points_ft']).bounds
        span = unary_union([LineString(o['points_ft']) for o in doors])
        # The steps descend toward the street doors, along the axis that separates them.
        centre = [(steps[0] + steps[2]) / 2, (steps[1] + steps[3]) / 2]
        axis = 1 if abs(span.centroid.y - centre[1]) >= abs(span.centroid.x - centre[0]) else 0
        toward_min = (span.centroid.y, span.centroid.x)[1 - axis] < centre[axis]
        low, foot, head = ((region[axis], steps[axis], steps[axis + 2]) if toward_min
                           else (region[axis + 2], steps[axis + 2], steps[axis]))
        side = [region[1 - axis], region[3 - axis]]
        door = [max(side[0], span.bounds[1 - axis]), min(side[1], span.bounds[3 - axis])]
        if (foot - low) * (head - foot) <= 0 or door[0] >= door[1]:
            raise ValueError(f"Entry stair does not fit its hall: {spec['id']}")
        ends = sorted([low, head])
        pit = box(side[0], ends[0], side[1], ends[1]) if axis else box(ends[0], side[0], ends[1], side[1])
        landing = sorted([low, foot])
        landing = box(side[0], landing[0], side[1], landing[1]) if axis else box(landing[0], side[0], landing[1], side[1])
        for key in ('room', 'floor'):
            scene[key] = serialize_polygons(geometry(scene[key]).difference(pit))
        scene['floor_surfaces'] = [{**s, 'polygons': serialize_polygons(geometry(s['polygons']).difference(pit))}
                                   for s in scene.get('floor_surfaces', [])]
        # Shared records also belong to the room scenes, so replace them instead of editing them.
        scene['openings'] = [{**o, 'bottom_m': -spec['drop_m']} if o['id'] in spec['street_door_ids'] else o
                             for o in scene['openings']]
        objects = []
        for obj in scene['objects']:
            if landing.covers(Polygon(obj['points_ft']).centroid):
                drop = spec['drop_m']
                obj = {**obj, 'bottom_m': obj['bottom_m'] - drop}
                if 'fixture_parts' in obj:
                    obj['fixture_parts'] = [
                        {**part, 'bottom_m': part['bottom_m'] - drop, 'top_m': part['top_m'] - drop}
                        for part in obj['fixture_parts']
                    ]
            objects.append(obj)
        scene['objects'] = objects
        records.append({
            'id': spec['id'], 'label': spec['label'], 'type': 'entry stair', 'status': spec['status'],
            'notes': ' '.join(spec['notes']), 'sources': spec['sources'],
            'photo_ids': [i for i in spec.get('photo_ids', []) if i in scene['photos']],
            'space_id': spec['space_id'], 'stair_object_id': spec['stair_object_id'],
            'along': 'y' if axis else 'x', 'low_m': low * FT, 'foot_m': foot * FT, 'head_m': head * FT,
            'side_m': [v * FT for v in side], 'door_m': [v * FT for v in door],
            'drop_m': spec['drop_m'], 'risers': spec['risers'], 'rail_height_m': spec['rail_height_m'],
            'wall_m': scene['display_estimates']['perimeter_thickness_m'], 'slab_m': .18})
    if records:
        scene['entry_stairs'] = records


def assemble_floor(root, bundle):
    """Build the shared assembly without writing individual preview files."""
    if bundle['schema_version'] != '1.0.0' or bundle['kind'] != 'floor1-room-studies':
        raise ValueError('Unsupported floor 1 snapshot')
    for name, checksum in bundle['reference_files'].items():
        if digest(source_path(root, name).read_bytes()) != checksum:
            raise ValueError(f'Stale floor 1 source checksum: {name}')
    scenes, reports = {}, {}
    for code, item in bundle['studies'].items():
        captured = {**item, 'annotations': bundle['annotations']}
        scene, report = build_scene(captured, root)
        scenes[code], reports[code] = scene, report
    shared = None
    if bundle.get('shared_study'):
        shared, shared_report = build_scene({**bundle['shared_study'], 'annotations': bundle['annotations']}, root)
    scene, report = combined_scene(bundle, scenes, reports, shared)
    if bundle.get('red_walls'):
        red_walls.apply_floor(bundle, 'floor1', scene, report, scenes, reports)
    apply_entry_stairs(scene, bundle['structural_config'].get('entry_stairs'))
    if shared:
        report['source_checksums'].update(shared_report['source_checksums'])
    report['source_checksums'] = {**bundle.get('configuration_checksums', {}), **bundle['reference_files'], **report['source_checksums']}
    return scene, report, scenes, reports


def build_floor(root, output, bundle):
    scene, report, scenes, reports = assemble_floor(root, bundle)
    for code, item in bundle['studies'].items():
        write_preview(root, output / f'room-{code}-reconstruction', scenes[code], reports[code],
                      {**item, 'annotations': bundle['annotations']})
    write_preview(root, output / 'floor1-reconstruction', scene, report, bundle)
    report['build_sources']['tools/reconstruct_floor1.py'] = digest((root / 'tools/reconstruct_floor1.py').read_bytes())
    report['build_sources']['tools/reconstruct_building.py'] = digest((root / 'tools/reconstruct_building.py').read_bytes())
    (output / 'floor1-reconstruction/report.json').write_bytes(json_bytes(report))
    return scene, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--database', type=Path)
    parser.add_argument('--snapshot', type=Path)
    parser.add_argument('--output', type=Path, default=Path('.asset-work'))
    args = parser.parse_args()
    root = args.root.resolve()
    output = args.output.resolve()
    try:
        bundle = read_json(args.snapshot) if args.snapshot else capture_floor(root, args.database or root / 'house-plan/_review-data/annotations.sqlite3')
        scene, report = build_floor(root, output, bundle)
        print(json.dumps({'preview': str(output / 'floor1-reconstruction/index.html'), 'rooms': len(LABELS),
                          'spaces': report['spaces'], 'objects': len(scene['objects']), 'photos': len(scene['photo_ids']),
                          'warnings': report['warnings'], 'snapshot': report['snapshot_path']}, indent=2))
    except (OSError, ValueError, KeyError, StopIteration, sqlite3.Error) as exc:
        print(f'Floor 1 reconstruction failed: {exc}')
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
