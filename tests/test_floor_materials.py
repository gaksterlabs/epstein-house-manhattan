"""Plan-view floor materials: rendering, catalogue integrity and 3D placement."""
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image
from shapely.geometry import box

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / 'tools'))
import floor_materials as fm


def sha(data):
    return hashlib.sha256(data).hexdigest()


class TextureTests(unittest.TestCase):
    def setUp(self):
        self.catalog = json.loads((PROJECT / fm.MATERIALS).read_text(encoding='utf-8'))
        self.exterior = json.loads((PROJECT / fm.EXTERIOR).read_text(encoding='utf-8'))

    def test_every_pattern_renders_deterministically_at_the_requested_size(self):
        seen = set()
        for catalog in (self.catalog, self.exterior):
            for material_id, material in catalog['materials'].items():
                if material['pattern'] in seen:
                    continue
                seen.add(material['pattern'])
                first, second = fm.render(material_id, material, 64), fm.render(material_id, material, 64)
                self.assertEqual(first.size, (64, 64))
                self.assertEqual(first.tobytes(), second.tobytes(), material['pattern'])
        self.assertEqual(seen, set(fm.PATTERNS), 'Every pattern function is used and covered')

    def test_tiles_join_without_a_seam(self):
        # The step across the wrapped edge must look like any other step inside the tile.
        for material_id in ('carpet-plush-amber', 'concrete-light', 'stone-verde-olive', 'carpet-keyfret-pearl'):
            image = np.asarray(fm.render(material_id, self.catalog['materials'][material_id], 128), dtype=float)
            for axis in (0, 1):
                steps = np.abs(np.diff(image, axis=axis)).mean()
                seam = np.abs(np.take(image, 0, axis=axis) - np.take(image, -1, axis=axis)).mean()
                self.assertLess(seam, steps * 2.5 + 1.5, f'{material_id} axis {axis}')

    def test_recorded_textures_match_their_files(self):
        for catalog in (self.catalog, self.exterior):
            for material_id, material in catalog['materials'].items():
                data = (PROJECT / material['texture']).read_bytes()
                self.assertEqual(sha(data), material['sha256'], material_id)
                self.assertEqual(Image.open(io.BytesIO(data)).size, (catalog['texture_px'],) * 2)
                self.assertRegex(material['average_color'], r'^#[0-9a-f]{6}$')
                self.assertTrue(all(0 < v <= 10 for v in material['size_m']))

    def test_every_assigned_snip_has_a_representation(self):
        coverings = json.loads((PROJECT / fm.COVERINGS).read_text(encoding='utf-8'))
        used = {r['asset_id'] for r in [*coverings['assignments'].values(), *coverings['areas'].values()]
                if r.get('asset_id') and not r.get('deleted')}
        self.assertEqual(used - set(self.catalog['assets']), set(), 'Each snip in use maps to a material or to its own image')
        self.assertEqual(set(self.catalog['assets']) - set(coverings['assets']), set(), 'No mapping for an unknown snip')
        for choice in self.catalog['assets'].values():
            self.assertTrue(choice['material'] == 'source' or choice['material'] in self.catalog['materials'])
        # Roof regions are aerial snips already in plan view.
        for record in coverings['assignments'].values():
            if record['floor_key'] == 'roof' and record['asset_id']:
                self.assertEqual(self.catalog['assets'][record['asset_id']]['material'], 'source')

    def test_exterior_rules_name_known_materials(self):
        for rule in self.exterior['rules']:
            self.assertIn(rule['material'], self.exterior['materials'])
        self.assertTrue(set(self.exterior['street']) <= set(self.exterior['materials']))


class PlacementTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        directory = self.root / 'house-plan/_floor-coverings'
        (directory / 'images').mkdir(parents=True); (directory / 'materials').mkdir()
        buffer = io.BytesIO(); Image.new('RGB', (40, 20), '#804020').save(buffer, 'PNG')
        self.asset = sha(buffer.getvalue())
        (directory / f'images/{self.asset}.png').write_bytes(buffer.getvalue())
        Image.new('RGB', (8, 8), '#336699').save(directory / 'materials/test-tile.jpg')
        frame = {'trace_image': 'house-plan/missing-trace.jpg', 'trace_sha256': 'x', 'dimensions_px': [1000, 1000],
                 'coordinate_frame': 'native_trace_pixels'}
        self.settings = {'image_fit': 'stretch', 'tile_scale': 1, 'rotation_deg': 0, 'opacity': 1, 'offset_x_px': 0, 'offset_y_px': 0}
        record = {'floor_key': 'floor9', 'frame': frame, 'asset_id': self.asset, 'settings': self.settings,
                  'provenance': {'confidence': 'probable'}, 'method': 'approximate_source_image_reference', 'revision': 1}
        self.coverings = {'schema_version': '1.2.0',
                          'assets': {self.asset: {'sha256': self.asset, 'path': f'house-plan/_floor-coverings/images/{self.asset}.png',
                                                  'width_px': 40, 'height_px': 20, 'media_type': 'image/png'}},
                          'assignments': {'floor9/A': {**record, 'space_id': 'A'}, 'floor9/B': {**record, 'space_id': 'B'},
                                          'floor8/A': {**record, 'floor_key': 'floor8', 'space_id': 'A'}},
                          'areas': {'AREA-1': {**record, 'space_id': 'A', 'area_id': 'AREA-1', 'label': 'Rug', 'deleted': False,
                                               'rect_px': {'x': 150, 'y': 150, 'width': 100, 'height': 50}},
                                    'AREA-2': {**record, 'space_id': 'A', 'area_id': 'AREA-2', 'label': 'Gone', 'deleted': True,
                                               'rect_px': {'x': 100, 'y': 100, 'width': 10, 'height': 10}}}}
        self.catalog = {'schema_version': '1.0.0', 'texture_px': 8,
                        'materials': {'test-tile': {'label': 'Test tile', 'pattern': 'plain', 'size_m': [.5, .25], 'params': {'color': '#336699'},
                                                    'texture': 'house-plan/_floor-coverings/materials/test-tile.jpg', 'average_color': '#336699'},
                                      'test-board': {'label': 'Test board', 'pattern': 'plain', 'size_m': [2, .5], 'orient': 'long-axis',
                                                     'params': {'color': '#336699'}, 'texture': 'house-plan/_floor-coverings/materials/test-tile.jpg',
                                                     'average_color': '#336699'}},
                        'assets': {self.asset: {'material': 'test-tile'}}, 'spaces': {'AREA-1': {'material': 'source'}}}
        self.spaces = {'A': box(100, 100, 300, 500), 'B': box(400, 100, 500, 200)}
        # 100 px to the metre, with plan Y upwards.
        self.pixel_to_plan = [.01, 0, 0, 0, -.01, 10]

    def layers(self, **options):
        directory = self.root / 'house-plan/_floor-coverings'
        (directory / 'floor-coverings.json').write_text(json.dumps(self.coverings), encoding='utf-8')
        (directory / 'floor-materials.json').write_text(json.dumps(self.catalog), encoding='utf-8')
        return fm.display_layers(self.root, 'floor9', self.spaces, self.pixel_to_plan, 1, **options)

    def test_material_tiles_at_real_size_from_the_room_centre(self):
        layers, library = self.layers()
        self.assertEqual([(l['space_id'], l['material'], l['order']) for l in layers],
                         [('A', 'test-tile', 0), ('B', 'test-tile', 0), ('A', 'source:' + self.asset, 1)])
        self.assertTrue(library['test-tile']['repeat'] and library['test-tile']['url'].startswith('data:image/jpeg;base64,'))
        room = layers[0]
        self.assertEqual(room['confidence'], 'probable')
        xs, ys = [p[0] for p in room['polygons'][0]['e']], [p[1] for p in room['polygons'][0]['e']]
        self.assertEqual([min(xs), max(xs), min(ys), max(ys)], [1, 3, 5, 9])
        centre = fm.apply(room['matrix'], [2, 7])
        self.assertAlmostEqual(centre[0], .5); self.assertAlmostEqual(centre[1], .5)
        # One tile is 0.5 m by 0.25 m.
        step = fm.apply(room['matrix'], [2.5, 7.25])
        self.assertAlmostEqual(step[0] - centre[0], 1); self.assertAlmostEqual(step[1] - centre[1], 1)

    def test_area_shows_its_snip_stretched_and_upright(self):
        layers, library = self.layers()
        area = layers[-1]
        self.assertFalse(library[area['material']]['repeat'])
        self.assertEqual(area['label'], 'Rug')
        # Pixel (150,150) is the image's top-left; (250,200) its bottom-right. Texture V runs upwards.
        top_left = fm.apply(area['matrix'], fm.apply(self.pixel_to_plan, [150, 150]))
        bottom_right = fm.apply(area['matrix'], fm.apply(self.pixel_to_plan, [250, 200]))
        for value, expected in zip([*top_left, *bottom_right], [0, 1, 1, 0]):
            self.assertAlmostEqual(value, expected)

    def test_boards_follow_the_long_side_unless_overridden(self):
        self.catalog['assets'][self.asset] = {'material': 'test-board'}
        tall, wide = self.layers()[0][:2]
        # Room A is taller than wide in plan, so the board length turns to plan Y.
        self.assertAlmostEqual(fm.apply(tall['matrix'], [2, 9])[0] - fm.apply(tall['matrix'], [2, 7])[0], 1)
        self.assertAlmostEqual(fm.apply(wide['matrix'], [5, 9])[0] - fm.apply(wide['matrix'], [4.5, 9])[0], .25)
        self.catalog['spaces']['floor9/A'] = {'rotation_deg': 0}
        fixed = self.layers()[0][0]
        self.assertAlmostEqual(fm.apply(fixed['matrix'], [4, 7])[0] - fm.apply(fixed['matrix'], [2, 7])[0], 1)

    def test_clip_and_stale_frames_remove_layers(self):
        self.assertEqual([l['space_id'] for l in self.layers(clip=box(0, 0, 3.5, 10))[0]], ['A', 'A'])
        self.assertEqual([l['space_id'] for l in self.layers(clip={'A': box(0, 0, 0, 0), 'B': box(0, 0, 10, 10)})[0]], ['B'])
        trace = self.root / 'house-plan/missing-trace.jpg'
        trace.write_bytes(b'changed trace')
        self.assertEqual(self.layers()[0], [], 'A changed trace hides the covering, as in the editor')
        for record in [*self.coverings['assignments'].values(), *self.coverings['areas'].values()]:
            record['frame'] = {**record['frame'], 'trace_sha256': sha(b'changed trace')}
        self.assertEqual(len(self.layers()[0]), 3)

    def test_unmapped_snip_falls_back_to_the_editor_fit(self):
        self.catalog['assets'] = {}
        self.settings.update(image_fit='tile', tile_scale=2, rotation_deg=0)
        layers, library = self.layers()
        room = layers[0]
        self.assertTrue(library[room['material']]['repeat'])
        # A 40 px by 20 px snip at scale 2 repeats every 80 px by 40 px.
        a = fm.apply(room['matrix'], fm.apply(self.pixel_to_plan, [100, 100]))
        b = fm.apply(room['matrix'], fm.apply(self.pixel_to_plan, [180, 140]))
        self.assertAlmostEqual(b[0] - a[0], 1); self.assertAlmostEqual(b[1] - a[1], -1)

    def test_affine_helpers(self):
        matrix = fm.compose(fm.rotation(30), [2, 0, 5, 0, 3, -1])
        back = fm.apply(fm.invert(matrix), fm.apply(matrix, [1.5, -2.5]))
        self.assertAlmostEqual(back[0], 1.5); self.assertAlmostEqual(back[1], -2.5)
        fitted, error = fm.affine_fit([[0, 0], [1, 0], [0, 1], [1, 1]], [fm.apply(matrix, p) for p in [[0, 0], [1, 0], [0, 1], [1, 1]]])
        self.assertLess(error, 1e-9)
        for a, b in zip(fitted, matrix):
            self.assertAlmostEqual(a, b)


