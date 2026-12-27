"""Connected grand-stair geometry, clear upper slab and preserved source evidence."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from reconstruct_room import Adapter, FT, build_scene, capture, json_bytes, write_preview
from reconstruction_stairs import build_staircase


class StairGeometryTests(unittest.TestCase):
    def setUp(self):
        self.adapter = Adapter({'source_to_floor': [FT, 0, 0, FT, 0, 0],
                                'floor_to_building': [1, 0, 0, 1, 0, 0], 'floor_elevation_m': 0},
                               {'legacy_first_floor_z_ft': 0})
        self.boundary = box(0, 0, 100, 100)
        self.spec = {'rise_m': 5.1, 'rail_height_m': .94, 'slab_thickness_m': .2,
                     'footprint_tolerance_px': .1, 'source_ids': ['lower', 'middle', 'upper'],
                     'flights': [
                         {'source_id': 'lower', 'start_px': [70, 85], 'end_px': [20, 85], 'width_px': 10, 'risers': 12, 'inner_side': 1},
                         {'source_id': 'middle', 'start_px': [15, 80], 'end_px': [15, 20], 'width_px': 10, 'risers': 10, 'inner_side': 1},
                         {'source_id': 'upper', 'start_px': [20, 15], 'end_px': [70, 15], 'width_px': 10, 'risers': 12, 'inner_side': 1}],
                     'turn_landings_px': [[10, 80, 20, 90], [10, 10, 20, 20]],
                     'upper_landing_px': [70, 10, 95, 90], 'arrival_px': [75, 15],
                     'upper_guard_px': [[70, 20], [70, 90]], 'photo_ids': [], 'interpretation': 'Test estimates'}
        self.objects = {k: {'data': {'shape_type': 'stairs', 'points_px': list(p.exterior.coords)[:-1]}}
                        for k, p in [('lower', box(20, 80, 70, 90)), ('middle', box(10, 20, 20, 80)),
                                     ('upper', box(20, 10, 70, 20))]}

    def build(self, spec=None):
        return build_staircase(spec or self.spec, self.adapter, self.boundary, self.objects)

    def test_risers_and_turns_join_at_exact_floor_elevations(self):
        s = self.build()
        self.assertEqual(len(s['steps']), 34)
        self.assertEqual(s['summary']['risers_estimated'], 34)
        self.assertAlmostEqual(s['summary']['riser_height_m'], .15)
        flights = s['summary']['flights']
        self.assertAlmostEqual(flights[0]['bottom_m'], 0)
        self.assertAlmostEqual(flights[0]['top_m'], 1.8)
        self.assertAlmostEqual(flights[1]['top_m'], 3.3)
        self.assertAlmostEqual(flights[2]['top_m'], 5.1)
        turns = [o for o in s['solids'] if o['label'] == 'Turning landing']
        self.assertEqual(len(turns), 2)
        for i, landing in enumerate(turns):
            self.assertAlmostEqual(landing['top_m'], flights[i]['top_m'])
            self.assertAlmostEqual(landing['top_m'], flights[i + 1]['bottom_m'])
        upper = next(o for o in s['solids'] if o['label'] == 'Floor 2 landing')
        self.assertAlmostEqual(upper['top_m'], flights[-1]['top_m'])

    def test_opening_preserves_landing_and_leaves_entire_route_uncapped(self):
        s = self.build()
        landing = unary_union([Polygon(p['e'], p['h']) for p in s['upper_landing']])
        opening = unary_union([Polygon(p['e'], p['h']) for p in s['opening']])
        self.assertTrue(landing.covers(Point(80, 50)))
        self.assertTrue(opening.covers(Point(45, 50)))
        self.assertAlmostEqual(landing.intersection(opening).area, 0)
        self.assertAlmostEqual(landing.union(opening).area, self.boundary.area)
        for xy in [(45, 85), (15, 50), (45, 15)]:
            self.assertFalse(landing.covers(Point(xy)))
            self.assertTrue(opening.covers(Point(xy)))

    def test_wedges_have_level_treads_and_sloping_undersides(self):
        for step in self.build()['steps']:
            vertices = step['vertices']
            self.assertEqual(len(vertices), 8)
            self.assertAlmostEqual(max(p[2] for p in vertices[:4]), min(p[2] for p in vertices[:4]))
            self.assertAlmostEqual(vertices[5][2] - vertices[4][2], .15)
            self.assertAlmostEqual(vertices[0][2] - vertices[4][2], .33)
            self.assertAlmostEqual(vertices[1][2] - vertices[5][2], .18)

    def test_inner_handrails_meet_at_turns_and_do_not_block_arrival(self):
        rails = self.build()['rails']
        for first, second in zip(rails[:2], rails[1:3]):
            for a, b in zip(first[-1], second[0]):
                self.assertAlmostEqual(a, b)
        self.assertEqual(rails[-1][0][:2], [70, 20])
        self.assertEqual(rails[2][-1][:2], [70, 20])  # Inner arrival corner, not the full stair width.

    def test_disconnected_displaced_or_obstructed_configuration_fails(self):
        mutations = [lambda c: c.update(rise_m=0), lambda c: c.update(rise_m=float('nan')),
                     lambda c: c['flights'][0].update(risers=True),
                     lambda c: c['flights'][0].update(end_px=[30, 85]),
                     lambda c: c['turn_landings_px'].__setitem__(0, [25, 80, 35, 90]),
                     lambda c: c.update(upper_landing_px=[5, 5, 95, 95]),
                     lambda c: c.update(arrival_px=[99, 15])]
        for mutation in mutations:
            spec = copy.deepcopy(self.spec)
            mutation(spec)
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                self.build(spec)


class RoomDOrientationTests(unittest.TestCase):
    def test_ascent_starts_left_facing_fireplace_and_arrives_at_clear_gallery_gap(self):
        spec = json.loads((ROOT / 'house-plan/_reconstruction/room-d.json').read_text())['staircase']
        # Independent F1 footprints in the v2 frame; native image-down is south in the model.
        adapter = Adapter({'source_to_floor': [FT / 24, 0, 0, -FT / 24, 0, 0],
                           'floor_to_building': [1, 0, 0, 1, 0, 0], 'floor_elevation_m': 0},
                          {'legacy_first_floor_z_ft': 0})
        objects = {aid: {'data': {'shape_type': 'stairs', 'points_px': list(p.exterior.coords)[:-1]}}
                   for aid, p in [('OBJ-29901DAD38E7', box(373, 1267, 652, 1378)),
                                  ('OBJ-E43A10B638C2', box(261, 1378, 373, 1602)),
                                  ('OBJ-B3487442AF6C', box(373, 1602, 652, 1713))]}
        stair = build_staircase(spec, adapter, box(250, 1257, 929, 1723), objects)
        # Looking east at the fireplace, north (larger model plan Y) is left.
        first, last = stair['steps'][0], stair['steps'][-1]
        fireplace_y = adapter.plan([919, (1267 + 1713) / 2])[1]
        self.assertGreater(sum(p[1] for p in first['vertices'][:4]) / 4, fireplace_y)
        self.assertLess(sum(p[1] for p in last['vertices'][:4]) / 4, fireplace_y)
        self.assertEqual(stair['summary']['flights'][0]['source_id'], 'OBJ-29901DAD38E7')
        self.assertAlmostEqual(stair['summary']['flights'][0]['bottom_m'], 0)
        for first_rail, next_rail in zip(stair['rails'][:3], stair['rails'][1:]):
            for a, b in zip(first_rail[-1], next_rail[0]):
                self.assertAlmostEqual(a, b)
        guard = LineString([p[:2] for p in stair['rails'][-1]])
        arrival = LineString([adapter.plan([652, 1657]), adapter.plan([672, 1657])])
        self.assertTrue(guard.disjoint(arrival), 'Gallery guard must leave the final flight exit clear')
        self.assertIn('EFTA00000055-000', stair['photo_ids'])


@unittest.skipUnless((ROOT / 'house-plan/_review-data/annotations.sqlite3').exists(), 'Local owner evidence required')
class RoomDIntegrationTests(unittest.TestCase):
    def test_real_build_replay_and_source_preservation(self):
        database = ROOT / 'house-plan/_review-data/annotations.sqlite3'
        before = database.read_bytes()
        config = json.loads((ROOT / 'house-plan/_reconstruction/room-d.json').read_text())
        bundle = capture(ROOT, config, database)
        original = json_bytes(bundle)
        scene, report = build_scene(bundle, ROOT)
        self.assertEqual(report['warnings'], [])
        self.assertAlmostEqual(scene['staircase']['rise_m'], 5.172075)
        self.assertEqual(len(scene['photo_ids']), 59)
        self.assertIn('EFTA00000130-000', scene['photo_ids'])
        self.assertNotIn('stairs', [o['type'] for o in scene['objects']])
        self.assertEqual(original, json_bytes(bundle))
        (ROOT / '.asset-work').mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT / '.asset-work') as directory:
            output = Path(directory)
            write_preview(ROOT, output, scene, report, bundle)
            frozen = json.loads((output / report['snapshot_path']).read_text(encoding='utf-8'))
            replay, _ = build_scene(frozen, ROOT)
            self.assertEqual(replay, scene)
            self.assertIn('tools/reconstruction_stairs.py', report['build_sources'])
        self.assertEqual(database.read_bytes(), before)
        self.assertIn('docs/_other-floorplans/EFTA258284.pdf', report['source_checksums'])
        stale = copy.deepcopy(bundle)
        stale['reference_files']['docs/_other-floorplans/EFTA258284.pdf'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'Stale source checksum'):
            build_scene(stale, ROOT)


if __name__ == '__main__':
    unittest.main()
