"""Portable, authored floor-covering references; never mutate plans or room geometry."""
import base64
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import tempfile
import warnings

from PIL import Image, ImageOps

from review_annotations import AnnotationConflict


DIRECTORY = 'house-plan/_floor-coverings'
VERSION = '1.2.0'
MAX_IMAGE_BYTES = 16 * 1024 * 1024
DEFAULT_SETTINGS = {'image_fit': 'stretch', 'tile_scale': 1, 'rotation_deg': 0, 'opacity': 1, 'offset_x_px': 0, 'offset_y_px': 0}
FORMATS = {'PNG': ('png', 'image/png'), 'JPEG': ('jpg', 'image/jpeg'), 'WEBP': ('webp', 'image/webp')}


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.covering-', delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


class FloorCoveringStore:
    def __init__(self, root, directory=None):
        self.root = Path(root).resolve()
        self.directory = Path(directory).resolve() if directory else self.root / DIRECTORY
        self.path = self.directory / 'floor-coverings.json'

    def snapshot(self):
        if not self.path.exists():
            return {'schema_version': VERSION, 'assets': {}, 'assignments': {}, 'areas': {}}
        data = json.loads(self.path.read_text(encoding='utf-8'))
        if data.get('schema_version') not in {'1.0.0', '1.1.0', VERSION} or not isinstance(data.get('assets'), dict) or not isinstance(data.get('assignments'), dict) or not isinstance(data.get('areas', {}), dict):
            raise ValueError('Unsupported floor-covering data; existing files were not changed')
        return data

    def commit(self, data):
        data['schema_version'] = VERSION
        data.setdefault('areas', {})
        atomic_write(self.path, (json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + '\n').encode('utf-8'))

    def asset_path(self, name):
        if not re.fullmatch(r'[a-f0-9]{64}\.(png|jpg|webp)', name):
            raise ValueError('Invalid floor-covering asset path')
        path = (self.directory / 'images' / name).resolve()
        if not path.is_relative_to(self.directory.resolve()):
            raise ValueError('Floor-covering asset escapes its directory')
        return path

    def import_image(self, body):
        encoded = body.get('image_base64')
        if not isinstance(encoded, str) or len(encoded) > (MAX_IMAGE_BYTES + 2) // 3 * 4:
            raise ValueError('Choose a PNG, JPEG or WebP image up to 16 MiB')
        try:
            original = base64.b64decode(encoded, validate=True)
        except ValueError as exc:
            raise ValueError('Invalid image encoding') from exc
        if not original or len(original) > MAX_IMAGE_BYTES:
            raise ValueError('Choose an image up to 16 MiB')
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(original)) as image:
                if image.format not in FORMATS or getattr(image, 'n_frames', 1) != 1:
                    raise ValueError('Choose a still PNG, JPEG or WebP image')
                extension, media_type = FORMATS[image.format]
                image.load()  # Reject incomplete images, and validate before any file is written.
                width, height = ImageOps.exif_transpose(image).size
        asset_id = hashlib.sha256(original).hexdigest()
        name = f'{asset_id}.{extension}'
        asset = {'sha256': asset_id, 'path': f'{DIRECTORY}/images/{name}',
                 'width_px': width, 'height_px': height, 'media_type': media_type}
        data = self.snapshot()
        target = self.asset_path(name)
        if target.exists():
            if target.read_bytes() != original:
                raise ValueError('Existing asset does not match its checksum; it was not replaced')
        else:
            atomic_write(target, original)  # Keep supplied bytes, including metadata, unchanged.
        data['assets'][asset_id] = asset
        self.commit(data)
        return {'asset_id': asset_id, 'asset': asset}

    def room_frame(self, floor_key, space_id, expected_hash):
        floors = json.loads((self.root / 'house-plan/_spatial-reference/floors.json').read_text(encoding='utf-8'))['floors']
        floor = next((f for f in floors if f['key'] == floor_key), None)
        if not floor or not floor.get('svg_to_source'):
            raise ValueError('Choose a registered floor')
        from room_boundaries import physical_space_ids
        if space_id not in physical_space_ids(self.root, floor_key):
            raise ValueError('Choose an existing physical space on this floor')
        trace = (self.root / floor['trace_image']).resolve()
        if not trace.is_relative_to(self.root):
            raise ValueError('Reference image escapes project root')
        checksum = hashlib.sha256(trace.read_bytes()).hexdigest()
        if checksum != expected_hash:
            raise AnnotationConflict('Reference image changed. Reload before saving the floor covering.')
        with Image.open(trace) as image:
            dimensions = list(image.size)
        return {'trace_image': floor['trace_image'], 'trace_sha256': checksum,
                'dimensions_px': dimensions, 'coordinate_frame': 'native_trace_pixels'}

    def write(self, body, operation='save'):
        data = self.snapshot()
        floor_key, space_id = body.get('floor_key'), body.get('space_id')
        frame = self.room_frame(floor_key, space_id, body.get('frame_sha256'))
        key = f'{floor_key}/{space_id}'
        area_id = body.get('area_id')
        if area_id is not None and (not isinstance(area_id, str) or not re.fullmatch(r'AREA-[A-F0-9]{32}', area_id)):
            raise ValueError('Invalid flooring area identifier')
        records = data.setdefault('areas', {}) if area_id else data['assignments']
        if area_id: key = area_id
        previous = records.get(key)
        if area_id and previous and (previous['floor_key'], previous['space_id']) != (floor_key, space_id):
            raise ValueError('A flooring area must keep its original parent room and floor')
        revision = previous['revision'] if previous else 0
        expected = body.get('expected_revision')
        if type(expected) is not int or expected != revision:
            raise AnnotationConflict('Floor covering changed in another tab. Reload saved coverings before retrying; your draft is retained.')
        asset_id, settings, provenance = None, dict(DEFAULT_SETTINGS), {}
        if operation == 'save':
            asset_id = body.get('asset_id')
            asset = data['assets'].get(asset_id)
            if not (area_id and asset_id is None) and (not asset or not self.asset_path(Path(asset['path']).name).is_file()):
                raise ValueError('Import an image or select an existing texture asset')
            supplied = body.get('settings', {})
            if not isinstance(supplied, dict):
                raise ValueError('Invalid texture settings')
            image_fit = supplied.get('image_fit', previous.get('settings', {}).get('image_fit', 'tile') if previous else DEFAULT_SETTINGS['image_fit'])
            if not isinstance(image_fit, str) or image_fit not in {'tile', 'stretch'}:
                raise ValueError('Invalid image_fit')
            settings['image_fit'] = image_fit
            limits = {'tile_scale': (.02, 20), 'rotation_deg': (-360, 360), 'opacity': (0, 1),
                      'offset_x_px': (-100000, 100000), 'offset_y_px': (-100000, 100000)}
            for name, (low, high) in limits.items():
                value = supplied.get(name, DEFAULT_SETTINGS[name])
                if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value) or not low <= value <= high:
                    raise ValueError(f'Invalid {name}')
                settings[name] = value
            supplied = body.get('provenance', {})
            if not isinstance(supplied, dict):
                raise ValueError('Invalid provenance')
            for name, limit in [('efta_id', 200), ('source_filename', 500), ('notes', 4000)]:
                value = supplied.get(name, '')
                if not isinstance(value, str) or len(value) > limit:
                    raise ValueError(f'Invalid {name}')
                provenance[name] = value
            provenance['confidence'] = supplied.get('confidence', 'speculative')
            if provenance['confidence'] not in {'confirmed', 'probable', 'speculative'}:
                raise ValueError('Invalid identification confidence')
        elif operation != 'remove':
            raise ValueError('Unknown floor-covering operation')
        record = {'floor_key': floor_key, 'space_id': space_id, 'frame': frame, 'asset_id': asset_id,
                  'settings': settings, 'provenance': provenance, 'method': 'approximate_source_image_reference'}
        if area_id:
            if operation == 'remove' and not previous:
                raise ValueError('Choose an existing flooring area to remove')
            label = body.get('label', previous.get('label') if previous else '')
            if not isinstance(label, str) or not 1 <= len(label.strip()) <= 100:
                raise ValueError('Name the flooring area (up to 100 characters)')
            rectangle = body.get('rect_px', previous.get('rect_px') if previous else None)
            if not isinstance(rectangle, dict): raise ValueError('Invalid flooring area rectangle')
            bounds = {}
            for name in ['x', 'y', 'width', 'height']:
                value = rectangle.get(name)
                low = 2 if name in {'width', 'height'} else -100000
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= 100000:
                    raise ValueError(f'Invalid flooring area {name}')
                bounds[name] = value
            record.update(area_id=area_id, label=label.strip(), rect_px=bounds, deleted=operation == 'remove')
        if previous and all(previous.get(k) == v for k, v in record.items()):
            return {'saved': previous}
        record['revision'] = revision + 1
        records[key] = record
        self.commit(data)
        return {'saved': record}
