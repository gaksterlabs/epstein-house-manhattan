"""Capture and assemble configured floor and room previews."""
import argparse
import json
from pathlib import Path
import sqlite3

from shapely.geometry import LineString, mapping
from shapely.ops import unary_union

import red_walls
import rooms
from reconstruct_building import floor_scene
from reconstruct_floor1 import combined_scene, geometry, in_feet
from reconstruct_room import (FT, ROOT, build_scene, capture, digest, json_bytes, polygons, read_annotations, read_json,
                              serialize_polygons, source_path, write_preview)


STRUCTURE = 'house-plan/_reconstruction/building.json'
SCHEDULE = 'house-plan/_room-evidence/level-elevations.json'


def capture_floor(root, database, number, level_id, template_code, annotations=None, *, use_editor_image=False):
    floor_key, floor_id, title = f'floor{number}', f'F{number}', f'Floor {number}'
    floor = next(f for f in rooms.config(root)[1] if f['key'] == floor_key)
    plan_image = floor.get('editor_image') if use_editor_image else None
    config_path = f'house-plan/_reconstruction/{floor_key}.json'
    names_path = 'house-plan/_room-names.json'
    paths = [config_path, STRUCTURE, SCHEDULE, names_path, floor['svg'], floor['trace_image'],
             'house-plan/_spatial-reference/building.json', 'house-plan/_spatial-reference/floors.json',
             f'house-plan/_spatial-reference/{floor_key}-spaces.json', f'house-plan/_room-boundaries/{floor_key}.json',
             f'house-plan/_room-corrections/{floor_key}.json', 'house-plan/9E71_all_floors_geometry.json']
    references = {p: digest(source_path(root, p).read_bytes()) for p in paths}
    config = read_json(root / config_path)
    if config['schema_version'] != '1.0.0':
        raise ValueError(f'Unsupported {title} configuration')
    structural_config = read_json(root / STRUCTURE)
    codes = sorted(set(config['studies']) - {'shared'})
    annotations = read_annotations(database) if annotations is None else annotations
    spaces, basis, dimensions = rooms.load_spaces(root, floor)
    names = read_json(root / names_path)['names']
    entry = {'config': floor, 'basis': basis, 'dimensions_px': dimensions, 'spaces': [
        {'id': s['space_id'], 'label': names.get(s['space_id'], {}).get('name') or s.get('source_description') or s['space_id'],
         'room_label': s.get('room_label', s.get('source_label')), 'classification': s.get('spatial_classification', 'unknown'),
         'authored': bool(s.get('authored_boundary')), 'corrected': bool(s.get('correction')),
         'geometry': mapping(s['geometry'])} for s in spaces]}
    navigation = [
        {'id': floor_id, 'label': f'{title} overview', 'url': f'../{floor_key}-reconstruction/index.html'},
        *[{'id': f'{floor_id}-{code.upper()}', 'label': f"{code.upper()} · {config['studies'][code]['subtitle']}",
           'url': f'../room-{code}-reconstruction/index.html'} for code in codes],
    ]
    studies = {}
    for code in [*codes, 'shared']:
        spec = config['studies'][code]
        room_id = f'{floor_id}-{code.upper()}' if code != 'shared' else spec.get('room_id', f'{floor_id}-UNLABELLED-001')
        room_config = {
            'schema_version': '1.0.0', 'floor_key': floor['key'], 'room_id': room_id,
            # Floor 7 was never in the legacy model; it takes the building study's frame.
            'legacy_level_key': str(number) if config.get('legacy_model', True) else None,
            **({'building_registration': True} if config.get('building_registration') else {}),
            'elevation_reference': {'path': SCHEDULE, 'level_id': level_id},
            'display_estimates': config['display_estimates'], 'reference_files': config['reference_files'],
            'floor_navigation': navigation, 'title': f'Room {code.upper()}' if code != 'shared' else f'Shared {title} fittings',
            'notes': [*config['notes'], *spec.get('notes', [])], 'closet_id': None, 'landmarks': [], 'hosts': [],
            'opening_bindings': {}, 'passage_bindings': {},
            **{k: v for k, v in spec.items() if k not in ('subtitle', 'presentation', 'notes', 'marker_ids', 'room_id')},
            'object_ids': [*spec['objects'], *spec.get('marker_ids', []), *spec.get('plan_only_object_ids', [])],
            'presentation': {**config['presentation'], **spec.get('presentation', {}), 'subtitle': spec['subtitle']},
        }
        if plan_image:
            room_config['plan_alignment_image'] = plan_image
        if code == 'shared':
            associated = {photo for item in studies.values() for photo in item['associated_photo_ids']}
            room_config['camera_photo_ids'] = sorted(
                r['annotation_id'] for r in annotations['cameras']
                if not r['deleted'] and r['data']['floor_key'] == floor['key'] and r['annotation_id'] not in associated)
            room_config['additional_photo_ids'] = list(dict.fromkeys([
                *room_config.get('additional_photo_ids', []), *room_config['camera_photo_ids']]))
        item = capture(root, room_config, database, annotations)
        item.pop('annotations')
        for path, checksum in item['reference_files'].items():
            if references.setdefault(path, checksum) != checksum:
                raise ValueError(f'{title} evidence changed during capture; rebuild after saving')
        studies[code] = item
    walls = red_walls.capture_spec(root, floor_key, references)
    if any(digest(source_path(root, p).read_bytes()) != h for p, h in references.items()):
        raise ValueError(f'{title} evidence changed during capture; rebuild after saving')
    shared = studies.pop('shared')
    structure = config.get('structure_options')
    return {'schema_version': '1.0.0', 'kind': f'{floor_key}-room-studies', 'floor_id': floor_id, 'title': title,
            'template_code': template_code, 'notes': config['notes'], 'annotations': annotations, 'studies': studies,
            'shared_study': shared, 'floor_entry': entry, 'structural_config': structural_config,
            'plan_only_openings': config['plan_only_openings'],
            **({'red_walls': walls} if walls else {}),
            **({'passage_reach_m': config['passage_reach_m']} if config.get('passage_reach_m') else {}),
            **({'shared_surface_colors': config['shared_surface_colors']} if config.get('shared_surface_colors') else {}),
            **({'structure_options': {**structure, 'plan_only_openings': sorted(config['plan_only_openings'])}}
               if structure else {}),
            'configuration_checksums': {p: references.pop(p) for p in (config_path, STRUCTURE)},
            'reference_files': references, 'viewer_source_sha256': studies[template_code]['viewer_source_sha256']}


