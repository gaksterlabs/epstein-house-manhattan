import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

from shapely.geometry import Point

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / 'tools'))

import build_cellar_2019_model as model  # noqa: E402


class Cellar2019ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.layout = json.loads(model.LAYOUT.read_text(encoding='utf-8'))
        cls.built = model.build(cls.layout)

    def test_every_room_has_a_floor_and_the_walls_exist(self):
        names = {m.name for m in self.built['meshes'] if not m.empty}
        for room in self.layout['rooms']:
            self.assertIn(f"Floor {room['id']}", names)
        self.assertIn('Walls', names)

    def test_doors_cut_the_walls(self):
        depth = self.layout['interior_ft'][1]
        faces = [s for s in self.built['segments'] if s[4] == 0]
        fixtures = [model.plan_polygon([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], depth)
                    for x0, y0, x1, y1 in (f['rect'] for f in self.layout['fixtures'])]
        for door in self.layout['doors']:
            if door.get('kind') == 'window':
                continue
            line = model.opening_line(door, depth)
            middle = line.interpolate(.5, normalized=True)
            if any(f.distance(middle) < .05 for f in fixtures):
                continue  # A lift door opens onto its shaft, which stays solid.
            # No full-height wall face crosses the middle of a door.
            for ax, ay, bx, by, _, _ in faces:
                crossing = Point(middle).distance(model.LineString([(ax, ay), (bx, by)]))
                self.assertGreater(crossing, .05, door['id'])

    def test_building_model_draws_the_kitchen_fit_out(self):
        import reconstruct_building
        items = [f for f in self.layout['fixtures'] if 'kitchen_no' in f and not f.get('plan_only')]
        built = reconstruct_building.layout_fixtures(self.layout)
        self.assertEqual([o['id'] for o in built], [f"LAYOUT-{f['id']}" for f in items])
        for o in built:
            self.assertEqual(o['type'], 'kitchen_fixture')
            self.assertTrue(o['parts'])
            for part in o['parts']:
                self.assertLess(part['bottom_m'], part['top_m'], o['id'])
                self.assertLessEqual(part['top_m'], model.CEILING_M + .05, o['id'])

    def test_glb_is_well_formed(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'cellar.glb'
            model.write_glb(self.built['meshes'], path)
            data = path.read_bytes()
        magic, version, length = struct.unpack('<III', data[:12])
        self.assertEqual((magic, version, length), (0x46546C67, 2, len(data)))
        size, _ = struct.unpack('<II', data[12:20])
        gltf = json.loads(data[20:20 + size])
        self.assertEqual(len(gltf['nodes']), sum(1 for m in self.built['meshes'] if not m.empty))

    def test_start_point_is_in_the_corridor(self):
        spawn = self.built['spawn']
        corridor = next(s for s in self.built['spaces'] if s['id'] == 'CORRIDOR')
        ring = corridor['polygons'][0]['e']
        self.assertTrue(model.Polygon(ring).contains(Point(spawn['x'], spawn['y'])))


if __name__ == '__main__':
    unittest.main()
