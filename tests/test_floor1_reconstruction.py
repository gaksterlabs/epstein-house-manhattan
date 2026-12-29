"""Explicit room extensions, fitted counters, shared floor shell and frozen replay."""
import copy
import json
from pathlib import Path
import sys
import unittest

from shapely.geometry import LineString, Point, Polygon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from reconstruct_room import FT, bind_opening, build_scene, json_bytes, serialize_polygons, wall_layers
from reconstruct_floor1 import apply_entry_stairs, capture_floor, combined_scene, geometry, navigation
from reconstruct_building import build as build_building, detailed_floor, floor_scene, metric
import test_reconstruction as reconstruction_fixture


class RoomExtensionTests(unittest.TestCase):
    def setUp(self):
        self.fixture = reconstruction_fixture.SnapshotTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.bundle = copy.deepcopy(self.fixture.bundle)

    def test_explicit_extension_keeps_source_outline_and_adapter_check(self):
        self.bundle['config']['boundary_extensions_px'] = [[[9, 4], [12, 4], [12, 6], [9, 6]]]
        scene, report = build_scene(self.bundle, self.fixture.root)
        self.assertTrue(geometry(scene['room']).covers(Point(11, 5)))
        self.assertFalse(geometry(scene['source_boundary_px']).covers(Point(11, 5)))
        self.assertAlmostEqual(report['alignment']['legacy_boundary_hausdorff_m'], 0)
        self.assertEqual(report['warnings'], [])

    def test_shared_polygon_wall_survives_the_corridor_shell_replacement(self):
        room, report = build_scene(self.bundle, self.fixture.root)
        polygon_ft = [[12,1],[14,1],[14,2],[13,2],[13,4],[12,4]]
        polygon_m = [[x * FT, y * FT] for x, y in polygon_ft]
        marker = {'id': 'wall', 'type': 'wall_polygon', 'label': 'Corridor wall',
                  'points': polygon_m, 'points_px': polygon_ft, 'confidence': 'possible',
                  'revision': 1, 'photo_ids': [], 'notes': ''}
        structural = {'floor': [], 'voids': [], 'spaces': [], 'openings': [], 'objects': [marker],
                      'walls': [{'bottom_m': 0, 'top_m': 3, 'polygons': serialize_polygons(Polygon(polygon_m))}]}
        bundle = {'floor_entry': {'spaces': []}, 'template_code': 'a',
                  'studies': {'a': self.bundle}, 'annotations': self.bundle['annotations'],
                  'shared_study': {'config': {'service_corridor_extension_m': [11 * FT, 0, 15 * FT, 5 * FT]}}}
        scene, _ = combined_scene(bundle, {'a': room}, {'a': report}, structural=structural)
        walls = geometry([p for layer in scene['walls'] for p in layer['polygons']])
        self.assertAlmostEqual(walls.intersection(Polygon(polygon_ft)).area, Polygon(polygon_ft).area)
        self.assertFalse(walls.covers(Point(13.5, 3)))
        self.assertTrue(geometry(scene['wall_footprints_px']).equals(Polygon(marker['points_px'])))

    def test_disconnected_extension_fails(self):
        self.bundle['config']['boundary_extensions_px'] = [[[11, 4], [12, 4], [12, 6], [11, 6]]]
        with self.assertRaisesRegex(ValueError, 'disconnected'):
            build_scene(self.bundle, self.fixture.root)

    def test_multipart_source_keeps_both_components_and_the_gap(self):
        self.bundle['room']['geometry_px'] = {'type': 'MultiPolygon', 'coordinates': [
            [[[0, 0], [4, 0], [4, 10], [0, 10], [0, 0]]],
            [[[6, 0], [10, 0], [10, 10], [6, 10], [6, 0]]]]}
        scene, _ = build_scene(self.bundle, self.fixture.root)
        self.assertEqual(len(scene['room']), 2)
        self.assertFalse(geometry(scene['room']).covers(Point(5, 5)))

    def test_counter_cutout_does_not_change_saved_footprint(self):
        first = self.bundle['annotations']['furnishings'][0]
        first['data'].update(points_px=[[5, 5], [9, 5], [9, 9], [5, 9]], label='Counter')
        second = copy.deepcopy(first)
        second['annotation_id'] = 'OBJ-000000000002'
        second['data'].update(feature_id=second['annotation_id'], points_px=[[6, 6], [7, 6], [7, 7], [6, 7]], label='Sink', shape_type='sink')
        self.bundle['annotations']['furnishings'].append(second)
        c = self.bundle['config']
        c['object_ids'].append(second['annotation_id'])
        c['objects'][first['annotation_id']] = {'style': 'counter', 'placement': 'floor', 'major': True,
                                                'bottom_m': 0, 'height_m': .9, 'footprint_cutouts': [second['annotation_id']]}
        c['objects'][second['annotation_id']] = {'style': 'sink', 'placement': 'floor', 'major': True, 'bottom_m': 0, 'height_m': .91}
        before = json_bytes(self.bundle)
        scene, _ = build_scene(self.bundle, self.fixture.root)
        counter = scene['objects'][0]
        # The fixture adapter reflects Y about 10 feet.
        self.assertFalse(geometry(counter['polygons']).covers(Point(6.5, 3.5)))
        self.assertAlmostEqual(geometry(counter['polygons']).area, 15)
        self.assertEqual(len(counter['points_ft']), 4)
        self.assertEqual(before, json_bytes(self.bundle))

    def test_missing_counter_cutout_source_fails(self):
        self.bundle['config']['objects'][self.fixture.obj_id]['footprint_cutouts'] = ['missing']
        with self.assertRaisesRegex(ValueError, 'selected source footprint'):
            build_scene(self.bundle, self.fixture.root)

    def test_explicit_corner_clearance_removes_only_bound_return_below_head(self):
        def host(hid, a, b):
            line = LineString([a, b])
            return {'id': hid, 'line': line, 'polygon': line.buffer(.2, cap_style='square'), 'thickness_px': .4, 'height_m': 3}
        hosts = {'front': host('front', (0, 0), (4, 0)), 'return': host('return', (0, 0), (0, 3)),
                 'other': host('other', (3, 1), (3, 3))}
        record = {'data': {'points_px': [[0, 0], [2, 0]]}}
        binding, _ = bind_opening(record, hosts, 'front', .2)
        opening = {'binding': binding, 'bottom_m': 0, 'top_m': 2}
        uncut = wall_layers(hosts, [opening], {'wall_height_m': 3})
        self.assertTrue(uncut[0]['geometry'].covers(Point(.1, 0)))
        binding['clearance_host_ids'] = ['return']
        cut = wall_layers(hosts, [opening], {'wall_height_m': 3})
        self.assertFalse(cut[0]['geometry'].covers(Point(.1, 0)))
        self.assertTrue(cut[-1]['geometry'].covers(Point(.1, 0)))
        self.assertTrue(cut[0]['geometry'].covers(Point(3, 2)))


