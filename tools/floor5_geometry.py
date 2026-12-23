"""Carry the reviewed A-106 shell into the registered furnished studies."""
import numpy as np
from shapely import Polygon, union_all

from inspect_calibration import build_scene
from opening_geometry import footprint
from plan_calibration import project
from plan_circulation import transformed_polygon
from reconstruct_floor1 import geometry
from reconstruct_floor_studies import paint_walls, walk_connectivity
from reconstruct_room import FT, serialize_polygons
from rooms import config, read_json, safe, sha


PILOT = 'house-plan/_reconstruction/floor5-calibration.json'
SOURCES = ['tools/floor5_geometry.py', 'tools/inspect_calibration.py', 'tools/plan_calibration.py',
           'tools/slab_geometry.py', 'tools/exterior_geometry.py', 'tools/interior_geometry.py',
           'tools/opening_geometry.py', 'tools/opening_fittings.py', 'tools/plan_circulation.py']


def capture_geometry(root, database, bundle):
    refs = bundle['reference_files']

    def pin(path):
        checksum = sha(safe(root, path))
        if refs.setdefault(path, checksum) != checksum:
            raise ValueError(f'Floor 5 evidence changed during capture: {path}')
        return safe(root, path)

    pilot = read_json(pin(PILOT))
    pin(pilot['slab']['section_evidence'])
    for key in ('exterior', 'interior_drawing', 'interior_checks', 'openings', 'fittings', 'circulation'):
        pin(pilot[key])
    pin('house-plan/_room-evidence/blueprints-inventory.json')
    for floor in config(root)[1]:
        key = floor['key']
        if key == 'floor5':
            pin(floor['registration']['reference'])
        if key in ('floor4', 'floor6'):
            pin(floor['svg'])
            pin(floor['trace_image'])
            for folder, filename in (('_spatial-reference', f'{key}-spaces.json'),
                                     ('_room-boundaries', f'{key}.json'), ('_room-corrections', f'{key}.json')):
                path = f'house-plan/{folder}/{filename}'
                if (root / path).exists():
                    pin(path)
    review = build_scene(root, pilot, database, annotations=bundle['annotations'], include_wall_bands=True)
    for name, checksum, _ in review['images'].values():
        if sha(pin(name)) != checksum:
            raise ValueError(f'Floor 5 registration source changed: {name}')
    circulation = read_json(pin(pilot['circulation']))
    for path in refs:
        pin(path)
    for path, checksum in bundle['configuration_checksums'].items():
        if sha(safe(root, path)) != checksum:
            raise ValueError(f'Floor 5 configuration changed during capture: {path}')
    shell = registered_geometry(review)
    shell['stair_envelope_m'] = circulation['stair_preview_envelope_building_m']
    return shell


def registered_geometry(review):
    shared = review['frames']['shared']['trace_to_xy']
    drawing_to_trace = np.asarray(review['frames']['drawing']['xy_to_trace'])
    to_building = np.asarray(shared) @ drawing_to_trace
    to_feet = np.diag([1 / FT, 1 / FT, 1]) @ to_building
    finish = review['elevation']['z_m']

    def band(shape, bottom_m, top_m, **fields):
        return dict(fields, polygons=serialize_polygons(transformed_polygon(shape, to_feet)),
                    bottom_m=bottom_m - finish, top_m=top_m - finish)

    slab = review['circulation']['slab_with_openings']
    features = {item['id']: item for item in review['circulation']['features']}

    def feature_shape(key):
        points = features[key]['guides'][0]['xy_m']
        return serialize_polygons(transformed_polygon(Polygon(points), to_building))

    fittings = {item['id']: item for item in review['fittings']['items']}
    openings = {}
    for item in review['openings']['records']:
        span = item.get('span_m', item['points_m'])
        fitting = fittings.get(item['id'], {})
        removed_area = (item['removed_volume_m3'] / (item['top_m'] - item['bottom_m'])
                        if item['status'] == 'cut' else 0)
        openings[item['id']] = dict(label=item['label'], type=item['kind'],
            points_ft=[project(to_feet, p) for p in span],
            points_px=[project(drawing_to_trace, p) for p in item['points_m']],
            bottom_m=item.get('bottom_m', finish) - finish,
            top_m=item.get('top_m', finish) - finish,
            host_id=item.get('host_id'), notes=item['note'], evidence=item['evidence'],
            review_status=item['status'], width_m=item.get('width_m'), removed_wall_area_m2=removed_area,
            fitting_parts=[band(footprint(part), part['bottom_m'], part['top_m'],
                                role=part['role'], state=part['state'])
                           for part in fitting.get('parts', [])])
    return dict(sheet=review['sheet'], page_id=review['page_id'], finish_m=finish,
                slab=band(footprint(slab), slab['bottom_m'], slab['top_m']),
                walls=[band(w['footprint'], w['bottom_m'], w['top_m'], kind=w['kind'])
                       for w in review['openings']['wall_bands']],
                openings=openings, stair_opening=feature_shape('F5-SERVICE-ROUTE'),
                stair_landing=feature_shape('F5-SERVICE-LANDING'),
                lift_opening=feature_shape('F5-LIFT-SHAFT'), fitting_review=review['fittings']['review'])