class PreviewTests(unittest.TestCase):
    def test_building_levels_receive_layers_in_metres(self):
        scene = json.loads((PROJECT / '.asset-work/building-reconstruction/scene.json').read_text(encoding='utf-8')) \
            if (PROJECT / '.asset-work/building-reconstruction/scene.json').is_file() else None
        if scene is None:
            self.skipTest('No working building preview')
        before = json.dumps(scene, sort_keys=True)
        display = json.loads(json.dumps(scene))
        fm.building_preview(PROJECT, display)
        self.assertEqual(json.dumps(scene, sort_keys=True), before)
        floors = {f['key']: f for f in display['floors']}
        self.assertTrue(floors['floor1']['detail']['hall_floor_covered'])
        hall = next(l for l in floors['floor1']['floor_coverings'] if l['space_id'] == 'F1-D-01')
        self.assertEqual(hall['material'], 'limestone-octagon-cabochon')
        # The Cellar moved to the 2019 layout on 2027-01-01; its earlier coverings belong to the 1988 rooms.
        for key in ('floor1', 'floor2', 'floor3', 'floor4', 'floor5', 'floor6', 'roof'):
            self.assertTrue(floors[key]['floor_coverings'], key)
            for layer in floors[key]['floor_coverings']:
                self.assertIn(layer['material'], display['floor_materials'])
                bounds = floors[key]['bounds']
                for polygon in layer['polygons']:
                    self.assertTrue(all(bounds[0] - 3 <= x <= bounds[2] + 3 and bounds[1] - 3 <= y <= bounds[3] + 3 for x, y in polygon['e']))
        self.assertEqual(set(display['floor_covering_sources']), {fm.COVERINGS, fm.MATERIALS})
        fm.exterior_preview(PROJECT, display)
        materials = {p.get('material') for p in display['exterior_facade']['floor_parts']}
        self.assertTrue({'limestone-ashlar', 'slate-mansard', 'brick-buff'} <= materials)
        self.assertTrue({'sidewalk-concrete', 'asphalt'} <= set(display['exterior_materials']))


if __name__ == '__main__':
    unittest.main()
