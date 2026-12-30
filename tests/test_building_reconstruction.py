"""Independent geometry cases for the structural building preview."""
import math
import json
from copy import deepcopy
from pathlib import Path
import sys
import unittest

from shapely.affinity import rotate, scale
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from reconstruct_building import attach_court_roofs, attach_street_doors, build, cap_storeys, check_floor_gaps, clear_entry_pits, candidate_opening, connect_grand_stair, door_thresholds, floor_gaps, floor_scene, join_floor_walls, layers, metric, solid_floors, stair_core


class BuildingGeometryTests(unittest.TestCase):
    def test_door_thresholds_fill_the_slab_gap_under_doors_only(self):
        ring = lambda g: {'e': [list(p) for p in g.exterior.coords[:-1]], 'h': []}
        # Two rooms with a 0.4 m wall zone between them, and a shaft beside the second door.
        floor = {'metric': True, 'floor': [ring(box(0, 0, 4, 4)), ring(box(4.4, 0, 8, 4))], 'voids': [ring(box(4, 2.6, 4.4, 4))],
                 'openings': [{'type': 'door', 'points': [[4.2, .6], [4.2, 1.4]], 'bottom_m': 0},
                              {'type': 'door', 'points': [[4.2, 2.9], [4.2, 3.7]], 'bottom_m': 0},
                              {'type': 'window', 'points': [[0, 1], [0, 2]], 'bottom_m': .8}]}
        sunken = {'metric': True, 'floor': deepcopy(floor['floor']), 'voids': [],
                  'openings': [{'type': 'door', 'points': [[4.2, .6], [4.2, 1.4]], 'bottom_m': -1.3}]}
        roof = {**deepcopy(floor), 'slabs': [{'polygons': [], 'bottom_m': -.2, 'top_m': 0}]}
        plan = {'metric': False, 'floor': [], 'openings': []}
        display = {'floors': [floor, sunken, roof, plan]}
        before = json.dumps([floor['floor'], floor['voids']])
        door_thresholds(display)
        patch = unary_union([Polygon(p['e'], p['h']) for p in floor['thresholds']])
        self.assertTrue(patch.contains(box(4.01, .6, 4.39, 1.4)), 'the doorway has a floor')
        self.assertTrue(patch.within(box(4, 0, 4.4, 4).buffer(1e-6)), 'only the gap is filled')
        self.assertLess(patch.intersection(box(4, 2.6, 4.4, 4)).area, 1e-6, 'a void stays open')
        self.assertLess(patch.bounds[1], .1)
        self.assertGreater(patch.bounds[1], -1e-9, 'the patch stays inside the building outline')
        self.assertEqual(json.dumps([floor['floor'], floor['voids']]), before, 'slab and voids are unchanged')
        for other in (sunken, roof, plan):
            self.assertNotIn('thresholds', other)

    def test_solid_floors_fill_gaps_between_rooms_and_keep_marked_voids(self):
        ring = lambda g: {'e': [list(p) for p in g.exterior.coords[:-1]], 'h': [[list(p) for p in r.coords[:-1]] for r in g.interiors]}
        # Two rooms with a 1.2 m strip between them; the outer wall leaves a doorway in the strip.
        # A shaft and an open-to-below area stay open. A walled, untraced 3 m area becomes floor.
        outer = box(-.2, -.2, 14.2, 4.2).difference(box(0, 0, 14, 4)).difference(box(4, -.3, 5.2, 0))
        floor = {'metric': True, 'detail_report': {'red_walls': {'wall_polygons': 1}}, 'warnings': [],
                 'floor': [ring(box(0, 0, 4, 4)), ring(box(5.2, 0, 8, 4).difference(box(6, 1, 7, 2))), ring(box(11, 0, 14, 4))],
                 'voids': [ring(box(6, 1, 7, 2))],
                 'walls': [{'bottom_m': 0, 'top_m': 3, 'kind': 'red markup', 'polygons': [ring(outer)]},
                           {'bottom_m': 0, 'top_m': 1, 'kind': 'estimated parapet', 'polygons': [ring(box(8, 0, 11, 4))]}],
                 'spaces': [{'classification': 'open_to_below', 'polygons': [ring(box(4, 3, 5.2, 4))]}]}
        unmarked = {**deepcopy(floor), 'detail_report': {}}
        fitted = {**deepcopy(floor), 'slabs': [{'polygons': [], 'bottom_m': -.2, 'top_m': 0}]}
        solid_floors([floor, unmarked, fitted], .8)
        slab = unary_union([Polygon(p['e'], p['h']) for p in floor['floor']])
        self.assertTrue(slab.contains(box(4.01, .01, 5.19, 2.99)), 'the strip between rooms has a floor')
        self.assertLess(slab.intersection(box(6, 1, 7, 2)).area, 1e-6, 'a stair or shaft void stays open')
        self.assertLess(slab.intersection(box(4, 3, 5.2, 4)).area, 1e-6, 'an open-to-below space stays open')
        self.assertTrue(slab.contains(box(8.01, .01, 10.99, 3.99)), 'an enclosed, unmarked area is floor')
        self.assertAlmostEqual(floor['filled_floor_gaps_m2'], 1.2 * 3 + 3 * 4 + 1.2 * .2, places=2)  # strip, area, doorway sill
        for other in (unmarked, fitted):
            self.assertNotIn('filled_floor_gaps_m2', other)

    def test_every_level_fills_enclosed_holes_but_not_edge_gaps_without_red_walls(self):
        ring = lambda g: {'e': [list(p) for p in g.exterior.coords[:-1]], 'h': [[list(p) for p in r.coords[:-1]] for r in g.interiors]}
        # A slab with an untraced 0.5 m hole, a marked lift void, and a 1 m notch in its edge.
        slab = box(0, 0, 10, 4).difference(box(2, 1, 2.5, 3)).difference(box(5, 1, 6, 2)).difference(box(8, 3, 9, 4))
        floor = {'metric': True, 'detail_report': {}, 'warnings': [], 'floor': [ring(slab)],
                 'voids': [ring(box(5, 1, 6, 2))], 'walls': [], 'spaces': []}
        untouched = deepcopy(floor)
        solid_floors([untouched], .8)
        self.assertNotIn('filled_floor_gaps_m2', untouched, 'off unless configured')
        solid_floors([floor], .8, every_level=True)
        filled = unary_union([Polygon(p['e'], p['h']) for p in floor['floor']])
        self.assertTrue(filled.contains(box(2.01, 1.01, 2.49, 2.99)), 'the enclosed hole is floor')
        self.assertLess(filled.intersection(box(5, 1, 6, 2)).area, 1e-6, 'the lift void stays open')
        self.assertLess(filled.intersection(box(8, 3, 9, 4)).area, 1e-6, 'an edge notch is not bridged')
        self.assertAlmostEqual(floor['filled_floor_gaps_m2'], 1.0)

    def test_floor_gaps_report_unmarked_holes_and_thin_void_strips_only(self):
        ring = lambda g: {'e': [list(p) for p in g.exterior.coords[:-1]], 'h': [[list(p) for p in r.coords[:-1]] for r in g.interiors]}
        # The strip leaves the stair well as a 0.15 m tongue, like the Floor 2 landing ends.
        stair, strip, hole, walled, court = box(1, 1, 3, 3), box(3, 1, 4, 1.15), box(6, 1, 7, 2), box(8, 1, 8.2, 3), box(4, 3, 5, 4)
        voids = stair.union(strip).union(walled)
        slab = box(0, 0, 10, 5).difference(voids).difference(hole).difference(court)
        floor = {'metric': True, 'warnings': [], 'floor': [ring(slab)], 'voids': [ring(p) for p in voids.geoms],
                 'walls': [{'bottom_m': 0, 'top_m': 3, 'polygons': [ring(walled)]}],
                 'stairs': [{'polygons': [ring(stair)]}],
                 'spaces': [{'classification': 'open_to_below', 'polygons': [ring(court)]}]}
        found = {(g['kind'], tuple(g['bounds_m'])) for g in floor_gaps(floor, .3)}
        self.assertEqual(found, {('hole', (6, 1, 7, 2)), ('sliver', (3, 1, 4, 1.15))})
        check_floor_gaps([floor, {'metric': False, 'warnings': []}], .3)
        self.assertEqual(floor['counts']['floor_gaps'], 2)
        self.assertTrue(all(w.startswith('Unintended floor ') for w in floor['warnings']))
        fitted = {**floor, 'slabs': [{'polygons': [ring(box(0, 0, 10, 5).difference(voids))]}]}
        self.assertEqual([g['kind'] for g in floor_gaps(fitted, .3)], ['sliver'], 'a fitted slab replaces the floor')

    def test_spiral_base_well_closes_only_when_configured(self):
        from spiral_stairs import layout
        spec = {'center_m': [0, 0], 'outer_apothem_m': 1.5, 'inner_apothem_m': .4,
                'levels': {'floor2': {}, 'floor3': {}}}
        self.assertGreater(layout(spec, 'floor2')['opening'].area, 0)
        closed = {**spec, 'closed_base_well': True}
        self.assertTrue(layout(closed, 'floor2')['opening'].is_empty)
        self.assertEqual(layout(closed, 'floor3')['opening'].area, layout(spec, 'floor3')['opening'].area)

    def test_assembled_infill_joins_each_clear_height_without_stretching_openings_or_low_walls(self):
        from reconstruct_room import serialize_polygons as polys
        def wall(geom, bottom, top, **extra):
            return dict(polygons=polys(geom), bottom_m=bottom, top_m=top, **extra)
        short, tall, cupboard, parapet = [box(x, 0, x+1, .2) for x in (0, 2, 4, 6)]
        # A door has no wall at eye height, but retains its original lintel.
        lower = dict(key='lower', metric=True, elevation_m=0, slab_thickness_m=.18, walls=[
            wall(short, 2.1, 2.9), wall(tall, 0, 6), wall(cupboard, 0, 2.4),
            wall(parapet, 0, 3.1, kind='estimated parapet')])
        upper = dict(key='upper', metric=True, elevation_m=5, slab_thickness_m=.2, walls=[])
        before = deepcopy(lower)
        # Input order and independent plan-only levels do not change stacking.
        join_floor_walls([upper, dict(metric=False), lower], {'lower':2.9, 'upper':3})
        self.assertEqual(lower['walls'], before['walls'])
        self.assertEqual(lower['elevation_m'], 0)
        self.assertEqual(upper['stacked_wall_infill'], [])
        band, = lower['stacked_wall_infill']
        self.assertAlmostEqual(band['bottom_m'], 2.9)
        self.assertAlmostEqual(band['top_m'], 4.8)
        polygon, = band['polygons']
        self.assertLess(Polygon(polygon['e'], polygon['h']).symmetric_difference(short).area, 1e-8)

    def test_assembled_infill_handles_overlapping_wall_layers_and_short_storeys(self):
        from reconstruct_room import serialize_polygons as polys
        foot = box(0, 0, 2, .2)
        floor = dict(key='a', metric=True, elevation_m=0, slab_thickness_m=.18, walls=[
            dict(bottom_m=0, top_m=3, polygons=polys(foot)),
            dict(bottom_m=3, top_m=3.5, polygons=polys(box(1, 0, 2, .2)))])
        upper = dict(key='b', metric=True, elevation_m=5, slab_thickness_m=.18, walls=[])
        join_floor_walls([floor, upper], {'a':3, 'b':3})
        bands = floor['stacked_wall_infill']
        self.assertEqual(len(bands), 2)
        self.assertAlmostEqual(sum(Polygon(p['e'], p['h']).area for b in bands for p in b['polygons']), foot.area)
        upper['elevation_m'] = 3
        join_floor_walls([floor, upper], {'a':3, 'b':3})
        self.assertEqual(floor['stacked_wall_infill'], [])

    def test_detailed_upper_stair_void_replaces_core_and_keeps_other_voids(self):
        def polys(g):
            from reconstruct_room import serialize_polygons
            return serialize_polygons(g)
        core, service, opening = box(2,2,4,4), box(8,8,9,9), box(1,1,6,6)
        slab = box(0,0,10,10).difference(core.union(service))
        upper = {'key':'floor2', 'metric':True, 'floor':polys(slab),
                 'voids':polys(core.union(service)), 'spaces':[{'polygons':polys(box(0,0,10,10))}],
                 'stairs':[{'system':'grand', 'polygons':polys(core)}], 'warnings':[]}
        # Room coordinates are feet, not metres, and have no legacy viewer offset.
        detail = {'staircase':{'opening':polys(scale(opening, xfact=1/.3048, yfact=1/.3048, origin=(0,0)))}}
        before = deepcopy(detail)
        connect_grand_stair([upper], detail)
        actual = Polygon(upper['floor'][0]['e'], upper['floor'][0]['h'])
        self.assertAlmostEqual(actual.area, 74)
        self.assertLess(actual.intersection(opening).area, 1e-8)
        self.assertFalse(actual.covers(Point(8.5,8.5)), 'service hole remains clear')
        surface = upper['spaces'][0]['surface_polygons'][0]
        self.assertLess(actual.symmetric_difference(Polygon(surface['e'], surface['h'])).area, 1e-8)
        self.assertEqual(detail, before)
        self.assertAlmostEqual(Polygon(metric(detail['staircase']['opening'])[0]['e']).area, 25)

    def test_grand_stair_opening_drops_strips_between_room_outline_and_landing(self):
        from reconstruct_room import serialize_polygons as polys
        # The room outline runs 0.14 m past the landing on three sides, as on Floor 2.
        room, landing = box(0, 0, 9, 6), box(5, .14, 8.87, 5.86)
        upper = {'key': 'floor2', 'metric': True, 'floor': polys(box(-1, -1, 10, 7).difference(room)),
                 'voids': [], 'spaces': [], 'stairs': [{'system': 'grand', 'polygons': polys(room)}], 'warnings': []}
        plain = deepcopy(upper)
        opening = polys(scale(room.difference(landing), xfact=1/.3048, yfact=1/.3048, origin=(0, 0)))
        connect_grand_stair([plain], {'staircase': {'opening': opening}})
        connect_grand_stair([upper], {'staircase': {'opening': opening}}, .3)
        void = lambda f: unary_union([Polygon(p['e'], p['h']) for p in f['voids']])
        self.assertGreater(void(plain).difference(box(0, 0, 5, 6)).area, .5, 'without the setting the strips stay open')
        self.assertLess(void(upper).symmetric_difference(box(0, 0, 5, 6)).area, 1e-6, 'only the stair well stays open')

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

    def test_rotated_benchtop_has_recessed_sink_and_raised_item(self):
        entry, record, cfg = self.fixture('benchtop')
        records = []
        for key, kind, footprint, extra in [
            ('bench', 'benchtop', box(1, 1, 4, 1.8), {'upper_cupboards': True}),
            ('sink', 'sink', box(1.4, 1.15, 2, 1.65), {}),
            ('tray', 'rectangle', box(2.7, 1.2, 3.1, 1.6), {'on_benchtop': True}),
            ('plain', 'rectangle', box(3.2, 1.2, 3.6, 1.6), {}),
        ]:
            item = deepcopy(record)
            item['annotation_id'] = key
            item['data'].update(shape_type=kind, label=key,
                                points_px=[list(p) for p in rotate(footprint, 25, origin=(0, 0)).exterior.coords[:-1]], **extra)
            records.append(item)
        scene = floor_scene(entry, records, [], cfg, 0, 'hash')
        features = {o['id']: o for o in scene['objects']}
        parts = features['bench']['fixture_parts']
        center = rotate(Point(1.7, 1.4), 25, origin=(0, 0))
        worktop = next(p for p in parts if p['kind'] == 'worktop')
        self.assertEqual(worktop['top_m'], .92)
        self.assertFalse(any(Polygon(p['e'], p['h']).covers(center) for p in worktop['polygons']))
        self.assertFalse(any(Polygon(g['e'], g['h']).covers(center) for p in parts if p['bottom_m'] < .82 < p['top_m']
                             for g in p['polygons']), 'sink recess is clear inside the lower cupboard')
        self.assertTrue(any(p['kind'] == 'upper_cupboard' and p['bottom_m'] > .92 for p in parts))
        self.assertEqual(features['sink']['benchtop_id'], 'bench')
        self.assertEqual(features['tray']['fixture_parts'][0]['bottom_m'], .92)
        self.assertNotIn('fixture_parts', features['plain'])
        json.dumps(scene, allow_nan=False)

        duplicate = deepcopy(records[0])
        duplicate['annotation_id'] = 'other-bench'
        scene = floor_scene(entry, [*records, duplicate], [], cfg, 0, 'hash')
        self.assertNotIn('fixture_parts', next(o for o in scene['objects'] if o['id'] == 'sink'))
        self.assertTrue(any('one benchtop' in warning for warning in scene['warnings']))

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

    def test_polygon_wall_keeps_the_reentrant_corner_in_the_structural_wall(self):
        entry, wall, cfg = self.fixture('wall_polygon')
        points = [[1,1],[5,1],[5,2],[2,2],[2,5],[1,5]]
        wall['data'].update(label='L-shaped partition', points_px=points)
        scene = floor_scene(entry, [wall], [], cfg, 0, 'hash')
        self.assertEqual(scene['counts']['walls'], 1)
        self.assertEqual(scene['objects'][0]['points_px'], points)
        layer, = scene['walls']
        self.assertEqual((layer['bottom_m'], layer['top_m']), (0, cfg['wall_height_m']))
        geometry = unary_union([Polygon(p['e'], p['h']) for p in layer['polygons']])
        footprint = Polygon(points)
        self.assertTrue(geometry.covers(footprint))
        self.assertAlmostEqual(geometry.intersection(footprint.envelope).area, footprint.area)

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

    def study_fixture(self):
        entry, record, cfg = self.fixture()
        entry['config']['source_to_floor'] = None
        entry['config']['floor_to_building'] = None
        cfg['level_studies'] = {'floor1': {
            'status': 'provisional', 'method': 'Independent test registration',
            'trace_sha256': 'hash', 'source_to_building': [0,-.5,-.5,0,12,20],
            'landmarks': [{'label': 'Conflicting elevator', 'source_px': [0,0], 'building_m': [12,12]}],
        }}
        return entry, record, cfg, cfg['level_studies']['floor1']

    def test_study_registration_preserves_saved_pixels_and_reports_conflicting_check(self):
        entry, record, cfg, study = self.study_fixture()
        before = deepcopy((entry, record, cfg))
        result = floor_scene(entry, [record], [], cfg, -6.848475, 'hash')
        self.assertTrue(result['metric'])
        self.assertEqual(result['objects'][0]['points'][0], [12.1,19])
        self.assertEqual(result['objects'][0]['points_px'], record['data']['points_px'])
        self.assertEqual(result['spaces'][0]['source_polygons'][0]['e'][0], [0,0])
        self.assertEqual(result['registration']['landmarks'][0]['residual_m'], 8)
        self.assertIn('8.00 m', result['warnings'][0])
        self.assertEqual((entry, record, cfg), before)

    def test_study_rejects_stale_or_singular_registration(self):
        entry, _, cfg, study = self.study_fixture()
        with self.assertRaisesRegex(ValueError, 'Stale building-study'):
            floor_scene(entry, [], [], cfg, 0, 'new-frame')
        study['source_to_building'] = [0,0,0,0,12,20]
        with self.assertRaisesRegex(ValueError, 'Invalid building-study'):
            floor_scene(entry, [], [], cfg, 0, 'hash')

    def test_preview_shell_never_becomes_an_authored_editor_room(self):
        entry, _, cfg, study = self.study_fixture()
        entry['spaces'] = []
        study['preview_spaces'] = [{'id':'STUDY-SHELL','label':'Mechanical shell',
            'classification':'interior','points_px':[[0,0],[6,0],[6,6],[0,6]]}]
        result = floor_scene(entry, [], [], cfg, -6.848475, 'hash')
        self.assertTrue(result['floor'])
        self.assertTrue(result['walls'])
        self.assertTrue(result['spaces'][0]['preview_only'])
        self.assertEqual(result['counts']['added'], 0)
        self.assertEqual(entry['spaces'], [])

    def test_stepped_roof_has_no_full_height_partitions_or_slab_over_open_area(self):
        entry, _, cfg, study = self.study_fixture()
        study['infer_walls'] = False
        study['space_settings'] = {'F1-A': {'classification':'exterior', 'surface_elevation_m':-2}}
        study['preview_spaces'] = [{'id':'ROOF-VOID','label':'Open to below',
            'classification':'open_to_below','points_px':[[2,2],[4,2],[4,4],[2,4]]}]
        study['parapets'] = [{'points_px':[[0,0],[6,0]],'elevation_offset_m':-2,'height_m':1}]
        result = floor_scene(entry, [], [], cfg, 30.565725, 'hash')
        self.assertTrue(all(w['kind']=='estimated parapet' and w['top_m']==-1 for w in result['walls']))
        self.assertTrue(any(s['top_m']==-2 and s['polygons'] for s in result['slabs']))
        center = Point(10.5,18.5)
        for polygons in [result['floor'], *[s['polygons'] for s in result['slabs']],
                         *[s['surface_polygons'] for s in result['spaces']]]:
            self.assertFalse(any(Polygon(p['e'],p['h']).covers(center) for p in polygons))

    def test_schedule_rebases_basements_and_upper_levels_and_legacy_snapshot_still_builds(self):
        entry, _, cfg = self.fixture()
        cfg.update(schema_version='1.0.0', notes=[])
        bundle = {'schema_version':'1.0.0', 'config':cfg, 'floors':[entry],
            'annotations':{'furnishings':[], 'cameras':[]}, 'source_checksums':{'trace.jpg':'hash'},
            'vertical_evidence':{'candidate_building_elevations':{'values':[
                {'candidate_project_floor_key':'floor1','elevation_m':0}]}}, 'photos':{}}
        self.assertEqual(build(bundle)['floors'][0]['elevation_m'], 0)
        keys = ['subcellar','cellar','floor1','floor7','roof']
        inches = [-209.625,-90.375,60,1132,1263.375]
        expected = [-6.848475,-3.819525,0,27.2288,30.565725]
        cfg.update(schema_version='1.1.0', elevation_schedule='schedule.json', elevation_level_ids={k:k for k in keys})
        bundle.update(schema_version='1.1.0', elevation_schedule={
            'datum':{'ground_elevation_inches':60},
            'levels':[{'level_id':k,'elevation_inches':v} for k,v in zip(keys,inches)]})
        bundle['floors'] = []
        for key in keys:
            floor = deepcopy(entry); floor['config']['key'] = key
            bundle['floors'].append(floor)
        for floor, height in zip(build(bundle)['floors'],expected):
            self.assertAlmostEqual(floor['elevation_m'], height)

    def test_roof_bulkhead_cap_is_not_a_stair_access_hole(self):
        entry, _, cfg, study = self.study_fixture()
        study['infer_walls'] = False
        study['space_settings'] = {'F1-A': {'classification':'exterior', 'surface_elevation_m':-.073025}}
        cfg['stairs'] = {'service': {'label':'Service core cap','color':'#397f82',
            'spaces':{'floor1':'F1-A'},'opening_floors':[]}}
        result = floor_scene(entry, [], [], cfg, 30.565725, 'hash')
        center = Point(10.5,18.5)
        self.assertFalse(result['stairs'][0]['opening'])
        self.assertEqual(result['stairs'][0]['elevation_offset_m'], -.073025)
        self.assertTrue(any(Polygon(p['e'],p['h']).covers(center) for s in result['slabs'] for p in s['polygons']))

    def test_canonical_snapshot_key_order_does_not_change_stairs_or_void_geometry(self):
        entry, _, cfg = self.fixture()
        second = deepcopy(entry['spaces'][0]); second['id'] = 'F1-B'
        second['geometry']['coordinates'] = [[[7,0],[9,0],[9,6],[7,6],[7,0]]]
        entry['spaces'].append(second)
        cfg['stairs'] = {key:{'label':key,'color':'#397f82','spaces':{'floor1':sid},'opening_floors':['floor1']}
                        for key,sid in [('spiral','F1-A'),('service','F1-B')]}
        before = floor_scene(entry, [], [], cfg, 0, 'hash')
        frozen = json.loads(json.dumps(cfg, sort_keys=True))
        self.assertEqual(before, floor_scene(entry, [], [], frozen, 0, 'hash'))

    def test_court_roof_follows_saved_region_and_rejects_impossible_heights(self):
        entry, _, cfg = self.fixture()
        floor = floor_scene(entry, [], [], cfg, 0, 'hash')
        before = deepcopy(floor)
        spec = {'id':'ROOF-A','label':'Court roof','floor':'floor1','space_id':'F1-A','spring_m':4.8,'crown_m':6.3,
                'lantern':{'axes_m':[2.9,2],'top_m':7.6,'posts':12},
                'cap':{'axes_m':[4,3.2],'eaves_m':7.7,'apex_m':8.8,'facets':16},
                'status':'Estimate','sources':['Section'],'notes':['One.','Two.']}
        attach_court_roofs([floor], [spec])
        roof = floor.pop('court_roofs')[0]
        self.assertEqual(floor, before)
        self.assertEqual((roof['center_m'], roof['half_m'], roof['wall_top_m']), ([3,3], [3,3], 3))
        self.assertEqual((roof['type'], roof['notes'], roof['photo_ids']), ('court roof', 'One. Two.', []))
        attach_court_roofs([floor], [{**spec, 'space_id':'missing'}, {**spec, 'floor':'floor9'}])
        self.assertNotIn('court_roofs', floor)
        for change in ({'crown_m':4.8}, {'cap':{**spec['cap'],'apex_m':7.7}}, {'cap':{**spec['cap'],'axes_m':[7,3.2]}},
                       {'lantern':{**spec['lantern'],'axes_m':[4.2,2]}}):
            with self.assertRaisesRegex(ValueError, 'Invalid court roof'):
                attach_court_roofs([floor], [{**spec, **change}])

    def test_street_doors_follow_the_level_registration_and_the_sidewalk(self):
        floor = {'key': 'cellar', 'metric': True, 'elevation_m': -3.8, 'bounds': [0, 0, 15, 28],
                 'registration': {'source_to_building': [.01, 0, 0, -.012, 0, 29]}}
        spec = {'id': 'DOOR-A', 'label': 'Service door', 'floor': 'cellar', 'door_px': [[250, 2400], [350, 2400]],
                'sill_below_street_m': .5, 'height_m': 1.9, 'status': 'Estimate', 'sources': ['Plan'], 'notes': ['One.', 'Two.'],
                'stair': {'platform_px': [225, 2300, 350, 2400], 'flight_px': [350, 2300, 565, 2400], 'risers': 10, 'rail_height_m': .9},
                'areaway': {'depth_m': 1.1, 'risers': 3}}
        before = deepcopy(floor)
        self.assertEqual(attach_street_doors([floor], [spec], None), [])
        self.assertEqual(floor, before)
        doors = attach_street_doors([floor], [spec, {**spec, 'floor': 'missing'}], -1.5)
        door = floor['street_doors'][0]
        self.assertEqual(len(floor['street_doors']), 1)
        self.assertEqual((door['along'], door['out'], door['notes']), ('x', -1, 'One. Two.'))
        for actual, expected in zip([*door['door_m'], door['wall_m'], door['sidewalk_m'], door['sill_m']], [2.5, 3.5, .2, 2.3, 1.8]):
            self.assertAlmostEqual(actual, expected)
        stair = door['stair']
        # The flight ends at the platform beside the door; its foot is on the Cellar floor.
        for actual, expected in zip([stair['head_m'], stair['foot_m'], stair['end_m'], *stair['side_m']], [3.5, 5.65, 2.25, .2, 1.4]):
            self.assertAlmostEqual(actual, expected)
        self.assertEqual(len(doors), 1)
        for actual, expected in zip([doors[0]['center_m'], doors[0]['width_m'], doors[0]['bottom_m'], doors[0]['top_m']], [3, 1, -2, -.1]):
            self.assertAlmostEqual(actual, expected)
        for change in ({'height_m': 0}, {'sill_below_street_m': 3}, {'door_px': [[250, 2400], [251, 2400]]},
                       {'stair': {**spec['stair'], 'risers': 1}}, {'sill_below_street_m': 0}):
            with self.assertRaisesRegex(ValueError, 'Invalid street door'):
                attach_street_doors([deepcopy(before)], [{**spec, **change}], -1.5)

    def test_sunken_entry_caps_the_lower_walls_beneath_it_only(self):
        square = lambda a, b, c, d: [{'e': [[a, b], [c, b], [c, d], [a, d]], 'h': []}]
        upper = {'key': 'floor1', 'metric': True, 'elevation_m': 0, 'detail': {'entry_stairs': [{
            'along': 'y', 'low_m': 0, 'foot_m': 2, 'head_m': 4, 'side_m': [0, 3], 'wall_m': .2, 'drop_m': 1.3, 'slab_m': .2}]}}
        lower = {'key': 'cellar', 'metric': True, 'elevation_m': -4,
                 'walls': [{'bottom_m': 0, 'top_m': 2.1, 'polygons': square(-2, 1, 8, 1.2)},
                           {'bottom_m': 2.1, 'top_m': 3, 'polygons': square(-2, 1, 8, 1.2)},
                           {'bottom_m': 0, 'top_m': 3, 'polygons': square(6, 6, 8, 6.2)},
                           {'bottom_m': 0, 'top_m': 3, 'kind': 'estimated parapet', 'polygons': square(1, 2, 2, 2.2)}],
                 'stacked_wall_infill': [{'bottom_m': 3, 'top_m': 3.8, 'polygons': square(-2, 1, 8, 1.2)}]}
        far, parapet = deepcopy(lower['walls'][2]), deepcopy(lower['walls'][3])
        clear_entry_pits([upper, lower])
        cap, pit = 2.5, box(-.1, -.1, 3.1, 4.1)
        area = lambda w: unary_union([Polygon(p['e'], p['h']) for p in w['polygons']]).intersection(pit).area
        for wall in [*lower['walls'], *lower['stacked_wall_infill']]:
            if not wall.get('kind'):
                self.assertTrue(wall['top_m'] <= cap + 1e-9 or area(wall) < 1e-9, wall)
        self.assertIn(far, lower['walls'])
        self.assertIn(parapet, lower['walls'])
        self.assertTrue(any(w['top_m'] == 2.1 and area(w) > .5 for w in lower['walls']))
        self.assertTrue(any(w['top_m'] == cap and w['bottom_m'] == 2.1 and area(w) > .5 for w in lower['walls']))
        self.assertTrue(any(w['top_m'] == 3.8 and area(w) < 1e-9 for w in lower['stacked_wall_infill']))

    def test_walls_stop_at_the_floor_above_and_only_grand_stair_halls_rise_through_it(self):
        square = lambda a, b, c, d: [{'e': [[a, b], [c, b], [c, d], [a, d]], 'h': []}]
        lower = {'key': 'floor1', 'metric': True, 'elevation_m': 0, 'slab_thickness_m': .2,
                 'stairs': [{'system': 'service', 'polygons': square(10, 0, 12, 4)},
                            {'system': 'grand', 'polygons': square(3, .3, 5, 2)}], 'voids': [],
                 'walls': [{'bottom_m': 0, 'top_m': 8, 'kind': 'red markup', 'polygons': square(0, 0, 14, .2)},
                           {'bottom_m': 5.5, 'top_m': 8, 'polygons': square(0, 6, 1, 6.2)},
                           {'bottom_m': 0, 'top_m': 3, 'polygons': square(0, 8, 14, 8.2)}],
                 'stacked_wall_infill': [{'bottom_m': 3, 'top_m': 4.8, 'polygons': square(0, 8, 14, 8.2)}]}
        upper = {'key': 'floor2', 'metric': True, 'elevation_m': 5, 'slab_thickness_m': .2, 'stairs': [],
                 'voids': square(3, .3, 5, 2), 'walls': [{'bottom_m': 0, 'top_m': 9, 'polygons': square(0, 0, 1, .2)}]}
        top_walls = deepcopy(upper['walls'])
        cap_storeys([upper, lower])
        footprint = lambda w: unary_union([Polygon(p['e'], p['h']) for p in w['polygons']])
        top_over = lambda area: max(w['top_m'] for w in lower['walls'] if footprint(w).intersection(area).area > .05)
        self.assertEqual(top_over(box(3.2, 0, 4.8, .2)), 8)      # grand-stair hall: full height
        self.assertEqual(top_over(box(10.2, 0, 11.8, .2)), 5)    # service stair: up to the floor above
        self.assertEqual(top_over(box(6, 0, 8, .2)), 4.8)        # elsewhere: under the slab
        self.assertFalse(any(footprint(w).intersection(box(0, 6, 1, 6.2)).area > 1e-9 for w in lower['walls']))
        self.assertTrue(any(w['top_m'] == 3 for w in lower['walls']))
        self.assertEqual(len(lower['stacked_wall_infill']), 1)
        self.assertEqual(upper['walls'], top_walls)

    def test_sunken_entry_caps_lower_walls_under_the_threshold_door_width_only(self):
        square = lambda a, b, c, d: [{'e': [[a, b], [c, b], [c, d], [a, d]], 'h': []}]
        upper = {'key': 'floor1', 'metric': True, 'elevation_m': 0, 'detail': {'entry_stairs': [{
            'along': 'y', 'low_m': 0, 'foot_m': 2, 'head_m': 4, 'side_m': [0, 3], 'door_m': [1, 2],
            'wall_m': .2, 'drop_m': 1.3, 'slab_m': .2}]}}
        lower = {'key': 'cellar', 'metric': True, 'elevation_m': -4,
                 'walls': [{'bottom_m': 0, 'top_m': 3, 'polygons': square(-2, -.6, 8, -.5)},
                           {'bottom_m': 0, 'top_m': 3, 'polygons': square(-2, -1.6, 8, -1.5)}]}
        beyond = deepcopy(lower['walls'][1])
        clear_entry_pits([upper, lower])
        footprint = lambda w: unary_union([Polygon(p['e'], p['h']) for p in w['polygons']])
        threshold = box(1, -1, 2, 0)
        tall = [w for w in lower['walls'] if w['top_m'] > 2.5 + 1e-9]
        self.assertTrue(all(footprint(w).intersection(threshold).area < 1e-9 for w in tall))
        self.assertTrue(any(w['top_m'] == 3 and footprint(w).intersection(box(-2, -.6, 1, -.5)).area > .2 for w in tall))
        self.assertTrue(any(w['top_m'] == 2.5 and footprint(w).intersection(threshold).area > .05 for w in lower['walls']))
        self.assertIn(beyond, lower['walls'])


if __name__ == '__main__':
    unittest.main()
