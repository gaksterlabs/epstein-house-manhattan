"""Snapshot preservation and independently specified reconstruction geometry."""
import copy
import hashlib
import json
import math
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

from PIL import Image
from shapely.geometry import LineString, Point, Polygon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from reconstruct_room import (Adapter, FT, ROOT_OFFSET, bind_opening, build_scene, capture, digest,
                              door_leaves, json_bytes, read_annotations, validate, wall_layers, write_preview)
from review_annotations import AnnotationStore


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = Adapter({'source_to_floor':[.0127,0,0,-.0127,-.9144,29.2608],
                                'floor_to_building':[1,0,0,1,0,0], 'floor_elevation_m':0},
                               {'legacy_first_floor_z_ft':9.5})

    def assertPoint(self, actual, expected):
        for a, b in zip(actual, expected):
            self.assertAlmostEqual(a, b, places=9)

    def test_independent_grid_landmarks_and_root_offset(self):
        self.assertPoint(self.adapter.plan([72,2304]), [0,0])
        self.assertPoint(self.adapter.plan([1207.2,1680]), [47.3,26])
        self.assertPoint(self.adapter.viewer([72,2304],1.65), [0,9.5+1.65/FT,0])
        self.assertPoint(self.adapter.viewer([72,2304],0,True), [-25,9.5,46])
        self.assertPoint(self.adapter.pixels([47.3,3]), [1207.2,2232])

    def test_cardinal_headings_include_image_y_and_viewer_z_changes(self):
        for degrees, direction in [(0,[0,0,-1]),(90,[1,0,0]),(180,[0,0,1]),(270,[-1,0,0])]:
            self.assertPoint(self.adapter.heading([850,1900],degrees), direction)

    def test_nonidentity_building_transform_and_elevation(self):
        a=Adapter({'source_to_floor':[1,0,0,1,0,0], 'floor_to_building':[0,1,-1,0,2,3], 'floor_elevation_m':2}, {'legacy_first_floor_z_ft':9.5})
        self.assertPoint(a.plan([4,5]), [-3/FT,7/FT])
        self.assertPoint(a.heading([4,5],90), [0,0,-1])
        self.assertAlmostEqual(a.viewer([4,5])[1],9.5+2/FT)


