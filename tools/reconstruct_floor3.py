"""Build Floor 3 room studies and a furnished overview from one read-only snapshot."""
import argparse
import json
from pathlib import Path
import sqlite3

from shapely.geometry import mapping

import red_walls
import rooms
from reconstruct_floor1 import combined_scene
from reconstruct_room import (ROOT, build_scene, capture, digest, json_bytes,
                              read_annotations, read_json, source_path, write_preview)


LABELS = {'p': 'P - Exercise room and wet suite', 'q': 'Q - Her dressing room',
          'r': 'R - Bath and vestibule', 's': 'S - His dressing room',
          't': 'T - Vestibule and bathroom court', 'u': 'U - Bedroom and ancillary spaces',
          'v': 'V - Sitting room'}
NOTES = [
    'Seven room studies share one frozen annotation transaction. Room names follow the saved catalogue; the V photographs show a bed despite the saved Sitting Room name.',
    'P and R retain separate physical components. Boundaries describe review regions; unverified partitions and the bathroom court remain architectural interpretations.',
    'The display elevation is 10.96645 m above F1 main finish from the third-floor drawing schedule. This does not establish clear ceiling or object heights; active editor adapters are unchanged.',
    'Furniture profiles, colours, clear heights, window levels and door poses are schematic estimates. The blue floral wallpaper and carpet motifs are not reconstructed as photo textures.',
    'R and T photographs show work in progress. Their doorways, bays and fixtures follow the Despont and Pinto plans; each record states its evidence and confidence. The service and spiral stair cores retain structural voids and landing regions; detailed flights are deferred.',
    'Use the room links and original photographs for review. Camera poses are illustrative and navigation has no collision constraints.'
]


def navigation():
    return [{'id': 'F3', 'label': 'Floor 3 overview', 'url': '../floor3-reconstruction/index.html'},
            *[{'id': 'F3-' + c.upper(), 'label': label, 'url': f'../room-{c}-reconstruction/index.html'}
              for c, label in LABELS.items()]]


def capture_floor(root, database, annotations=None):
    paths = ['house-plan/_spatial-reference/floors.json', 'house-plan/_spatial-reference/building.json',
             'house-plan/_room-names.json', 'house-plan/_spatial-reference/floor3-spaces.json',
             'house-plan/_room-boundaries/floor3.json', 'house-plan/_room-corrections/floor3.json',
             'house-plan/_reconstruction/building.json', 'house-plan/_reconstruction/floor3.json',
             'house-plan/_room-evidence/level-elevations.json',
             *[f'house-plan/_reconstruction/room-{c}.json' for c in LABELS]]
    references = {p: digest((root / p).read_bytes()) for p in paths if (root / p).exists()}
    annotations = read_annotations(database) if annotations is None else annotations
    floor = next(f for f in rooms.config(root)[1] if f['key'] == 'floor3')
    references.update({p: digest((root / p).read_bytes()) for p in [floor['svg'], floor['trace_image']]})
    walls = red_walls.capture_spec(root, 'floor3', references)
    spaces, _, dimensions = rooms.load_spaces(root, floor)
    names = read_json(root / 'house-plan/_room-names.json')['names']
    entry = {'config': floor, 'dimensions_px': dimensions, 'spaces': [
        {'id': s['space_id'], 'label': names.get(s['space_id'], {}).get('name') or s.get('source_description') or s['space_id'],
         'room_label': s.get('room_label', s.get('source_label')), 'classification': s.get('spatial_classification', 'unknown'),
         'authored': bool(s.get('authored_boundary')), 'corrected': bool(s.get('correction')),
         'geometry': mapping(s['geometry'])} for s in spaces]}
    studies = {}
    structural_config = read_json(root / 'house-plan/_reconstruction/building.json')
    for code in [*LABELS, 'shared']:
        config = read_json(root / f"house-plan/_reconstruction/{'floor3' if code == 'shared' else 'room-' + code}.json")
        config['floor_navigation'] = navigation()
        roofs = [r for r in structural_config.get('court_roofs', [])
                 if r['floor'] == 'floor3' and r['space_id'] in config.get('space_ids', [])]
        if roofs:
            config['court_roofs'] = roofs
        item = capture(root, config, database, annotations)
        item.pop('annotations')
        for name, checksum in item['reference_files'].items():
            if name in references and references[name] != checksum:
                raise ValueError('Floor 3 evidence changed during capture; rebuild after saving')
            references[name] = checksum
        studies[code] = item
    if any(digest(source_path(root, p).read_bytes()) != h for p, h in references.items()):
        raise ValueError('Floor 3 evidence changed during capture; rebuild after saving')
    shared = studies.pop('shared')
    return {'schema_version': '1.0.0', 'kind': 'floor3-room-studies', 'floor_id': 'F3', 'title': 'Floor 3',
            'template_code': 'v', 'notes': NOTES, 'annotations': annotations, 'studies': studies,
            'floor_entry': entry, 'structural_config': structural_config,
            'shared_study': shared, 'red_walls': walls,
            'configuration_checksums': {p: h for p, h in references.items() if p.startswith('house-plan/_reconstruction/')},
            'reference_files': {p: h for p, h in references.items() if not p.startswith('house-plan/_reconstruction/')},
            'viewer_source_sha256': studies['v']['viewer_source_sha256']}