def apply_geometry(scene, report, bundle):
    shell = bundle['reviewed_geometry']
    court = union_all([geometry(s['polygons']) for s in scene['spaces'] if s.get('model_role') == 'plan_reference'])
    slab = geometry(shell['slab']['polygons']).difference(court)
    scene['floor'] = scene['room'] = serialize_polygons(slab)
    scene['slab_bottom_m'] = shell['slab']['bottom_m']
    scene['structural_slab_top_m'] = shell['slab']['top_m']
    scene['display_estimates'] = dict(scene['display_estimates'],
        wall_height_m=max(w['top_m'] for w in shell['walls']))
    scene['bounds_ft'] = list(slab.union(union_all([geometry(w['polygons']) for w in shell['walls']])).bounds)
    scene['walls'] = shell['walls']
    for surface in scene['floor_surfaces']:
        surface['polygons'] = serialize_polygons(geometry(surface['polygons']).intersection(slab))
    for space in scene['spaces']:
        space['surface_polygons'] = ([] if space.get('model_role') == 'plan_reference'
                                     else serialize_polygons(geometry(space['polygons']).intersection(slab)))
    surfaces = {s['id']: geometry(s['surface_polygons']) for s in scene['spaces']}
    paint_walls(scene, [(surfaces[sid].buffer(.34), color) for study in bundle['studies'].values()
                        for sid, color in study['config'].get('wall_finish_colors', {}).items()])

    previous = {item['id']: item for item in scene['openings']}
    openings = []
    for key, reviewed in sorted(shell['openings'].items(), key=lambda item: (item[1]['label'], item[0])):
        status = reviewed['review_status']
        opening = dict(previous.get(key, {}), **reviewed)
        opening.update(id=key, plan_only=status == 'shared',
                       unresolved=reviewed['notes'] if status == 'unresolved' else None,
                       photo_ids=[photo for photo in reviewed['evidence'] if photo in scene['photos']])
        opening.setdefault('revision', None)
        openings.append(opening)
    openings.extend(dict(o, plan_only=True, unresolved=None) for key, o in previous.items()
                    if key not in shell['openings'])
    scene['openings'] = report['openings'] = openings
    scene['notes'] = [
        f"The {shell['sheet']} review supplies the corrected walls, openings and fitted slab holes.",
        "Floor 5 uses the finished floor datum. The court remains an open plan reference while its slab coverage is reviewed.",
        *[note for note in scene['notes'] if 'stair or skylight' not in note],
    ]
    report['warnings'] = [w for w in report['warnings']
                          if 'isolated from the main walking area' not in w and not any(
                              f"{o['label']}: {o['unresolved']}" in w for o in previous.values() if o['unresolved'])]
    report['warnings'].extend(f"{o['label']}: {o['unresolved']}" for o in openings if o['unresolved'])
    report['walk_connectivity'] = walk_connectivity(scene)
    report['warnings'].extend(f'{sid}: isolated from the main walking area'
                              for sid in report['walk_connectivity']['isolated'])
    report['shared_space_policy'] = 'Reviewed A-106 shell with registered saved furnishings and room finishes.'
    shared_ids = {r['id'] for r in report['shared_openings']}
    report['shared_openings'] = [o for o in openings if o['id'] in shared_ids]
    report['geometry_review'] = {k: shell[k] for k in ('sheet', 'page_id', 'stair_opening', 'stair_envelope_m',
                                                       'stair_landing', 'lift_opening', 'fitting_review')}


def apply_building_geometry(floor, scene, report):
    review = report['geometry_review']
    floor['geometry_review'] = review
    floor['slab_thickness_m'] = -scene['slab_bottom_m']
    floor['vertical_bounds_m'][0] = scene['slab_bottom_m']
    floor['slabs'] = [dict(polygons=floor['floor'], bottom_m=scene['slab_bottom_m'], top_m=0)]
    court = [p for space in floor['spaces'] if space.get('model_role') == 'plan_reference'
             for p in space['polygons']]
    floor['voids'] = [*review['stair_opening'], *review['lift_opening'], *court]
    for space in floor['spaces']:
        if space.get('model_role') == 'plan_reference':
            space['surface_polygons'] = []
    floor['warnings'] = list(report['warnings'])
    floor['lift_opening'] = review['lift_opening']

    openings = {o['id']: o for o in floor['openings']}
    for detail in scene['openings']:
        if 'review_status' not in detail:
            continue
        status = detail['review_status']
        key = detail['id']
        entry = openings.get(key, {'id': key, 'label': detail['label'], 'type': detail['type'],
                                  'points_px': detail['points_px'], 'removed_wall_area_m2': 0})
        status_label = f"unresolved: {detail['unresolved']}" if detail['unresolved'] else f'A-106 {status}'
        entry.update(points=[[x * FT, y * FT] for x, y in detail['points_ft']],
                     status=status_label,
                     host_ids=detail['host_id'], bottom_m=max(0, detail['bottom_m']), top_m=detail['top_m'],
                     removed_wall_area_m2=detail['removed_wall_area_m2'],
                     notes=detail['notes'], photo_ids=detail['photo_ids'])
        openings[key] = entry
    floor['openings'] = list(openings.values())
    floor['counts'].update(openings=len(openings), wall_cuts=sum(o['status'] == 'A-106 cut' for o in openings.values()),
                           already_clear=sum(o['status'] == 'A-106 passage' for o in openings.values()))
