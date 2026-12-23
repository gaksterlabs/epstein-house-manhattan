"""Render saved review records into a portable, read-only HTML catalog."""
import base64
from datetime import datetime, timezone
from html import escape
import io
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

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


def catalog_floors(root):
    manifest = read_json(root / OUTPUT / 'manifest.json')
    floors = []
    for floor in manifest['floors']:
        index = safe(root, f"{OUTPUT}/{floor['key']}/rooms.json")
        floors.append({**floor, 'entities': read_json(index)['entities'] if index.exists() else []})
    return floors


def build_catalog(root, annotation_store, covering_store, name_store, photo_store):
    """Called under the review server mutation lock; never changes authored data."""
    floors = catalog_floors(root)
    for floor in floors:
        key = floor['key']
        for label, directory in [('boundaries', '_room-boundaries'), ('corrections', '_room-corrections')]:
            path = safe(root, f'house-plan/{directory}/{key}.json')
            if path.exists():
                floor[label] = read_json(path)
    evidence_path = root / 'house-plan/_room-evidence/features.json'
    evidence = read_json(evidence_path) if evidence_path.exists() else {}
    evidence['saved_scan_registrations'] = [read_json(p) for p in sorted(
        (root / 'house-plan/_room-evidence/scan-registrations').glob('*.json'))]
    return render_catalog(root, annotation_store.snapshot(history=True), floors,
                          covering_store.snapshot(), name_store.snapshot(),
                          {**photo_store.snapshot(), 'authored_overrides': photo_store.read()},
                          covering_store.asset_path, evidence)


def build_auction_catalog(root, annotation_store, name_store):
    """Read current saved objects and load only the reference images used in the export."""
    return render_auction_catalog(annotation_store.snapshot()['furnishings'], catalog_floors(root),
                                  name_store.snapshot().get('names', {}), annotation_store.reference_image)


def image_data_uri(data, media):
    if media not in {'image/png', 'image/jpeg', 'image/webp'}:
        raise ValueError('Unsupported catalog image format')
    data, media = catalog_image(data, media)
    return f'data:{media};base64,' + base64.b64encode(data).decode('ascii')


def image_figure(key, caption, assets, warnings):
    if key not in assets:
        message = 'Image unavailable: ' + caption
        if message not in warnings:
            warnings.append(message)
        return '<p class="missing">' + escape(message) + '</p>'
    return (f'<figure><button class="image" type="button" data-asset="{escape(key, quote=True)}" '
            f'aria-label="Enlarge {escape(caption, quote=True)}"><img loading="lazy" '
            f'data-asset="{escape(key, quote=True)}" alt="{escape(caption, quote=True)}"></button>'
            f'<figcaption>{escape(caption)}</figcaption></figure>')


def link_https_urls(value):
    parts, end = [], 0
    opening = {')': '(', ']': '[', '}': '{'}
    for match in re.finditer(r"""(?<![\w/])https://[^\s<>"'\\]+""", value, re.IGNORECASE):
        url = match[0].rstrip('.,;:!?')
        while url[-1] in opening and url.count(url[-1]) > url.count(opening[url[-1]]):
            url = url[:-1].rstrip('.,;:!?')
        try:
            if not urlsplit(url).hostname:
                continue
        except ValueError:
            continue
        parts.append(escape(value[end:match.start()]))
        safe_url = escape(url, quote=True)
        parts.append(f'<a href="{safe_url}">{safe_url}</a>')
        end = match.start() + len(url)
    parts.append(escape(value[end:]))
    return ''.join(parts)


def cells(values, *, render_text=escape):
    return ''.join('<td>' + render_text(str(v if v is not None else '')) + '</td>' for v in values)


def catalog_table(headers, rows, table_id):
    return (f'<div class="scroll"><table id="{table_id}"><thead><tr>' +
            ''.join('<th scope="col">' + escape(h) + '</th>' for h in headers) +
            '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table></div>')


def natural_order(value):
    return tuple(int(part) if i % 2 else part for i, part in enumerate(re.split(r'([0-9]+)', value.casefold())))


