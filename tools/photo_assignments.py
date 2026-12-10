"""Owner photo assignments reuse the extraction pipeline's authored overrides."""
from copy import deepcopy
from pathlib import Path

from rooms import OUTPUT, build_photos, read_json, save_json, sha
from room_collections import read_definitions, collection_catalogue
from review_annotations import AnnotationConflict, timestamp


class PhotoAssignmentStore:
    def __init__(self, root, path=None):
        self.root = Path(root)
        self.path = Path(path) if path else self.root/'house-plan/_room-evidence/photograph-overrides.json'
        self._cache = None

    def read(self):
        data = read_json(self.path) if self.path.exists() else {'schema_version': '1.0.0', 'photographs': {}}
        if data.get('schema_version') != '1.0.0' or not isinstance(data.get('photographs'), dict):
            raise ValueError('Unsupported photograph override file')
        return data

    def catalogue(self, data, manifest):
        photos = build_photos(self.root, manifest['floors'], overrides=data['photographs'])['photographs']
        collections = collection_catalogue(self.root, read_definitions(self.root, manifest['floors']), photos)
        assignments = {image_id: {'revision': record['revision'], 'can_undo': bool(record['undo_stack'])}
                       for image_id, record in data.get('room_assignments', {}).items()}
        return {'photographs': photos, 'photo_collections': collections, 'photo_assignments': assignments}

    def signature(self):
        paths = [self.path, self.root/OUTPUT/'manifest.json', self.root/'assets/efta-catalog.json',
                 self.root/'house-plan/_room-evidence/collections.json']
        return tuple(sha(p) if p.exists() else None for p in paths)

    def snapshot(self):
        signature = self.signature()
        if self._cache is None or self._cache[0] != signature:
            self._cache = (signature, self.catalogue(self.read(), read_json(self.root/OUTPUT/'manifest.json')))
        return self._cache[1]

    def write(self, body, operation='save'):
        if not isinstance(body, dict):
            raise ValueError('Expected a photograph reassignment')
        data = self.read()
        manifest = read_json(self.root/OUTPUT/'manifest.json')
        image_id = body.get('image_id')
        if not isinstance(image_id, str) or not any(p['image_id'] == image_id for p in self.snapshot()['photographs']):
            raise ValueError('Choose an existing EFTA photograph')
        records = data.setdefault('room_assignments', {})
        record = records.get(image_id, {'revision': 0, 'history': [], 'undo_stack': []})
        revision = body.get('expected_revision')
        if type(revision) is not int or revision != record['revision']:
            raise AnnotationConflict('Photo assignment changed in another session. Reload its assignment before retrying.')
        previous = deepcopy(data['photographs'].get(image_id))
        stack = list(record['undo_stack'])
        if operation == 'undo':
            if not stack:
                raise ValueError('No room reassignment to undo')
            override = deepcopy(record['history'][stack.pop()]['previous_override'])
        elif operation == 'save':
            floor = next((f for f in manifest['floors'] if f['key'] == body.get('floor')), None)
            if floor is None or not floor['extraction_enabled']:
                raise ValueError('Choose an extracted floor')
            entities = read_json(self.root/OUTPUT/floor['key']/'rooms.json')['entities']
            target = next((e for e in entities if e['entity_id'] == body.get('entity_id')), None)
            if target is None:
                raise ValueError('Choose an existing room or physical space on this floor')
            # Named components belong to their logical room; unlettered spaces can
            # be assigned directly. A room change never estimates camera location.
            target_id = target['logical_room_id'] or target['entity_id']
            override = {**(previous or {}), 'candidate_floor': floor['floor_id'],
                        'candidate_rooms': [target_id], 'confirmed_room_id': None,
                        'collection_memberships': [], 'associations': [{
                            'room_id': target_id, 'method': 'project_owner_confirmed',
                            'source': 'Project owner via room-review editor',
                            'rationale': 'Owner reassigned this photographic reference; camera location and visible rooms remain separate.',
                            'confidence': 'confirmed', 'review_status': 'unreviewed',
                            'floorplan_link_status': 'svg_label_present' if target['logical_room_id'] else 'physical_space_present'}]}
            stack.append(len(record['history']))
        else:
            raise ValueError('Unknown reassignment operation')
        if override is None:
            data['photographs'].pop(image_id, None)
        else:
            data['photographs'][image_id] = override
        records[image_id] = {'revision': revision + 1, 'undo_stack': stack,
                            'history': record['history'] + [{'operation': operation, 'updated_at': timestamp(),
                                        'previous_override': previous, 'override': deepcopy(override)}]}
        # Validate the complete prospective catalogue before publishing authored data.
        result = self.catalogue(data, manifest)
        save_json(self.path, data)
        self._cache = (self.signature(), result)
        return result
