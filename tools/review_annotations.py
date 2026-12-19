"""Transactional owner annotations; source geometry and photographs are never modified."""
from contextlib import contextmanager, closing
from datetime import datetime, timezone, timedelta
import hashlib
import base64
import io
import json
import math
from pathlib import Path
import re
import sqlite3
import uuid

from PIL import Image, ImageOps
from image_assets import decode_image
from plan_object_types import ANNOTATION_EXPORT_VERSION, BENCHTOP_ITEM_TYPES, PLAN_OBJECT_TYPES, RECTANGLE_TYPES
from shapely.geometry import Polygon


DEFAULT_DATABASE = 'house-plan/_review-data/annotations.sqlite3'
CONFIDENCE = {'unknown', 'possible', 'probable', 'confirmed'}
REVIEW_TIMEZONE = timezone(timedelta(hours=10), 'AEST')  # Australia/Brisbane; no daylight saving.


class AnnotationConflict(ValueError):
    pass


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec='microseconds')


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def number(value, name, low=-10_000_000, high=10_000_000):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f'Invalid {name}')
    return float(value)


def short_text(value, name, limit=4000):
    if not isinstance(value, str) or len(value) > limit:
        raise ValueError(f'Invalid {name}')
    return value.strip()


def prepare_reference_image(body):
    original, _, media_type, width, height = decode_image(body)
    preview = io.BytesIO()
    with Image.open(io.BytesIO(original)) as image:
        thumb = ImageOps.exif_transpose(image).convert('RGBA')
        thumb.thumbnail((320, 240))
        thumb.save(preview, format='PNG')
    return hashlib.sha256(original).hexdigest(), original, preview.getvalue(), media_type, width, height


def validate_markup(annotation_id, payload, floor_key, frame):
    """Free research graphics have no room, photograph or architectural membership."""
    if not re.fullmatch(r'MARK-[A-F0-9]{32}', annotation_id):
        raise ValueError('Invalid markup identifier')
    shape = payload.get('shape_type')
    if shape not in {'arrow', 'text', 'callout', 'line', 'rectangle', 'ellipse'}:
        raise ValueError('Invalid markup shape')
    points = payload.get('points_px')
    if not isinstance(points, list) or len(points) != 2:
        raise ValueError('Markup requires two control points')
    checked = []
    for p in points:
        if not isinstance(p, list) or len(p) != 2:
            raise ValueError('Invalid markup point')
        checked.append([number(p[0], 'markup X'), number(p[1], 'markup Y')])
    if shape in {'arrow', 'line'} and math.dist(*checked) < 2:
        raise ValueError('Endpoints must be at least two pixels apart')
    if shape in {'text', 'callout', 'rectangle', 'ellipse'} and any(checked[1][i] - checked[0][i] < 2 for i in (0, 1)):
        raise ValueError('Markup box must have positive width and height')
    target = payload.get('target_px', checked[1])
    if not isinstance(target, list) or len(target) != 2:
        raise ValueError('Invalid callout target')
    style = payload.get('style', {})
    if not isinstance(style, dict):
        raise ValueError('Invalid markup style')
    def colour(key, default, optional=False):
        value = style.get(key, default)
        if optional and value is None:
            return None
        if not isinstance(value, str) or not re.fullmatch(r'#[a-fA-F0-9]{6}', value):
            raise ValueError('Invalid markup colour')
        return value.lower()
    dash, head, bold = style.get('dash', 'solid'), style.get('arrowhead', 'filled'), style.get('bold', False)
    if dash not in {'solid', 'dashed', 'dotted'} or head not in {'filled', 'open', 'none'} or not isinstance(bold, bool):
        raise ValueError('Invalid markup appearance')
    refs = payload.get('efta_refs', [])
    if not isinstance(refs, list) or len(refs) > 100:
        raise ValueError('Invalid EFTA references')
    text = payload.get('text', '')
    if not isinstance(text, str) or len(text) > 10000:
        raise ValueError('Invalid markup text')
    return {'floor_key': floor_key, 'frame': frame, 'shape_type': shape, 'points_px': checked,
            'target_px': [number(target[0], 'target X'), number(target[1], 'target Y')],
            'rotation_deg': number(payload.get('rotation_deg', 0), 'rotation', -360, 360),
            'text': text,
            'notes': short_text(payload.get('notes', ''), 'research note', 20000),
            'efta_refs': [short_text(r, 'EFTA reference', 500) for r in refs],
            'style': {'color': colour('color', '#e84c3d'), 'fill': colour('fill', None, True),
                      'background': colour('background', None, True), 'dash': dash, 'bold': bold, 'arrowhead': head,
                      'stroke_width': number(style.get('stroke_width', 3), 'stroke width', .1, 100),
                      'font_size': number(style.get('font_size', 24), 'font size', 4, 500),
                      'opacity': number(style.get('opacity', 1), 'opacity', 0, 1)}}


