"""Floor-covering assets/configuration use disposable projects and a loopback server."""
import base64
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from PIL import Image
from jsonschema import validate

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / 'tools'))
from floor_coverings import FloorCoveringStore, DIRECTORY, DEFAULT_SETTINGS
from review_annotations import AnnotationConflict
from room_review import handler, ReviewHTTPServer


class FloorCoveringTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        spatial = self.root / 'house-plan/_spatial-reference'; spatial.mkdir(parents=True)
        self.trace = self.root / 'house-plan/trace.jpg'
        Image.new('RGB', (200, 120), 'white').save(self.trace)
        self.checksum = hashlib.sha256(self.trace.read_bytes()).hexdigest()
        self.floors = []
        for key, space_id in [('floor1', 'F1-A-01'), ('floor2', 'F2-J-01')]:
            self.floors.append({'key': key, 'trace_image': 'house-plan/trace.jpg', 'svg_to_source': [1, 0, 0, 1, 0, 0]})
            (spatial / f'{key}-spaces.json').write_text(json.dumps({'spaces': [{'space_id': space_id}]}))
        (spatial / 'floors.json').write_text(json.dumps({'floors': self.floors}))
        self.originals = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        self.store = FloorCoveringStore(self.root)
        stream = io.BytesIO(); Image.new('RGB', (16, 10), '#a67335').save(stream, 'PNG')
        self.image = stream.getvalue()

    def upload(self, image=None):
        return self.store.import_image({'image_base64': base64.b64encode(image or self.image).decode()})

    def body(self, asset_id, revision=0, **updates):
        value = {'floor_key': 'floor1', 'space_id': 'F1-A-01', 'frame_sha256': self.checksum,
                 'asset_id': asset_id, 'expected_revision': revision, 'settings': dict(DEFAULT_SETTINGS),
                 'provenance': {'efta_id': 'EFTA00000882-000', 'source_filename': 'Original.png',
                                'notes': 'Flooring identification only', 'confidence': 'probable'}}
        value.update(updates); return value

    def test_legacy_project_is_empty_and_read_does_not_create_or_change_files(self):
        self.assertEqual(self.store.snapshot(), {'schema_version': '1.2.0', 'assets': {}, 'assignments': {}, 'areas': {}})
        self.assertFalse(self.store.path.exists())
        for path, original in self.originals.items(): self.assertEqual(path.read_bytes(), original)

    def test_original_bytes_deduplicated_and_reused_across_floors_after_restart(self):
        asset = self.upload(); self.assertEqual(self.upload(), asset)
        self.assertEqual(len(list((self.store.directory / 'images').iterdir())), 1)
        path = self.root / asset['asset']['path']
        self.assertEqual(path.read_bytes(), self.image)
        self.assertEqual(hashlib.sha256(self.image).hexdigest(), asset['asset_id'])
        body = self.body(asset['asset_id']); body['settings'].update(tile_scale=.4, rotation_deg=35, offset_x_px=-80, offset_y_px=90, opacity=.6)
        self.store.write(body)
        self.store.write(self.body(asset['asset_id'], floor_key='floor2', space_id='F2-J-01'))
        data = FloorCoveringStore(self.root).snapshot()
        self.assertEqual(len(data['assets']), 1); self.assertEqual(len(data['assignments']), 2)
        saved = data['assignments']['floor1/F1-A-01']
        self.assertEqual(saved['settings'], body['settings']); self.assertEqual(saved['provenance'], body['provenance'])
        self.assertEqual(saved['frame']['coordinate_frame'], 'native_trace_pixels')
        schema = json.loads((PROJECT / 'schemas/floor-coverings.schema.json').read_text())
        validate(data, schema)
        for path, original in self.originals.items(): self.assertEqual(path.read_bytes(), original)

    def test_replace_remove_and_stale_saves_preserve_images_and_geometry(self):
        first = self.upload()['asset_id']; self.store.write(self.body(first))
        stream = io.BytesIO(); Image.new('RGB', (7, 11), 'blue').save(stream, 'JPEG')
        second = self.upload(stream.getvalue())['asset_id']
        saved = self.store.write(self.body(second, 1))['saved']; self.assertEqual(saved['revision'], 2)
        with self.assertRaises(AnnotationConflict): self.store.write(self.body(first, 1))
        removed = self.store.write(self.body(second, 2), 'remove')['saved']
        self.assertIsNone(removed['asset_id']); self.assertEqual(removed['revision'], 3)
        self.assertEqual(len(list((self.store.directory / 'images').iterdir())), 2)
        self.assertEqual(self.store.write(self.body(first, 3))['saved']['revision'], 4)
        for path, original in self.originals.items(): self.assertEqual(path.read_bytes(), original)

    def test_invalid_images_settings_rooms_and_frames_do_not_write_assignments(self):
        for content in [b'<svg/>', b'not an image', self.image[:30]]:
            with self.assertRaises(Exception): self.upload(content)
        self.assertFalse(self.store.path.exists())
        asset_id = self.upload()['asset_id']; before = self.store.path.read_bytes()
        invalid = [dict(space_id='F2-J-01'), dict(floor_key='../../escape'), dict(space_id='F1-A'),
                   dict(frame_sha256='0' * 64), dict(asset_id='no-such-asset'), dict(expected_revision=True),
                   dict(provenance={'confidence': 'verified'})]
        invalid += [dict(settings={name: value}) for name, value in [('tile_scale', 0), ('opacity', 1.1),
                    ('offset_x_px', float('nan')), ('rotation_deg', True), ('image_fit', 'cover'), ('image_fit', None), ('image_fit', [])]]
        for updates in invalid:
            with self.subTest(updates=updates), self.assertRaises(ValueError): self.store.write({**self.body(asset_id), **updates})
            self.assertEqual(self.store.path.read_bytes(), before)
        for name in ['../../trace.jpg', 'a.png', '0' * 64 + '.svg']:
            with self.assertRaises(ValueError): self.store.asset_path(name)

    def test_exif_image_preserves_original_and_uses_oriented_dimensions(self):
        stream = io.BytesIO(); image = Image.new('RGB', (20, 10), 'red')
        exif = Image.Exif(); exif[274] = 6
        image.save(stream, 'JPEG', exif=exif)
        original = stream.getvalue(); result = self.upload(original)
        self.assertEqual((result['asset']['width_px'], result['asset']['height_px']), (10, 20))
        self.assertEqual((self.root / result['asset']['path']).read_bytes(), original)

    def test_flooring_areas_keep_parent_coverings_and_sources_intact(self):
        asset = self.upload()['asset_id']; base = self.store.write(self.body(asset))['saved']
        area = self.body(asset, area_id='AREA-'+'A'*32, label='Toilet tiles', rect_px={'x':-5,'y':10,'width':50,'height':30})
        saved = self.store.write(area)['saved']
        self.assertEqual(saved['revision'], 1)
        area['expected_revision'] = 1; area['rect_px']['width'] = 80
        area['settings']['rotation_deg'] = 45
        self.store.write(area)
        with self.assertRaises(AnnotationConflict): self.store.write(area)
        restart = FloorCoveringStore(self.root).snapshot()
        self.assertEqual(restart['assignments']['floor1/F1-A-01'], base)
        self.assertEqual(restart['areas'][area['area_id']]['rect_px']['width'], 80)
        self.assertEqual(restart['areas'][area['area_id']]['settings']['rotation_deg'], 45)
        validate(restart,json.loads((PROJECT/'schemas/floor-coverings.schema.json').read_text()))
        self.store.write({**area,'expected_revision':2}, 'remove')
        self.assertTrue(self.store.snapshot()['areas'][area['area_id']]['deleted'])
        self.assertEqual(self.store.snapshot()['assignments']['floor1/F1-A-01'], base)
        self.assertEqual(len(self.store.snapshot()['assets']), 1)
        for path, original in self.originals.items(): self.assertEqual(path.read_bytes(), original)

    def test_blank_areas_validate_rectangles_and_cannot_change_parent(self):
        area = self.body(None, area_id='AREA-'+'B'*32, label='Bathroom', rect_px={'x':10,'y':20,'width':30,'height':40})
        saved = self.store.write(area)['saved']; self.assertIsNone(saved['asset_id'])
        before = self.store.path.read_bytes()
        invalid = [{'rect_px':{'x':0,'y':0,'width':0,'height':40}},
                   {'rect_px':{'x':float('inf'),'y':0,'width':20,'height':40}},
                   {'area_id':'../escape'}, {'label':''},
                   {'floor_key':'floor2','space_id':'F2-J-01'}]
        for updates in invalid:
            with self.subTest(updates=updates), self.assertRaises(ValueError): self.store.write({**area,'expected_revision':1,**updates})
            self.assertEqual(self.store.path.read_bytes(),before)

    def test_schema_100_is_read_without_rewrite_and_preserved_when_areas_are_added(self):
        asset = self.upload()['asset_id']; self.store.write(self.body(asset))
        legacy = self.store.snapshot(); legacy['schema_version']='1.0.0'; del legacy['areas']
        self.store.path.write_text(json.dumps(legacy)); before=self.store.path.read_bytes()
        self.assertEqual(FloorCoveringStore(self.root).snapshot(), legacy)
        self.assertEqual(self.store.path.read_bytes(), before)
        area = self.body(asset, area_id='AREA-'+'C'*32, label='Tile patch', rect_px={'x':10,'y':20,'width':30,'height':40})
        self.store.write(area)
        current=self.store.snapshot()
        self.assertEqual(current['schema_version'],'1.2.0')
        self.assertEqual(current['assignments'],legacy['assignments'])
        self.assertEqual(current['assets'],legacy['assets'])

    def test_new_coverings_default_to_stretch_and_legacy_settings_keep_tile(self):
        asset = self.upload()['asset_id']
        body = self.body(asset); del body['settings']['image_fit']
        self.assertEqual(self.store.write(body)['saved']['settings']['image_fit'], 'stretch')
        legacy = self.store.snapshot(); legacy['schema_version'] = '1.1.0'
        del legacy['assignments']['floor1/F1-A-01']['settings']['image_fit']
        self.store.path.write_text(json.dumps(legacy)); before = self.store.path.read_bytes()
        self.assertEqual(FloorCoveringStore(self.root).snapshot(), legacy)
        self.assertEqual(self.store.path.read_bytes(), before)
        body['expected_revision'] = 1
        saved = self.store.write(body)['saved']
        self.assertEqual(saved['settings']['image_fit'], 'tile', 'legacy saves preserve tiling when fit is omitted')
        body['expected_revision'] = saved['revision']; body['settings']['image_fit'] = 'stretch'
        self.store.write(body)
        area = self.body(asset, area_id='AREA-'+'D'*32, label='Stretch sample',
                         rect_px={'x':10,'y':20,'width':80,'height':30})
        del area['settings']['image_fit']; self.store.write(area)
        restart = FloorCoveringStore(self.root).snapshot()
        self.assertEqual(restart['schema_version'], '1.2.0')
        self.assertEqual(restart['assignments']['floor1/F1-A-01']['settings']['image_fit'], 'stretch')
        self.assertEqual(restart['areas'][area['area_id']]['settings']['image_fit'], 'stretch')
        body['expected_revision'] = restart['assignments']['floor1/F1-A-01']['revision']
        del body['settings']['image_fit']
        self.assertEqual(self.store.write(body)['saved']['settings']['image_fit'], 'stretch', 'omitting fit preserves a saved stretch choice')
        validate(restart, json.loads((PROJECT/'schemas/floor-coverings.schema.json').read_text()))
        for path, original in self.originals.items(): self.assertEqual(path.read_bytes(), original)

    def test_unknown_schema_and_corrupt_asset_are_never_overwritten(self):
        asset = self.upload(); path = self.root / asset['asset']['path']; path.write_bytes(b'corrupt')
        with self.assertRaisesRegex(ValueError, 'checksum'): self.upload()
        self.assertEqual(path.read_bytes(), b'corrupt')
        self.store.path.write_text('{"schema_version":"9.0.0"}')
        before = self.store.path.read_bytes()
        with self.assertRaisesRegex(ValueError, 'Unsupported'): self.store.snapshot()
        self.assertEqual(self.store.path.read_bytes(), before)

    def test_http_import_save_assets_conflicts_origin_and_isolated_directory(self):
        isolated = self.root / 'test-coverings'
        server = ThreadingHTTPServer(('127.0.0.1', 0), handler(self.root, 'token', 0, floor_coverings_dir=isolated))
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        origin = f'http://127.0.0.1:{server.server_port}'
        def post(route, body, **extra):
            headers = {'Origin': origin, 'X-Review-Token': 'token', 'Content-Type': 'application/json', **extra}
            with urlopen(Request(origin + '/api/floor-coverings/' + route, data=json.dumps(body).encode(), headers=headers)) as response:
                return json.load(response)
        body = {'image_base64': base64.b64encode(self.image).decode()}
        with self.assertRaises(HTTPError) as rejected: post('import', body, Origin='https://example.com')
        self.assertEqual(rejected.exception.code, 403)
        asset = post('import', body)
        self.assertTrue((isolated / 'images' / Path(asset['asset']['path']).name).exists())
        self.assertFalse((self.root / DIRECTORY).exists())
        with urlopen(origin + '/api/floor-coverings/assets/' + Path(asset['asset']['path']).name) as response:
            self.assertEqual(response.headers['Content-Type'], 'image/png'); self.assertEqual(response.read(), self.image)
        request = self.body(asset['asset_id'])
        def save(_):
            try: post('save', request); return 200
            except HTTPError as exc: return exc.code
        with ThreadPoolExecutor(max_workers=2) as pool: self.assertEqual(sorted(pool.map(save, [1, 2])), [200, 409])
        with urlopen(origin + '/api/floor-coverings') as response:
            self.assertEqual(json.load(response), FloorCoveringStore(self.root, isolated).snapshot())
        for route in ['assets/../../trace.jpg', 'assets/' + '0' * 64 + '.svg']:
            with self.assertRaises(HTTPError): urlopen(origin + '/api/floor-coverings/' + route)

    def test_review_port_is_exclusive_and_editor_scripts_are_not_cached(self):
        tools = self.root / 'tools'; tools.mkdir()
        (tools / 'floor-coverings.js').write_bytes((PROJECT / 'tools/floor-coverings.js').read_bytes())
        server = ReviewHTTPServer(('127.0.0.1', 0), handler(self.root, 'token', 0))
        self.addCleanup(server.server_close)
        with self.assertRaises(OSError):
            with ReviewHTTPServer(server.server_address, handler(self.root, 'token', 0)): pass
        # Also block legacy HTTPServer instances that explicitly enable SO_REUSEADDR.
        with self.assertRaises(OSError):
            with ThreadingHTTPServer(server.server_address, handler(self.root, 'token', 0)): pass
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        self.addCleanup(server.shutdown)
        with urlopen(f'http://127.0.0.1:{server.server_port}/tools/floor-coverings.js') as response:
            self.assertEqual(response.headers['Cache-Control'], 'no-store')
            self.assertIn(b'function initializeFloorCoverings', response.read())


if __name__ == '__main__': unittest.main()