def render_auction_catalog(records, floors, names, reference_image):
    floor_by_key = {floor['key']: (i, floor) for i, floor in enumerate(floors)}
    objects = []
    for record in records:
        data = record['data']
        auction_ref = (data.get('auction_ref') or '').strip()
        if record['deleted'] or not auction_ref:
            continue
        floor_position, floor = floor_by_key.get(data['floor_key'], (len(floors), {}))
        floor_name = floor.get('floor_id', data['floor_key'])
        room = room_label(data, floor, names)
        order = (floor_position, natural_order(floor_name), natural_order(room),
                 natural_order(auction_ref), object_order(record))
        objects.append((order, record, floor_name, room, auction_ref))
    objects.sort(key=lambda item: item[0])

    assets, warnings, rows = {}, [], []
    for _, record, floor_name, room, auction_ref in objects:
        data = record['data']
        identity = data.get('object_id') or record['annotation_id']
        efta = set()
        for photo_id in data.get('photo_ids', []):
            match = re.match(r'^EFTA([0-9]+)(?:-|$)', photo_id, re.IGNORECASE)
            if match:
                efta.add(int(match[1]))
        image = 'No reference image.'
        if image_id := data.get('reference_image_id'):
            key = 'reference:' + image_id
            if key not in assets:
                try:
                    assets[key] = image_data_uri(*reference_image(image_id))
                except (OSError, ValueError):
                    pass
            image = image_figure(key, identity + ' reference', assets, warnings)
        values = [floor_name, room, auction_ref, data.get('label') or 'Unnamed object', data.get('notes', ''),
                  identity, '; '.join(map(str, sorted(efta)))]
        rows.append('<tr>' + cells(values, render_text=link_https_urls) +
                    f'<td>{image}</td></tr>')
    headers = ['Floor', 'Room', 'Auction Ref', 'Object Name', 'Object Notes', 'Object ID', 'EFTA', 'Object Image']
    sections = '<section>' + catalog_table(headers, rows, 'auction-catalog')
    if not rows:
        sections += '<p>No saved objects have an auction reference.</p>'
    sections += '</section>'
    return catalog_page('Auction catalog', 'Saved objects with an auction reference across all floors. '
                        'Sorted by Floor, Room and Auction Ref. Select an object image to enlarge it.',
                        len(rows), sections, assets, warnings)


def render_catalog(root, editor, floors, coverings, room_names, photos, covering_path, evidence=None):
    assets, warnings = {}, []
    photo_by_id = {p['image_id']: p for p in photos['photographs']}
    floor_by_key = {f['key']: f for f in floors}

    def add_asset(key, data, media):
        assets[key] = image_data_uri(data, media)

    for key, image in editor.get('reference_images', {}).items():
        add_asset('reference:' + key, base64.b64decode(image['image_base64'], validate=True), image['media_type'])

    def figure(key, caption):
        return image_figure(key, caption, assets, warnings)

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

    def table(headers, rows, table_id=''):
        return catalog_table(headers, rows, table_id) if rows else '<p>No saved items.</p>'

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
    return catalog_page('Saved review catalog', 'Saved items across all floors. Browser drafts are excluded. '
                        'Associated image viewing copies are embedded for offline viewing (up to 1600 pixels); '
                        'select an image to enlarge. Original source files remain separate.',
                        len(objects), sections, assets, warnings,
                        '<a href="#objects">Objects</a><a href="#cameras">Cameras</a><a href="#markups">Annotations</a>'
                        '<a href="#coverings">Floor coverings</a><a href="#saved-data">Saved data and history</a>')


def catalog_page(title, summary, count, sections, assets, warnings, links=''):
    warning_html = ('<aside><h2>Export warnings</h2><ul>' + ''.join('<li>' + escape(w) + '</li>' for w in warnings) + '</ul></aside>') if warnings else ''
    template = Path(__file__).with_name('review-catalog.html').read_text(encoding='utf-8')
    replacements = {'VERSION': escape(APP_VERSION), 'CREATED': datetime.now(timezone.utc).isoformat(timespec='seconds'),
                    'TITLE': escape(title), 'SUMMARY': escape(summary), 'LINKS': links,
                    'COUNT': str(count), 'WARNINGS': warning_html, 'SECTIONS': sections,
                    'ASSETS': json.dumps(assets, ensure_ascii=True).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')}
    # Substitute once so authored text containing template tokens stays literal.
    return re.sub(r'@@([A-Z]+)@@', lambda m: replacements[m[1]], template).encode('utf-8')
