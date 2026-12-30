"""Build the six Floor 2 room studies and an offline furnished overview."""
import argparse
import json
from pathlib import Path
import sqlite3

from shapely.geometry import LineString, Polygon, box, mapping, shape
from shapely.ops import unary_union

import red_walls
import rooms
from reconstruct_building import connect_grand_stair, floor_scene
from reconstruct_floor1 import combined_scene, geometry, in_feet
from reconstruct_room import (
    Adapter, ROOT, build_scene, capture, digest, json_bytes, read_annotations, read_json,
    serialize_polygons, source_path, write_preview,
)
from reconstruction_stairs import build_staircase


FLOOR = 'floor2'
CONFIG = 'house-plan/_reconstruction/floor2.json'
STRUCTURE = 'house-plan/_reconstruction/building.json'
SCHEDULE = 'house-plan/_room-evidence/level-elevations.json'
ROOMS = 'jklmno'
NOTES = [
    'Six rooms and their shared landing, corridors and stair cores follow the saved Floor 2 plan.',
    'Room K retains the saved Study name. Its photographs show a round table, canopy and cane chairs.',
    'Floor 2 is placed 5.172075 m above the first-floor finish using the drawing schedule. Clear heights, furnishing profiles and colours are estimates.',
    'Use the building or stair previews for continuous flights. Review the original photographs and saved markers through Plan alignment.',
]


def navigation(config):
    return [{'id': 'F2', 'label': 'Floor 2 overview', 'url': '../floor2-reconstruction/index.html'},
            *[{'id': f'F2-{code.upper()}', 'label': f"{code.upper()} · {config['studies'][code]['subtitle']}",
               'url': f'../room-{code}-reconstruction/index.html'} for code in ROOMS]]


def capture_floor(root, database, annotations=None, *, grand_study=None):
    floor = next(f for f in rooms.config(root)[1] if f['key'] == FLOOR)
    building_path = 'house-plan/_spatial-reference/building.json'
    names_path = 'house-plan/_room-names.json'
    paths = [CONFIG, STRUCTURE, SCHEDULE, building_path, names_path, floor['svg'], floor['trace_image'],
             'house-plan/_spatial-reference/floors.json', 'house-plan/_spatial-reference/floor2-spaces.json',
             'house-plan/_room-boundaries/floor2.json', 'house-plan/_room-corrections/floor2.json']
    references = {p: digest(source_path(root, p).read_bytes()) for p in paths}
    walls = red_walls.capture_spec(root, FLOOR, references)
    config = read_json(root / CONFIG)
    annotations = read_annotations(database) if annotations is None else annotations
    spaces, basis, dimensions = rooms.load_spaces(root, floor)
    names = read_json(root / names_path)['names']
    entry = {'config': floor, 'basis': basis, 'dimensions_px': dimensions, 'spaces': [
        {'id': s['space_id'], 'label': names.get(s['space_id'], {}).get('name') or s.get('source_description') or s['space_id'],
         'room_label': s.get('room_label', s.get('source_label')), 'classification': s.get('spatial_classification', 'unknown'),
         'authored': bool(s.get('authored_boundary')), 'corrected': bool(s.get('correction')),
         'geometry': mapping(s['geometry'])} for s in spaces]}
    studies = {}
    landing = config.get('grand_stair_landing')
    for code, spec in config['studies'].items():
        room_id = f'F2-{code.upper()}' if code != 'shared' else 'F2-UNLABELLED-001'
        room_config = {'schema_version': '1.0.0', 'floor_key': FLOOR, 'room_id': room_id, 'legacy_level_key': '2',
                       'elevation_reference': {'path': SCHEDULE, 'level_id': 'second'},
                       'display_estimates': config['display_estimates'], 'reference_files': config['reference_files'],
                       'floor_navigation': navigation(config), 'title': f'Room {code.upper()}' if code != 'shared' else 'Shared Floor 2 fittings',
                       'notes': [*NOTES, *spec.get('notes', [])], 'closet_id': None, 'landmarks': [], 'hosts': [],
                       'opening_bindings': {}, 'passage_bindings': {},
                       'space_ids': [f'{room_id}-01'] if code != 'shared' else [room_id],
                       **{k: v for k, v in spec.items() if k not in ('subtitle', 'presentation', 'notes')},
                       'presentation': {**config['presentation'], **spec.get('presentation', {}), 'subtitle': spec['subtitle']}}
        item = capture(root, room_config, database, annotations)
        item.pop('annotations')
        for path, checksum in item['reference_files'].items():
            if path in references and references[path] != checksum:
                raise ValueError('Floor 2 evidence changed during capture; rebuild after saving')
            references[path] = checksum
        studies[code] = item
    structural_config = read_json(root / STRUCTURE)
    room_d_path = 'house-plan/_reconstruction/room-d.json'
    if grand_study is None:
        references[room_d_path] = digest((root / room_d_path).read_bytes())
        grand_study = capture(root, read_json(root / room_d_path), database, annotations)
    for path, checksum in grand_study['reference_files'].items():
        if references.setdefault(path, checksum) != checksum:
            raise ValueError('Floor 2 evidence changed during capture; rebuild after saving')
    adapter = Adapter(grand_study['floor'], grand_study['building'])
    stair_spec = grand_study['config']['staircase']
    stair_objects = {r['annotation_id']: r for r in annotations['furnishings']
                     if not r['deleted'] and r['annotation_id'] in stair_spec['source_ids']}
    grand_opening = build_staircase(stair_spec, adapter, shape(grand_study['room']['geometry_px']), stair_objects)['opening']
    if any(digest(source_path(root, p).read_bytes()) != h for p, h in references.items()):
        raise ValueError('Floor 2 evidence changed during capture; rebuild after saving')
    shared = studies.pop('shared')
    return {'schema_version': '1.0.0', 'kind': 'floor2-room-studies', 'floor_id': 'F2', 'title': 'Floor 2',
            'template_code': 'o', 'notes': NOTES, 'annotations': annotations, 'studies': studies, 'shared_study': shared,
            'floor_entry': entry, 'structural_config': structural_config, 'grand_opening': grand_opening,
            'plan_only_openings': config['plan_only_openings'], 'red_walls': walls,
            **({'grand_stair_landing': landing} if landing else {}),
            'configuration_checksums': {p: references.pop(p) for p in [CONFIG, STRUCTURE]},
            'reference_files': references, 'viewer_source_sha256': studies['o']['viewer_source_sha256']}


