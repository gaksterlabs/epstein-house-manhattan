"""Floor 3 source preservation, evidence selection, openings and frozen assembly."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from shapely.geometry import LineString

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from reconstruct_room import capture, build_scene, digest, json_bytes, read_json
from reconstruct_floor1 import geometry
from reconstruct_floor3 import capture_floor, assemble_floor, navigation
from reconstruct_building import detailed_floor, floor_scene, build as building_scene
import test_reconstruction as reconstruction_fixture


class StudyAdapterTests(unittest.TestCase):
    def setUp(self):
        self.fixture = reconstruction_fixture.SnapshotTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)

    def test_schedule_adapter_is_frozen_and_pinned_without_changing_native_floor(self):
        f = self.fixture
        path = 'house-plan/_room-evidence/levels.json'
        f.write(path, {'datum': {'ground_elevation_inches': 60},
                       'levels': [{'level_id':'third', 'elevation_inches':491.75}]})
        config = copy.deepcopy(f.config)
        config['elevation_reference'] = {'path':path, 'level_id':'third'}
        before = (f.root / 'house-plan/_spatial-reference/floors.json').read_bytes()
        bundle = capture(f.root, config, f.store.path)
        self.assertAlmostEqual(bundle['floor']['floor_elevation_m'], 10.96645)
        self.assertEqual(before, (f.root / 'house-plan/_spatial-reference/floors.json').read_bytes())
        self.assertIn(path, bundle['reference_files'])
        f.write(path, {'datum': {'ground_elevation_inches': 60},
                       'levels': [{'level_id':'third', 'elevation_inches':500}]})
        with self.assertRaisesRegex(ValueError, 'Stale source checksum'):
            build_scene(bundle, f.root)

    def test_intentionally_plan_only_object_keeps_its_source_without_a_solid(self):
        f = self.fixture
        bundle = copy.deepcopy(f.bundle)
        bundle['config']['plan_only_object_ids'] = [f.obj_id]
        scene, report = build_scene(bundle, f.root)
        self.assertEqual(scene['objects'], [])
        self.assertEqual(scene['annotation_objects'][0]['id'], f.obj_id)
        self.assertFalse(any('display role' in w for w in report['warnings']))
        bundle['config']['plan_only_object_ids'] = ['missing']
        with self.assertRaisesRegex(ValueError, 'Plan-only objects'):
            build_scene(bundle, f.root)


@unittest.skipUnless((ROOT / 'house-plan/_review-data/annotations.sqlite3').exists(), 'Local owner evidence required')
class Floor3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.database = ROOT / 'house-plan/_review-data/annotations.sqlite3'
        paths = [cls.database, ROOT / 'house-plan/_spatial-reference/floors.json',
                 ROOT / 'house-plan/_room-boundaries/floor3.json', ROOT / 'house-plan/_room-corrections/floor3.json',
                 ROOT / 'house-plan/_room-names.json', ROOT / '3d-models/9E71_3d_viewer_offline.html']
        cls.before = {p: digest(p.read_bytes()) for p in paths}
        cls.bundle = capture_floor(ROOT, cls.database)
        cls.scene, cls.report, cls.rooms, cls.reports = assemble_floor(ROOT, cls.bundle)

    def test_seven_rooms_current_spaces_fittings_and_all_saved_markers(self):
        self.assertEqual(set(self.rooms), set('pqrstuv'))
        self.assertEqual(len(self.scene['spaces']), len(self.bundle['floor_entry']['spaces']))
        self.assertEqual(len(navigation()), 8)
        self.assertEqual(len(self.scene['label_space_ids']), 7)
        surfaces = {s['room_id']: s for s in self.rooms['p']['floor_surfaces']}
        self.assertNotEqual(surfaces['F3-P-01']['color'], surfaces['F3-P-02']['color'])
        types = {o['style'] for o in self.scene['objects']}
        self.assertTrue({'bed', 'massage-table', 'wardrobe', 'steam-room', 'toilet', 'sink', 'shower'}.issubset(types))
        ids = {r['annotation_id'] for r in self.bundle['annotations']['furnishings']
               if not r['deleted'] and r['data']['floor_key'] == 'floor3'}
        self.assertEqual(ids, {o['id'] for o in self.scene['annotation_objects']})
        tagged = {r['annotation_id'] for r in self.bundle['annotations']['furnishings']
                  if r['annotation_id'] in ids and r['data']['shape_type'] in ('door', 'window', 'open_space')}
        self.assertEqual(tagged, {o['id'] for o in self.scene['openings']})
        # R and T fittings come from saved records that state their drawing or photograph evidence.
        for code in 'rt':
            self.assertTrue(self.rooms[code]['objects'])
            for obj in self.rooms[code]['objects']:
                self.assertIn('EFTA', obj['notes'], obj['label'])
                self.assertIn(obj['confidence'], ('possible', 'probable', 'confirmed'), obj['label'])

    def test_court_roof_reaches_its_room_and_the_floor_overview_only(self):
        specs = self.bundle['structural_config'].get('court_roofs', [])
        self.assertEqual([r['id'] for r in specs], ['F3-BATH-COURT-ROOF'])
        self.assertEqual(self.bundle['studies']['t']['config']['court_roofs'], specs)
        roof = self.rooms['t']['court_roofs'][0]
        self.assertEqual(self.scene['court_roofs'], [roof])
        self.assertFalse(any('court_roofs' in self.rooms[c] for c in 'pqrsuv'))
        court = geometry(next(s['polygons'] for s in self.scene['spaces'] if s['id'] == roof['space_id']))
        x0, y0, x1, y1 = (v * .3048 for v in court.bounds)
        for actual, expected in zip([*roof['center_m'], *roof['half_m']],
                                    [(x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2]):
            self.assertAlmostEqual(actual, expected, places=6)
        self.assertEqual(roof['wall_top_m'], self.rooms['t']['display_estimates']['wall_height_m'])
        older = copy.deepcopy(self.bundle['studies']['t'])
        del older['config']['court_roofs'], older['room']['court_roof_regions_px']
        scene, _ = build_scene({**older, 'annotations': self.bundle['annotations']}, ROOT)
        self.assertNotIn('court_roofs', scene)

    def test_preview_elevation_preserves_active_frame_and_saved_names(self):
        native = next(f for f in read_json(ROOT / 'house-plan/_spatial-reference/floors.json')['floors'] if f['key'] == 'floor3')
        self.assertIsNone(native['floor_elevation_m'])
        for item in self.bundle['studies'].values():
            self.assertAlmostEqual(item['floor']['floor_elevation_m'], 10.96645)
        self.assertEqual(next(s for s in self.scene['spaces'] if s['id']=='F3-V-01')['label'], 'Sitting Room')
        self.assertIn('bed', {o['style'] for o in self.rooms['v']['objects']})
        self.assertTrue(all(digest(p.read_bytes()) == h for p, h in self.before.items()))

    def test_supported_openings_clear_every_combined_wall(self):
        # With red wall markup, openings that overlap red walls are reported for review instead.
        reported = {c['id'] for c in self.report.get('red_walls', {}).get('openings_overlapping_red_walls', [])}
        tolerance = .1 if 'red_walls' in self.report else .01  # Painted markup is accurate to about an inch.
        for op in self.scene['openings']:
            if op['unresolved'] or op.get('plan_only') or op['id'] in reported:
                continue
            for wall in self.scene['walls']:
                if wall['bottom_m'] >= op['top_m'] or wall['top_m'] <= op['bottom_m']:
                    continue
                self.assertLess(geometry(wall['polygons']).intersection(LineString(op['points_ft'])).length, tolerance, op['label'])
        self.assertTrue(any(o['label']=='Door_07' and o['unresolved'] for o in self.scene['openings']))
        # Doors 18 and 19 close the pantry passage with explicit door-frame partitions.
        for label in ('Door_18', 'Door_19'):
            self.assertTrue(any(o['label']==label and not o['unresolved'] and o['host_id']==f'door-{label[-2:]}-frame' for o in self.scene['openings']), label)

    def test_red_markup_supersedes_wall_annotations(self):
        spec = self.bundle['red_walls']
        self.assertIsNotNone(spec)
        self.assertIn(spec['source_image'], self.bundle['reference_files'])
        walls = [w for w in self.scene['walls'] if w.get('kind') != 'estimated parapet']
        self.assertTrue(walls and all(w['kind'] == 'red markup' for w in walls))
        self.assertEqual(self.scene['wall_source']['sha256'], spec['source_sha256'])
        for room in self.rooms.values():
            self.assertTrue(all(w['kind'] == 'red markup' for w in room['walls'] if w.get('kind') != 'estimated parapet'))
        saved = {r['annotation_id'] for r in self.bundle['annotations']['furnishings'] if not r['deleted']
                 and r['data']['floor_key'] == 'floor3' and r['data']['shape_type'] in ('wall', 'wall_polygon')}
        self.assertEqual(set(self.report['red_walls']['superseded_wall_annotations']), saved)
        # Owner correction: Door_13 opens the P suite shower through the markup.
        self.assertNotIn('Door_13', {c['label'] for c in self.report['red_walls']['openings_overlapping_red_walls']})
        door = next(o for o in self.scene['openings'] if o['label'] == 'Door_13')
        head = [w for w in walls if w['bottom_m'] >= self.scene['display_estimates']['door_height_m']]
        self.assertTrue(all(geometry(w['polygons']).intersection(LineString(door['points_ft'])).length > .5 for w in head))

    def test_frozen_replay_never_reads_annotations_and_retains_separate_components(self):
        frozen = copy.deepcopy(self.bundle)
        with patch('reconstruct_floor3.read_annotations', side_effect=AssertionError('Replay read live data')):
            replay, _, _, _ = assemble_floor(ROOT, frozen)
        self.assertEqual(json_bytes(replay), json_bytes(self.scene))
        self.assertEqual(len(self.rooms['r']['room']), 2)
        self.assertGreaterEqual(len(self.rooms['p']['room']), 2)
        for code in ['r', 't', 'u']:
            self.assertLess(self.reports[code]['alignment']['legacy_boundary_hausdorff_m'], .001,
                            'Ancillary selection must not inflate labelled-component alignment')
        for p, h in self.before.items():
            self.assertEqual(digest(p.read_bytes()), h, str(p))

    def test_building_embedding_keeps_voids_and_works_without_a_detailed_stair(self):
        floor = floor_scene(self.bundle['floor_entry'], self.bundle['annotations']['furnishings'],
                            self.bundle['annotations']['cameras'], self.bundle['structural_config'], 10.96645,
                            self.bundle['reference_files'][self.bundle['floor_entry']['config']['trace_image']])
        before = json_bytes(self.scene)
        detailed_floor(floor, self.scene, self.report)
        self.assertEqual(floor['counts']['detailed_rooms'], 7)
        self.assertEqual(floor['detail']['origin_z_ft'], 0)
        self.assertAlmostEqual(floor['vertical_bounds_m'][1], 3.55)
        voids = geometry(floor['voids'])
        self.assertLess(geometry(floor['floor']).intersection(voids).area, 1e-8)
        self.assertEqual(before, json_bytes(self.scene))

    def test_stale_reference_and_incomplete_new_building_snapshot_are_rejected(self):
        bundle = copy.deepcopy(self.bundle)
        bundle['reference_files']['house-plan/_room-evidence/level-elevations.json'] = 'invalid'
        with self.assertRaisesRegex(ValueError, 'Stale Floor 3 source checksum'):
            assemble_floor(ROOT, bundle)
        with self.assertRaisesRegex(ValueError, 'requires captured floor 1 and floor 3'):
            building_scene({'schema_version':'1.3.0', 'config':{'schema_version':'1.1.0'}}, ROOT)


if __name__ == '__main__':
    unittest.main()
