"""Exterior display geometry never edits the room reconstruction."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from building_facade import facade, split_by_floor


class FacadeTests(unittest.TestCase):
    def fixture(self):
        elevations = [0, 5.17, 10.97, 16.14, 19.99, 23.50, 27.23]
        floors = [dict(key=f'floor{i}', metric=True, elevation_m=z,
                       bounds=[.4, .6, 15, 28]) for i, z in enumerate(elevations, 1)]
        floors.append(dict(key='roof', metric=True, elevation_m=30.57, spaces=[
            dict(label='light-court glazing', polygons=[dict(e=[[1,11],[10,11],[10,17],[1,17]], h=[])])]))
        return floors, dict(status='Photo-based study', sources=[dict(path='front.png')], notes=['Estimated rear'])

    def test_opt_in_and_older_or_incomplete_scenes(self):
        floors, spec = self.fixture()
        self.assertIsNone(facade(floors, None))
        self.assertIsNone(facade(floors[:-1], spec))
        floors[0]['metric'] = False
        self.assertIsNone(facade(floors, spec))

    def test_shell_uses_schedule_and_opposite_street_rear_faces_without_changing_inputs(self):
        floors, spec = self.fixture()
        before = deepcopy(floors)
        result = facade(floors, spec)
        self.assertEqual(floors, before)
        self.assertEqual(result['sources'], spec['sources'])
        self.assertEqual(len([w for w in result['windows'] if w['door']]), 1)
        front = next(p for p in result['parts'] if p['label']=='Three-bay limestone street facade')
        rear = next(p for p in result['parts'] if p['label']=='Rear masonry and estimated openings')
        self.assertAlmostEqual(front['offset_m'], -(.6-.25)-.12)
        self.assertAlmostEqual(rear['offset_m'], 28+.2-.16)
        self.assertAlmostEqual(max(y for p in front['polygons'] for x,y in p['e']), 19.99)
        self.assertEqual(result['bounds_m'][1], -.35, 'Shell stops at ground plinth, not basement')

    def test_recorded_street_level_lowers_the_base_and_the_street_door_only(self):
        floors, spec = self.fixture()
        before, lowered = facade(floors, spec), facade(floors, spec, -1.524, -1.3208)
        self.assertEqual(before, facade(floors, spec, None, None))
        door = lambda result: next(w for w in result['windows'] if w['door'])
        self.assertAlmostEqual(door(before)['bottom_m'], .12)
        self.assertAlmostEqual(door(lowered)['bottom_m'], -1.3208)
        self.assertAlmostEqual(door(lowered)['top_m'], -1.3208+5.1)
        others = lambda result: [w for w in result['windows'] if not w['door']]
        self.assertEqual(others(before), others(lowered))
        def base(result):
            front = next(p for p in result['parts'] if p['label']=='Three-bay limestone street facade')
            return min(v[1] for p in front['polygons'] for v in p['e'])
        self.assertAlmostEqual(base(before), -.25)
        self.assertAlmostEqual(base(lowered), -1.574)
        plinth = next(p for p in lowered['parts'] if p['label']=='Exterior plinth')
        self.assertTrue(plinth['bottom_m'] < -1.524 < plinth['top_m'])
        self.assertTrue(all(p['h'] for p in plinth['polygons']), 'The base course is a ring, not a plate through the Cellar')

    def test_street_service_doors_are_voids_in_the_base_of_the_front(self):
        floors, spec = self.fixture()
        doors = [dict(center_m=3, width_m=1, bottom_m=-2, top_m=-.1, label='Service door'),
                 dict(center_m=12, width_m=1, bottom_m=-1.5, top_m=.6, label='East door')]
        plain = facade(floors, spec, -1.524, -1.3208)
        self.assertEqual(plain, facade(floors, spec, -1.524, -1.3208, []))
        self.assertEqual(facade(floors, spec), facade(floors, spec, None, None, doors), 'No recorded street, no service doors')
        result = facade(floors, spec, -1.524, -1.3208, doors)
        service = [w for w in result['windows'] if w.get('service')]
        self.assertEqual([(w['center_m'], w['bottom_m'], w['top_m']) for w in service], [(3, -2, -.1), (12, -1.5, .6)])
        self.assertEqual(len([w for w in result['windows'] if w['door']]), 3)
        front = next(p for p in result['parts'] if p['label']=='Three-bay limestone street facade')
        wall = unary_union([Polygon(p['e'], p['h']) for p in front['polygons']])
        self.assertAlmostEqual(wall.bounds[1], -2.05)
        for door in doors:
            self.assertFalse(wall.intersects(Point(door['center_m'], (door['bottom_m']+door['top_m'])/2)))
        self.assertEqual(len([p for p in result['parts'] if p['label']=='Street service door']), 2)

    def test_front_and_rear_openings_are_real_masonry_voids(self):
        floors, spec = self.fixture()
        result = facade(floors, spec)
        for label, plane, limit in [('Three-bay limestone street facade','front',19.99),
                                    ('Rear masonry and estimated openings','rear',23.50)]:
            wall = next(p for p in result['parts'] if p['label']==label)
            polys = [Polygon(p['e'],p['h']) for p in wall['polygons']]
            self.assertTrue(all(p.is_valid for p in polys))
            for w in result['windows']:
                if w['plane']!=plane or w['top_m']>limit:
                    continue
                pt = Point(w['center_m'], (w['bottom_m']+w['top_m'])/2)
                self.assertFalse(any(p.covers(pt) for p in polys), f'{plane} opening blocked')

    def test_roof_profile_setback_and_registered_light_court(self):
        floors, spec = self.fixture()
        result = facade(floors, spec)
        slope = next(p for p in result['parts'] if p['label']=='Slate mansard')
        self.assertEqual(sorted({v[2] for v in slope['vertices_m']}), [19.99,23.50])
        glazing = [p for p in result['parts'] if p['label']=='Estimated hipped skylight']
        self.assertEqual(len(glazing),4)
        self.assertTrue(all(1<=v[0]<=10 and 11<=v[1]<=17 for p in glazing for v in p['vertices_m']))
        self.assertTrue(all(v[2]>27.23 for p in glazing for v in p['vertices_m']))
        for p in result['parts']:
            for poly in p.get('polygons',[]):
                self.assertTrue(Polygon(poly['e'],poly['h']).is_valid, p['label'])

    def test_slicing_preserves_masonry_and_assigns_slabs_to_their_floor(self):
        floors, spec = self.fixture()
        result = facade(floors, spec)
        self.assertEqual(result['schema_version'], '1.1.0')
        label = 'Three-bay limestone street facade'
        original = next(p for p in result['parts'] if p['label']==label)
        pieces = [p for p in result['floor_parts'] if p['label']==label]
        def geometry(parts):
            return unary_union([Polygon(poly['e'],poly['h']) for p in parts for poly in p['polygons']])
        self.assertLess(geometry([original]).symmetric_difference(geometry(pieces)).area, 1e-8)
        self.assertEqual({p['floor_key'] for p in pieces}, {'floor1','floor2','floor3','floor4','floor5'})
        decks = [p for p in result['floor_parts'] if p['label']=='Terrace roof deck']
        self.assertEqual({p['floor_key'] for p in decks}, {'floor6'})

    def test_inspection_north_openings_and_rear_stair_follow_the_schedule(self):
        floors, spec = self.fixture()
        floors.extend([dict(key='cellar', metric=True, elevation_m=-3.81),
                       dict(key='subcellar', metric=True, elevation_m=-6.84)])
        before = deepcopy(floors)
        result = facade(floors, dict(spec, inspection_report='p. 28'))
        self.assertEqual(floors, before)
        windows = [w for w in result['windows'] if w['plane']=='rear' and w['floor_key'].startswith('floor')]
        north = next(p for p in result['parts'] if p['label']=='North elevation brickwork')
        masonry = unary_union([Polygon(p['e'],p['h']) for p in north['polygons']])
        for i, count in enumerate((3,3,4,5,6,5,5), 1):
            row = [w for w in windows if w['floor_key']==f'floor{i}']
            self.assertEqual(len(row), count)
            for w in row:
                self.assertFalse(masonry.covers(Point(w['center_m'],(w['bottom_m']+w['top_m'])/2)))
        first = [w for w in windows if w['floor_key']=='floor1']
        self.assertEqual(first[0]['center_m'], max(w['center_m'] for w in first), 'Drawing left maps to east')
        self.assertLess(first[0]['top_m']-first[0]['bottom_m'], first[1]['top_m']-first[1]['bottom_m'])
        treads = [p for p in result['floor_parts'] if p['label']=='North exterior stair tread']
        self.assertEqual({p['floor_key'] for p in treads}, {'subcellar'})
        self.assertAlmostEqual(max(p['top_m'] for p in treads), -3.81)
        self.assertTrue(any(w['door'] and w.get('floor_key')=='cellar' for w in result['windows']))

    def test_inspection_roof_leaves_court_clear_and_replaces_the_pyramidal_skylight(self):
        floors, spec = self.fixture()
        result = facade(floors, dict(spec, inspection_report='p. 26'))
        by_name = {p['label']: p for p in result['parts']}
        def footprint(label):
            return unary_union([Polygon(p['e'], p['h']) for p in by_name[label]['polygons']])
        court = footprint('Recessed east court floor')
        self.assertLess(court.intersection(footprint('Main roof and connecting strips')).area, 1e-8)
        for label in ('East court north bulkhead', 'East court south bulkhead', 'Northwest roof bulkhead'):
            self.assertEqual(by_name[label]['floor_key'], 'roof')
            self.assertLess(court.intersection(footprint(label)).area, 1e-8)
        self.assertNotIn('Rear roof extension (approximate)', by_name)
        panes = [p for p in result['parts'] if p['label']=='Hipped skylight glazing']
        high = max(v[2] for p in panes for v in p['vertices_m'])
        self.assertEqual(len({tuple(v) for p in panes for v in p['vertices_m'] if v[2]==high}), 2)
        self.assertEqual(len([p for p in result['parts'] if p['label']=='Skylight glazing rib']), 14)

    def test_slicing_clips_slopes_and_solids_without_changing_the_sources(self):
        floors = [dict(key='floor1',metric=True,elevation_m=0,slab_thickness_m=.2),
                  dict(key='floor2',metric=True,elevation_m=5,slab_thickness_m=.2)]
        parts = [dict(plane='surface',vertices_m=[[0,0,0],[2,0,0],[2,2,8],[0,2,8]]),
                 dict(plane='plan',bottom_m=0,top_m=8,polygons=[dict(e=[[0,0],[1,0],[1,1],[0,1]],h=[])])]
        before = deepcopy(parts)
        pieces = split_by_floor(parts, floors)
        self.assertEqual(parts,before)
        self.assertEqual(len(pieces),4)
        for p in pieces:
            heights = [v[2] for v in p['vertices_m']] if p['plane']=='surface' else [p['bottom_m'],p['top_m']]
            if p['floor_key']=='floor1':
                self.assertAlmostEqual(max(heights),4.8)
            else:
                self.assertAlmostEqual(min(heights),4.8)


if __name__ == '__main__':
    unittest.main()