def paint_walls(scene, finishes):
    if not finishes:
        return
    painted = unary_union([region for region, _ in finishes])
    layers = []
    for wall in scene['walls']:
        solid = geometry(wall['polygons'])
        neutral = solid.difference(painted)
        if not neutral.is_empty:
            layers.append({**wall, 'polygons': serialize_polygons(neutral)})
        for region, color in finishes:
            part = solid.intersection(region)
            if part.area > 0:
                layers.append({**wall, 'polygons': serialize_polygons(part), 'color': color})
    scene['walls'] = layers


def connect_passages(scene, structural, reaches):
    """Carry reviewed spans through both wall faces after merging room and corridor shells."""
    from reconstruct_floor2 import cut_wall_band

    openings = {o['id']: o for o in scene['openings']}
    slab = geometry(scene['floor'])
    voids = geometry(in_feet(structural['voids']))
    for marker, reach in reaches.items():
        opening = openings.get(marker)
        if (not opening or opening['type'] not in ('open_space', 'door') or
                opening.get('plan_only') or opening['unresolved'] or not 0 < reach <= 1):
            raise ValueError(f'Review passage binding: {marker}')
        span = LineString(opening['points_ft'])
        threshold = span.buffer(reach / FT, cap_style='flat')
        if threshold.intersection(voids).area > 1e-8 or not threshold.intersects(slab):
            raise ValueError(f'Passage outside supported floor: {marker}')
        scene['walls'] = cut_wall_band(scene['walls'], threshold, 0, opening['top_m'])
        slab = slab.union(threshold)
    scene['room'] = scene['floor'] = serialize_polygons(slab)


def walk_connectivity(scene):
    """Find connected areas available to the Walk body in the finished floor shell."""
    walls = unary_union([geometry(w['polygons']) for w in scene['walls']
                         if w['bottom_m'] < 1.7 and w['top_m'] > .32])
    clear = geometry(scene['floor']).difference(walls).buffer(-.22 / FT)
    parts = sorted(polygons(clear), key=lambda p: -p.area)
    reachable, isolated = [], []
    for space in scene['spaces']:
        if not space['surface_polygons'] or space['classification'] in ('elevator_shaft', 'stairs', 'stair'):
            continue
        surface = geometry(space['surface_polygons'])
        # A sliver across the wall must not count as access to the room interior.
        areas = [part.intersection(surface).area for part in parts]
        connected = bool(areas and areas[0] > 0 and areas[0] == max(areas))
        (reachable if connected else isolated).append(space['id'])
    return {'radius_m': .22, 'height_m': 1.7, 'step_up_m': .32,
            'reachable': reachable, 'isolated': isolated}


