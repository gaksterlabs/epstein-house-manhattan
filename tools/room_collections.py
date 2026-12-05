"""Owner-authored photo collections and connections, independent of room geometry."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path

from jsonschema import Draft202012Validator


DEFINITIONS = 'house-plan/_room-evidence/collections.json'


def read_definitions(root, floors):
    path = root / DEFINITIONS
    if not path.exists():
        return {'schema_version': '1.0.0', 'levels': [], 'collections': [],
                'folder_bindings': [], 'fallback_collection_id': None}
    data = json.loads(path.read_text(encoding='utf-8'))
    schema = json.loads((root / 'schemas/collections.schema.json').read_text(encoding='utf-8'))
    Draft202012Validator(schema).validate(data)
    by_id = {c['collection_id']: c for c in data['collections']}
    if len(by_id) != len(data['collections']):
        raise ValueError('Duplicate collection identifier')
    level_ids = {f['floor_id'] for f in floors} | {'OUTSIDE'}
    for level in data['levels']:
        if level['level_id'] in level_ids:
            raise ValueError('Duplicate or conflicting reference level')
        level_ids.add(level['level_id'])
    spaces = {}
    for floor in floors:
        binding = root / f"house-plan/_spatial-reference/{floor['key']}-spaces.json"
        if binding.exists():
            for s in json.loads(binding.read_text(encoding='utf-8'))['spaces']:
                spaces[s['space_id']] = floor['floor_id']
            additions=root/f"house-plan/_room-boundaries/{floor['key']}.json"
            if additions.exists():
                from room_boundaries import physical_space_ids
                spaces.update({eid:floor['floor_id'] for eid in physical_space_ids(root,floor['key'])})
    for collection in data['collections']:
        cid = collection['collection_id']
        if not set(collection['level_ids']) <= level_ids:
            raise ValueError(f'{cid}: unknown level reference')
        if not set(collection['space_ids']) <= spaces.keys():
            raise ValueError(f'{cid}: unknown physical-space reference')
        if any(spaces[s] not in collection['level_ids'] for s in collection['space_ids']):
            raise ValueError(f'{cid}: physical-space reference has wrong level')
        chain = set()
        current = cid
        while current:
            if current in chain:
                raise ValueError('Cycle in collection parents')
            chain.add(current)
            if current not in by_id:
                raise ValueError(f'{cid}: unknown parent collection')
            current = by_id[current]['parent_id']
        parent = by_id.get(collection['parent_id'])
        if parent and (not set(collection['level_ids']) <= set(parent['level_ids']) or
                       not set(collection['space_ids']) <= set(parent['space_ids'])):
            raise ValueError(f'{cid}: child references fall outside its parent')
        if collection['kind'] == 'connection':
            connection = collection.get('connection')
            if not connection or connection['lower_level'] == connection['upper_level']:
                raise ValueError(f'{cid}: connection needs two different levels')
            if set(connection.values()) != set(collection['level_ids']):
                raise ValueError(f'{cid}: connection endpoints do not match its levels')
        elif 'connection' in collection:
            raise ValueError(f'{cid}: only connections have endpoints')
        annotation = collection.get('owner_annotation')
        if annotation:
            image = (root / annotation['path']).resolve()
            if not image.is_relative_to(root.resolve()):
                raise ValueError('Annotation path escapes project root')
            if hashlib.sha256(image.read_bytes()).hexdigest() != annotation['sha256']:
                raise ValueError(f'{cid}: owner annotation checksum changed')
    seen_folders = set()
    for binding in data['folder_bindings']:
        folder = binding['folder']
        if folder in seen_folders:
            raise ValueError(f'Duplicate collection folder binding: {folder}')
        seen_folders.add(folder)
        if not (root / folder).resolve().is_relative_to(root.resolve()):
            raise ValueError('Collection folder escapes project root')
        cid = binding['collection_id']
        if cid not in by_id:
            raise ValueError(f'Unknown collection folder target: {cid}')
        target = by_id[cid]
        if not set(binding['space_ids']) <= set(target['space_ids']):
            raise ValueError(f'{folder}: photo space references fall outside collection')
        if binding['scope'] == 'physical_space' and len(binding['space_ids']) != 1:
            raise ValueError(f'{folder}: a physical-space association needs one space')
        if binding['scope'] == 'connection':
            connection = target.get('connection', {})
            endpoints = {binding['from_level'], binding['to_level']}
            if endpoints != set(connection.values()):
                raise ValueError(f'{folder}: incorrect connection endpoints')
            expected = (connection['lower_level'], connection['upper_level'])
            if binding['direction_hint'] == 'down':
                expected = expected[::-1]
            if binding['direction_hint'] not in {'up', 'down'} or (binding['from_level'], binding['to_level']) != expected:
                raise ValueError(f'{folder}: direction disagrees with connection endpoints')
        elif any(binding[k] is not None for k in ('from_level', 'to_level', 'direction_hint')):
            raise ValueError(f'{folder}: direction belongs to a connection, not a camera pose')
    fallback = data['fallback_collection_id']
    if fallback is not None and fallback not in by_id:
        raise ValueError('Unknown fallback photo collection')
    return data


def assign_memberships(photo, definitions, floors):
    """Folder assertions never set camera, bearing, visible-space or metric fields."""
    by_id = {c['collection_id']: c for c in definitions['collections']}
    binding = next((b for b in definitions['folder_bindings'] if b['folder'] == photo['original_folder']), None)
    if binding:
        return [{k: v for k, v in binding.items() if k != 'folder'} | {
            'source': binding['folder'], 'method': 'project_owner_confirmed',
            'rationale': 'Owner supplied this folder/space or stair-connection association; camera pose remains unresolved.'}]
    floor_id = photo['candidate_floor']
    floor = next((f for f in floors if f['floor_id'] == floor_id), None)
    parts = Path(photo['original_folder']).parts
    label = parts[2] if len(parts) > 2 else None
    # Preserve named corridor/elevator/etc. folders even when a filename also names a room.
    cid = f'{floor_id}-OTHER'
    if floor and label not in floor.get('labels', {}) and cid in by_id:
        return [{'collection_id': cid, 'scope': 'floor', 'space_ids': [],
                 'from_level': None, 'to_level': None, 'direction_hint': None,
                 'source': photo['original_folder'], 'method': 'project_owner_confirmed',
                 'rationale': 'Existing owner floor folder; precise physical space remains unresolved.'}]
    fallback = definitions['fallback_collection_id']
    if fallback and not photo['associations']:
        return [{'collection_id': fallback, 'scope': 'unlocated', 'space_ids': [],
                 'from_level': None, 'to_level': None, 'direction_hint': None,
                 'source': photo['original_folder'], 'method': 'unresolved',
                 'rationale': 'Preserved source folder without an established spatial association.'}]
    return []


def validate_memberships(photo, definitions):
    by_id = {c['collection_id']: c for c in definitions['collections']}
    for membership in photo.get('collection_memberships', []):
        cid = membership['collection_id']
        if cid not in by_id or not set(membership['space_ids']) <= set(by_id[cid]['space_ids']):
            raise ValueError(f"{photo['image_id']}: invalid photo collection/space reference")
        if membership['scope'] == 'physical_space' and len(membership['space_ids']) != 1:
            raise ValueError(f"{photo['image_id']}: a physical-space reference needs one space")
        expected_kind = {'system': 'stair_system', 'connection': 'connection', 'floor': 'floor_context',
                         'level': 'level_context', 'unlocated': 'unlocated'}.get(membership['scope'])
        if expected_kind and by_id[cid]['kind'] != expected_kind:
            raise ValueError(f"{photo['image_id']}: membership scope disagrees with collection kind")
        if membership['scope'] == 'connection':
            connection = by_id[cid].get('connection', {})
            expected = (connection.get('lower_level'), connection.get('upper_level'))
            if membership['direction_hint'] == 'down':
                expected = expected[::-1]
            if membership['direction_hint'] not in {'up', 'down'} or (membership['from_level'], membership['to_level']) != expected:
                raise ValueError(f"{photo['image_id']}: invalid connection direction")
        elif any(membership[k] is not None for k in ('from_level', 'to_level', 'direction_hint')):
            raise ValueError(f"{photo['image_id']}: direction must describe a connection")


def collection_catalogue(root, definitions, photos):
    by_id = {c['collection_id']: c for c in definitions['collections']}
    members = defaultdict(set)
    for photo in photos:
        validate_memberships(photo, definitions)
        for membership in photo.get('collection_memberships', []):
            cid = membership['collection_id']
            while cid:
                members[cid].add(photo['image_id'])
                cid = by_id[cid]['parent_id']
    photo_by_id = {p['image_id']: p for p in photos}
    collections = []
    for definition in definitions['collections']:
        ids = sorted(members[definition['collection_id']])
        folders = defaultdict(list)
        for image_id in ids:
            folders[photo_by_id[image_id]['original_folder']].append(image_id)
        collections.append({**definition, 'photograph_ids': ids,
                            'folder_groups': [{'folder': k, 'photograph_ids': v} for k, v in sorted(folders.items())]})
    source = root / DEFINITIONS
    return {'schema_version': '1.0.0', 'source': DEFINITIONS,
            'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest() if source.exists() else None,
            'levels': definitions['levels'], 'collections': collections,
            'notes': ['Connections describe owner-associated topology, not traversable stair geometry.',
                      'Photo membership does not establish camera location, direction or visible surfaces.']}


def related_photographs(photos, entity_id, logical_id):
    return [p for p in photos if (logical_id and any(a['room_id'] == logical_id for a in p['associations'])) or
            any(entity_id in m['space_ids'] for m in p.get('collection_memberships', []))]
