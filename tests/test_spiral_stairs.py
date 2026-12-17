"""Stair continuity, elevations, slab clearance and preservation of source regions."""
import copy
import json
from pathlib import Path
import sys
import unittest

from shapely.geometry import Point

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from spiral_stairs import build_stair, edge_point, geometry, layout, sector
from reconstruct_building import capture, build
from reconstruct_room import digest, json_bytes, read_json


class SpiralGeometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = read_json(ROOT / 'house-plan/_reconstruction/building.json')
        cls.spec = cls.config['spiral_reconstruction']
        cls.elevations = {'floor2': 5.172075, 'floor3': 10.96645, 'floor4': 16.1417}

    def test_drawing_counts_exact_levels_and_three_raised_access_steps(self):
        for key, counts in [('floor2', [16, 13]), ('floor3', [13, 15])]:
            stair = build_stair(self.spec, key, self.elevations)
            self.assertEqual([f['risers'] for f in stair['flights']], counts)
            self.assertEqual(len([s for s in stair['solids'] if s['label']=='Tread cap']), sum(counts))
            self.assertAlmostEqual(stair['top_m'] + self.elevations[key], self.elevations[stair['target_floor']])
            intermediate = next(s for s in stair['solids'] if s['label']=='Intermediate landing')
            self.assertAlmostEqual(intermediate['top_m'] + self.elevations[key],
                                   self.spec['levels'][key]['intermediate_elevation_inches'] * .0254 - 1.524)
            entry = [s for s in stair['solids'] if s['label']=='F2 access step']
            self.assertEqual(len(entry), 3 if key == 'floor2' else 0)
            if entry:
                self.assertAlmostEqual(entry[-1]['top_m'], .542925)

    def test_floor_openings_keep_landings_and_never_cover_flight_or_well(self):
        for key in ['floor3', 'floor4']:
            plan = layout(self.spec, key)
            floor = plan['envelope'].difference(plan['opening'])
            self.assertGreater(floor.area, .5)
            self.assertLess(floor.intersection(plan['well']).area, 1e-9)
            lower = 'floor2' if key == 'floor3' else 'floor3'
            stair = build_stair(self.spec, lower, self.elevations)
            for solid in stair['solids']:
                if solid['label'] == 'Tread cap':
                    self.assertLess(geometry(solid['polygons']).intersection(floor).area, 1e-8)
            for angle in [170, 180, 190]:
                self.assertTrue(floor.covers(Point(edge_point(self.spec, 1.2, angle))))

    def test_each_flight_meets_landing_with_no_plan_gap_and_well_is_clear(self):
        stair = build_stair(self.spec, 'floor2', self.elevations)
        caps = [s for s in stair['solids'] if s['label']=='Tread cap']
        mid = geometry(next(s for s in stair['solids'] if s['label']=='Intermediate landing')['polygons'])
        self.assertLess(geometry(caps[15]['polygons']).distance(mid), 1e-8)
        self.assertLess(geometry(caps[16]['polygons']).distance(mid), 1e-8)
        for s in stair['solids']:
            self.assertLess(geometry(s['polygons']).intersection(layout(self.spec, 'floor2')['well']).area, 1e-8)
        # Flat outer faces, rather than a circular staircase substituted for the plan.
        p = sector(self.spec, 225, 315)
        self.assertTrue(p.is_valid)
        self.assertAlmostEqual(p.bounds[1], self.spec['center_m'][1] - self.spec['outer_apothem_m'])


@unittest.skipUnless((ROOT / 'house-plan/_review-data/annotations.sqlite3').exists(), 'Local editor evidence required')
class SpiralBuildingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.protected = [ROOT / 'house-plan/_review-data/annotations.sqlite3', ROOT / 'house-plan/_room-names.json',
                         ROOT / 'house-plan/_spatial-reference/floors.json',
                         *[ROOT / f'house-plan/_room-boundaries/floor{n}.json' for n in [2, 3, 4]],
                         *[ROOT / f'house-plan/_room-corrections/floor{n}.json' for n in [2, 3, 4]]]
        cls.hashes = {p: digest(p.read_bytes()) for p in cls.protected}
        cls.bundle = capture(ROOT, read_json(ROOT / 'house-plan/_reconstruction/building.json'), cls.protected[0])
        cls.scene = build(cls.bundle)

    def test_no_radial_walls_surviving_detailed_floor_embedding(self):
        spec = self.bundle['config']['spiral_reconstruction']
        mask = layout(spec, 'floor3')['envelope'].buffer(-.15)
        for floor in self.scene['floors']:
            if floor['key'] not in spec['levels']:
                continue
            for w in floor['walls']:
                self.assertLess(geometry(w['polygons']).intersection(mask).area, 1e-8, floor['key'])
            self.assertLess(geometry(floor['floor']).intersection(geometry(floor['voids'])).area, 1e-8)
            self.assertIn('spiral_staircase', floor)
            ids = set(spec['levels'][floor['key']]['segment_space_ids'])
            self.assertTrue(ids.issubset({s['id'] for s in floor['spaces']}))
        for path, checksum in self.hashes.items():
            self.assertEqual(digest(path.read_bytes()), checksum, str(path))

    def test_canonical_frozen_replay_and_source_checksums(self):
        frozen = json.loads(json_bytes(self.bundle))
        replay = build(frozen)
        self.assertEqual(json_bytes(replay), json_bytes(self.scene))
        for p in self.bundle['config']['spiral_reconstruction']['source_pages']:
            self.assertEqual(self.bundle['source_checksums'][p], digest((ROOT / p).read_bytes()))
        original = copy.deepcopy(frozen)
        build(frozen)
        self.assertEqual(frozen, original)


if __name__ == '__main__':
    unittest.main()
