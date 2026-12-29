"""Floor 4 room geometry, source evidence, openings and frozen replay."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from shapely.geometry import LineString

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

from reconstruct_building import build, detailed_floor, floor_scene
from reconstruct_floor1 import geometry, in_feet
from reconstruct_floor4 import assemble_floor, capture_floor
from reconstruct_room import digest, json_bytes


DATABASE = ROOT / 'house-plan/_review-data/annotations.sqlite3'


@unittest.skipUnless(DATABASE.is_file(), 'Local owner evidence required')
class Floor4ReconstructionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        paths = [
            DATABASE, ROOT / 'house-plan/_room-names.json',
            ROOT / 'house-plan/_spatial-reference/floors.json',
            ROOT / 'house-plan/_room-boundaries/floor4.json', ROOT / 'house-plan/_room-corrections/floor4.json',
        ]
        cls.before = {path: digest(path.read_bytes()) for path in paths}
        cls.bundle = capture_floor(ROOT, DATABASE)
        cls.scene, cls.report, cls.rooms, _ = assemble_floor(ROOT, cls.bundle)

    def structural_floor(self):
        entry = self.bundle['floor_entry']
        annotations = self.bundle['annotations']
        return floor_scene(entry, annotations['furnishings'], annotations['cameras'], self.bundle['structural_config'],
                           16.1417, self.bundle['reference_files'][entry['config']['trace_image']])

    def test_four_rooms_keep_saved_evidence_and_physical_components(self):
        self.assertEqual(list(self.rooms), list('wxyz'))
        self.assertEqual(len(self.scene['floor_navigation']), 5)
        self.assertEqual(len(self.scene['spaces']), len(self.bundle['floor_entry']['spaces']))
        self.assertEqual(len(self.scene['objects']), len({o['id'] for o in self.scene['objects']}))
        self.assertEqual({o['id'] for o in self.scene['annotation_objects']}, {
            r['annotation_id'] for r in self.bundle['annotations']['furnishings']
            if not r['deleted'] and r['data']['floor_key'] == 'floor4'})
        self.assertEqual({c['id'] for c in self.scene['cameras']}, {
            r['annotation_id'] for r in self.bundle['annotations']['cameras']
            if not r['deleted'] and r['data']['floor_key'] == 'floor4'})
        for code in 'xz':
            room = self.rooms[code]
            self.assertEqual(len(room['room']), 2)
            self.assertEqual(len({s['color'] for s in room['floor_surfaces']}), 2)
        self.assertIn('cross-trainer', {o['style'] for o in self.rooms['y']['objects']})
        self.assertTrue({'exercise-bike', 'bathtub'}.issubset({o['style'] for o in self.rooms['z']['objects']}))
        self.assertIn('EFTA00001114-000-W-to-X', self.scene['photo_ids'])
        self.assertEqual(next(s['label'] for s in self.scene['spaces'] if s['id'] == 'F4-Z-01'), 'Meditation Room')

    def test_supported_openings_clear_full_shell(self):
        openings = {opening['label']: opening for opening in self.scene['openings']}
        # Saved openings that overlap the red walls wait for the annotation sweep; the report lists them.
        reported = {c['label'] for c in self.report['red_walls']['openings_overlapping_red_walls']}
        for label in ('Door_01', 'Door_11', 'Door_14', 'Door_20', 'Window_01', 'Window_03', 'OpenSpace_02'):
            if label not in reported:
                self.assertIsNone(openings[label]['unresolved'], label)
            self.assertFalse(openings[label].get('plan_only'), label)
        self.assertTrue(openings['OpenSpace_01']['plan_only'])
        # The closet and dressing-area doors use explicit door-frame partitions.
        for label in ('Door_07', 'Door_10', 'Door_23'):
            if label not in reported:
                self.assertIsNone(openings[label]['unresolved'], label)
            self.assertEqual(openings[label]['host_id'], f'door-{label[-2:]}-frame')
        for opening in openings.values():
            if opening['unresolved'] or opening.get('plan_only'):
                continue
            span = LineString(opening['points_ft'])
            for wall in self.scene['walls']:
                if wall['bottom_m'] < opening['top_m'] and wall['top_m'] > opening['bottom_m']:
                    self.assertLess(geometry(wall['polygons']).intersection(span).length, .1, opening['label'])

    def test_red_markup_supersedes_wall_annotations(self):
        spec = self.bundle['red_walls']
        self.assertEqual(spec['marker_style'], 'door-symbols')
        self.assertIn(spec['source_image'], self.bundle['reference_files'])
        self.assertEqual(spec['skipped_markers'], [])
        self.assertEqual(sum(o['kind'] == 'window' for o in spec['openings']), 8)
        # The Z-Y wall is added by correction, with its double door cut back out.
        self.assertEqual([c['action'] for c in spec['corrections']], ['add_wall', 'open_door'])
        walls = [w for w in self.scene['walls'] if w.get('kind') != 'estimated parapet']
        self.assertTrue(walls and all(w['kind'] == 'red markup' for w in walls))
        for room in self.rooms.values():
            self.assertTrue(all(w['kind'] == 'red markup' for w in room['walls'] if w.get('kind') != 'estimated parapet'))
        saved = {r['annotation_id'] for r in self.bundle['annotations']['furnishings'] if not r['deleted']
                 and r['data']['floor_key'] == 'floor4' and r['data']['shape_type'] in ('wall', 'wall_polygon')}
        self.assertEqual(set(self.report['red_walls']['superseded_wall_annotations']), saved)

    def test_building_and_standalone_preserve_the_same_slab_voids(self):
        floor = self.structural_floor()
        self.assertIsNone(self.bundle['floor_entry']['config']['floor_elevation_m'])
        self.assertAlmostEqual(self.bundle['studies']['y']['floor']['floor_elevation_m'], 16.1417)
        voids = geometry(floor['voids'])
        self.assertGreater(voids.area, 1)
        self.assertLess(geometry(self.scene['floor']).intersection(geometry(in_feet(floor['voids']))).area, 1e-8)
        scene, report, _, _ = assemble_floor(ROOT, self.bundle, structural=floor)
        self.assertEqual(json_bytes(scene), json_bytes(self.scene))
        detailed_floor(floor, scene, report)
        self.assertEqual(floor['counts']['detailed_rooms'], 4)
        self.assertEqual(floor['detail']['origin_z_ft'], 0)
        self.assertEqual(floor['detail']['objects'], self.scene['objects'])
        self.assertLess(geometry(floor['floor']).intersection(voids).area, 1e-8)

    def test_frozen_replay_and_source_preservation(self):
        frozen = copy.deepcopy(self.bundle)
        with patch('reconstruct_floor4.read_annotations', side_effect=AssertionError('Replay reads live data')):
            replay, _, _, _ = assemble_floor(ROOT, frozen)
        self.assertEqual(json_bytes(replay), json_bytes(self.scene))
        frozen['reference_files']['house-plan/_room-evidence/level-elevations.json'] = 'stale'
        with self.assertRaisesRegex(ValueError, 'Stale Floor 4 source checksum'):
            assemble_floor(ROOT, frozen)
        with self.assertRaisesRegex(ValueError, 'requires captured Floor 1 through 4'):
            build({'schema_version': '1.8.0', 'config': {'schema_version': '1.4.0'}}, ROOT)
        self.assertEqual({p: digest(p.read_bytes()) for p in self.before}, self.before)
