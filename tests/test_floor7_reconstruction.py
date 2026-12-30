"""Floor 7: rooms outside the FBI set, no legacy model level, and the building study's frame."""
from pathlib import Path
import sys
import unittest

from shapely.geometry import Polygon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

from reconstruct_building import detailed_floor, floor_scene
from reconstruct_floor1 import geometry
from reconstruct_floor7 import assemble_floor, capture_floor
from reconstruct_room import Adapter, json_bytes, read_json


DATABASE = ROOT / 'house-plan/_review-data/annotations.sqlite3'


@unittest.skipUnless(DATABASE.is_file(), 'Local owner evidence required')
class Floor7ReconstructionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = capture_floor(ROOT, DATABASE)
        cls.scene, cls.report, cls.rooms, _ = assemble_floor(ROOT, cls.bundle)

    def test_added_rooms_get_their_own_pages(self):
        self.assertEqual(list(self.rooms), ['7a', '7b', '7c'])
        self.assertEqual([n['url'] for n in self.scene['floor_navigation']], [
            '../floor7-reconstruction/index.html', '../room-7a-reconstruction/index.html',
            '../room-7b-reconstruction/index.html', '../room-7c-reconstruction/index.html'])
        self.assertEqual(self.rooms['7a']['title'], 'Room 7A')

    def test_studies_use_the_building_frame_without_a_legacy_level(self):
        study = read_json(ROOT / 'house-plan/_reconstruction/building.json')['level_studies']['floor7']
        for item in [*self.bundle['studies'].values(), self.bundle['shared_study']]:
            self.assertIsNone(item['legacy_level'])
            self.assertIsNone(item['legacy_room_polygon'])
            self.assertEqual(item['floor']['source_to_floor'], study['source_to_building'])
            self.assertIn('house-plan/_reconstruction/building.json', item['reference_files'])
        self.assertAlmostEqual(self.bundle['studies']['7c']['floor']['floor_elevation_m'], (1132 - 60) * .0254)
        # The editor frame stays native: floors.json keeps no metric adapter for Floor 7.
        self.assertIsNone(self.bundle['floor_entry']['config']['source_to_floor'])

    def test_red_walls_parapets_and_open_court_match_the_building(self):
        self.assertEqual(self.scene['wall_source']['kind'], 'red markup')
        self.assertEqual(self.report['red_walls']['windows'], 9)
        # The greenhouse highlight edge and the white lining lines are no-door zones.
        self.assertEqual(self.report['red_walls']['doors'], 5)
        parapets = [w for w in self.scene['walls'] if w.get('kind') == 'estimated parapet']
        self.assertEqual({w['top_m'] for w in parapets}, {1.05})
        item = self.bundle['studies']['7c']
        adapter = Adapter(item['floor'], item['building'])
        court = Polygon([adapter.plan(p) for p in [[260, 1300], [870, 1300], [870, 1740], [260, 1740]]])
        self.assertLess(geometry(self.scene['floor']).intersection(court).area, 1e-8)
        entry, annotations = self.bundle['floor_entry'], self.bundle['annotations']
        structural = floor_scene(entry, annotations['furnishings'], annotations['cameras'],
                                 self.bundle['structural_config'], item['floor']['floor_elevation_m'],
                                 self.bundle['reference_files'][entry['config']['trace_image']],
                                 **self.bundle['structure_options'])
        scene, report, _, _ = assemble_floor(ROOT, self.bundle, structural=structural)
        self.assertEqual(json_bytes(scene), json_bytes(self.scene))
        detailed_floor(structural, scene, report)
        self.assertEqual(structural['counts']['detailed_rooms'], 3)


if __name__ == '__main__':
    unittest.main()