@unittest.skipUnless((ROOT / 'house-plan/_review-data/annotations.sqlite3').exists(), 'Local owner evidence required')
class FloorIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.database = ROOT / 'house-plan/_review-data/annotations.sqlite3'
        cls.before = cls.database.read_bytes()
        cls.bundle = capture_floor(ROOT, cls.database)
        cls.scenes, cls.reports = {}, {}
        for code, item in cls.bundle['studies'].items():
            cls.scenes[code], cls.reports[code] = build_scene({**item, 'annotations': cls.bundle['annotations']}, ROOT)
        cls.shared, _ = build_scene({**cls.bundle['shared_study'], 'annotations': cls.bundle['annotations']}, ROOT)
        cls.scene, cls.report = combined_scene(cls.bundle, cls.scenes, cls.reports, cls.shared)

    def test_red_markup_supersedes_wall_annotations(self):
        from reconstruct_floor1 import assemble_floor
        spec = self.bundle['red_walls']
        self.assertEqual(spec['marker_style'], 'door-symbols')
        self.assertIn(spec['source_image'], self.bundle['reference_files'])
        self.assertEqual(spec['skipped_markers'], [])
        windows = [Polygon(o['fill_px']['coordinates'][0]) for o in spec['openings'] if o['kind'] == 'window']
        doors = [Polygon(o['fill_px']['coordinates'][0]) for o in spec['openings'] if o['kind'] == 'door']
        self.assertEqual(len(windows), 6)
        # The front door gap in the street wall is a door, not a window.
        self.assertFalse(any(w.intersects(d) for w in windows for d in doors))
        self.assertEqual([c['action'] for c in spec['corrections']], ['add_door', 'add_door'])
        scene, report, rooms, _ = assemble_floor(ROOT, copy.deepcopy(self.bundle))
        walls = [w for w in scene['walls'] if w.get('kind') != 'estimated parapet']
        self.assertTrue(walls and all(w['kind'] == 'red markup' for w in walls))
        for room in rooms.values():
            self.assertTrue(all(w['kind'] == 'red markup' for w in room['walls'] if w.get('kind') != 'estimated parapet'))
        saved = {r['annotation_id'] for r in self.bundle['annotations']['furnishings'] if not r['deleted']
                 and r['data']['floor_key'] == 'floor1' and r['data']['shape_type'] in ('wall', 'wall_polygon')}
        self.assertEqual(set(report['red_walls']['superseded_wall_annotations']), saved)
        self.assertTrue(all(c['overlap_ft'] < .5 for c in report['red_walls']['openings_overlapping_red_walls']
                            if c['type'] == 'door'))

    def test_all_nine_rooms_and_nineteen_current_spaces_are_present(self):
        self.assertEqual(set(self.scenes), set('abcdefghi'))
        self.assertEqual(len(self.scene['spaces']), 19)
        self.assertEqual(len(self.scene['floor_surfaces']), 9)
        self.assertTrue({'toilet', 'sink', 'shower'}.issubset({o['style'] for o in self.shared['objects']}))
        self.assertEqual(len(navigation()), 10)
        for link in navigation():
            self.assertTrue(link['url'].endswith('/index.html'))

    def test_new_rooms_have_supported_openings_and_explicit_display_roles(self):
        for code, count in [('c', 2), ('e', 2), ('f', 7), ('g', 7), ('h', 1), ('i', 1)]:
            with self.subTest(room=code):
                self.assertEqual(sum(not o['unresolved'] for o in self.scenes[code]['openings']), count)
                self.assertTrue(self.scenes[code]['objects'])
                self.assertEqual(self.reports[code]['warnings'], [] if code != 'i' else [
                    'Room boundary differs from the legacy model by more than 5 cm; inspect alignment'])
        tagged = {r['annotation_id'] for r in self.bundle['annotations']['furnishings']
                  if not r['deleted'] and r['data']['floor_key'] == 'floor1'
                  and r['data']['shape_type'] in ('door', 'window', 'open_space')}
        self.assertEqual(tagged, {o['id'] for o in self.scene['openings']})
        self.assertEqual(sum(o.get('plan_only', False) for o in self.scene['openings']), 4)
        for opening in self.scene['openings']:
            if opening.get('plan_only') or opening['unresolved']:
                continue
            line = LineString(opening['points_ft'])
            for wall in self.scene['walls']:
                if wall['bottom_m'] >= opening['top_m'] or wall['top_m'] <= opening['bottom_m']:
                    continue
                self.assertLess(geometry(wall['polygons']).intersection(line).length, .01,
                                f"Combined wall obstructs {opening['label']}")

    def test_elevator_remains_a_shaft_and_stair_gallery_remains_separate(self):
        shaft = next(s for s in self.scene['spaces'] if s['classification'] == 'elevator_shaft')
        self.assertFalse(geometry(self.scene['room']).covers(geometry(shaft['polygons']).centroid))
        self.assertEqual(self.scene['staircase'], self.scenes['d']['staircase'])
        self.assertEqual(self.scene['hall_bounds_ft'], self.scenes['d']['bounds_ft'])

    def test_service_corridor_floor_reaches_kitchen_wall_with_the_partition_retained(self):
        floor = geometry(self.scene['floor'])
        wall = geometry([p for w in self.scene['walls'] if w['bottom_m'] < 1.5 < w['top_m'] for p in w['polygons']])
        corridor = Point(13 / .3048, 19.96 / .3048)
        partition = Point(13 / .3048, 20.21 / .3048)
        self.assertTrue(floor.covers(corridor))
        self.assertFalse(wall.covers(corridor))
        self.assertTrue(wall.covers(partition))

    def test_entry_steps_sink_the_street_landing_without_changing_room_scenes(self):
        spec = self.bundle['structural_config']['entry_stairs'][0]
        scene, rooms_before = copy.deepcopy(self.scene), copy.deepcopy(self.scenes)
        apply_entry_stairs(scene, [spec])
        stair = scene['entry_stairs'][0]
        self.assertEqual(self.scenes, rooms_before)
        self.assertEqual((stair['along'], stair['risers'], stair['drop_m']), ('y', 8, 1.3208))
        # The street doors are at the low end; the landing, then the steps, rise toward the hall.
        self.assertLess(stair['low_m'], stair['foot_m'])
        self.assertLess(stair['foot_m'], stair['head_m'])
        self.assertTrue(stair['side_m'][0] <= stair['door_m'][0] < stair['door_m'][1] <= stair['side_m'][1])
        ft = 1 / .3048
        landing, upper = Point(sum(stair['side_m']) / 2 * ft, (stair['low_m'] + .5) * ft), Point(sum(stair['side_m']) / 2 * ft, (stair['head_m'] + .5) * ft)
        for key in ('room', 'floor'):
            self.assertTrue(geometry(self.scene[key]).covers(landing))
            self.assertFalse(geometry(scene[key]).covers(landing))
            self.assertTrue(geometry(scene[key]).covers(upper))
        lowered = {o['id']: o['bottom_m'] for o in scene['openings'] if o['bottom_m'] < 0}
        self.assertEqual(lowered, {i: -1.3208 for i in spec['street_door_ids']})
        self.assertTrue(all(o['bottom_m'] == 0 for o in self.scene['openings'] if o['id'] in spec['street_door_ids']))
        self.assertEqual(scene['annotation_objects'], self.scene['annotation_objects'])
        self.assertEqual(scene['spaces'], self.scene['spaces'])
        footprint = list(landing.buffer(.1).envelope.exterior.coords)[:-1]
        part = {'bottom_m': .2, 'top_m': .9}
        fixture = {'points_ft': footprint, 'bottom_m': 0, 'fixture_parts': [part]}
        with_fixture = {**copy.deepcopy(self.scene), 'objects': [fixture]}
        apply_entry_stairs(with_fixture, [spec])
        lowered_part = with_fixture['objects'][0]['fixture_parts'][0]
        self.assertAlmostEqual(lowered_part['bottom_m'], .2 - stair['drop_m'])
        self.assertAlmostEqual(lowered_part['top_m'], .9 - stair['drop_m'])
        self.assertEqual(fixture['fixture_parts'], [{'bottom_m': .2, 'top_m': .9}])
        for change, message in (({'stair_object_id': 'missing'}, 'evidence is missing'), ({'risers': 1}, 'Invalid entry stair')):
            with self.assertRaisesRegex(ValueError, message):
                apply_entry_stairs(copy.deepcopy(self.scene), [{**spec, **change}])

    def test_hanging_sculpture_is_in_room_d_and_the_floor_overview(self):
        spec = self.bundle['studies']['d']['config']['hanging_sculptures'][0]
        figure = self.scenes['d']['hanging_sculptures'][0]
        self.assertEqual(self.scene['hanging_sculptures'], [figure])
        self.assertFalse(any('hanging_sculptures' in self.scenes[c] for c in 'abcefghi'))
        self.assertEqual((figure['type'], figure['height_m'], figure['feet_m']), ('hanging sculpture', 1.73, spec['feet_m']))
        self.assertTrue(set(figure['photo_ids']) <= set(self.scenes['d']['photos']))
        self.assertGreater(len(figure['photo_ids']), 3)
        # The figure hangs in the open well: inside the hall and clear of the floor 2 gallery.
        point = Point(*(v / .3048 for v in figure['point_m']))
        self.assertTrue(geometry(self.scenes['d']['room']).covers(point))
        self.assertFalse(geometry(self.scenes['d']['staircase']['upper_landing']).covers(point))
        for change in ({'point_px': [5, 5]}, {'ceiling_m': 5}, {'tail_m': -1}):
            item = copy.deepcopy(self.bundle['studies']['d'])
            item['config']['hanging_sculptures'][0].update(change)
            with self.assertRaisesRegex(ValueError, 'Invalid hanging sculpture'):
                build_scene({**item, 'annotations': self.bundle['annotations']}, ROOT)

    def test_shared_transaction_and_authored_data_are_preserved(self):
        self.assertEqual(self.before, self.database.read_bytes())
        self.assertTrue(all('annotations' not in b for b in self.bundle['studies'].values()))
        frozen = copy.deepcopy(self.bundle)
        replay, _ = build_scene({**frozen['studies']['g'], 'annotations': frozen['annotations']}, ROOT)
        self.assertEqual(replay, self.scenes['g'])

    def test_building_uses_the_same_shell_fittings_stairs_and_native_records(self):
        entry = self.bundle['floor_entry']
        structural = floor_scene(entry, self.bundle['annotations']['furnishings'], self.bundle['annotations']['cameras'],
                                 self.bundle['structural_config'], 0, self.bundle['reference_files'][entry['config']['trace_image']])
        before = json_bytes(self.scene)
        source_objects = copy.deepcopy(structural['objects'])
        detailed_floor(structural, self.scene, self.report)
        self.assertEqual(structural['objects'], source_objects)
        self.assertEqual(structural['walls'], [{**w, 'polygons':metric(w['polygons'])} for w in self.scene['walls']])
        self.assertAlmostEqual(geometry(structural['floor']).area, geometry(self.scene['room']).area * .3048**2)
        self.assertEqual(structural['counts']['detailed_rooms'], 9)
        self.assertEqual(structural['detail']['objects'], self.scene['objects'])
        self.assertEqual(structural['detail']['staircase'], self.scene['staircase'])
        self.assertEqual(structural['detail']['origin_z_ft'], 0)
        self.assertEqual(structural['detail']['root_offset'], [0,0,0])
        self.assertGreater(structural['vertical_bounds_m'][1], 8)
        self.assertEqual(structural['closets'], [], 'detailed hosts replace the schematic closet shells')
        self.assertTrue(all(not o['status'].startswith('unresolved') for o in structural['openings']))
        self.assertEqual(before, json_bytes(self.scene), 'embedding never changes the standalone scene')

    def test_building_frozen_room_input_replays_without_new_annotation_reads(self):
        from unittest.mock import patch
        cfg = copy.deepcopy(self.bundle['structural_config'])
        cfg.pop('elevation_schedule', None)
        study = {k:v for k,v in self.bundle.items() if k != 'annotations'}
        bundle = {'schema_version':'1.2.0', 'config':cfg, 'floor1_study':study,
                  'floors':[self.bundle['floor_entry']], 'annotations':self.bundle['annotations'],
                  'source_checksums':self.bundle['reference_files'], 'photos':{},
                  'vertical_evidence':{'candidate_building_elevations':{'values':[
                      {'candidate_project_floor_key':'floor1','elevation_m':0}]}}}
        with patch('reconstruct_building.read_annotations', side_effect=AssertionError('Replay read live annotations')):
            live = build_building(bundle, ROOT)
            replay = build_building(json.loads(json_bytes(bundle)), ROOT)
        self.assertEqual(json_bytes(live), json_bytes(replay))
        self.assertEqual(live['floors'][0]['detail']['objects'], self.scene['objects'])


if __name__ == '__main__':
    unittest.main()
