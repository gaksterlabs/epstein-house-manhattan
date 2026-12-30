"""Additive physical boundaries and room assignments; original identities stay fixed."""
from datetime import datetime, timezone
import copy
import re

from room_geometry import valid_geometry


def boundary_path(root, floor):
    from rooms import authored_floor_key
    return root / f"house-plan/_room-boundaries/{authored_floor_key(floor)}.json"


def added_space_prefix(floor):
    return f"{floor['floor_id']}-2019-ADDED" if floor.get("room_layout") else f"{floor['floor_id']}-ADDED"


ADDED_ROOM_LABEL = re.compile(r'[0-9][A-Z]')


def added_room_labels(floor):
    """Room labels for plans outside the FBI set, such as 7A on Floor 7.

    FBI plans use letters only, so a leading digit marks these as added. The floor's
    record in floors.json lists them under added_room_labels.
    """
    labels = floor.get('added_room_labels', [])
    if (not isinstance(labels, list) or len(set(labels)) != len(labels)
            or not all(isinstance(l, str) and ADDED_ROOM_LABEL.fullmatch(l) for l in labels)):
        raise ValueError(f"Invalid added room labels for {floor['key']}: use a digit then a letter, such as 7A")
    return labels


def room_labels(floor, records):
    """Room labels a space on this floor may take: the plan's own letters and its added labels."""
    return {s['source_label'] for s in records if s['source_label']} | set(added_room_labels(floor))


def boundary_snapshot(root, floor):
    from rooms import read_json, source_basis
    path = boundary_path(root, floor)
    data = read_json(path) if path.exists() else {
        'schema_version': '1.0.0', 'revision': 0, 'basis_sha256': source_basis(root, floor),
        'added_spaces': {}, 'room_assignments': {}, 'history': []}
    if data.get('schema_version') != '1.0.0' or data.get('basis_sha256') != source_basis(root, floor):
        raise ValueError('Authored boundaries use a changed source frame; reconcile explicitly before continuing')
    return data


def apply_boundaries(root, floor, records, dimensions):
    """Called before corrections so new spaces use the normal correction workflow."""
    if not boundary_path(root, floor).exists():
        return records
    data = boundary_snapshot(root, floor)
    ids = {s['space_id'] for s in records}
    for eid, authored in data['added_spaces'].items():
        if eid in ids or not re.fullmatch(re.escape(added_space_prefix(floor)) + r'-\d{2}', eid):
            raise ValueError('Invalid or duplicate authored space ID')
        ids.add(eid)
        records.append({'space_id': eid, 'source_index': None, 'source_label': None,
            'spatial_classification': 'unknown', 'source_description': None,
            'classification_method': 'unresolved', 'confidence': 'unknown', 'notes': [],
            'geometry': valid_geometry(authored['geometry_px'], dimensions),
            'source_geometry': None, 'correction': None, 'authored_boundary': authored})
    for eid, assignment in data['room_assignments'].items():
        if eid not in ids:
            raise ValueError('Room assignment references a missing physical space')
        if assignment['room_label'] is not None and assignment['room_label'] not in room_labels(floor, records):
            raise ValueError('Room assignment references an unknown source designation')
        space = next(s for s in records if s['space_id'] == eid)
        space['room_label'] = assignment['room_label']
        space['room_assignment'] = assignment
    return records


def physical_space_ids(root, floor_key):
    """Shared by camera and floor-covering validators, including unregenerated additions."""
    from rooms import layout_floors, read_json, safe
    ids = {s['space_id'] for s in read_json(root / f'house-plan/_spatial-reference/{floor_key}-spaces.json')['spaces']}
    # Read the floor record directly: listing IDs must not need building.json or valid matrices.
    floors = read_json(root / 'house-plan/_spatial-reference/floors.json')['floors']
    floor = next((f for f in floors if f['key'] == floor_key), None)
    if floor is None:
        return ids
    if boundary_path(root, floor).exists():
        ids.update(boundary_snapshot(root, floor)['added_spaces'])
    for variant in layout_floors(floor):
        layout = read_json(safe(root, variant['room_layout']))
        ids.update(f"{floor['floor_id']}-2019-{room['id']}" for room in layout['rooms'])
        if boundary_path(root, variant).exists():
            ids.update(boundary_snapshot(root, variant)['added_spaces'])
    return ids


def save_boundary(root, body):
    from rooms import load_spaces, review_floor, save_json
    from review_annotations import AnnotationConflict
    floor = review_floor(root, body.get('floor'), body.get('layout_id'))
    if not floor or not floor['extraction_enabled'] or not floor['svg_to_source']:
        raise ValueError('Choose a registered, enabled floor')
    spaces, basis, dimensions = load_spaces(root, floor)
    data = boundary_snapshot(root, floor)
    if body.get('basis_sha256') != basis:
        raise AnnotationConflict('Source frame changed. Reload before editing boundaries.')
    if type(body.get('expected_revision')) is not int or body['expected_revision'] != data['revision']:
        raise AnnotationConflict('Boundaries changed in another session. Reload boundaries and retry; your draft is retained.')
    fields = {}
    for name, limit in [('reviewer', 150), ('notes', 4000), ('evidence', 1000)]:
        value = body.get(name)
        if not isinstance(value, str) or not value.strip() or len(value) > limit:
            raise ValueError(f'A {name} value is required (maximum {limit} characters)')
        fields[name] = value.strip()
    label = body.get('room_label') or None
    if label is not None and label not in room_labels(floor, spaces):
        raise ValueError('Choose an existing room designation, or leave the space unassigned')
    stamp = datetime.now(timezone.utc).isoformat(timespec='microseconds')
    authored = {**fields, 'recorded_at': stamp, 'review_status': 'manually_corrected'}
    operation = body.get('operation')
    if operation == 'add':
        geometry = valid_geometry(body.get('geometry_px'), dimensions)
        for space in spaces:
            if geometry.intersection(space['geometry']).area > .25:
                raise ValueError(f"New boundary overlaps {space['space_id']}; correct the existing outline or draw in the uncovered area")
        prefix = added_space_prefix(floor)
        ids = {space['space_id'] for space in spaces}
        eid = next((f"{prefix}-{n:02}" for n in range(1, 100) if f"{prefix}-{n:02}" not in ids), None)
        if not eid:
            raise ValueError('No available added-space identifiers')
        from shapely.geometry import mapping
        data['added_spaces'][eid] = {**authored, 'geometry_px': mapping(geometry)}
        previous = None
    elif operation == 'assign':
        eid = body.get('space_id')
        if eid not in {s['space_id'] for s in spaces}:
            raise ValueError('Choose an existing physical space')
        previous = copy.deepcopy(data['room_assignments'].get(eid))
    else:
        raise ValueError('Unknown boundary operation')
    assignment = {**authored, 'room_label': label}
    data['room_assignments'][eid] = assignment
    data['revision'] += 1
    data['history'].append({'revision': data['revision'], 'operation': operation,
        'space_id': eid, 'previous_assignment': previous, 'assignment': assignment,
        'added_boundary': data['added_spaces'][eid] if operation == 'add' else None})
    # Atomic replacement retains every prior assignment in the same authored file.
    save_json(boundary_path(root, floor), data)
    return {'space_id': eid, 'revision': data['revision'], 'regeneration_required': True}