def cut_wall_band(walls, cut, bottom, top):
    """Take a footprint out of a height band while keeping the wall above and below it."""
    result = []
    for wall in walls:
        low, high = wall['bottom_m'], wall['top_m']
        if high <= bottom or low >= top:
            result.append(wall)
            continue
        footprint = geometry(wall['polygons'])
        if not footprint.intersects(cut):
            result.append(wall)
            continue
        if low < bottom:
            result.append({**wall, 'top_m': bottom})
        remaining = footprint.difference(cut)
        if not remaining.is_empty:
            result.append({**wall, 'bottom_m': max(low, bottom), 'top_m': min(high, top),
                           'polygons': serialize_polygons(remaining)})
        if high > top:
            result.append({**wall, 'bottom_m': top})
    return result


def apply_grand_landing(scene, structural, spec):
    markers = {o['id']: o for o in structural['objects']}
    guard_wall = Polygon(markers[spec['guard_wall_id']]['points'])
    head, extension = spec['passage_head_m'], spec['passage_extension_m']
    # The plan spans set the widths. Extend along travel to meet both wall faces and the landing slab.
    thresholds = []
    for passage_id in spec['passage_ids']:
        left, start, right, end = Polygon(markers[passage_id]['points']).bounds
        thresholds.append(box(left, start - extension, right, end + extension))
    passage_polygons = in_feet(serialize_polygons(unary_union(thresholds)))
    passages = geometry(passage_polygons)
    guard = geometry(in_feet(serialize_polygons(guard_wall)))
    scene['walls'] = cut_wall_band(scene['walls'], guard, 0, float('inf'))
    scene['walls'] = cut_wall_band(scene['walls'], passages, 0, head)
    scene['floor'] = scene['room'] = serialize_polygons(geometry(scene['floor']).union(passages))
    for opening in scene['openings']:
        if opening['id'] in spec['passage_ids']:
            opening['top_m'] = head
    scene['grand_stair_landing'] = {'passages': passage_polygons, 'head_m': head,
                                   'plan_only_stair_ids': spec['stair_marker_ids']}