class AnnotationStore:
    def __init__(self, root, database=None):
        self.root = Path(root).resolve()
        self.path = Path(database).resolve() if database else self.root / DEFAULT_DATABASE
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            if db.execute('PRAGMA user_version').fetchone()[0] in (1, 2, 3, 4):
                self.backup()  # Keep a complete pre-upgrade database, including revision history.
            db.execute('BEGIN IMMEDIATE')
            version = db.execute('PRAGMA user_version').fetchone()[0]
            if version not in (0, 1, 2, 3, 4, 5):
                raise ValueError('Unsupported annotation database version; existing data was not modified')
            if version == 0:
                if db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchone():
                    raise ValueError('This file is not an empty or recognized annotation database')
                db.execute('''CREATE TABLE annotations (
                    kind TEXT NOT NULL CHECK(kind IN ('camera','furnishing')),
                    annotation_id TEXT NOT NULL, revision INTEGER NOT NULL,
                    floor_key TEXT NOT NULL, payload TEXT NOT NULL,
                    deleted INTEGER NOT NULL CHECK(deleted IN (0,1)), updated_at TEXT NOT NULL,
                    PRIMARY KEY(kind,annotation_id))''')
                db.execute('''CREATE TABLE revisions (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL,
                    annotation_id TEXT NOT NULL, revision INTEGER NOT NULL,
                    operation TEXT NOT NULL, payload TEXT NOT NULL, deleted INTEGER NOT NULL,
                    updated_at TEXT NOT NULL, UNIQUE(kind,annotation_id,revision))''')
            if version < 2:
                db.execute('''CREATE TABLE object_ids (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    annotation_id TEXT NOT NULL UNIQUE)''')
                # Include tombstones; first creation order is independent of mutable labels.
                ids = db.execute('''SELECT a.annotation_id FROM annotations a
                    LEFT JOIN revisions r ON r.kind=a.kind AND r.annotation_id=a.annotation_id
                    WHERE a.kind='furnishing' GROUP BY a.annotation_id
                    ORDER BY MIN(r.event_id),a.annotation_id''').fetchall()
                db.executemany('INSERT INTO object_ids(annotation_id) VALUES(?)', [(r[0],) for r in ids])
                db.execute('''CREATE TABLE object_reference_images (
                    image_id TEXT PRIMARY KEY, original BLOB NOT NULL, thumbnail BLOB NOT NULL,
                    media_type TEXT NOT NULL, width_px INTEGER NOT NULL, height_px INTEGER NOT NULL)''')
            if version < 3:
                db.execute('''CREATE TABLE IF NOT EXISTS photo_relevance (
                    image_id TEXT PRIMARY KEY, irrelevant INTEGER NOT NULL CHECK(irrelevant IN (0,1)),
                    revision INTEGER NOT NULL, updated_at TEXT NOT NULL)''')
                db.execute('PRAGMA user_version=3')
            if version < 4:
                # Only widen the kind constraint; retain all payloads, IDs and history verbatim.
                db.execute('''CREATE TABLE annotations_v4 (
                    kind TEXT NOT NULL CHECK(kind IN ('camera','furnishing','markup')),
                    annotation_id TEXT NOT NULL, revision INTEGER NOT NULL,
                    floor_key TEXT NOT NULL, payload TEXT NOT NULL,
                    deleted INTEGER NOT NULL CHECK(deleted IN (0,1)), updated_at TEXT NOT NULL,
                    PRIMARY KEY(kind,annotation_id))''')
                db.execute('INSERT INTO annotations_v4 SELECT * FROM annotations')
                db.execute('DROP TABLE annotations')
                db.execute('ALTER TABLE annotations_v4 RENAME TO annotations')
                db.execute('PRAGMA user_version=4')
            if version < 5:
                db.execute('''CREATE TABLE IF NOT EXISTS building_issues (
                    issue_id TEXT PRIMARY KEY, payload TEXT NOT NULL, created_at TEXT NOT NULL)''')
                db.execute('PRAGMA user_version=5')

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('PRAGMA synchronous=FULL')
        try:
            with db:
                yield db
        finally:
            db.close()

    def sources(self):
        floors = json.loads((self.root / 'house-plan/_spatial-reference/floors.json').read_text(encoding='utf-8'))['floors']
        photos = json.loads((self.root / 'house-plan/_room-extracts/photographs.json').read_text(encoding='utf-8'))['photographs']
        return {f['key']: f for f in floors}, {p['image_id']: p for p in photos}

    def frame(self, floor_key, expected_hash):
        floors, _ = self.sources()
        floor = floors.get(floor_key)
        if floor is None or not floor['svg_to_source']:
            raise ValueError('Choose a registered reference plan; unplanned levels have no placement coordinates')
        trace = (self.root / floor['trace_image']).resolve()
        if not trace.is_relative_to(self.root):
            raise ValueError('Reference image escapes project root')
        checksum = hashlib.sha256(trace.read_bytes()).hexdigest()
        if checksum != expected_hash:
            raise AnnotationConflict('Reference image changed. Reload the reference before saving this placement.')
        with Image.open(trace) as im:
            dimensions = list(im.size)
        return {'floor_key': floor_key, 'floor_id': floor['floor_id'], 'trace_image': floor['trace_image'],
                'trace_sha256': checksum, 'dimensions_px': dimensions,
                'coordinate_frame': 'native_trace_pixels', 'heading_convention': 'clockwise_from_plan_top'}

    def validate(self, kind, annotation_id, payload):
        if kind not in {'camera', 'furnishing', 'markup'} or not isinstance(payload, dict):
            raise ValueError('Unknown annotation type or missing annotation')
        floor_key = short_text(payload.get('floor_key'), 'reference level', 80)
        frame = self.frame(floor_key, payload.get('frame_sha256'))
        if kind == 'markup':
            return validate_markup(annotation_id, payload, floor_key, frame)
        confidence = payload.get('confidence', 'possible')
        if confidence not in CONFIDENCE:
            raise ValueError('Invalid confidence')
        common = {'floor_key': floor_key, 'frame': frame, 'confidence': confidence,
                  'notes': short_text(payload.get('notes', ''), 'notes'),
                  'annotator': short_text(payload.get('annotator', ''), 'annotator', 150),
                  'method': 'project_owner_estimate'}
        _, photos = self.sources()
        if kind == 'camera':
            photo = photos.get(annotation_id)
            if not photo:
                raise ValueError('Unknown source photograph')
            if payload.get('photo_sha256') not in (None,photo['sha256']):
                raise AnnotationConflict('Photograph source changed. Inspect the current image and re-place its camera before saving.')
            space_id = payload.get('camera_space_id') or None
            if space_id:
                from room_boundaries import physical_space_ids
                if space_id not in physical_space_ids(self.root, floor_key):
                    raise ValueError('Camera space must belong to the selected reference level')
            return {**common, 'image_id': annotation_id, 'photo_sha256': photo['sha256'],
                    'x_px': number(payload.get('x_px'), 'camera X'), 'y_px': number(payload.get('y_px'), 'camera Y'),
                    'heading_deg': number(payload.get('heading_deg'), 'plan heading', 0, math.nextafter(360,0)),
                    'fov_deg': number(payload.get('fov_deg', 60), 'estimated cone angle', 15, 150),
                    'cone_length_px': number(payload.get('cone_length_px', 240), 'display cone length', 20, 2000),
                    'camera_space_id': space_id, 'field_of_view_status': 'illustrative_estimate'}
        if not re.fullmatch(r'OBJ-[A-F0-9]{12}', annotation_id):
            raise ValueError('Invalid plan-object identifier')
        label = short_text(payload.get('label'), 'object name', 100)
        if not label:
            raise ValueError('Give the plan object a name')
        shape_type = payload.get('shape_type', 'polygon')
        if shape_type not in PLAN_OBJECT_TYPES:
            raise ValueError('Invalid plan-object type')
        benchtop = {}
        for flag, types in (('upper_cupboards', {'benchtop'}), ('on_benchtop', BENCHTOP_ITEM_TYPES)):
            if flag in payload:
                if shape_type not in types or not isinstance(payload[flag], bool):
                    raise ValueError(f'Invalid {flag} for this plan-object type')
                if payload[flag]:
                    benchtop[flag] = True
        opening = shape_type in {'door', 'window'}
        points = payload.get('points_px')
        if not isinstance(points, list) or (len(points) != 2 if opening else not 3 <= len(points) <= 200):
            raise ValueError('An opening needs two endpoints' if opening else 'A footprint needs 3 to 200 vertices')
        checked = []
        for point in points:
            if not isinstance(point, list) or len(point) != 2:
                raise ValueError('Invalid footprint vertex')
            checked.append([number(point[0], 'vertex X'), number(point[1], 'vertex Y')])
        if opening:
            if math.dist(checked[0], checked[1]) < 2 - 1e-8:
                raise ValueError('Opening endpoints must be at least 2 native pixels apart')
        else:
            polygon = Polygon(checked)
            if not polygon.is_valid or polygon.area < 1:
                raise ValueError('Footprint must have a non-intersecting boundary and positive area')
        if shape_type in RECTANGLE_TYPES and len(checked) != 4:
            raise ValueError('Invalid footprint type')
        if shape_type in RECTANGLE_TYPES:
            for i, a in enumerate(checked):
                b, c = checked[(i+1)%4], checked[(i-1)%4]
                u, v = (b[0]-a[0],b[1]-a[1]), (c[0]-a[0],c[1]-a[1])
                scale = math.hypot(*u)*math.hypot(*v)
                if scale < 1e-8 or abs(u[0]*v[0]+u[1]*v[1]) > 1e-6*scale:
                    raise ValueError('Rectangle corners must remain perpendicular; use a polygon for an irregular footprint')
        ids = payload.get('photo_ids', [])
        if not isinstance(ids, list) or len(ids) > 1505 or any(not isinstance(i, str) or i not in photos for i in ids):
            raise ValueError('Unknown supporting photograph')
        ids = sorted(set(ids))
        door = {}
        if shape_type == 'door':
            hinge = payload.get('hinge_side', 'left')
            swing = payload.get('swing_side', 'in')
            leaves = payload.get('door_leaves', 1)
            if hinge not in {'left', 'right'} or swing not in {'in', 'out'}:
                raise ValueError('Invalid door hinge or swing side')
            if isinstance(leaves, bool) or not isinstance(leaves, int) or leaves not in (1, 2):
                raise ValueError('Choose one or two door leaves')
            door = {'hinge_side': hinge, 'swing_side': swing, 'door_leaves': leaves}
        reference = payload.get('reference_image_id')
        if reference is not None:
            self.reference_image(reference)  # Only allow validated, already imported image bytes.
        auction_ref = short_text(payload.get('auction_ref', ''), 'auction ref', 100)
        if '\r' in auction_ref or '\n' in auction_ref:
            raise ValueError('Invalid auction ref')
        return {**common, **door, **benchtop, **({'reference_image_id': reference} if reference else {}),
                **({'auction_ref': auction_ref} if auction_ref else {}),
                'feature_id': annotation_id, 'label': label,
                'shape_type': shape_type, 'points_px': checked, 'photo_ids': ids,
                'photo_sources': [{'image_id': i, 'sha256': photos[i]['sha256']} for i in ids]}

    @staticmethod
    def record(row, object_ids=None):
        data = json.loads(row['payload'])
        if row['kind'] == 'furnishing' and object_ids is not None:
            data['object_id'] = object_ids[row['annotation_id']]
        return {'kind': row['kind'], 'annotation_id': row['annotation_id'], 'revision': row['revision'],
                'deleted': bool(row['deleted']), 'data': data, 'updated_at': row['updated_at']}

    @staticmethod
    def identities(db):
        return {r['annotation_id']: f"Object_{r['sequence']:04d}" for r in db.execute('SELECT * FROM object_ids')}

    def import_reference_image(self, body):
        image = prepare_reference_image(body)
        image_id, _, _, _, width, height = image
        with self.connect() as db:
            db.execute('INSERT OR IGNORE INTO object_reference_images VALUES(?,?,?,?,?,?)', image)
        return {'image_id': image_id, 'width_px': width, 'height_px': height}

    def reference_image(self, image_id, thumbnail=False):
        if not isinstance(image_id, str) or not re.fullmatch(r'[a-f0-9]{64}', image_id):
            raise ValueError('Invalid object reference image')
        with self.connect() as db:
            row = db.execute('SELECT * FROM object_reference_images WHERE image_id=?', (image_id,)).fetchone()
        if row is None:
            raise ValueError('Object reference image is missing; paste or upload it again')
        return (row['thumbnail'], 'image/png') if thumbnail else (row['original'], row['media_type'])

    def snapshot(self, history=False):
        with self.connect() as db:
            return self._snapshot(db, history)

    def _snapshot(self, db, history=False):
        rows = db.execute('SELECT * FROM annotations ORDER BY kind,annotation_id').fetchall()
        object_ids = self.identities(db)
        try:
            location = self.path.relative_to(self.root).as_posix()
        except ValueError:
            location = str(self.path)
        result = {'schema_version': ANNOTATION_EXPORT_VERSION, 'database': location,
                  'photo_relevance': [{**dict(r), 'irrelevant': bool(r['irrelevant'])} for r in
                                      db.execute('SELECT * FROM photo_relevance ORDER BY image_id')],
                  'cameras': [self.record(r) for r in rows if r['kind'] == 'camera'],
                  'furnishings': [self.record(r, object_ids) for r in rows if r['kind'] == 'furnishing'],
                  'markups': [self.record(r) for r in rows if r['kind'] == 'markup']}
        if history:
            result['history'] = [{**self.record(r, object_ids), 'operation': r['operation']} for r in
                                 db.execute('SELECT * FROM revisions ORDER BY event_id')]
            # Portable export includes original image bytes used by current OR historical revisions.
            used = {r['data']['reference_image_id'] for r in result['history'] + result['furnishings']
                    if r['data'].get('reference_image_id')}
            result['reference_images'] = {r['image_id']: {
                'image_base64': base64.b64encode(r['original']).decode('ascii'),
                'media_type': r['media_type'], 'width_px': r['width_px'], 'height_px': r['height_px']}
                for r in db.execute('SELECT * FROM object_reference_images') if r['image_id'] in used}
        return result

    def set_photo_relevance(self, body):
        image_id, irrelevant, expected = body.get('image_id'), body.get('irrelevant'), body.get('expected_revision')
        _, photos = self.sources()
        if not isinstance(image_id, str) or image_id not in photos:
            raise ValueError('Unknown source photograph')
        if not isinstance(irrelevant, bool):
            raise ValueError('Invalid photo relevance')
        if isinstance(expected, bool) or not isinstance(expected, int) or expected < 0:
            raise ValueError('Invalid expected revision')
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            old = db.execute('SELECT * FROM photo_relevance WHERE image_id=?', (image_id,)).fetchone()
            revision = old['revision'] if old else 0
            if expected != revision:
                raise AnnotationConflict('Photo relevance changed in another tab. Reload saved annotations before retrying.')
            if old and bool(old['irrelevant']) == irrelevant:
                saved = {**dict(old), 'irrelevant': irrelevant}
            else:
                saved = {'image_id': image_id, 'irrelevant': irrelevant, 'revision': revision + 1, 'updated_at': timestamp()}
                db.execute('''INSERT INTO photo_relevance VALUES(?,?,?,?) ON CONFLICT(image_id)
                    DO UPDATE SET irrelevant=excluded.irrelevant,revision=excluded.revision,updated_at=excluded.updated_at''',
                           (image_id, irrelevant, saved['revision'], saved['updated_at']))
        warnings = []
        try:
            self.export_snapshot()
            self.backup(daily=True)
        except (OSError, sqlite3.Error) as exc:
            warnings.append(f'Photo relevance committed, but snapshot/backup needs retry: {exc}')
        return {'saved': saved, 'warnings': warnings}

    def write(self, body, operation='save'):
        kind, aid = body.get('kind'), body.get('annotation_id')
        expected = body.get('expected_revision')
        if kind not in {'camera', 'furnishing', 'markup'} or not isinstance(aid, str):
            raise ValueError('Unknown annotation identifier')
        if isinstance(expected, bool) or not isinstance(expected, int) or expected < 0:
            raise ValueError('Supply the saved revision before changing this annotation')
        data = self.validate(kind, aid, body.get('data')) if operation == 'save' else None
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            old = db.execute('SELECT * FROM annotations WHERE kind=? AND annotation_id=?', (kind, aid)).fetchone()
            revision = old['revision'] if old else 0
            if revision != expected:
                raise AnnotationConflict('This annotation changed in another tab. Reload saved annotations before saving again; your draft is retained.')
            object_ids = self.identities(db)
            if operation == 'save' and kind == 'furnishing':
                supplied_id = body['data'].get('object_id')
                if supplied_id is not None and supplied_id != object_ids.get(aid):
                    raise ValueError('Object ID is permanent and assigned by the server')
                if aid not in object_ids:
                    sequence = db.execute('INSERT INTO object_ids(annotation_id) VALUES(?)', (aid,)).lastrowid
                    object_ids[aid] = f'Object_{sequence:04d}'
                data['object_id'] = object_ids[aid]
            if operation == 'save' and old and not old['deleted'] and encoded(data) == encoded(self.record(old, object_ids)['data']):
                return {'saved':self.record(old, object_ids),'warnings':[]}
            deleted = 0
            if operation == 'delete':
                if not old or old['deleted']:
                    raise ValueError('No saved annotation to remove')
                data, deleted = json.loads(old['payload']), 1
            elif operation == 'restore':
                target = body.get('target_revision')
                if isinstance(target, bool) or not isinstance(target, int):
                    raise ValueError('Choose a revision to restore')
                row = db.execute('SELECT * FROM revisions WHERE kind=? AND annotation_id=? AND revision=?', (kind, aid, target)).fetchone()
                if not row:
                    raise ValueError('Unknown historical revision')
                # Historical frame/provenance remain unchanged, including a potentially stale frame.
                data, deleted = json.loads(row['payload']), row['deleted']
            elif operation != 'save':
                raise ValueError('Unknown annotation operation')
            if kind == 'furnishing':
                data['object_id'] = object_ids[aid]
            if kind == 'furnishing' and not deleted:
                others = db.execute("SELECT annotation_id,payload FROM annotations WHERE kind='furnishing' AND floor_key=? AND deleted=0", (data['floor_key'],))
                if any(r['annotation_id'] != aid and json.loads(r['payload'])['label'].casefold() == data['label'].casefold() for r in others):
                    raise ValueError('Another object on this floor has that name; choose a distinct label')
            revision += 1
            now = timestamp()
            params = (kind, aid, revision, data['floor_key'], encoded(data), deleted, now)
            db.execute('''INSERT INTO annotations VALUES(?,?,?,?,?,?,?) ON CONFLICT(kind,annotation_id)
                DO UPDATE SET revision=excluded.revision,floor_key=excluded.floor_key,payload=excluded.payload,
                deleted=excluded.deleted,updated_at=excluded.updated_at''', params)
            db.execute('INSERT INTO revisions(kind,annotation_id,revision,operation,payload,deleted,updated_at) VALUES(?,?,?,?,?,?,?)',
                       (kind, aid, revision, operation, encoded(data), deleted, now))
            saved = {'kind': kind, 'annotation_id': aid, 'revision': revision, 'deleted': bool(deleted), 'data': data, 'updated_at': now}
        # Persistence success means the transaction above committed. Export failure must not imply rollback.
        warnings = []
        try:
            self.export_snapshot()
            self.backup(daily=True)
        except (OSError, sqlite3.Error) as exc:
            warnings.append(f'Annotation committed, but snapshot/backup needs retry: {exc}')
        return {'saved': saved, 'warnings': warnings}

    def history(self, kind, aid):
        with self.connect() as db:
            object_ids = self.identities(db)
            return [{**self.record(r, object_ids), 'operation': r['operation']} for r in db.execute(
                'SELECT * FROM revisions WHERE kind=? AND annotation_id=? ORDER BY revision DESC', (kind, aid))]

    def export_snapshot(self):
        target = self.path.parent / 'latest-export.json'
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            content = self._snapshot(db, history=True)
            temp = target.with_name(target.name + '.' + uuid.uuid4().hex + '.tmp')
            try:
                temp.write_text(json.dumps(content, indent=2, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8')
                temp.replace(target)
            finally:
                temp.unlink(missing_ok=True)
        return content

    def backup(self, daily=False):
        directory = self.path.parent / 'backups'
        directory.mkdir(exist_ok=True)
        day = datetime.now(REVIEW_TIMEZONE).strftime('%Y%m%d')
        if daily and any(directory.glob(f'daily-{day}-*.sqlite3')):
            return None
        name = ('daily-' if daily else 'manual-') + datetime.now(REVIEW_TIMEZONE).strftime('%Y%m%d-%H%M%S-%f-AEST') + '-' + uuid.uuid4().hex[:6] + '.sqlite3'
        destination = directory / name
        with self.connect() as source, closing(sqlite3.connect(destination)) as target:
            source.backup(target)
            if target.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
                raise sqlite3.DatabaseError('Backup verification failed')
        try:
            return destination.relative_to(self.root).as_posix()
        except ValueError:
            return str(destination)