class OpeningTests(unittest.TestCase):
    def host(self, hid='wall', a=(0,0), b=(10,0), height=3):
        line=LineString([a,b])
        return {'id':hid,'line':line,'polygon':line.buffer(.2,cap_style='square'),'thickness_px':.4,'height_m':height}

    def door(self, pts=((4,.05),(6,.05)), **extra):
        return {'data':{'shape_type':'door','points_px':pts,'door_leaves':1,'hinge_side':'left','swing_side':'in',**extra}}

    def test_binding_requires_explicit_host_and_matching_angle_and_offset(self):
        hosts={'wall':self.host()}
        self.assertIsNone(bind_opening(self.door(),hosts,None,.2)[0])
        bound,error=bind_opening(self.door(),hosts,'wall',.2)
        self.assertIsNone(error);self.assertAlmostEqual(bound['offset_px'],.05)
        self.assertEqual(list(bound['line'].coords),[(4,0),(6,0)])
        self.assertIsNone(bind_opening(self.door(((4,1),(6,1))),hosts,'wall',.2)[0])
        self.assertIsNone(bind_opening(self.door(((5,-1),(5,1))),hosts,'wall',.2)[0])

    def test_door_cut_has_empty_opening_and_solid_lintel(self):
        hosts={'wall':self.host()};binding,_=bind_opening(self.door(),hosts,'wall',.2)
        layers=wall_layers(hosts,[{'binding':binding,'bottom_m':0,'top_m':2}],{'wall_height_m':3})
        lower=next(l for l in layers if l['bottom_m']==0);upper=next(l for l in layers if l['bottom_m']==2)
        self.assertFalse(lower['geometry'].covers(Point(5,0)))
        self.assertTrue(lower['geometry'].covers(Point(3,0)))
        self.assertTrue(upper['geometry'].covers(Point(5,0)))
        self.assertAlmostEqual(lower['geometry'].area,8.4*.4,places=6)

    def test_window_retains_sill_and_lintel(self):
        hosts={'wall':self.host()};binding,_=bind_opening(self.door(),hosts,'wall',.2)
        layers=wall_layers(hosts,[{'binding':binding,'bottom_m':.8,'top_m':2.3}],{'wall_height_m':3})
        self.assertEqual([(l['bottom_m'],l['top_m']) for l in layers],[(0,.8),(.8,2.3),(2.3,3)])
        self.assertEqual([l['geometry'].covers(Point(5,0)) for l in layers],[True,False,True])

    def test_rotated_door_projects_and_cuts_in_its_own_axis(self):
        hosts={'wall':self.host(a=(0,0),b=(10,10))}
        binding,error=bind_opening(self.door(((4,4),(6,6))),hosts,'wall',.2)
        self.assertIsNone(error)
        layers=wall_layers(hosts,[{'binding':binding,'bottom_m':0,'top_m':2}],{'wall_height_m':3})
        self.assertFalse(layers[0]['geometry'].covers(Point(5,5)))
        self.assertTrue(layers[0]['geometry'].covers(Point(3,3)))

    def test_duplicate_host_is_detectable_as_an_obstruction(self):
        hosts={'wall':self.host(),'duplicate':self.host('duplicate')};binding,_=bind_opening(self.door(),hosts,'wall',.2)
        layers=wall_layers(hosts,[{'binding':binding,'bottom_m':0,'top_m':2}],{'wall_height_m':3})
        self.assertTrue(layers[0]['geometry'].covers(Point(5,0)))

    def test_curved_wall_group_cuts_both_sides_of_join_and_keeps_lintel(self):
        hosts={'left':self.host('left',(0,0),(5,.5)), 'right':self.host('right',(5,.5),(10,0))}
        record=self.door(((3,.3),(7,.3)))
        binding,error=bind_opening(record,hosts,['left','right'],.25)
        self.assertIsNone(error)
        self.assertEqual(list(binding['line'].coords),[(3,.3),(7,.3)])
        layers=wall_layers(hosts,[{'binding':binding,'bottom_m':0,'top_m':2}],{'wall_height_m':3})
        for p in [(4,.4),(5,.5),(6,.4)]:
            self.assertFalse(layers[0]['geometry'].covers(Point(p)))
            self.assertTrue(layers[1]['geometry'].covers(Point(p)))
        self.assertTrue(layers[0]['geometry'].covers(Point(2,.2)))
        for ids in [['left','missing'],['left','left']]:
            self.assertIsNone(bind_opening(record,hosts,ids,.25)[0])
        self.assertIsNone(bind_opening(self.door(((3,2),(7,2))),hosts,['left','right'],.25)[0])

    def test_closet_opening_clears_its_overlapping_corner_without_cutting_other_closets(self):
        hosts={'front':self.host(a=(0,0),b=(2,0)), 'side':self.host(a=(0,0),b=(0,2)),
               'back':self.host(a=(0,2),b=(2,2)), 'other':self.host(a=(0,3),b=(2,3))}
        for hid in ('front','side','back'): hosts[hid]['closet_id']='closet-one'
        hosts['other']['closet_id']='closet-two'
        binding,_=bind_opening(self.door(((.1,0),(1.8,0))),hosts,'front',.01)
        result=wall_layers(hosts,[{'binding':binding,'bottom_m':0,'top_m':2}],{'wall_height_m':3})
        self.assertFalse(result[0]['geometry'].covers(Point(.15,0)))
        self.assertTrue(result[0]['geometry'].covers(Point(0,1)))
        self.assertTrue(result[0]['geometry'].covers(Point(1,2)))
        self.assertTrue(result[0]['geometry'].covers(Point(1,3)))
        self.assertTrue(result[-1]['geometry'].covers(Point(1,0)))

    def test_leaf_hinges_swings_and_paired_widths(self):
        d=self.door()['data'];line=LineString([(0,0),(4,0)])
        left=door_leaves(d,line,90,.02)[0]
        right=door_leaves({**d,'hinge_side':'right','swing_side':'out'},line,90,.02)[0]
        self.assertTrue(left.covers(Point(0,-3)))
        self.assertTrue(right.covers(Point(4,3)))
        pair=door_leaves({**d,'door_leaves':2},line,90,.02)
        self.assertEqual(len(pair),2)
        self.assertTrue(pair[0].covers(Point(0,-1.5)))
        self.assertTrue(pair[1].covers(Point(4,-1.5)))
        self.assertFalse(pair[0].covers(Point(0,-2.5)))


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        def write(path,value):
            p=self.root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(json_bytes(value))
        self.write=write
        trace=self.root/'house-plan/trace.jpg';trace.parent.mkdir(parents=True);Image.new('RGB',(40,40),'white').save(trace)
        photo=self.root/'house-plan/photo.png';Image.new('RGB',(40,40),'green').save(photo)
        svg=self.root/'house-plan/plan.svg';svg.write_text('<svg/>',encoding='utf-8')
        self.trace_hash=digest(trace.read_bytes());self.photo_hash=digest(photo.read_bytes())
        self.floor={'key':'floor1','floor_id':'F1','trace_image':'house-plan/trace.jpg','svg':'house-plan/plan.svg',
                    'svg_to_source':[1,0,0,1,0,0],'source_to_floor':[FT,0,0,-FT,0,10*FT],
                    'floor_to_building':[1,0,0,1,0,0],'floor_elevation_m':0}
        write('house-plan/_spatial-reference/floors.json',{'floors':[self.floor]})
        write('house-plan/_spatial-reference/building.json',{'legacy_first_floor_z_ft':9.5})
        write('house-plan/_spatial-reference/floor1-spaces.json',{'spaces':[{'space_id':'F1-A-01'}]})
        photos=[{'image_id':i,'source_path':'house-plan/photo.png','sha256':self.photo_hash,'associations':[{'room_id':'F1-A'}]} for i in ['EFTA00000001-000','EFTA00000002-000']]
        write('house-plan/_room-extracts/photographs.json',{'photographs':photos})
        boundary=[[0,0],[0,10],[10,10],[10,0],[0,0]]
        write('house-plan/_room-extracts/floor1/F1-A/room.json',{'geometry_px':{'type':'Polygon','coordinates':[boundary]},'source_image_dimensions_px':[40,40]})
        legacy_polygon=[[0,10],[0,0],[10,0],[10,10]]
        level={'key':'1','z':9.5,'h':14.5,'slab':[{'e':legacy_polygon,'h':[]}],'bands':[]}
        viewer=self.root/'3d-models/9E71_3d_viewer_offline.html';viewer.parent.mkdir()
        viewer.write_text('<script>/* THREE */</script><script>/* OrbitControls */</script><script>const M = '+json.dumps({'levels':[level]})+';\n/* WALK_DATA_START */</script>',encoding='utf-8')
        write('house-plan/9E71_all_floors_geometry.json',{'levels':{'1':{'spaces':[{'zone':'A','polygon':legacy_polygon}]}}})
        self.store=AnnotationStore(self.root)
        common={'floor_key':'floor1','frame_sha256':self.trace_hash,'confidence':'possible','notes':'','annotator':''}
        self.camera_data={**common,'x_px':2,'y_px':2,'heading_deg':0,'fov_deg':60,'cone_length_px':100,'camera_space_id':None}
        self.store.write({'kind':'camera','annotation_id':'EFTA00000001-000','expected_revision':0,'data':self.camera_data})
        self.store.write({'kind':'camera','annotation_id':'EFTA00000002-000','expected_revision':0,'data':{**self.camera_data,'x_px':-2}})
        self.obj_id='OBJ-000000000001'
        obj={**common,'shape_type':'rectangle','label':'Ceiling hatch','points_px':[[7,7],[8,7],[8,8],[7,8]],'photo_ids':['EFTA00000001-000']}
        self.store.write({'kind':'furnishing','annotation_id':self.obj_id,'expected_revision':0,'data':obj})
        self.config={'schema_version':'1.0.0','room_id':'F1-A','floor_key':'floor1','legacy_level_key':'1','object_ids':[self.obj_id],
                     'hosts':[],'opening_bindings':{},'closet_id':'none','objects':{self.obj_id:{'placement':'ceiling','style':'hatch','bottom_m':2.8,'height_m':.02,'major':False}},
                     'display_estimates':{'wall_height_m':2.9,'perimeter_thickness_m':.22,'closet_height_m':2.4,'closet_panel_thickness_m':.06,'door_height_m':2.1,'window_sill_m':.8,'window_head_m':2.3,'camera_height_m':1.65,'camera_pitch_deg':0,'door_pose_deg':75,'binding_tolerance_m':.22},
                     'landmarks':[{'label':'origin','source_px':[0,10],'legacy_xy_ft':[0,0]}],'notes':['Estimated display dimensions.']}
        self.bundle=capture(self.root,self.config,self.store.path)

    def test_read_only_snapshot_preserves_database_bytes_and_all_history(self):
        before=self.store.path.read_bytes();s=read_annotations(self.store.path)
        self.assertEqual(before,self.store.path.read_bytes());self.assertEqual(len(s['history']),3)
        self.assertEqual(s['cameras'],self.store.snapshot()['cameras'])

    def test_research_markups_are_preserved_without_changing_reconstruction(self):
        self.store.write({'kind':'markup','annotation_id':'MARK-'+'A'*32,'expected_revision':0,
            'data':{'floor_key':'floor1','frame_sha256':self.trace_hash,'shape_type':'arrow',
                    'points_px':[[-50,-50],[200,300]],'text':'Hypothesis'}})
        before = self.store.path.read_bytes()
        bundle = capture(self.root,self.config,self.store.path)
        self.assertEqual(bundle['annotations']['schema_version'],'1.11.0')
        self.assertEqual(bundle['annotations']['markups'],self.store.snapshot()['markups'])
        self.assertEqual(build_scene(bundle,self.root)[0],build_scene(self.bundle,self.root)[0])
        self.assertEqual(before,self.store.path.read_bytes())

    def test_missing_database_is_never_created(self):
        missing=self.root/'not-created.sqlite3'
        with self.assertRaises(sqlite3.OperationalError):read_annotations(missing)
        self.assertFalse(missing.exists())

    def test_outside_camera_is_retained_and_ceiling_role_survives(self):
        scene,report=build_scene(self.bundle,self.root)
        self.assertEqual(len(scene['cameras']),2);self.assertEqual(report['cameras_outside_room'],1)
        self.assertTrue(next(c for c in scene['cameras'] if c['outside_room'])['warnings'])
        self.assertEqual(scene['objects'][0]['placement'],'ceiling')
        self.assertEqual(scene['objects'][0]['bottom_m'],2.8)

    def test_room_captures_benchtop_and_fittings_without_manual_config(self):
        common = {'floor_key': 'floor1', 'frame_sha256': self.trace_hash, 'photo_ids': ['EFTA00000001-000']}
        for i, label, kind, points, extra in [
            (2, 'Kitchen bench', 'benchtop', [[1,1],[8,1],[8,3],[1,3]], {'upper_cupboards': True}),
            (3, 'Basin', 'sink', [[3,1.3],[5,1.3],[5,2.7],[3,2.7]], {}),
            (4, 'Tray', 'polygon', [[5.7,1.1],[7.7,1.1],[7.7,2.6]], {'on_benchtop': True}),
            (5, 'Other room', 'benchtop', [[12,1],[14,1],[14,3],[12,3]], {}),
        ]:
            self.store.write({'kind': 'furnishing', 'annotation_id': f'OBJ-{i:012X}', 'expected_revision': 0,
                              'data': {**common, **extra, 'label': label, 'shape_type': kind, 'points_px': points}})
        bundle = capture(self.root, self.config, self.store.path)
        scene, _ = build_scene(bundle, self.root)
        rendered = {o['label']: o for o in scene['objects']}
        self.assertEqual(set(rendered), {'Ceiling hatch', 'Kitchen bench', 'Basin', 'Tray'})
        bench = rendered['Kitchen bench']
        self.assertEqual(rendered['Basin']['benchtop_id'], bench['id'])
        self.assertEqual(rendered['Tray']['bottom_m'], .92)
        worktop = next(p for p in bench['fixture_parts'] if p['kind'] == 'worktop')
        self.assertEqual(len(worktop['polygons'][0]['h']), 1)
        self.assertEqual(self.config['object_ids'], [self.obj_id])

    def test_polygon_wall_is_captured_and_built_as_a_room_wall(self):
        points = [[1,1],[7,1],[7,2],[2,2],[2,7],[1,7]]
        common = {'floor_key': 'floor1', 'frame_sha256': self.trace_hash, 'shape_type': 'wall_polygon'}
        for suffix, footprint in [('2', points), ('3', [[12,1],[14,1],[14,3],[12,3]])]:
            self.store.write({'kind': 'furnishing', 'annotation_id': 'OBJ-' + suffix.zfill(12),
                              'expected_revision': 0,
                              'data': {**common, 'label': 'Wall ' + suffix, 'points_px': footprint}})
        bundle = capture(self.root, self.config, self.store.path)
        wall_id = 'OBJ-000000000002'
        self.assertEqual(bundle['config']['object_ids'], [self.obj_id, wall_id])
        scene, _ = build_scene(bundle, self.root)
        marker = next(o for o in scene['annotation_objects'] if o['id'] == wall_id)
        self.assertEqual(marker['points_px'], points)
        self.assertFalse(any(o['id'] == wall_id for o in scene['objects']))
        footprint = Polygon(marker['points_ft'])
        wall_layer, = scene['walls']
        wall = next(Polygon(p['e'], p['h']) for p in wall_layer['polygons'] if Polygon(p['e'], p['h']).intersects(footprint))
        self.assertAlmostEqual(wall.symmetric_difference(footprint).area, 0)

    def test_unknown_schema_and_type_are_rejected(self):
        for mutate in [lambda b:b['annotations'].update(schema_version='9.0.0'),lambda b:b['annotations']['furnishings'][0]['data'].update(shape_type='unknown')]:
            b=copy.deepcopy(self.bundle);mutate(b)
            with self.assertRaises(ValueError):validate(b,self.root)

    def test_older_annotation_snapshot_remains_supported(self):
        for version in ('1.3.0', '1.10.0'):
            older = copy.deepcopy(self.bundle)
            older['annotations']['schema_version'] = version
            self.assertEqual(build_scene(older, self.root)[0], build_scene(self.bundle, self.root)[0])

    def test_typed_furnishing_preserves_its_explicit_display_role(self):
        data = {**self.bundle['annotations']['furnishings'][0]['data'], 'frame_sha256': self.trace_hash,
                'shape_type': 'mirror'}
        self.store.write({'kind': 'furnishing', 'annotation_id': self.obj_id, 'expected_revision': 1, 'data': data})
        bundle = capture(self.root, self.config, self.store.path)
        original = build_scene(self.bundle, self.root)[0]['objects'][0]
        typed = build_scene(bundle, self.root)[0]['objects'][0]
        self.assertEqual(typed, {**original, 'type': 'mirror', 'revision': 2})

        bundle['config']['objects'] = {}
        scene, _ = build_scene(bundle, self.root)
        self.assertFalse(scene['objects'])
        self.assertEqual(scene['annotation_objects'][0]['type'], 'mirror')

    def test_typed_closet_keeps_the_pilots_reviewed_shell_and_old_snapshots(self):
        original=copy.deepcopy(self.bundle)
        original['config']['closet_id']=self.obj_id
        original['annotations']['schema_version']='1.7.0'
        expected=build_scene(original,self.root)[0]
        typed=copy.deepcopy(original)
        typed['annotations']['schema_version']='1.8.0'
        typed['annotations']['furnishings'][0]['data']['shape_type']='closet'
        actual=build_scene(typed,self.root)[0]
        self.assertEqual(actual['walls'],expected['walls'])
        self.assertEqual(actual['wall_footprints_px'],expected['wall_footprints_px'])
        self.assertEqual(actual['objects'][0]['style'],'closet')
        self.assertEqual(actual['objects'][0]['type'],'closet')

    def test_selected_additional_typed_closet_gets_its_own_shell_and_display_role(self):
        typed=copy.deepcopy(self.bundle)
        typed['annotations']['furnishings'][0]['data']['shape_type']='closet'
        actual, report=build_scene(typed,self.root)
        self.assertEqual(actual['objects'][0]['style'],'closet')
        self.assertEqual(actual['objects'][0]['height_m'],2.4)
        self.assertEqual(len([h for h in report['wall_hosts'] if h['id'].startswith('closet-'+self.obj_id)]),4)

    def test_open_space_stays_plan_evidence_even_with_a_solid_display_role(self):
        b=copy.deepcopy(self.bundle)
        b['annotations']['furnishings'][0]['data'].update(shape_type='open_space',label='Clear passage')
        before=json_bytes(b)
        scene,report=build_scene(b,self.root)
        self.assertEqual(scene['objects'],[])
        self.assertEqual(scene['openings'],[])
        self.assertEqual(scene['annotation_objects'][0]['type'],'open_space')
        self.assertEqual(scene['walls'],build_scene(self.bundle,self.root)[0]['walls'])
        self.assertEqual(before,json_bytes(b))

    def test_explicit_passage_cuts_only_bound_hosts_and_keeps_source_footprint(self):
        b=copy.deepcopy(self.bundle)
        b['config']['room_id']='F1-B'
        b['annotations']['furnishings'][0]['data'].update(shape_type='open_space',label='Entrance',
            points_px=[[3,-1],[7,-1],[7,1],[3,1]])
        b['config']['passage_bindings']={self.obj_id:['perimeter-3']}
        before=json_bytes(b)
        scene,report=build_scene(b,self.root)
        self.assertEqual(scene['title'],'Room B')
        self.assertEqual(scene['objects'],[])
        self.assertEqual(scene['openings'][0]['type'],'open_space')
        self.assertIsNone(scene['openings'][0]['unresolved'])
        layers=[(l,Polygon(p['e'],p['h'])) for l in scene['walls'] for p in l['polygons']]
        midpoint=Point(5,10)
        self.assertFalse(any(p.covers(midpoint) for l,p in layers if l['bottom_m']==0))
        self.assertTrue(any(p.covers(midpoint) for l,p in layers if l['bottom_m']==2.1))
        self.assertEqual(json_bytes(b),before)
        b['config']['passage_bindings'][self.obj_id]=['perimeter-1']
        with self.assertRaisesRegex(ValueError,'no longer intersects'):build_scene(b,self.root)

    def test_deleted_selected_records_remain_deleted(self):
        b=copy.deepcopy(self.bundle);b['annotations']['furnishings'][0]['deleted']=True
        objs,cameras,available,warnings,checks=validate(b,self.root)
        self.assertEqual(objs,[]);self.assertTrue(any('deleted' in w for w in warnings))

    def test_stale_trace_and_frame_and_evidence_are_rejected(self):
        cases=[lambda b:b['reference_files'].update({'house-plan/trace.jpg':'0'*64}),
               lambda b:b['annotations']['cameras'][0]['data']['frame'].update(trace_sha256='0'*64),
               lambda b:b['annotations']['furnishings'][0]['data']['photo_sources'][0].update(sha256='0'*64),
               lambda b:b['room'].update(source={'sha256':{'trace_image':'0'*64,'geometry_svg':b['reference_files']['house-plan/plan.svg']}})]
        for mutate in cases:
            b=copy.deepcopy(self.bundle);mutate(b)
            with self.assertRaises(ValueError):validate(b,self.root)

    def test_missing_photo_is_reported_without_destroying_structure(self):
        (self.root/'house-plan/photo.png').unlink()
        scene,report=build_scene(self.bundle,self.root)
        self.assertTrue(report['warnings']);self.assertTrue(scene['walls'])
        self.assertTrue(all(not p['available'] for p in scene['photos'].values()))

    def test_explicit_window_trim_preserves_owner_span_and_creates_clear_opening(self):
        b=copy.deepcopy(self.bundle);aid='OBJ-000000000002'
        r=copy.deepcopy(b['annotations']['furnishings'][0]);r['annotation_id']=aid
        r['data'].update(feature_id=aid,label='Window',shape_type='window',points_px=[[4,0],[6,0]])
        b['annotations']['furnishings'].append(r);b['config']['object_ids'].append(aid)
        b['config']['opening_bindings'][aid]='perimeter-3';b['config']['opening_trims_m']={aid:[.1,.2]}
        before=json_bytes(b)
        scene,report=build_scene(b,self.root);op=scene['openings'][0]
        self.assertIsNone(op['unresolved']);self.assertEqual(op['trims_m'],[.1,.2])
        self.assertAlmostEqual(op['points_ft'][0][0],4+.1/FT)
        self.assertAlmostEqual(op['points_ft'][1][0],6-.2/FT)
        self.assertEqual(before,json_bytes(b))

    def test_unresolved_metric_floor_is_not_assigned_an_invented_transform(self):
        floor={**self.floor,'source_to_floor':None}
        self.write('house-plan/_spatial-reference/floors.json',{'floors':[floor]})
        with self.assertRaisesRegex(ValueError,'metric/vertical'):capture(self.root,self.config,self.store.path)

    def test_paths_cannot_escape_root(self):
        b=copy.deepcopy(self.bundle);b['photos']['EFTA00000001-000']['source_path']='../outside.png'
        with self.assertRaisesRegex(ValueError,'escapes'):validate(b,self.root)

    def test_rebuilding_older_snapshot_does_not_consume_new_owner_edits(self):
        first=json_bytes(build_scene(self.bundle,self.root)[0])
        self.store.write({'kind':'camera','annotation_id':'EFTA00000001-000','expected_revision':1,'data':{**self.camera_data,'heading_deg':90}})
        db_bytes=self.store.path.read_bytes()
        second=json_bytes(build_scene(self.bundle,self.root)[0])
        self.assertEqual(first,second);self.assertEqual(db_bytes,self.store.path.read_bytes())
        self.assertEqual(self.store.snapshot()['cameras'][0]['data']['heading_deg'],90)
        newer=capture(self.root,self.config,self.store.path)
        self.assertNotEqual(json_bytes(newer),json_bytes(self.bundle))

    def test_preview_serialization_escapes_labels_and_is_reproducible(self):
        for name in ('reconstruction-preview.html', 'reconstruction-preview.js', 'reconstruction-geometry.js',
                     'reconstruct_room.py', 'plan_object_types.py', 'reconstruct_benchtops.py', 'preview_navigation.py',
                     'floor_materials.py', 'floor-covering-materials.js'):
            target=self.root/'tools'/name;target.parent.mkdir(exist_ok=True);target.write_bytes((ROOT/'tools'/name).read_bytes())
        b=copy.deepcopy(self.bundle);b['annotations']['furnishings'][0]['data']['label']='</script><script>window.evil=1</script>'
        output=self.root/'.asset-work/preview'
        scene,report=build_scene(b,self.root);write_preview(self.root,output,scene,report,b)
        page=(output/'index.html').read_bytes();scene_bytes=(output/'scene.json').read_bytes()
        self.assertNotIn(b'</script><script>window.evil',page)
        self.assertEqual(json.loads((output/'report.json').read_text())['scene_sha256'],digest(scene_bytes))
        scene2,report2=build_scene(b,self.root);write_preview(self.root,output,scene2,report2,b)
        self.assertEqual(page,(output/'index.html').read_bytes())
        self.assertEqual(len(list((output/'snapshots').glob('*.json'))),1)


if __name__=='__main__':
    unittest.main()
