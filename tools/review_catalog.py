"""Render saved review records into a portable, read-only HTML catalog."""
import base64
from datetime import datetime, timezone
from html import escape
import io
import json
from pathlib import Path
import re

from shapely.geometry import Point, shape
from PIL import Image, ImageOps

from rooms import APP_VERSION, OUTPUT, read_json, safe


def catalog_image(data, media):
    """Bound viewing copies while leaving source files and small originals intact."""
    with Image.open(io.BytesIO(data)) as source:
        image = ImageOps.exif_transpose(source)
        resized = max(image.size) > 1600
        image.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
        output = io.BytesIO()
        if image.mode in {'RGBA', 'LA'} or 'transparency' in image.info:
            image.convert('RGBA').save(output, 'PNG')
            converted_media = 'image/png'
        else:
            image.convert('RGB').save(output, 'JPEG', quality=82, optimize=True)
            converted_media = 'image/jpeg'
        if resized or output.tell() < len(data):
            return output.getvalue(), converted_media
    return data, media


def object_order(record):
    identity = record['data'].get('object_id', '')
    match = re.fullmatch(r'Object_(\d+)', identity)
    return (int(match[1]) if match else float('inf'), record['annotation_id'])


def room_label(data, floor, names):
    if not floor or data.get('frame', {}).get('trace_sha256', data.get('frame_sha256')) != floor.get('trace_sha256'):
        return 'Reference changed — room unresolved'
    points = data.get('points_px', [])
    if not points:
        return 'Outside mapped rooms'
    center = Point(*(sum(p[i] for p in points) / len(points) for i in (0, 1)))
    labels = []
    for entity in floor.get('entities', []):
        if entity['entity_type'] != 'physical_space' or not shape(entity['geometry_px']).buffer(.01).covers(center):
            continue
        key = entity.get('logical_room_id') or entity['entity_id']
        name = (names.get(entity['entity_id'], {}).get('name', '').strip() or
                names.get(key, {}).get('name', '').strip())
        label = key + (' · ' + name if name else '')
        if label not in labels:
            labels.append(label)
    return '; '.join(labels) or 'Outside mapped rooms'


def build_catalog(root, annotation_store, covering_store, name_store, photo_store):
    """Called under the review server mutation lock; never changes authored data."""
    manifest = read_json(root / OUTPUT / 'manifest.json')
    floors = []
    for floor in manifest['floors']:
        key = floor['key']
        index = safe(root, f'{OUTPUT}/{key}/rooms.json')
        authored = {}
        for label, directory in [('boundaries', '_room-boundaries'), ('corrections', '_room-corrections')]:
            path = safe(root, f'house-plan/{directory}/{key}.json')
            if path.exists():
                authored[label] = read_json(path)
        floors.append({**floor, 'entities': read_json(index)['entities'] if index.exists() else [], **authored})
    evidence_path = root / 'house-plan/_room-evidence/features.json'
    evidence = read_json(evidence_path) if evidence_path.exists() else {}
    evidence['saved_scan_registrations'] = [read_json(p) for p in sorted(
        (root / 'house-plan/_room-evidence/scan-registrations').glob('*.json'))]
    return render_catalog(root, annotation_store.snapshot(history=True), floors,
                          covering_store.snapshot(), name_store.snapshot(),
                          {**photo_store.snapshot(), 'authored_overrides': photo_store.read()},
                          covering_store.asset_path, evidence)


