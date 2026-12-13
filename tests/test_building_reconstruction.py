"""Independent geometry cases for the structural building preview."""
import math
import json
from copy import deepcopy
from pathlib import Path
import sys
import unittest

from shapely.affinity import rotate, scale
from shapely.geometry import LineString, Point, Polygon, box

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from reconstruct_building import candidate_opening, floor_scene, layers, stair_core


class BuildingGeometryTests(unittest.TestCase):
    def closet_fixture(self):
        entry, record, cfg = self.fixture('closet')
        record['annotation_id'] = 'OBJ-closet'
        record['data']['points_px'] = [[1,1],[3,1],[3,2],[1,2]]
        door = deepcopy(record)
        door['annotation_id'] = 'OBJ-door'
        door['data'].update(shape_type='door', points_px=[[1.5,1],[2.5,1]],
                            hinge_side='left', swing_side='out', door_leaves=2)
        return entry, [record, door], cfg

    def test_closet_is_hollow_with_cut_door_lintel_roof_and_open_paired_leaves(self):
        entry, records, cfg = self.closet_fixture()
        scene = floor_scene(entry, records, [], cfg, 0, 'hash')
        closet = scene['closets'][0]
        self.assertEqual(scene['counts']['closets'], 1)
        self.assertEqual(scene['openings'][0]['status'], 'candidate closet cut')
        self.assertEqual(scene['openings'][0]['closet_id'], 'OBJ-closet')
        def covers(z, xy):
            return any(Polygon(p['e'],p['h']).covers(Point(*xy)) for layer in closet['walls']
                       if layer['bottom_m'] <= z <= layer['top_m'] for p in layer['polygons'])
        self.assertFalse(covers(1, (2,1.5)), 'interior is empty')
        self.assertFalse(covers(1, (2,1.03)), 'door cuts through front panel')
        self.assertTrue(covers(2.2, (2,1.03)), 'lintel remains')
        self.assertTrue(covers(1, (2,1.97)), 'back panel remains')
        self.assertTrue(covers(1, (1.03,1.5)), 'side remains')
        self.assertTrue(any(Polygon(p['e'],p['h']).covers(Point(2,1.5)) for p in closet['roof']['polygons']))
        self.assertEqual(len(closet['doors'][0]['polygons']), 2)
        self.assertEqual(closet['door_pose_deg'], 75)
        self.assertEqual(closet['height_m'], 2.4)
        self.assertTrue(any(Polygon(p['e'],p['h']).covers(Point(2,1.5)) for p in scene['floor']))
        self.assertEqual(records[0]['data']['shape_type'], 'closet', 'input is never modified')

    def test_rotated_closet_and_offset_door_keep_native_positions(self):
        entry, records, cfg = self.closet_fixture()
        for r in records:
            geom = LineString(r['data']['points_px']) if r['data']['shape_type']=='door' else Polygon(r['data']['points_px'])
            if r['data']['shape_type']=='door':
                geom = LineString([(1.5,.96),(2.5,.96)])
            geom = rotate(geom, 37, origin=(2,1.5))
            r['data']['points_px'] = [list(p) for p in (geom.coords if geom.geom_type=='LineString' else list(geom.exterior.coords)[:-1])]
        before = deepcopy(records)
        scene = floor_scene(entry, records, [], cfg, 0, 'hash')
        self.assertEqual(scene['openings'][0]['closet_id'], 'OBJ-closet')
        self.assertEqual(scene['counts']['unresolved'], 0)
        self.assertEqual(records, before)

    def test_closet_door_swing_follows_native_plan_through_reflection(self):
        entry, records, cfg = self.closet_fixture()
        normal = floor_scene(entry, records, [], cfg, 0, 'hash')['closets'][0]['doors'][0]
        entry['config']['source_to_floor'] = [1,0,0,-1,0,0]
        reflected = floor_scene(entry, records, [], cfg, 0, 'hash')['closets'][0]['doors'][0]
        for expected, actual in zip(normal['polygons'], reflected['polygons']):
            expected = scale(Polygon(expected['e'],expected['h']), yfact=-1, origin=(0,0))
            actual = Polygon(actual['e'],actual['h'])
            self.assertLess(expected.symmetric_difference(actual).area, 1e-8)

    def test_closet_matching_rejects_ambiguous_or_overwide_doors(self):
        entry, records, cfg = self.closet_fixture()
        duplicate = deepcopy(records[0]); duplicate['annotation_id'] = 'OBJ-other'
        scene = floor_scene(entry, [*records, duplicate], [], cfg, 0, 'hash')
        self.assertEqual(scene['openings'][0]['status'], 'unresolved closet association')
        self.assertTrue(all(not c['doors'] for c in scene['closets']))
        self.assertEqual(len(scene['warnings']), 2)
        records[1]['data']['points_px'] = [[.5,1],[3.5,1]]
        scene = floor_scene(entry, records, [], cfg, 0, 'hash')
        self.assertEqual(scene['openings'][0]['status'], 'unresolved wall association')
        self.assertFalse(scene['closets'][0]['doors'])

    def test_generic_rectangle_is_not_interpreted_as_a_closet_and_plan_only_stays_flat(self):
        entry, records, cfg = self.closet_fixture()
        records[0]['data']['shape_type'] = 'rectangle'
        scene = floor_scene(entry, records, [], cfg, 0, 'hash')
        self.assertEqual(scene['closets'], [])
        self.assertEqual(scene['openings'][0]['status'], 'unresolved wall association')
        records[0]['data']['shape_type'] = 'closet'
        entry['config']['source_to_floor'] = None
        scene = floor_scene(entry, records, [], cfg, None, 'hash')
        self.assertEqual(scene['closets'], [])
        self.assertEqual(scene['objects'][0]['type'], 'closet')
        json.dumps(scene, allow_nan=False)

    def test_door_cut_is_clear_below_head_and_retains_lintel(self):
        wall = box(0, -.1, 6, .1)
        span = LineString([(2, 0), (3, 0)])
        ids, cut = candidate_opening(span, [{'id': 'w', 'line': LineString([(0, 0), (6, 0)]), 'thickness': .2}], .3, 18)
        self.assertEqual(ids, ['w'])
        result = layers(wall, [{'cut': cut, 'bottom': 0, 'top': 2.1}], 3)
        self.assertEqual(len(result), 2)
        self.assertAlmostEqual(result[0]['geometry'].area, 1.0)
        self.assertFalse(result[0]['geometry'].covers(Point(2.5, 0)))
        self.assertTrue(result[1]['geometry'].covers(Point(2.5, 0)))

    def test_rotated_window_keeps_sill_and_head(self):
        wall = rotate(box(0, -.1, 6, .1), 37, origin=(0, 0))
        axis = rotate(LineString([(0, 0), (6, 0)]), 37, origin=(0, 0))
        span = rotate(LineString([(2, 0), (3, 0)]), 37, origin=(0, 0))
        _, cut = candidate_opening(span, [{'id': 'rotated', 'line': axis, 'thickness': .2}], .3, 18)
        result = layers(wall, [{'cut': cut, 'bottom': .8, 'top': 2.3}], 3)
        p = rotate(Point(2.5, 0), 37, origin=(0, 0))
        self.assertTrue(result[0]['geometry'].covers(p))
        self.assertFalse(result[1]['geometry'].covers(p))
        self.assertTrue(result[2]['geometry'].covers(p))

    def test_wrong_direction_or_distant_wall_is_unresolved(self):
        host = {'id': 'w', 'line': LineString([(0, 0), (6, 0)]), 'thickness': .2}
        for line in [LineString([(2, -1), (2, 1)]), LineString([(2, 2), (3, 2)])]:
            self.assertEqual(candidate_opening(line, [host], .3, 18), ([], None))

    def test_offset_marker_cuts_through_far_wall_face(self):
        axis = LineString([(0, .35), (6, .35)])
        wall = box(0, .25, 6, .45)
        _, cut = candidate_opening(LineString([(2,0),(3,0)]), [{'id':'offset','line':axis,'thickness':.2}], .3, 18)
        self.assertIsNotNone(cut)
        self.assertFalse(wall.difference(cut).covers(Point(2.5,.44)))

    def test_stair_core_preserves_landing_coverage(self):
        footprint = box(0, 0, 4, 6)
        core = stair_core(footprint, .5)
        slab = footprint.difference(core)
        self.assertAlmostEqual(core.area, 6)
        self.assertAlmostEqual(slab.area, 18)
        self.assertFalse(slab.covers(Point(2, 3)))
        self.assertTrue(slab.covers(Point(.3, 3)))

    def fixture(self, shape_type='open_space'):
        entry = {'config': {'key': 'floor1', 'floor_id': 'F1', 'source_to_floor': [1,0,0,1,0,0],
                           'floor_to_building': [1,0,0,1,0,0], 'trace_image': 'trace.jpg'},
                 'dimensions_px': [10, 10], 'spaces': [{'id': 'F1-A', 'label': 'Room', 'classification': 'unknown',
                    'authored': True, 'corrected': True, 'geometry': {'type':'Polygon','coordinates':[[[0,0],[6,0],[6,6],[0,6],[0,0]]]}}]}
        record = {'annotation_id':'OBJ-one','revision':1,'deleted':False,'data':{
            'floor_key':'floor1','frame':{'trace_image':'trace.jpg','trace_sha256':'hash','dimensions_px':[10,10],'coordinate_frame':'native_trace_pixels'},
            'shape_type':shape_type,'label':'Passage','points_px':[[2,-.2],[3,-.2],[3,.2],[2,.2]]}}
        config = {'wall_thickness_m':.2,'wall_height_m':3,'slab_thickness_m':.18,'door_height_m':2.1,
                  'window_sill_m':.8,'window_head_m':2.3,'opening_tolerance_m':.3,'opening_angle_deg':18,
                  'stairs':{},'candidate_void_spaces':{},'stair_core_scale':.68}
        return entry, record, config

    def test_open_space_cuts_wall_but_never_floor(self):
        entry, record, cfg = self.fixture()
        scene = floor_scene(entry, [record], [], cfg, 0, 'hash')
        self.assertEqual(scene['openings'][0]['status'], 'candidate passage')
        self.assertEqual(scene['voids'], [])
        self.assertTrue(any(Polygon(p['e'],p['h']).covers(Point(2.5,.05)) for p in scene['floor']))
        self.assertFalse(any(Polygon(p['e'],p['h']).covers(Point(2.5,0)) for layer in scene['walls'] for p in layer['polygons']))

    def test_stale_frame_is_rejected_deleted_object_ignored(self):
        entry, record, cfg = self.fixture()
        with self.assertRaisesRegex(ValueError,'Stale annotation'):
            floor_scene(entry,[record],[],cfg,0,'new-hash')
        record['deleted'] = True
        self.assertEqual(floor_scene(entry,[record],[],cfg,0,'new-hash')['objects'],[])

    def test_stair_hole_is_not_covered_by_room_display_surface(self):
        entry, _, cfg = self.fixture()
        cfg['stairs'] = {'grand': {'label':'Grand','color':'#b48241','spaces':{'floor1':'F1-A'},'opening_floors':['floor1']}}
        result = floor_scene(entry,[],[],cfg,0,'hash')
        self.assertEqual(result['counts']['stair_cavities'],1)
        for polys in [result['floor'], result['spaces'][0]['surface_polygons']]:
            self.assertFalse(any(Polygon(p['e'],p['h']).covers(Point(3,3)) for p in polys))
            self.assertTrue(any(Polygon(p['e'],p['h']).covers(Point(.3,3)) for p in polys))

    def test_affine_transform_preserves_native_plan_overlay(self):
        entry, record, cfg = self.fixture()
        entry['config']['source_to_floor'] = [0,-1,1,0,10,20]
        entry['config']['floor_to_building'] = [2,0,0,2,0,0]
        result = floor_scene(entry,[record],[],cfg,5.172075,'hash')
        self.assertEqual(result['spaces'][0]['polygons'][0]['e'][0],[20,40])
        self.assertEqual(result['spaces'][0]['source_polygons'][0]['e'][0],[0,0])
        self.assertEqual(result['objects'][0]['points'][0],[19.6,36])
        self.assertEqual(result['objects'][0]['points_px'][0],[2,-.2])
        self.assertEqual(result['elevation_m'],5.172075)

    def test_unregistered_floor_retains_native_pixels_without_solids(self):
        entry, record, cfg = self.fixture()
        entry['config']['source_to_floor'] = None
        entry['config']['display_rotation_clockwise_deg'] = 90
        result = floor_scene(entry,[record],[],cfg,None,'hash')
        self.assertFalse(result['metric'])
        self.assertEqual(result['display_rotation_clockwise_deg'], 90)
        self.assertEqual(result['walls'],[])
        self.assertEqual(result['objects'][0]['points'][0],[2,-.2])

    def test_empty_reference_level_has_finite_view_bounds_without_invented_geometry(self):
        entry, _, cfg = self.fixture()
        entry['config']['source_to_floor'] = None
        entry['spaces'] = []
        result = floor_scene(entry, [], [], cfg, None, 'hash')
        self.assertEqual(result['bounds'], [0, 0, 10, 10])
        self.assertFalse(result['metric'])
        for key in ['spaces', 'floor', 'walls', 'openings', 'stairs']:
            self.assertEqual(result[key], [])
        json.dumps(result, allow_nan=False)


if __name__ == '__main__':
    unittest.main()
