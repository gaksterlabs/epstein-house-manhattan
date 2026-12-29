"""Floor 2 evidence, clear openings, and replay through the building viewer."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from shapely.geometry import LineString, Point

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

from reconstruct_building import build, capture
from reconstruct_floor1 import geometry, in_feet
from reconstruct_floor2 import assemble_floor
from reconstruct_room import digest, json_bytes, read_json


DB = ROOT / 'house-plan/_review-data/annotations.sqlite3'


@unittest.skipUnless(DB.is_file(), 'Local owner evidence required')
class Floor2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        paths = [DB, *[ROOT / name for name in [
            'house-plan/_room-names.json', 'house-plan/_spatial-reference/floors.json',
            'house-plan/_room-boundaries/floor2.json', 'house-plan/_room-corrections/floor2.json']]]
        cls.before = {p: digest(p.read_bytes()) for p in paths}
        cls.building_bundle = capture(ROOT, read_json(ROOT / 'house-plan/_reconstruction/building.json'), DB)
        cls.bundle = {**cls.building_bundle['floor2_study'], 'annotations': cls.building_bundle['annotations']}
        cls.scene, cls.report, cls.rooms, _ = assemble_floor(ROOT, cls.bundle)

    def test_current_spaces_and_saved_evidence(self):
        self.assertEqual(list(self.rooms), list('jklmno'))
        self.assertEqual(len(self.scene['floor_navigation']), 7)
        self.assertEqual(len(self.scene['spaces']), len(self.bundle['floor_entry']['spaces']))
        expected = {r['annotation_id'] for r in self.bundle['annotations']['furnishings']
                    if not r['deleted'] and r['data']['floor_key'] == 'floor2'}
        self.assertEqual({o['id'] for o in self.scene['annotation_objects']}, expected)
        self.assertEqual(len(self.scene['objects']), len({o['id'] for o in self.scene['objects']}))
        self.assertIn('EFTA00000670-000', self.rooms['j']['photo_ids'])
        for room, style in zip('jklmno', ['range', 'canopy', 'grand-piano', 'toilet', 'toilet', 'chandelier']):
            self.assertIn(style, {o['style'] for o in self.rooms[room]['objects']})
        self.assertEqual(len([s for s in self.scene['spaces'] if s.get('model_role') == 'photo_mapping_sector']), 7)

    def test_supported_openings_clear_the_combined_walls(self):
        openings = {o['label']: o for o in self.scene['openings']}
        for label in ('Door_06', 'Door_07', 'Door_10', 'Door_14', 'Window_02', 'Window_06'):
            self.assertIsNone(openings[label]['unresolved'], label)
        self.assertTrue(openings['Door_02']['unresolved'])
        self.assertTrue(openings['OpenSpace_18']['plan_only'])
        # With red wall markup, openings that overlap red walls are reported for review instead.
        reported = {c['id'] for c in self.report.get('red_walls', {}).get('openings_overlapping_red_walls', [])}
        tolerance = .1 if 'red_walls' in self.report else .01  # Painted markup is accurate to about an inch.
        for op in self.scene['openings']:
            if op['unresolved'] or op.get('plan_only') or op['id'] in reported:
                continue
            line = LineString(op['points_ft'])
            for wall in self.scene['walls']:
                if wall['bottom_m'] < op['top_m'] and wall['top_m'] > op['bottom_m']:
                    self.assertLess(geometry(wall['polygons']).intersection(line).length, tolerance, op['label'])

    def test_red_markup_supersedes_wall_annotations(self):
        spec = self.bundle['red_walls']
        self.assertEqual(spec['marker_style'], 'door-symbols')
        self.assertIn(spec['source_image'], self.bundle['reference_files'])
        self.assertEqual(sum(o['kind'] == 'window' for o in spec['openings']), 6)
        walls = [w for w in self.scene['walls'] if w.get('kind') != 'estimated parapet']
        self.assertTrue(walls and all(w['kind'] == 'red markup' for w in walls))
        for room in self.rooms.values():
            self.assertTrue(all(w['kind'] == 'red markup' for w in room['walls'] if w.get('kind') != 'estimated parapet'))
        saved = {r['annotation_id'] for r in self.bundle['annotations']['furnishings'] if not r['deleted']
                 and r['data']['floor_key'] == 'floor2' and r['data']['shape_type'] in ('wall', 'wall_polygon')}
        self.assertEqual(set(self.report['red_walls']['superseded_wall_annotations']), saved)
        # Door heads follow the taller saved passages in their gaps, so no passage is cut short.
        self.assertTrue(all(c['overlap_ft'] < .5 for c in self.report['red_walls']['openings_overlapping_red_walls']))

    def test_building_reuses_furnishings_and_retains_stair_voids(self):
        result = build(self.building_bundle, ROOT)
        self.assertEqual(result['schema_version'], '1.10.0')
        floor = next(f for f in result['floors'] if f['key'] == 'floor2')
        self.assertAlmostEqual(floor['elevation_m'], 5.172075)
        self.assertEqual(floor['detail']['origin_z_ft'], 0)
        self.assertEqual(floor['detail']['objects'], self.scene['objects'])
        self.assertTrue(floor['spiral_staircase']['solids'])
        self.assertTrue(floor['service_staircase']['solids'])
        self.assertLess(geometry(floor['floor']).intersection(geometry(floor['voids'])).area, 1e-7)
        grand = next(s for s in floor['stairs'] if s['system'] == 'grand')
        self.assertLess(geometry(self.scene['floor']).intersection(geometry(in_feet(grand['polygons']))).area, 1e-7)

        # The Room D walls and the Floor 2 walls both meet the doorway thresholds.
        first = next(f for f in result['floors'] if f['key'] == 'floor1')
        for start, end in [(10.8, 12.0), (16.0, 17.7)]:
            route = LineString([(7.5, start), (7.5, end)])
            self.assertTrue(geometry(floor['floor']).covers(route))
            for level in (first, floor):
                height = floor['elevation_m'] - level['elevation_m'] + 1.65
                for wall in level['walls']:
                    if wall['bottom_m'] <= height < wall['top_m']:
                        self.assertFalse(geometry(wall['polygons']).intersects(route))
        self.assertTrue(geometry(floor['voids']).covers(Point(3, 14)))

    def test_frozen_replay_and_source_preservation(self):
        frozen = json.loads(json_bytes(self.bundle))
        with patch('reconstruct_floor2.read_annotations', side_effect=AssertionError('Replay reads live data')):
            replay, _, _, _ = assemble_floor(ROOT, frozen)
        self.assertEqual(json_bytes(replay), json_bytes(self.scene))
        outdated = copy.deepcopy(frozen)
        outdated['reference_files']['house-plan/_room-evidence/level-elevations.json'] = 'stale'
        with self.assertRaisesRegex(ValueError, 'Stale Floor 2 source checksum'):
            assemble_floor(ROOT, outdated)
        self.assertEqual({p: digest(p.read_bytes()) for p in self.before}, self.before)