def assemble_floor(root, bundle):
    if bundle['schema_version'] != '1.0.0' or bundle['kind'] != 'floor3-room-studies':
        raise ValueError('Unsupported Floor 3 snapshot')
    for name, checksum in bundle['reference_files'].items():
        if digest(source_path(root, name).read_bytes()) != checksum:
            raise ValueError(f'Stale Floor 3 source checksum: {name}')
    scenes, reports = {}, {}
    for code, item in bundle['studies'].items():
        scene, report = build_scene({**item, 'annotations': bundle['annotations']}, root)
        scene['floor_label'] = 'Floor 3'
        scenes[code], reports[code] = scene, report
    shared, shared_report = build_scene({**bundle['shared_study'], 'annotations': bundle['annotations']}, root)
    scene, report = combined_scene(bundle, scenes, reports, shared)
    scene['label_space_ids'] = [f'F3-{c}-01' for c in 'PQRSTUV']
    if bundle.get('red_walls'):
        red_walls.apply_floor(bundle, 'floor3', scene, report, scenes, reports)
    report['source_checksums'] = {**bundle['configuration_checksums'], **bundle['reference_files'],
                                  **report['source_checksums'], **shared_report['source_checksums']}
    report['warnings'] += [f'Shared fittings: {w}' for w in shared_report['warnings']]
    return scene, report, scenes, reports


def build_floor(root, output, bundle):
    scene, report, scenes, reports = assemble_floor(root, bundle)
    for code, item in bundle['studies'].items():
        write_preview(root, output / f'room-{code}-reconstruction', scenes[code], reports[code],
                      {**item, 'annotations': bundle['annotations']})
    write_preview(root, output / 'floor3-reconstruction', scene, report, bundle)
    report['build_sources'].update({p: digest((root / p).read_bytes()) for p in [
        'tools/reconstruct_floor3.py', 'tools/reconstruct_floor1.py', 'tools/reconstruct_building.py']})
    (output / 'floor3-reconstruction/report.json').write_bytes(json_bytes(report))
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
        print(json.dumps({'preview': str(output / 'floor3-reconstruction/index.html'), 'rooms': len(LABELS),
                          'spaces': report['spaces'], 'objects': len(scene['objects']), 'photos': len(scene['photo_ids']),
                          'warnings': report['warnings'], 'snapshot': report['snapshot_path']}, indent=2))
    except (OSError, ValueError, KeyError, StopIteration, sqlite3.Error) as exc:
        print(f'Floor 3 reconstruction failed: {exc}')
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
