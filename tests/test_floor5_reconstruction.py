"""Floor 5 evidence, room components, plan references and frozen replay."""
import json
from pathlib import Path
import sys
import unittest

from shapely.geometry import LineString

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

from floor5_geometry import apply_building_geometry
from reconstruct_building import build, detailed_floor, floor_scene, metric
from reconstruct_floor1 import geometry, in_feet
from reconstruct_floor5 import assemble_floor, capture_floor
from reconstruct_room import digest, json_bytes


DATABASE = ROOT / 'house-plan/_review-data/annotations.sqlite3'


@unittest.skipUnless(DATABASE.is_file(), 'Local owner evidence required')
class Floor5ReconstructionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        paths = [
            DATABASE, ROOT / 'house-plan/_room-names.json', ROOT / 'house-plan/_spatial-reference/floors.json',
            ROOT / 'house-plan/_room-boundaries/floor5.json', ROOT / 'house-plan/_room-corrections/floor5.json',
        ]
        cls.before = {path: digest(path.read_bytes()) for path in paths}
        cls.bundle = capture_floor(ROOT, DATABASE)
        cls.scene, cls.report, cls.rooms, _ = assemble_floor(ROOT, cls.bundle)

    def test_seven_rooms_capture_all_saved_markers_and_viewpoints(self):
        self.assertEqual(list(self.rooms), ['aa', 'bb', 'cc', 'dd', 'ee', 'ff', 'gg'])
        self.assertEqual(len(self.scene['floor_navigation']), 8)
        self.assertEqual(len(self.scene['label_space_ids']), 7)
        self.assertEqual(len(self.scene['spaces']), len(self.bundle['floor_entry']['spaces']))
        for key, scene_key in [('furnishings', 'annotation_objects'), ('cameras', 'annotation_cameras')]:
            expected = {r['annotation_id'] for r in self.bundle['annotations'][key]
                        if not r['deleted'] and r['data']['floor_key'] == 'floor5'}
            self.assertEqual({r['id'] for r in self.scene[scene_key]}, expected)
        self.assertEqual(len(self.scene['objects']), len({o['id'] for o in self.scene['objects']}))
        self.assertIn('EFTA00000291-000', self.rooms['bb']['photo_ids'])
        self.assertEqual({s['room_id'] for s in self.rooms['ff']['floor_surfaces']},
                         {'F5-FF-01', 'F5-FF-02', 'F5-FF-03', 'F5-ADDED-02'})
        self.assertEqual(len(self.rooms['ff']['room']), 4)
        self.assertEqual(next(s['label'] for s in self.scene['spaces'] if s['id'] == 'F5-FF-01'), 'Bedroom')
        self.assertTrue({'plotter', 'desktop-computer', 'shower'}.issubset({o['style'] for o in self.rooms['ff']['objects']}))
        self.assertTrue({'fridge', 'range', 'dishwasher'}.issubset({o['style'] for o in self.rooms['cc']['objects']}))
        kitchen = self.rooms['cc']
        units = [o for o in kitchen['objects'] if o['type'] == 'fitted_unit']
        self.assertEqual(len(units), 5)
        for unit in units:
            self.assertIn('EFTA00000302-000', unit['photo_ids'])
            self.assertIsNone(unit['revision'])
            self.assertNotIn(unit['id'], {o['id'] for o in kitchen['annotation_objects']})
            self.assertTrue(geometry(kitchen['room']).covers(geometry(unit['polygons'])))

    def test_plan_reference_omits_the_central_slab_and_keeps_other_voids(self):
        entry = self.bundle['floor_entry']
        annotations = self.bundle['annotations']
        elevation = self.bundle['studies']['ff']['floor']['floor_elevation_m']
        self.assertAlmostEqual(elevation, 19.9898)
        self.assertIsNone(entry['config']['floor_elevation_m'])
        structural = floor_scene(entry, annotations['furnishings'], annotations['cameras'],
                                 self.bundle['structural_config'], elevation,
                                 self.bundle['reference_files'][entry['config']['trace_image']],
                                 **self.bundle['structure_options'])
        self.assertEqual(structural['trace_path'], entry['config']['editor_image'])
        court = next(s for s in structural['spaces'] if s['id'] == 'F5-UNLABELLED-004')
        self.assertEqual(court['classification'], 'unknown')
        self.assertEqual(court['model_role'], 'plan_reference')
        self.assertFalse(court['surface_polygons'])
        self.assertGreater(geometry(court['polygons']).area, 30)
        self.assertLess(geometry(self.scene['floor']).intersection(geometry(in_feet(court['polygons']))).area, 1e-8)
        review = self.report['geometry_review']
        for key in ('stair_opening', 'lift_opening'):
            hole = geometry(in_feet(review[key]))
            self.assertGreater(hole.area, 10)
            self.assertLess(geometry(self.scene['floor']).intersection(hole).area, 1e-8)
        self.assertTrue(geometry(self.scene['floor']).covers(geometry(in_feet(review['stair_landing'])).representative_point()))
        scene, report, _, _ = assemble_floor(ROOT, self.bundle, structural=structural)
        self.assertEqual(json_bytes(scene), json_bytes(self.scene))
        detailed_floor(structural, scene, report)
        apply_building_geometry(structural, scene, report)
        self.assertEqual(structural['counts']['detailed_rooms'], 7)
        self.assertEqual(structural['detail']['origin_z_ft'], 0)
        self.assertFalse(court['surface_polygons'])
        self.assertEqual(structural['slabs'][0]['polygons'], metric(scene['floor']))
        self.assertAlmostEqual(structural['slabs'][0]['bottom_m'], -.4016)
        self.assertEqual(structural['lift_opening'], review['lift_opening'])

    def test_plan_alignment_uses_the_registered_background_in_the_trace_frame(self):
        floor = self.bundle['floor_entry']['config']
        background = floor['editor_image']
        frame = floor['trace_image']
        for scene in [self.scene, *self.rooms.values()]:
            self.assertEqual(scene['trace_path'], background)
            self.assertEqual(scene['trace_dimensions'], self.bundle['floor_entry']['dimensions_px'])
        for references in [self.report['source_checksums'],
                           *(room['reference_files'] for room in self.bundle['studies'].values())]:
            for path in (background, frame):
                self.assertEqual(references[path], digest((ROOT / path).read_bytes()))

    def test_supported_openings_remain_clear(self):
        openings = {opening['label']: opening for opening in self.scene['openings']}
        for label in ('Door_02', 'Door_11', 'Door_12', 'Door_14', 'Door_15', 'Door_16', 'Door_18', 'Window_01', 'Window_15'):
            self.assertIsNone(openings[label]['unresolved'], label)
            self.assertFalse(openings[label].get('plan_only'), label)
        for label in ('Door_03', 'Door_14'):
            self.assertEqual(openings[label]['review_status'], 'passage')
            self.assertFalse(openings[label]['fitting_parts'])
        self.assertAlmostEqual(openings['Door_11']['width_m'], .888, places=3)
        for label in ('Door_02', 'Door_06'):
            self.assertEqual(sum(p['role'] == 'leaf' and p['state'] == 'open'
                                 for p in openings[label]['fitting_parts']), 2)
        self.assertEqual(openings['Door_18']['id'], 'F5-A106-S13-SHOWER-DOOR')
        self.assertTrue(openings['Door_18']['fitting_parts'])
        self.assertEqual(openings['Window_17']['review_status'], 'unresolved')
        self.assertTrue(openings['OpenSpace_14']['plan_only'])
        walls = [(w['bottom_m'], w['top_m'], geometry(w['polygons'])) for w in self.scene['walls']]
        # Red walls replace the reviewed shell; their reported overlaps are left for the owner's sweep.
        swept = {c['label'] for c in self.report['red_walls']['openings_overlapping_red_walls']}
        for opening in openings.values():
            if opening['unresolved'] or opening.get('plan_only') or opening['label'] in swept:
                continue
            if opening['review_status'] != 'cut':
                continue
            span = LineString(opening['points_ft'])
            for low, high, wall in walls:
                if low < opening['top_m'] - 1e-8 and high > opening['bottom_m'] + 1e-8:
                    self.assertLess(wall.intersection(span).length, .1, opening['label'])

    def test_red_markup_supersedes_the_reviewed_shell_walls(self):
        spec = self.bundle['red_walls']
        self.assertEqual(spec['marker_style'], 'door-symbols')
        self.assertTrue(spec['parameters']['white_line_openings'])
        self.assertIn(spec['source_image'], self.bundle['reference_files'])
        # Six rear windows, three front bay windows and nine light-court windows.
        self.assertEqual(sum(o['kind'] == 'window' for o in spec['openings']), 16)
        self.assertEqual([c['action'] for c in spec['corrections']], [])
        self.assertTrue(self.scene['walls'] and all(w['kind'] == 'red markup' for w in self.scene['walls']))
        for room in self.rooms.values():
            self.assertTrue(all(w['kind'] == 'red markup' for w in room['walls'] if w.get('kind') != 'estimated parapet'))
        saved = {r['annotation_id'] for r in self.bundle['annotations']['furnishings'] if not r['deleted']
                 and r['data']['floor_key'] == 'floor5' and r['data']['shape_type'] in ('wall', 'wall_polygon')}
        self.assertEqual(set(self.report['red_walls']['superseded_wall_annotations']), saved)
        # The Door_15 correction keeps the FF suite reachable.
        self.assertFalse(any(sid.startswith(('F5-FF', 'F5-GG')) for sid in self.report['walk_connectivity']['isolated']))

    def test_frozen_replay_and_source_preservation(self):
        frozen = json.loads(json_bytes(self.bundle))
        replay, _, _, _ = assemble_floor(ROOT, frozen)
        self.assertEqual(json_bytes(replay), json_bytes(self.scene))
        frozen.pop('reviewed_geometry')
        legacy, _, _, _ = assemble_floor(ROOT, frozen)
        self.assertNotIn('slab_bottom_m', legacy)
        self.assertEqual(legacy['objects'], self.scene['objects'])
        self.assertEqual(legacy['cameras'], self.scene['cameras'])
        frozen['reference_files']['house-plan/_room-evidence/level-elevations.json'] = 'stale'
        with self.assertRaisesRegex(ValueError, 'Stale Floor 5 source checksum'):
            assemble_floor(ROOT, frozen)
        with self.assertRaisesRegex(ValueError, 'requires captured Floor 1 through 5'):
            build({'schema_version': '1.9.0', 'config': {'schema_version': '1.4.0'}}, ROOT)
        self.assertEqual({p: digest(p.read_bytes()) for p in self.before}, self.before)
