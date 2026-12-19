"""Issue reports from the building preview, stored alongside review annotations."""
import json
import math
import re

from image_assets import MAX_IMAGE_BYTES
from review_annotations import AnnotationConflict, encoded, number, prepare_reference_image, short_text, timestamp


FLOOR = re.compile(r'subcellar|cellar|floor[1-7]|roof')


def floor_key(value, whole_building=False):
    if whole_building and value == 'all':
        return value
    if not isinstance(value, str) or not FLOOR.fullmatch(value):
        raise ValueError('Invalid building issue floor')
    return value


def point(value, name):
    if not isinstance(value, list) or len(value) != 3:
        raise ValueError(f'Invalid {name}')
    return [number(coordinate, name) for coordinate in value]


def view_data(view):
    if not isinstance(view, dict):
        raise ValueError('A saved viewpoint is required')
    hidden = view.get('hidden')
    if not isinstance(hidden, list) or len(hidden) > 10:
        raise ValueError('Invalid viewpoint floor visibility')
    result = {'floor': floor_key(view.get('floor')), 'selection': floor_key(view.get('selection'), True),
              'position': point(view.get('position'), 'camera position'),
              'target': point(view.get('target'), 'camera target'),
              'fov': number(view.get('fov'), 'field of view', 1, 179),
              'hidden': sorted({floor_key(key) for key in hidden})}
    if math.dist(result['position'], result['target']) < .0001:
        raise ValueError('A viewpoint needs a direction')
    for key in ('exploded', 'cutaway'):
        if not isinstance(view.get(key), bool):
            raise ValueError('Invalid viewpoint layout')
        result[key] = view[key]
    walk = view.get('walk')
    if walk is not None:
        if not isinstance(walk, dict) or result['selection'] != 'all' or result['exploded'] or result['cutaway']:
            raise ValueError('Invalid walkthrough viewpoint')
        result['walk'] = {'offset': number(walk.get('offset'), 'standing height'),
                          'pitch': number(walk.get('pitch'), 'pitch', -math.pi / 2, math.pi / 2),
                          'yaw': number(walk.get('yaw'), 'yaw')}
    return result


def issue_record(row):
    return {'id': row['issue_id'], 'created_at': row['created_at'], **json.loads(row['payload'])}


def list_issues(store):
    with store.connect() as db:
        return [issue_record(row) for row in db.execute('SELECT * FROM building_issues ORDER BY created_at, issue_id')]


def save_issue(store, body):
    if not isinstance(body, dict):
        raise ValueError('Invalid building issue')
    issue_id = body.get('id')
    if not isinstance(issue_id, str) or not re.fullmatch(r'[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}', issue_id):
        raise ValueError('Invalid building issue ID')
    note = short_text(body.get('note'), 'issue note')
    if not note:
        raise ValueError('Describe what should change')
    snapshot = body.get('snapshot')
    if not isinstance(snapshot, str) or not re.fullmatch(r'[a-f0-9]{64}', snapshot):
        raise ValueError('Invalid building snapshot')
    photos = body.get('photos', [])
    if not isinstance(photos, list) or len(photos) > 3 or any(not isinstance(photo, dict) for photo in photos):
        raise ValueError('Attach at most three reference images')
    images = [(short_text(photo.get('name'), 'image name', 200), prepare_reference_image(photo)) for photo in photos]
    if sum(len(image[1]) for _, image in images) > MAX_IMAGE_BYTES:
        raise ValueError('Attach up to 16 MiB of reference images total')
    payload = encoded({'floor': floor_key(body.get('floor')), 'point': point(body.get('point'), 'pin position'),
                       'view': view_data(body.get('view')), 'note': note, 'snapshot': snapshot,
                       'photos': [{'image_id': image[0], 'name': name} for name, image in images]})
    with store.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        existing = db.execute('SELECT * FROM building_issues WHERE issue_id=?', (issue_id,)).fetchone()
        if existing:
            if existing['payload'] != payload:
                raise AnnotationConflict('This issue ID already has a different saved report')
            return issue_record(existing)
        db.executemany('INSERT OR IGNORE INTO object_reference_images VALUES(?,?,?,?,?,?)', [image for _, image in images])
        db.execute('INSERT INTO building_issues VALUES(?,?,?)', (issue_id, payload, timestamp()))
        return issue_record(db.execute('SELECT * FROM building_issues WHERE issue_id=?', (issue_id,)).fetchone())