def assemble_floor(root, bundle, number, *, structural=None):
    title = f'Floor {number}'
    floor_id = f'F{number}'
    if bundle['schema_version'] != '1.0.0' or bundle['kind'] != f'floor{number}-room-studies':
        raise ValueError(f'Unsupported {title} snapshot')
    codes = sorted(bundle['studies'])
    template_code = bundle['template_code']
    for path, checksum in bundle['reference_files'].items():
        if digest(source_path(root, path).read_bytes()) != checksum:
            raise ValueError(f'Stale {title} source checksum: {path}')
    annotations = bundle['annotations']
    scenes, reports = {}, {}
    for code in codes:
        scenes[code], reports[code] = build_scene({**bundle['studies'][code], 'annotations': annotations}, root)
    shared, shared_report = build_scene({**bundle['shared_study'], 'annotations': annotations}, root)
    entry = bundle['floor_entry']
    if structural is None:
        structural = floor_scene(entry, annotations['furnishings'], annotations['cameras'], bundle['structural_config'],
                                 bundle['studies'][template_code]['floor']['floor_elevation_m'],
                                 bundle['reference_files'][entry['config']['trace_image']],
                                 **bundle.get('structure_options', {}))
    scene, report = combined_scene(bundle, scenes, reports, shared, structural=structural)
    if bundle.get('red_walls'):
        # Before the reviewed passage cuts, so they still carry through the red walls.
        red_walls.apply_floor(bundle, f'floor{number}', scene, report, scenes, reports)
    if bundle.get('passage_reach_m'):
        connect_passages(scene, structural, bundle['passage_reach_m'])
    shared_colors = bundle.get('shared_surface_colors', {})
    scene['floor_surfaces'] += [
        {'room_id': s['id'], 'polygons': in_feet(s['surface_polygons']), 'color': shared_colors[s['id']]}
        for s in structural['spaces'] if s['id'] in shared_colors and s['surface_polygons']]
    # Apply photograph-led paint after combining the geometry, so material
    # boundaries do not affect doorway clearances or the structural wall union.
    finishes = []
    surfaces = {s['room_id']: s['polygons'] for s in scene['floor_surfaces']}
    for code, room in scenes.items():
        colors = bundle['studies'][code]['config'].get('wall_finish_colors', {})
        room_finishes = [(geometry(surfaces[sid]).buffer(.34), color) for sid, color in colors.items()]
        paint_walls(room, room_finishes)
        finishes.extend(room_finishes)
    paint_walls(scene, finishes)
    if bundle.get('passage_reach_m'):
        report['walk_connectivity'] = walk_connectivity(scene)
        for space in report['walk_connectivity']['isolated']:
            report['warnings'].append(f'{space}: isolated from the main walking area')
    walls = [(w['bottom_m'], w['top_m'], geometry(w['polygons'])) for w in scene['walls']]
    # Red walls are hand-painted, so allow the same 0.1 ft as their overlap report.
    tolerance = .1 if bundle.get('red_walls') else .01
    for opening in scene['openings']:
        if opening['id'] in bundle['plan_only_openings']:
            opening['plan_only'] = True
            opening['unresolved'] = None
            opening['notes'] = bundle['plan_only_openings'][opening['id']] + ' ' + opening['notes']
        if opening['unresolved'] or opening.get('plan_only'):
            continue
        span = LineString(opening['points_ft'])
        if any(wall.intersection(span).length > tolerance for low, high, wall in walls
               if low < opening['top_m'] and high > opening['bottom_m']):
            opening['unresolved'] = 'Generated wall crosses the opening in the floor assembly'
            report['warnings'].append(f"{opening['label']}: {opening['unresolved']}")
    scene['label_space_ids'] = [f'{floor_id}-{code.upper()}-01' for code in codes]
    report['warnings'] += [f'Shared fittings: {w}' for w in shared_report['warnings']]
    report['source_checksums'].update({**bundle['configuration_checksums'], **bundle['reference_files'],
                                       **shared_report['source_checksums']})
    return scene, report, scenes, reports


def build_floor(root, output, bundle, number, *, assemble=None, build_sources=()):
    scene, report, scenes, reports = assemble(root, bundle) if assemble else assemble_floor(root, bundle, number)
    for code, item in bundle['studies'].items():
        write_preview(root, output / f'room-{code}-reconstruction', scenes[code], reports[code],
                      {**item, 'annotations': bundle['annotations']})
    directory = output / f'floor{number}-reconstruction'
    write_preview(root, directory, scene, report, bundle)
    report['build_sources'].update({p: digest((root / p).read_bytes()) for p in [
        f'tools/reconstruct_floor{number}.py', 'tools/reconstruct_floor_studies.py', 'tools/reconstruct_floor1.py', 'tools/reconstruct_building.py',
        'tools/spiral_stairs.py', *build_sources]})
    (directory / 'report.json').write_bytes(json_bytes(report))
    return scene, report


def main(number, capture_input, write_floor):
    parser = argparse.ArgumentParser(description=f'Build the furnished Floor {number} preview')
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--database', type=Path)
    parser.add_argument('--snapshot', type=Path)
    parser.add_argument('--output', type=Path, default=Path('.asset-work'))
    args = parser.parse_args()
    root, output = args.root.resolve(), args.output.resolve()
    try:
        bundle = read_json(args.snapshot) if args.snapshot else capture_input(
            root, args.database or root / 'house-plan/_review-data/annotations.sqlite3')
        scene, report = write_floor(root, output, bundle)
    except (OSError, ValueError, KeyError, StopIteration, sqlite3.Error) as exc:
        parser.exit(1, f'Floor {number} reconstruction failed: {exc}\n')
    print(json.dumps({'preview': str(output / f'floor{number}-reconstruction/index.html'),
                      'rooms': len(bundle['studies']), 'spaces': report['spaces'], 'objects': len(scene['objects']),
                      'photos': len(scene['photo_ids']), 'warnings': report['warnings'],
                      'snapshot': report['snapshot_path']}, indent=2))