def render_catalog(root, editor, floors, coverings, room_names, photos, covering_path, evidence=None):
    assets, warnings = {}, []
    photo_by_id = {p['image_id']: p for p in photos['photographs']}
    floor_by_key = {f['key']: f for f in floors}

    def warn(message):
        if message not in warnings:
            warnings.append(message)

    def add_asset(key, data, media):
        if media not in {'image/png', 'image/jpeg', 'image/webp'}:
            raise ValueError('Unsupported catalog image format')
        data, media = catalog_image(data, media)
        assets[key] = f'data:{media};base64,' + base64.b64encode(data).decode('ascii')

    for key, image in editor.get('reference_images', {}).items():
        add_asset('reference:' + key, base64.b64decode(image['image_base64'], validate=True), image['media_type'])

    def figure(key, caption):
        if key not in assets:
            message = 'Image unavailable: ' + caption
            warn(message)
            return '<p class="missing">' + escape(message) + '</p>'
        return (f'<figure><button class="image" type="button" data-asset="{escape(key, quote=True)}" '
                f'aria-label="Enlarge {escape(caption, quote=True)}"><img loading="lazy" '
                f'data-asset="{escape(key, quote=True)}" alt="{escape(caption, quote=True)}"></button>'
                f'<figcaption>{escape(caption)}</figcaption></figure>')

    def photo_image(image_id):
        key = 'photo:' + image_id
        if key not in assets:
            photo = photo_by_id.get(image_id)
            try:
                path = safe(root, photo['source_path']) if photo else None
                if path is not None:
                    media = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp'}[path.suffix.lower()]
                    add_asset(key, path.read_bytes(), media)
            except (OSError, ValueError, KeyError):
                pass
        return figure(key, image_id)

    def details(value, title='Saved record'):
        return f'<details><summary>{escape(title)}</summary><pre>{escape(json.dumps(value, ensure_ascii=False, indent=2))}</pre></details>'

    def cells(values):
        return ''.join('<td>' + escape(str(v if v is not None else '')) + '</td>' for v in values)

    def table(headers, rows, table_id=''):
        return (f'<div class="scroll"><table id="{table_id}"><thead><tr>' +
                ''.join('<th scope="col">' + escape(h) + '</th>' for h in headers) +
                '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table></div>') if rows else '<p>No saved items.</p>'

    object_rows = []
    objects = sorted((r for r in editor['furnishings'] if not r['deleted']), key=object_order)
    for record in objects:
        data = record['data']
        floor = floor_by_key.get(data['floor_key'])
        identity = data.get('object_id') or record['annotation_id']
        reference = figure('reference:' + data['reference_image_id'], identity + ' reference') if data.get('reference_image_id') else '<p>No reference image.</p>'
        linked = ''.join(photo_image(p) for p in dict.fromkeys(data.get('photo_ids', []))) or 'No linked photographs.'
        object_rows.append('<tr>' + cells([identity, data.get('label', 'Unnamed object'),
            floor.get('floor_id', data['floor_key']) if floor else data['floor_key'],
            room_label(data, floor, room_names.get('names', {})), data.get('shape_type', ''), data.get('notes', '')]) +
            f'<td>{reference}</td><td>{linked}</td><td>{details(record)}</td></tr>')

    camera_rows = []
    for r in editor['cameras']:
        if r['deleted']:
            continue
        d = r['data']
        camera_rows.append('<tr>' + cells([r['annotation_id'], d['floor_key'], d.get('camera_space_id'), d.get('notes', '')]) +
                           '<td>' + photo_image(r['annotation_id']) + '</td><td>' + details(r) + '</td></tr>')
    markup_rows = ['<tr>' + cells([r['annotation_id'], r['data']['floor_key'], r['data'].get('shape_type'),
                    r['data'].get('text'), r['data'].get('notes'), '; '.join(r['data'].get('efta_refs', []))]) +
                    '<td>' + details(r) + '</td></tr>' for r in editor.get('markups', []) if not r['deleted']]
    covering_rows = []
    for group in ('assignments', 'areas'):
        for key, record in coverings.get(group, {}).items():
            if record.get('deleted'):
                continue
            asset_id = record.get('asset_id')
            preview = 'No sample image.'
            if asset_id:
                asset_key = 'covering:' + asset_id
                asset = coverings.get('assets', {}).get(asset_id)
                if asset and asset_key not in assets:
                    try:
                        add_asset(asset_key, covering_path(Path(asset['path']).name).read_bytes(), asset['media_type'])
                    except (OSError, ValueError):
                        pass
                preview = figure(asset_key, key + ' sample')
            covering_rows.append('<tr>' + cells([key, record.get('floor_key'), record.get('space_id'), group]) +
                                 '<td>' + preview + '</td><td>' + details(record) + '</td></tr>')

    sections = '<section id="objects"><h2>Objects</h2><p>All floors · ascending numeric object ID. Room membership is estimated from the footprint centre.</p>'
    sections += table(['Object ID', 'Object name', 'Floor', 'Estimated room', 'Type', 'Notes', 'Reference image', 'Linked photographs / EFTA', 'Record'], object_rows, 'object-catalog') + '</section>'
    sections += '<section id="cameras"><h2>Saved cameras</h2>' + table(['Photo ID', 'Floor', 'Camera room', 'Notes', 'Photograph', 'Record'], camera_rows) + '</section>'
    sections += '<section id="markups"><h2>Plan annotations</h2>' + table(['ID', 'Floor', 'Type', 'Text', 'Notes', 'EFTA references', 'Record'], markup_rows) + '</section>'
    sections += '<section id="coverings"><h2>Floor coverings</h2>' + table(['ID', 'Floor', 'Room', 'Kind', 'Sample', 'Record'], covering_rows) + '</section>'
    sections += '<section id="saved-data"><h2>Related saved data and history</h2>'
    sections += details(room_names, 'Room names') + details(floors, 'Rooms, boundaries and corrections')
    sections += details(photos, 'Photograph associations, collections and authored overrides')
    sections += details(evidence or {}, 'Saved architectural evidence and scan registrations')
    # Image bytes occur once in the asset payload; keep the remaining export fields intact.
    metadata = {k: v for k, v in editor.items() if k != 'reference_images'}
    metadata['reference_images'] = {k: {field: value for field, value in image.items() if field != 'image_base64'}
                                    for k, image in editor.get('reference_images', {}).items()}
    sections += details(metadata, 'Annotation revisions, deleted records and photo relevance') + details(coverings, 'Complete floor-covering records') + '</section>'
    warning_html = ('<aside><h2>Export warnings</h2><ul>' + ''.join('<li>' + escape(w) + '</li>' for w in warnings) + '</ul></aside>') if warnings else ''
    template = Path(__file__).with_name('review-catalog.html').read_text(encoding='utf-8')
    replacements = {'VERSION': escape(APP_VERSION), 'CREATED': datetime.now(timezone.utc).isoformat(timespec='seconds'),
                    'COUNT': str(len(objects)), 'WARNINGS': warning_html, 'SECTIONS': sections,
                    'ASSETS': json.dumps(assets, ensure_ascii=True).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')}
    # Substitute once so authored text containing template tokens stays literal.
    return re.sub(r'@@([A-Z]+)@@', lambda m: replacements[m[1]], template).encode('utf-8')
