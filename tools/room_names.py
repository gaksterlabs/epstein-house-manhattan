"""Optional owner-authored room names, independent of generated room extracts."""
from pathlib import Path

from rooms import OUTPUT, read_json, save_json
from review_annotations import AnnotationConflict, short_text, timestamp

class RoomNameStore:
    def __init__(self, root, path=None):
        self.root = Path(root)
        self.path = Path(path) if path else self.root / 'house-plan/_room-names.json'

    def snapshot(self):
        data = read_json(self.path) if self.path.exists() else {'schema_version': '1.0.0', 'names': {}}
        if data.get('schema_version') != '1.0.0':
            raise ValueError('Unsupported room-name file version')
        return data

    def save(self, body):
        manifest = read_json(self.root / OUTPUT / 'manifest.json')
        floor = next((f for f in manifest['floors'] if f['key'] == body.get('floor')), None)
        if floor is None:
            raise ValueError('Choose an existing floor')
        entities = read_json(self.root / OUTPUT / floor['key'] / 'rooms.json')['entities']
        entity_id = body.get('entity_id')
        if not any(r['entity_id'] == entity_id for r in entities):
            raise ValueError('Choose an existing room or physical space on this floor')
        name = short_text(body.get('name'), 'room name', 200)
        data = self.snapshot()
        previous = data['names'].get(entity_id, {'revision': 0})
        revision = body.get('expected_revision')
        if type(revision) is not int or revision != previous['revision']:
            raise AnnotationConflict('Room name changed in another session. Reload the saved name before retrying; your draft is retained.')
        saved = {'name': name, 'floor': floor['key'], 'revision': revision + 1, 'updated_at': timestamp()}
        data['names'][entity_id] = saved
        save_json(self.path, data)
        return saved
