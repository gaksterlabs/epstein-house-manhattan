"""Mixed service flights: continuity, openings, clearance and frozen replay."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

from shapely.affinity import rotate
from shapely.geometry import Point, box

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from reconstruct_room import read_json, json_bytes, source_path, serialize_polygons
from reconstruct_building import build
from service_stairs import attach_stairs, build_stair, enclosure, flight_treads, geometry, plan, placed_point


class ServiceGeometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = read_json(ROOT / 'house-plan/_reconstruction/building.json')['service_reconstruction']
        schedule = read_json(ROOT / 'house-plan/_room-evidence/level-elevations.json')
        ids = read_json(ROOT / 'house-plan/_reconstruction/building.json')['elevation_level_ids']
        values = {s['level_id']: s['ground_relative_m'] for s in schedule['levels']}
        cls.elevations = {key: values[level] for key, level in ids.items()}

    def test_authorized_flight_counts_and_exact_arrivals(self):
        for key, level in self.spec['levels'].items():
            stair = build_stair(self.spec, key, self.elevations)
            if not level.get('target'):
                self.assertFalse(stair['flights'])
                self.assertFalse(stair['solids'], 'no invented flight onto the roof cap')
                continue
            expected = 4 if key in ('floor1','floor2','floor3') else 2
            self.assertEqual(len(stair['flights']), expected)
            self.assertAlmostEqual(stair['top_m']+self.elevations[key], self.elevations[level['target']])
            self.assertEqual(len(stair['samples']), sum(level['risers']))
            for flight in stair['flights']:
                self.assertTrue(.12 <= flight['riser_height_m'] <= .21)

    def test_turning_treads_join_straights_and_flat_landings_without_gaps(self):
        p = plan(self.spec)
        for key in ('floor1', 'floor2', 'floor5'):
            level = self.spec['levels'][key]
            for reverse in (False, True):
                pieces = flight_treads(self.spec, level['risers'][0], level['corner_risers'], reverse)
                start, end = (p['far'], p['near']) if reverse else (p['near'], p['far'])
                shapes = [start, *[g for g, _, _ in pieces], end]
                for a,b in zip(shapes, shapes[1:]):
                    self.assertLess(a.distance(b), 1e-8)
                    self.assertGreater(a.buffer(1e-7).intersection(b.buffer(1e-7)).area, 1e-10)
                for g, walk, _ in pieces:
                    self.assertTrue(g.covers(Point(walk)))
                    self.assertLess(g.intersection(p['well']).area, 1e-8)
                    self.assertLess(g.difference(p['envelope']).area, 1e-8)
                for a,b in zip(pieces, pieces[1:]):
                    self.assertLess(a[0].intersection(b[0]).area, 1e-8)

    def test_upper_slab_landing_does_not_cover_any_flight_tread(self):
        p = plan(self.spec)
        self.assertAlmostEqual(p['near'].area, .64)
        for reverse in (False, True):
            for g, _, _ in flight_treads(self.spec, 11, 3, reverse):
                self.assertLess(g.intersection(p['near']).area, 1e-8)
                self.assertLess(g.difference(p['opening']).area, 1e-8)

    def test_invalid_envelope_and_risers_fail_explicitly(self):
        invalid = copy.deepcopy(self.spec)
        invalid['flight_width_m'] = 2
        with self.assertRaises(ValueError):
            plan(invalid)
        invalid = copy.deepcopy(self.spec)
        invalid['levels']['floor1']['risers'] = [1,1]
        with self.assertRaises(ValueError):
            build_stair(invalid, 'floor1', self.elevations)

    def test_historical_reference_survives_source_move_without_escaping_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            moved = root / 'docs/floorplans/efta-pdf/reference.pdf'
            moved.parent.mkdir(parents=True)
            moved.write_bytes(b'original evidence')
            self.assertEqual(source_path(root, 'docs/_other-floorplans/reference.pdf'), moved.resolve())
            old = root / 'docs/_other-floorplans/reference.pdf'
            old.parent.mkdir(parents=True)
            old.write_bytes(b'original location takes priority')
            self.assertEqual(source_path(root, 'docs/_other-floorplans/reference.pdf'), old.resolve())
            with self.assertRaises(ValueError):
                source_path(root, '../reference.pdf')

    def test_partial_floor_snapshot_keeps_existing_guide_when_arrival_is_absent(self):
        floor = dict(key='floor1', metric=True, elevation_m=0, warnings=[])
        attach_stairs([floor], self.spec)
        self.assertNotIn('service_staircase', floor)
        self.assertIn('upper level absent', floor['warnings'][0])

    def test_plan_correction_rotates_whole_route_without_changing_heights(self):
        legacy = {**self.spec, 'rotation_deg':0}
        before = build_stair(legacy, 'floor5', self.elevations)
        after = build_stair(self.spec, 'floor5', self.elevations)
        self.assertEqual(after['flights'], before['flights'])
        for a,b in zip(before['solids'],after['solids']):
            self.assertEqual((a['bottom_m'],a['top_m']),(b['bottom_m'],b['top_m']))
            expected = rotate(geometry(a['polygons']),180,origin=self.spec['center_m'])
            self.assertLess(expected.symmetric_difference(geometry(b['polygons'])).area,1e-8)
        cx,cy=self.spec['center_m']
        for a,b in zip(before['rails'],after['rails']):
            for u,v in zip(a,b):
                self.assertAlmostEqual(v[0],2*cx-u[0])
                self.assertAlmostEqual(v[1],2*cy-u[1])
                self.assertEqual(v[2],u[2])
        p=plan(self.spec)
        self.assertGreater(p['near'].centroid.y,cy,'Floor access faces the saved corridor end')
        self.assertLess(after['samples'][0]['point'][0],cx,'First ascent matches the low-X plan run')
        self.assertGreater(after['samples'][0]['point'][1],after['samples'][10]['point'][1])
        self.assertFalse(enclosure(self.spec).covers(Point(placed_point(self.spec,(0,-self.spec['length_m']/2)))))
        self.assertTrue(enclosure(self.spec).covers(Point(placed_point(self.spec,(0,self.spec['length_m']/2)))))

    def test_registration_bridge_clears_doorway_but_retains_lintel(self):
        spec=copy.deepcopy(self.spec)
        spec.update(center_m=[0,0],levels={'lower':dict(target='upper',risers=[8,8,8,8],corner_risers=2)},
                    access_space_ids={'lower':'corridor'})
        p=plan(spec)
        polys=serialize_polygons
        lower=dict(key='lower',metric=True,elevation_m=0,warnings=[],slab_thickness_m=.18,
                   floor=polys(box(-3,-3,3,3)),voids=[],counts={},vertical_bounds_m=[-.18,3],
                   spaces=[dict(id='core',polygons=polys(p['envelope'])),dict(id='corridor',polygons=polys(box(-1.2,1.8,1.2,2.6)))],
                   stairs=[dict(system='service',space_id='core',polygons=polys(p['well']))],
                   walls=[dict(bottom_m=0,top_m=3,polygons=polys(box(-1.2,1.72,1.2,1.88)))])
        upper=dict(key='upper',metric=True,elevation_m=5.2,floor=[],slab_thickness_m=.18)
        attach_stairs([lower,upper],spec)
        self.assertAlmostEqual(lower['service_fit']['access']['gap_m'],.35)
        self.assertTrue(geometry(lower['floor']).covers(Point(0,1.8)))
        def blocked(z):
            return any(w['bottom_m']<z<w['top_m'] and geometry(w['polygons']).covers(Point(0,1.8)) for w in lower['walls'])
        self.assertFalse(blocked(1),'Access is clear at walking height')
        self.assertTrue(blocked(2.5),'Existing lintel remains above the doorway')


    def test_enclosure_opens_into_the_saved_lobby_and_passages_clear_to_door_height(self):
        spec=copy.deepcopy(self.spec)
        spec.update(center_m=[0,0],levels={'lower':dict(target='upper',risers=[8,8,8,8],corner_risers=2)},
                    access_space_ids={},access_passages_m={'lower':[[-3,2.2,-2.4,2.8]]})
        p=plan(spec)
        polys=serialize_polygons
        x0,y0,x1,y1=p['envelope'].bounds
        lobby=box(x0-.8,y1-.6,x1-.1,y1+.45)
        lower=dict(key='lower',metric=True,elevation_m=0,warnings=[],slab_thickness_m=.18,
                   floor=polys(box(-3,-3,3,3)),voids=[],counts={},vertical_bounds_m=[-.18,3],
                   spaces=[dict(id='core',polygons=polys(p['envelope'])),dict(id='lobby',polygons=polys(lobby))],
                   stairs=[dict(system='service',space_id='core',polygons=polys(p['well']))],
                   walls=[dict(bottom_m=0,top_m=3,polygons=polys(box(-3.2,2.4,-2.2,2.6)))])
        upper=dict(key='upper',metric=True,elevation_m=5.2,floor=[],slab_thickness_m=.18)
        attach_stairs([lower,upper],spec)
        enclosure_wall=geometry(lower['walls'][-1]['polygons'])
        self.assertFalse(enclosure_wall.intersects(box(x0-.1,y1-.5,x1-.2,y1+.1).intersection(lobby.buffer(-.01))),
                         'No enclosure wall inside the saved lobby')
        self.assertTrue(enclosure_wall.covers(Point(x0,y0+.3)),'The far walls stay')
        self.assertIn('open_to_lobby',lower['service_fit'])
        def blocked(x,y,z):
            return any(w['bottom_m']<z<w['top_m'] and geometry(w['polygons']).covers(Point(x,y)) for w in lower['walls'])
        self.assertFalse(blocked(-2.7,2.5,1),'The passage is clear at walking height')
        self.assertTrue(blocked(-2.7,2.5,2.5),'Wall stays above door height')
        self.assertTrue(blocked(-2.3,2.5,1),'Wall outside the passage stays')
        self.assertTrue(any('estimated passage' in w for w in lower['warnings']))

class ServiceBuildingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        report = ROOT / '.asset-work/building-reconstruction/report.json'
        if not report.exists():
            raise unittest.SkipTest('Generate the current building preview first')
        meta = read_json(report)
        cls.bundle = read_json(report.parent / meta['snapshot_path'])
        if not cls.bundle['config'].get('service_reconstruction'):
            raise unittest.SkipTest('Generate the service stair preview first')
        cls.scene = build(cls.bundle)

    def test_stairs_survive_detailed_floor_embedding_and_share_all_openings(self):
        spec = self.bundle['config']['service_reconstruction']
        p = plan(spec)
        for f in self.scene['floors']:
            if f['key'] not in spec['levels']:
                continue
            self.assertIn('service_staircase', f)
            slab = geometry(f['floor'])
            self.assertLess(slab.intersection(geometry(f['voids'])).area, 1e-8)
            review = f.get('geometry_review')
            if review:
                envelope = box(*review['stair_envelope_m'])
                landing = next(s for s in f['service_staircase']['solids'] if s['label'] == 'Floor landing')
                self.assertGreater(slab.intersection(geometry(landing['polygons'])).area, 0)
                self.assertTrue(slab.covers(geometry(review['stair_landing']).representative_point()))
                self.assertLess(slab.intersection(geometry(review['stair_opening'])).area, 1e-8)
            else:
                envelope = p['envelope']
                self.assertTrue(slab.covers(p['near'].representative_point()))
            if f['key'] != 'subcellar' and not review:
                self.assertLess(slab.intersection(p['opening']).area, 1e-8)
            for w in f['walls']:
                self.assertLess(geometry(w['polygons']).intersection(envelope.buffer(-.09)).area, 1e-8)
            for surface in [*f.get('floor_surfaces', []), *f['spaces']]:
                poly = surface.get('surface_polygons', surface['polygons'])
                self.assertLess(geometry(poly).difference(slab).area, 1e-8)

    def test_sampled_clearance_is_reported_without_hiding_plan_mismatch(self):
        for f in self.scene['floors']:
            if not f.get('service_fit'):
                continue
            fit = f['service_fit']
            self.assertGreater(fit['outside_saved_region_m2'], 0)
            if fit['sampled_clearance_m'] is not None:
                self.assertGreaterEqual(fit['sampled_clearance_m'], 2.0, f['key'])
            self.assertTrue(fit['source_outline'])

    def test_floor6_access_meets_corridor_and_faces_away_from_shed_roof(self):
        f=next(f for f in self.scene['floors'] if f['key']=='floor6')
        spec=self.bundle['config']['service_reconstruction']
        if spec.get('rotation_deg') != 180:
            self.skipTest('Rebuild current preview to test the plan correction')
        p=plan(spec)
        corridor=geometry(next(s for s in f['spaces'] if s['id']=='F6-ADDED-04')['polygons'])
        roof=next(s for s in f['spaces'] if s['id']=='F6-UNLABELLED-002')
        self.assertGreater(corridor.centroid.y,p['near'].centroid.y)
        self.assertLess(geometry(roof['polygons']).centroid.y,p['far'].centroid.y)
        self.assertEqual(roof['classification'],'exterior')
        self.assertEqual(roof['model_role'],'roof_reference')
        bridge=geometry(f['service_fit']['access_connector'])
        self.assertGreater(bridge.intersection(corridor).area,0)
        self.assertLess(bridge.distance(p['near']),1e-8)
        self.assertEqual(f['service_fit']['access']['space_id'],'F6-ADDED-04')

    def test_frozen_replay_is_identical_and_old_snapshots_retain_guides(self):
        frozen = json.loads(json_bytes(self.bundle))
        before = copy.deepcopy(frozen)
        self.assertEqual(json_bytes(build(frozen)), json_bytes(self.scene))
        self.assertEqual(frozen, before)
        legacy = copy.deepcopy(frozen)
        legacy['schema_version'] = '1.4.0'
        legacy['config']['schema_version'] = '1.2.0'
        legacy['config'].pop('service_reconstruction')
        old = build(legacy)
        self.assertFalse(any(f.get('service_staircase') for f in old['floors']))
        self.assertEqual(len([f for f in old['floors'] if f.get('spiral_staircase')]), 3)


if __name__ == '__main__':
    unittest.main()
