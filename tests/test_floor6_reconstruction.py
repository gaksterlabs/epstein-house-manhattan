"""Floor 6 room evidence, terrace thresholds, light court, and replay."""
import json
from pathlib import Path
import sys
import unittest

from shapely.geometry import LineString, Polygon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

from reconstruct_building import build, detailed_floor, floor_scene
from reconstruct_floor1 import geometry, in_feet
from reconstruct_floor6 import assemble_floor, capture_floor
from reconstruct_room import Adapter, digest, json_bytes


DATABASE = ROOT / 'house-plan/_review-data/annotations.sqlite3'


@unittest.skipUnless(DATABASE.is_file(), 'Local owner evidence required')
class Floor6ReconstructionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        paths = [
            DATABASE, ROOT / 'house-plan/_room-names.json', ROOT / 'house-plan/_spatial-reference/floors.json',
            ROOT / 'house-plan/_room-boundaries/floor6.json', ROOT / 'house-plan/_room-corrections/floor6.json',
        ]
        cls.before = {path: digest(path.read_bytes()) for path in paths}
        cls.bundle = capture_floor(ROOT, DATABASE)
        cls.scene, cls.report, cls.rooms, _ = assemble_floor(ROOT, cls.bundle)

    def test_room_components_and_all_saved_evidence(self):
        self.assertEqual(list(self.rooms), ['hh', 'ii'])
        self.assertEqual(self.scene['label_space_ids'], ['F6-HH-01', 'F6-II-01'])
        self.assertEqual(len(self.scene['floor_navigation']), 3)
        self.assertEqual(len(self.rooms['ii']['room']), 3)
        self.assertEqual(len(self.scene['spaces']), len(self.bundle['floor_entry']['spaces']))
        for records, layer in [('furnishings', 'annotation_objects'), ('cameras', 'annotation_cameras')]:
            expected = {r['annotation_id'] for r in self.bundle['annotations'][records]
                        if not r['deleted'] and r['data']['floor_key'] == 'floor6'}
            self.assertEqual({r['id'] for r in self.scene[layer]}, expected)
        self.assertIn('EFTA00000348-000', self.rooms['hh']['photo_ids'])
        self.assertIn('EFTA00000376-000', self.scene['photo_ids'])
        self.assertTrue({'air-handler', 'pipe-bank'}.issubset(o['style'] for o in self.rooms['hh']['objects']))
        self.assertTrue({'color-desk', 'checked-rug', 'dishwasher'}.issubset(o['style'] for o in self.rooms['ii']['objects']))
        self.assertTrue({'planter', 'tree-planter'}.issubset(o['style'] for o in self.scene['objects']))

    def test_terrace_thresholds_and_light_court_in_both_previews(self):
        entry = self.bundle['floor_entry']
        annotations = self.bundle['annotations']
        item = self.bundle['studies']['ii']
        elevation = item['floor']['floor_elevation_m']
        self.assertAlmostEqual(elevation, 23.498175)
        self.assertIsNone(entry['config']['floor_elevation_m'])
        structural = floor_scene(entry, annotations['furnishings'], annotations['cameras'],
                                 self.bundle['structural_config'], elevation,
                                 self.bundle['reference_files'][entry['config']['trace_image']],
                                 **self.bundle['structure_options'])
        court = next(s for s in structural['spaces'] if s['id'] == 'F6-UNLABELLED-004')
        terrace = next(s for s in structural['spaces'] if s['id'] == 'F6-UNLABELLED-005')
        shed = next(s for s in structural['spaces'] if s['id'] == 'F6-UNLABELLED-002')
        self.assertEqual(court['classification'], 'open_to_below')
        self.assertFalse(court['surface_polygons'])
        self.assertEqual(terrace['classification'], 'exterior')
        self.assertTrue(terrace['surface_polygons'])
        self.assertEqual(shed['model_role'], 'roof_reference')
        slab = geometry(self.scene['floor'])
        self.assertLess(slab.intersection(geometry(in_feet(structural['voids']))).area, 1e-8)
        self.assertFalse(slab.intersection(geometry(in_feet(court['polygons']))).area > 1e-8)
        adapter = Adapter(item['floor'], item['building'])
        for points in self.bundle['structure_options']['thresholds_px']:
            self.assertLess(Polygon([adapter.plan(p) for p in points]).difference(slab).area, 1e-8)
        scene, report, _, _ = assemble_floor(ROOT, self.bundle, structural=structural)
        self.assertEqual(json_bytes(scene), json_bytes(self.scene))
        detailed_floor(structural, scene, report)
        self.assertEqual(structural['counts']['detailed_rooms'], 2)
        self.assertEqual([w['top_m'] for w in structural['walls'] if w.get('kind') == 'estimated parapet'], [.96])
        self.assertLess(geometry(structural['floor']).intersection(geometry(court['polygons'])).area, 1e-8)

    def test_glazed_terrace_doors_clear_the_assembled_walls(self):
        openings = {o['label']: o for o in self.scene['openings']}
        self.assertTrue(openings['OpenSpace_08']['plan_only'])
        # Saved openings that overlap the red walls wait for the annotation sweep; the report lists them.
        reported = {c['label'] for c in self.report['red_walls']['openings_overlapping_red_walls']}
        doors = [o for o in self.scene['openings'] if o.get('glazed')]
        self.assertEqual(len(doors), 8)
        walls = [(w['bottom_m'], w['top_m'], geometry(w['polygons'])) for w in self.scene['walls']]
        for door in doors:
            self.assertEqual(door['type'], 'door')
            if door['label'] in reported:
                continue
            self.assertIsNone(door['unresolved'], door['label'])
            span = LineString(door['points_ft'])
            for low, high, wall in walls:
                if low < door['top_m'] and high > door['bottom_m']:
                    self.assertLess(wall.intersection(span).length, .1, door['label'])

    def test_red_markup_supersedes_wall_annotations(self):
        spec = self.bundle['red_walls']
        self.assertEqual(spec['marker_style'], 'door-symbols')
        self.assertIn(spec['source_image'], self.bundle['reference_files'])
        self.assertTrue(spec['parameters']['white_line_openings'])
        # Five rear windows and nine onto the light court.
        self.assertEqual(sum(o['kind'] == 'window' for o in spec['openings']), 14)
        # The east terrace door has a faint white line, so it is added by correction.
        self.assertEqual([c['action'] for c in spec['corrections']], ['add_door'])
        # The outline fix moves the rear wall onto the Floor 5 rear face and leaves the
        # terrace parapet to the estimated parapet.
        rear = min(min(y for ring in w['coordinates'] for _, y in ring) for w in spec['walls_px'])
        front = max(max(y for ring in w['coordinates'] for _, y in ring) for w in spec['walls_px'])
        self.assertAlmostEqual(rear, 483.5, delta=2)
        self.assertLessEqual(front, 2431.5)
        walls = [w for w in self.scene['walls'] if w.get('kind') != 'estimated parapet']
        self.assertTrue(walls and all(w['kind'] == 'red markup' for w in walls))
        self.assertTrue(any(w.get('kind') == 'estimated parapet' for w in self.scene['walls']))
        for room in self.rooms.values():
            self.assertTrue(all(w['kind'] == 'red markup' for w in room['walls'] if w.get('kind') != 'estimated parapet'))
        saved = {r['annotation_id'] for r in self.bundle['annotations']['furnishings'] if not r['deleted']
                 and r['data']['floor_key'] == 'floor6' and r['data']['shape_type'] in ('wall', 'wall_polygon')}
        self.assertEqual(set(self.report['red_walls']['superseded_wall_annotations']), saved)

    def test_frozen_replay_and_source_preservation(self):
        frozen = json.loads(json_bytes(self.bundle))
        replay, _, _, _ = assemble_floor(ROOT, frozen)
        self.assertEqual(json_bytes(replay), json_bytes(self.scene))
        frozen['reference_files']['house-plan/_room-evidence/level-elevations.json'] = 'stale'
        with self.assertRaisesRegex(ValueError, 'Stale Floor 6 source checksum'):
            assemble_floor(ROOT, frozen)
        with self.assertRaisesRegex(ValueError, 'requires captured Floor 1 through 6'):
            build({'schema_version': '1.10.0', 'config': {'schema_version': '1.4.0'}}, ROOT)
        self.assertEqual({path: digest(path.read_bytes()) for path in self.before}, self.before)