def assemble_floor(root, bundle):
    if bundle['schema_version'] != '1.0.0' or bundle['kind'] != 'floor2-room-studies':
        raise ValueError('Unsupported Floor 2 snapshot')
    for path, checksum in bundle['reference_files'].items():
        if digest(source_path(root, path).read_bytes()) != checksum:
            raise ValueError(f'Stale Floor 2 source checksum: {path}')
    scenes, reports = {}, {}
    for code in ROOMS:
        scenes[code], reports[code] = build_scene({**bundle['studies'][code], 'annotations': bundle['annotations']}, root)
    shared, shared_report = build_scene({**bundle['shared_study'], 'annotations': bundle['annotations']}, root)
    entry = bundle['floor_entry']
    structural = floor_scene(entry, bundle['annotations']['furnishings'], bundle['annotations']['cameras'],
                             bundle['structural_config'], bundle['studies']['o']['floor']['floor_elevation_m'],
                             bundle['reference_files'][entry['config']['trace_image']])
    connect_grand_stair([structural], {'staircase': {'opening': bundle['grand_opening']}},
                        bundle['structural_config'].get('min_slab_opening_m'))
    scene, report = combined_scene(bundle, scenes, reports, shared, structural=structural)
    if bundle.get('red_walls'):
        # Before the landing, so its gallery passages and guard cut through the red walls.
        red_walls.apply_floor(bundle, FLOOR, scene, report, scenes, reports)
    if spec := bundle.get('grand_stair_landing'):
        apply_grand_landing(scene, structural, spec)
    walls = [(w['bottom_m'], w['top_m'], geometry(w['polygons'])) for w in scene['walls']]
    for opening in scene['openings']:
        if opening['id'] in bundle['plan_only_openings']:
            opening['plan_only'] = True
            opening['notes'] = 'Saved passage context for a separately marked doorway. ' + opening['notes']
        if opening['unresolved'] or opening.get('plan_only'):
            continue
        span = LineString(opening['points_ft'])
        if any(wall.intersection(span).length > .01 for low, high, wall in walls
               if low < opening['top_m'] and high > opening['bottom_m']):
            opening['unresolved'] = 'Generated wall crosses the opening in the floor assembly'
            report['warnings'].append(f"{opening['label']}: {opening['unresolved']}")
    scene['label_space_ids'] = [f'F2-{c.upper()}-01' for c in ROOMS]
    report['source_checksums'].update({**bundle['configuration_checksums'], **bundle['reference_files'],
                                       **shared_report['source_checksums']})
    report['warnings'] += [f'Shared fittings: {w}' for w in shared_report['warnings']]
    return scene, report, scenes, reports


def build_floor(root, output, bundle):
    scene, report, scenes, reports = assemble_floor(root, bundle)
    for code, item in bundle['studies'].items():
        write_preview(root, output / f'room-{code}-reconstruction', scenes[code], reports[code],
                      {**item, 'annotations': bundle['annotations']})
    directory = output / 'floor2-reconstruction'
    write_preview(root, directory, scene, report, bundle)
    report['build_sources'].update({p: digest((root / p).read_bytes()) for p in [
        'tools/reconstruct_floor2.py', 'tools/reconstruct_floor1.py', 'tools/reconstruct_building.py',
        'tools/reconstruction_stairs.py', 'tools/spiral_stairs.py']})
    (directory / 'report.json').write_bytes(json_bytes(report))
    return scene, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--database', type=Path)
    parser.add_argument('--snapshot', type=Path)
    parser.add_argument('--output', type=Path, default=Path('.asset-work'))
    args = parser.parse_args()
    root, output = args.root.resolve(), args.output.resolve()
    try:
        bundle = read_json(args.snapshot) if args.snapshot else capture_floor(root, args.database or root / 'house-plan/_review-data/annotations.sqlite3')
        scene, report = build_floor(root, output, bundle)
        print(json.dumps({'preview': str(output / 'floor2-reconstruction/index.html'), 'rooms': len(ROOMS),
                          'spaces': report['spaces'], 'objects': len(scene['objects']), 'photos': len(scene['photo_ids']),
                          'warnings': report['warnings'], 'snapshot': report['snapshot_path']}, indent=2))
    except (OSError, ValueError, KeyError, StopIteration, sqlite3.Error) as exc:
        parser.exit(1, f'Floor 2 reconstruction failed: {exc}\n')


if __name__ == '__main__':
    main()
