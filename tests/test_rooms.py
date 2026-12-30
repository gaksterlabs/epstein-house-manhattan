"""Synthetic evidence fixtures exercise behavior without requiring the EFTA corpus."""
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import xml.etree.ElementTree as ET
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer

from PIL import Image, ImageChops
from shapely.geometry import Polygon, MultiPolygon, mapping

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from room_geometry import (read_svg, element_geometry, path_geometry, transform, svg_transform,
    point, compose, inverse, valid_geometry, raster_mask, bbox, building_bearing,
    fit_axis_aligned_registration)
from rooms import (extract, validate, sha, digest, save_json, read_json, source_basis,
                   build_photos, inventory, config, evidence_schema, entity_schema,
                   legacy_source_basis,migrate_correction_basis)
from room_review import save_correction, handler
from room_names import RoomNameStore
from photo_assignments import PhotoAssignmentStore
from rooms import APP_VERSION
from review_annotations import AnnotationConflict
from register_plan_scan import fit_registration, ingest

PROJECT=Path(__file__).resolve().parents[1]


class GeometryTests(unittest.TestCase):
    def test_independent_axis_registration_and_check_residuals(self):
        controls=[{'svg':[x,y],'source_px':[1.3*x+7,.9*y-2]} for x,y in [(0,0),(100,0),(0,100),(100,100)]]
        check=[{'svg':[40,60],'source_px':[59,52.5]}]
        fit=fit_axis_aligned_registration(controls,check)
        self.assertEqual(fit['svg_to_source'],[1.3,0,0,.9,7,-2])
        self.assertLess(fit['rms_error_px'],1e-10);self.assertAlmostEqual(fit['check_max_error_px'],.5)
        with self.assertRaises(ValueError):fit_axis_aligned_registration(controls[:2])
        mirror=[{'svg':r['svg'],'source_px':[-r['source_px'][0],r['source_px'][1]]} for r in controls]
        with self.assertRaisesRegex(ValueError,'orientation'):fit_axis_aligned_registration(mirror)

    def test_scan_affine_and_projective_registration(self):
        points=[{'scan_px':[x,y],'floor_local':[.02*x+1,-.03*y+5],'landmark':'synthetic','confidence':'possible'}
                for x,y in [(0,0),(100,0),(0,100),(100,100),(30,60)]]
        for kind in ('affine','homography'):
            fit=fit_registration(points,kind);self.assertLess(fit['rms_error_px'],1e-9)
        with self.assertRaises(ValueError):fit_registration(points[:2])
        bad=[{'scan_px':[i,i],'floor_local':[i,i]} for i in range(4)]
        with self.assertRaises(ValueError):fit_registration(bad)

    def test_rectangle_transparent_and_offsets(self):
        g=Polygon([(12,14),(32,14),(32,34),(12,34)])
        box=bbox(g,(80,90));self.assertEqual(box,[12,14,32,34])
        self.assertEqual(raster_mask(g,box).size,(20,20))
        self.assertEqual(point([1,0,0,1,12,14],[0,0]),[12,14])

    def test_irregular_native_mask(self):
        g=Polygon([(0,0),(20,0),(20,10),(10,10),(10,20),(0,20)])
        mask=raster_mask(g,(0,0,20,20))
        self.assertEqual(mask.getpixel((18,18)),0);self.assertEqual(mask.getpixel((5,18)),255)
        self.assertEqual(set(mask.getdata()),{0,255})

    def test_curves_and_circle(self):
        g=path_geometry('M0 10 A10 10 0 1 0 20 10 A10 10 0 1 0 0 10Z',tolerance=.02)
        self.assertAlmostEqual(g.area,314.159,delta=4)
        self.assertGreater(len(g.exterior.coords),16)
        # S curve must not collapse into the chord through its midpoint.
        s=path_geometry('M0 20 C0 0 20 40 20 20 L20 50 L0 50Z')
        self.assertGreater(len(s.exterior.coords),10)

    def test_holes_islands_and_disconnected(self):
        d='M0 0H40V40H0Z M10 10H30V30H10Z M15 15H25V25H15Z M50 0H60V10H50Z'
        g=path_geometry(d,fill_rule='evenodd');mask=raster_mask(g,(0,0,60,40))
        self.assertEqual(mask.getpixel((12,12)),0);self.assertEqual(mask.getpixel((20,20)),255)
        self.assertEqual(mask.getpixel((55,5)),255);self.assertEqual(mask.getpixel((45,5)),0)
        self.assertAlmostEqual(g.area,1400)

    def test_nonzero_winding(self):
        same=path_geometry('M0 0H40V40H0Z M10 10H30V30H10Z')
        opposite=path_geometry('M0 0H40V40H0Z M10 10V30H30V10Z')
        self.assertAlmostEqual(same.area,1600);self.assertAlmostEqual(opposite.area,1200)

    def test_nested_svg_transform_and_inverse(self):
        m=svg_transform('translate(10 20) scale(2 3) rotate(90)')
        q=point(m,[2,4]);self.assertAlmostEqual(q[0],2);self.assertAlmostEqual(q[1],26)
        for got,want in zip(point(inverse(m),q),[2,4]):self.assertAlmostEqual(got,want)
        with self.assertRaises(ValueError):inverse([0,0,0,0,1,1])

    def test_pixel_building_and_bearing(self):
        m=[.0127,0,0,-.0127,-.9144,29.2608]
        for got in point(m,[72,2304]):self.assertAlmostEqual(got,0)
        x,y=point(m,[96,2280]);self.assertAlmostEqual(x,.3048);self.assertAlmostEqual(y,.3048)
        self.assertEqual([building_bearing(x,y,30) for x,y in [(0,1),(1,0),(0,-1),(-1,0)]],[30,120,210,300])
        with self.assertRaises(ValueError):building_bearing(0,0,30)

    def test_invalid_open_and_out_of_bounds(self):
        for d in ['M0 0L20 20L0 20L20 0Z','M0 0L10 10']:
            with self.assertRaises(ValueError):path_geometry(d)
        with self.assertRaises(ValueError):valid_geometry(Polygon([(-1,0),(10,0),(10,10)]),(20,20))


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        shutil.copytree(PROJECT/'schemas',self.root/'schemas')
        shutil.copytree(PROJECT/'house-plan/_spatial-reference',self.root/'house-plan/_spatial-reference')
        shutil.copytree(PROJECT/'house-plan/_room-evidence',self.root/'house-plan/_room-evidence')
        save_json(self.root/'house-plan/_room-evidence/photograph-overrides.json',
            {'schema_version':'1.0.0','photographs':{}})
        save_json(self.root/'house-plan/_room-evidence/collections.json',{'schema_version':'1.0.0',
            'levels':[],'collections':[],'folder_bindings':[],'fallback_collection_id':None})
        floor=next(f for f in config(self.root)[1] if f['key']=='floor1')
        # Synthetic floors own their display assets; do not inherit live overrides.
        floor.pop('editor_image',None)
        floor.pop('editor_layers',None)
        floor.pop('v2_rebase',None);floor.pop('guides_image',None)
        floor.update(svg_to_source=[1,0,0,1,0,0],source_to_floor=None,floor_to_building=None,metric_status='unresolved',original_image=None)
        self.floor=floor
        save_json(self.root/'house-plan/_spatial-reference/floors.json',{'schema_version':'1.0.0','floors':[floor]})
        svg='''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><g id="spaces">
        <path d="M5 5H35V35H5Z"/><path d="M45 5H65V25H45Z"/><path d="M75 5H95V25H75Z"/>
        <path d="M5 55A15 15 0 1 0 35 55A15 15 0 1 0 5 55Z"/>
        <path d="M50 50H90V60H60V90H50Z"/>
        </g><g id="labels"><text class="zcode" x="15" y="20">A</text><text class="zcode" x="55" y="15">BB</text>
        <text class="zcode" x="85" y="15">BB</text><text class="zcode" x="20" y="55">C</text></g></svg>'''
        path=self.root/floor['svg'];path.parent.mkdir(parents=True,exist_ok=True);path.write_text(svg,encoding='utf-8')
        image=Image.new('RGB',(100,100));image.putdata([(x%256,y%256,(x+y)%256) for y in range(100) for x in range(100)])
        (self.root/floor['trace_image']).parent.mkdir(parents=True,exist_ok=True)
        image.save(self.root/floor['trace_image'])
        spaces=read_svg(path)['spaces'];counts={};bindings=[]
        for s in spaces:
            label=s['source_label'];counts[label]=counts.get(label,0)+1
            bindings.append({'space_id':f'F1-{label}-{counts[label]:02d}' if label else 'F1-UNLABELLED-001',
                'source_index':s['source_index'],'source_label':label,'geometry_sha256':digest(s['geometry'].wkb),
                'spatial_classification':'unknown','classification_method':'unresolved','source_description':None,'confidence':'unknown'})
        save_json(self.root/'house-plan/_spatial-reference/floor1-spaces.json',{'svg_sha256':sha(path),'spaces':bindings})
        save_json(self.root/'house-plan/_room-corrections/floor1.json',{'schema_version':'1.0.0','corrections':{}})
        photo=self.root/'house-plan/1st/A/EFTA00000014-000.png';photo.parent.mkdir(parents=True);image.save(photo)
        save_json(self.root/'assets/efta-catalog.json',{'folders':{'house-plan/1st/A':[photo.name]}})
        self.before={p:sha(p) for p in [path,self.root/floor['trace_image'],photo]}

    def run_extract(self):
        extract(self.root,'floor1');return read_json(self.root/'house-plan/_room-extracts/floor1/rooms.json')['entities']

    def test_new_reference_levels_start_empty_and_accept_first_owner_region(self):
        from room_boundaries import save_boundary, boundary_snapshot
        from rooms import load_spaces
        for key, prefix, expected_dimensions in [('subcellar','SUBCELLAR',[1600,2800]),
                                                  ('floor7','F7',[1600,2800]),('roof','ROOF',[1600,2800])]:
            with self.subTest(floor=key):
                level=next(copy.deepcopy(f) for f in config(PROJECT)[1] if f['key']==key)
                for name in {level['svg'],level['trace_image']}:
                    destination=self.root/name;destination.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copy2(PROJECT/name,destination)
                save_json(self.root/'house-plan/_spatial-reference/floors.json',{'schema_version':'1.0.0','floors':[level]})
                report=extract(self.root,key)[0]
                index=self.root/f'house-plan/_room-extracts/{key}/rooms.json'
                self.assertEqual(report['physical_spaces'],0)
                self.assertEqual(read_json(index)['entities'],[])
                spaces,basis,dimensions=load_spaces(self.root,level)
                self.assertEqual(spaces,[]);self.assertEqual(dimensions,expected_dimensions)
                self.assertIsNone(level['source_to_floor']);self.assertIsNone(level['floor_to_building'])
                self.assertEqual(boundary_snapshot(self.root,level)['revision'],0)
                saved=save_boundary(self.root,{'floor':key,'basis_sha256':basis,'expected_revision':0,
                    'operation':'add','geometry_px':mapping(Polygon([(100,100),(300,100),(300,300),(100,300)])),
                    'room_label':None,'reviewer':'Test owner','notes':'First region','evidence':'Source plan'})
                self.assertEqual(saved['space_id'],f'{prefix}-ADDED-01')
                extract(self.root,key)
                records=read_json(index)['entities']
                self.assertEqual([r['entity_id'] for r in records],[f'{prefix}-ADDED-01'])
                self.assertEqual(records[0]['entity_type'],'physical_space')
                self.assertEqual(source_basis(self.root,level),basis)
                self.assertEqual(validate(self.root,key)['errors'],[])

    def test_added_room_labels_group_spaces_on_plans_outside_the_fbi_set(self):
        from room_boundaries import save_boundary, added_room_labels
        from rooms import load_spaces
        level=next(copy.deepcopy(f) for f in config(PROJECT)[1] if f['key']=='floor7')
        self.assertIn('7A',added_room_labels(level))
        for name in {level['svg'],level['trace_image']}:
            destination=self.root/name;destination.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(PROJECT/name,destination)
        save_json(self.root/'house-plan/_spatial-reference/floors.json',{'schema_version':'1.0.0','floors':[level]})
        extract(self.root,'floor7')
        manifest=read_json(self.root/'house-plan/_room-extracts/manifest.json')
        self.assertEqual(manifest['floors'][0]['labels'],{label:0 for label in added_room_labels(level)},'offered before use')
        _,basis,_=load_spaces(self.root,level)
        body={'floor':'floor7','basis_sha256':basis,'expected_revision':0,'operation':'add',
              'geometry_px':mapping(Polygon([(100,100),(300,100),(300,300),(100,300)])),
              'reviewer':'Owner','notes':'Mechanical room','evidence':'A-108'}
        # FBI letters, including ones used on other floors, are not Floor 7 rooms.
        for label in ('PP','A','8A'):
            with self.assertRaisesRegex(ValueError,'existing room designation'):
                save_boundary(self.root,{**body,'room_label':label})
        save_boundary(self.root,{**body,'room_label':'7A'})
        extract(self.root,'floor7')
        records={r['entity_id']:r for r in read_json(self.root/'house-plan/_room-extracts/floor7/rooms.json')['entities']}
        self.assertEqual(records['F7-ADDED-01']['logical_room_id'],'F7-7A')
        self.assertEqual(records['F7-7A']['component_ids'],['F7-ADDED-01'])
        self.assertEqual(validate(self.root,'floor7')['errors'],[])
        with self.assertRaisesRegex(ValueError,'digit then a letter'):
            added_room_labels({**level,'added_room_labels':['PP']})

    def test_additive_boundaries_preserve_ids_corrections_cameras_and_coverings(self):
        from room_boundaries import save_boundary, physical_space_ids
        from review_annotations import AnnotationStore
        from floor_coverings import FloorCoveringStore
        before=self.run_extract(); basis=source_basis(self.root,self.floor)
        store=AnnotationStore(self.root)
        camera=store.write({'kind':'camera','annotation_id':'EFTA00000014-000','expected_revision':0,
            'data':{'floor_key':'floor1','frame_sha256':sha(self.root/self.floor['trace_image']),
                'x_px':55,'y_px':55,'heading_deg':15,'camera_space_id':'F1-UNLABELLED-001',
                'notes':'Preserve me','confidence':'possible','annotator':'Owner'}},'save')
        # Even unrelated pre-existing records/assets must stay byte-identical.
        covering=self.root/'house-plan/_floor-coverings/floor-coverings.json'
        save_json(covering,{'sentinel':'existing covering data'})
        corrections=self.root/'house-plan/_room-corrections/floor1.json'
        save_correction(self.root,{'floor':'floor1','space_id':'F1-A-01','basis_sha256':basis,
            'geometry_px':None,'review_status':'verified','reviewer':'Owner','notes':'Existing review'})
        protected={p:p.read_bytes() for p in [covering,corrections,store.path,*self.before]}
        body={'floor':'floor1','basis_sha256':basis,'expected_revision':0,'operation':'assign',
            'space_id':'F1-UNLABELLED-001','room_label':'A','reviewer':'Owner','notes':'New plan shows A',
            'evidence':'alternate plan, PDF page 5'}
        save_boundary(self.root,body)
        after=self.run_extract(); by_id={r['entity_id']:r for r in after}
        self.assertEqual({r['entity_id'] for r in before},set(by_id))
        assigned=by_id['F1-UNLABELLED-001']
        self.assertEqual(assigned['logical_room_id'],'F1-A'); self.assertIsNone(assigned['source_label'])
        self.assertEqual(assigned['geometry_px'],next(r['geometry_px'] for r in before if r['entity_id']==assigned['entity_id']))
        self.assertIn('F1-UNLABELLED-001',by_id['F1-A']['component_ids'])
        self.assertEqual(store.snapshot()['cameras'][0]['data']['camera_space_id'],'F1-UNLABELLED-001')
        added=save_boundary(self.root,{**body,'operation':'add','expected_revision':1,
            'geometry_px':mapping(Polygon([(72,72),(92,72),(92,92),(72,92)]))})
        self.assertEqual(added['space_id'],'F1-ADDED-01')
        self.assertIn('F1-ADDED-01',physical_space_ids(self.root,'floor1'))
        new=next(r for r in self.run_extract() if r['entity_id']==added['space_id'])
        self.assertEqual(new['logical_room_id'],'F1-A');self.assertIsNone(new['source_label'])
        self.assertTrue(new['authored_boundaries']);self.assertEqual(validate(self.root,'floor1')['errors'],[])
        # New regions are valid camera and covering targets without changing the image frame.
        FloorCoveringStore(self.root, self.root/'coverings-test').room_frame('floor1','F1-ADDED-01',sha(self.root/self.floor['trace_image']))
        self.assertEqual(protected,{p:p.read_bytes() for p in protected})
        save_boundary(self.root,{**body,'room_label':None,'expected_revision':2})
        self.assertIsNone(next(r for r in self.run_extract() if r['entity_id']=='F1-UNLABELLED-001')['logical_room_id'])
        history=read_json(self.root/'house-plan/_room-boundaries/floor1.json')['history']
        self.assertEqual(history[-1]['previous_assignment']['room_label'],'A')
        self.assertEqual(source_basis(self.root,self.floor),basis)

    def test_authored_boundaries_reject_overlap_stale_edits_and_changed_source(self):
        from room_boundaries import save_boundary, boundary_snapshot
        from review_annotations import AnnotationConflict
        body={'floor':'floor1','basis_sha256':source_basis(self.root,self.floor),'expected_revision':0,
            'operation':'add','room_label':'A','reviewer':'Owner','notes':'Missing area','evidence':'Plan page 5',
            'geometry_px':mapping(Polygon([(10,10),(20,10),(20,20),(10,20)]))}
        with self.assertRaisesRegex(ValueError,'overlaps'):save_boundary(self.root,body)
        path=self.root/'house-plan/_room-boundaries/floor1.json';self.assertFalse(path.exists())
        body['geometry_px']=mapping(Polygon([(72,72),(92,72),(92,92),(72,92)]))
        save_boundary(self.root,body); saved=path.read_bytes()
        with self.assertRaises(AnnotationConflict):save_boundary(self.root,body)
        with self.assertRaisesRegex(ValueError,'bounds'):
            save_boundary(self.root,{**body,'expected_revision':1,'geometry_px':mapping(Polygon([(90,90),(110,90),(110,110),(90,110)]))})
        self.assertEqual(path.read_bytes(),saved)
        # Source checks remain enforced; history is not silently migrated.
        Image.new('RGB',(100,100),'red').save(self.root/self.floor['trace_image'])
        with self.assertRaisesRegex(ValueError,'changed source frame'):boundary_snapshot(self.root,self.floor)

    def add_second_floor(self, elevation=-3.0):
        floor=copy.deepcopy(self.floor)
        floor.update(key='floor2',floor_id='F2',svg='house-plan/_base-floorplans/floor2_plan.svg',
            trace_image='house-plan/_base-floorplans/floor2_trace_check.jpg',
            svg_to_source=[.8,0,0,.7,8,9],source_to_floor=[.02,0,0,-.03,0,3],
            floor_to_building=[1,0,0,1,2,4],metric_status='estimated',floor_elevation_m=elevation)
        shutil.copyfile(self.root/self.floor['svg'],self.root/floor['svg'])
        shutil.copyfile(self.root/self.floor['trace_image'],self.root/floor['trace_image'])
        bindings=read_json(self.root/'house-plan/_spatial-reference/floor1-spaces.json')
        for s in bindings['spaces']:s['space_id']=s['space_id'].replace('F1-','F2-',1)
        save_json(self.root/'house-plan/_spatial-reference/floor2-spaces.json',bindings)
        data=read_json(self.root/'house-plan/_spatial-reference/floors.json');data['floors'].append(floor)
        save_json(self.root/'house-plan/_spatial-reference/floors.json',data)
        return floor

    def add_third_floor(self):
        floor=copy.deepcopy(self.floor)
        floor.update(key='floor3',floor_id='F3',svg='house-plan/_base-floorplans/floor3_plan.svg',
            trace_image='house-plan/_base-floorplans/floor3_trace_check.jpg',svg_to_source=[.6,0,0,.9,15,2],floor_elevation_m=None)
        shutil.copyfile(self.root/self.floor['svg'],self.root/floor['svg'])
        shutil.copyfile(self.root/self.floor['trace_image'],self.root/floor['trace_image'])
        bindings=read_json(self.root/'house-plan/_spatial-reference/floor1-spaces.json')
        for s in bindings['spaces']:s['space_id']=s['space_id'].replace('F1-','F3-',1)
        save_json(self.root/'house-plan/_spatial-reference/floor3-spaces.json',bindings)
        data=read_json(self.root/'house-plan/_spatial-reference/floors.json');data['floors'].append(floor)
        save_json(self.root/'house-plan/_spatial-reference/floors.json',data)
        image=self.root/'house-plan/3rd/BB/EFTA00000016-000.png';image.parent.mkdir(parents=True)
        shutil.copyfile(self.root/'house-plan/1st/A/EFTA00000014-000.png',image)
        catalogue=read_json(self.root/'assets/efta-catalog.json');catalogue['folders']['house-plan/3rd/BB']=[image.name]
        save_json(self.root/'assets/efta-catalog.json',catalogue)
        return floor

    def test_third_floor_disconnected_group_and_prior_floor_preservation(self):
        self.run_extract();self.add_second_floor();extract(self.root,'floor2')
        for key,prefix in [('floor1','F1'),('floor2','F2')]:
            r=next(r for r in read_json(self.root/f'house-plan/_room-extracts/{key}/rooms.json')['entities'] if r['entity_id']==prefix+'-A-01')
            save_correction(self.root,{'floor':key,'space_id':r['entity_id'],'basis_sha256':r['basis_sha256'],
                'geometry_px':None,'review_status':'needs_correction','reviewer':'Owner','notes':'Prior floor review'})
            extract(self.root,key)
        prior={p:(sha(p),p.stat().st_mtime_ns) for key in ['floor1','floor2']
               for p in (self.root/'house-plan/_room-extracts'/key).rglob('*') if p.is_file()}
        reviews={p:p.read_bytes() for p in (self.root/'house-plan/_room-corrections').glob('*.json')}
        self.add_third_floor();extract(self.root,'floor3')
        self.assertEqual(prior,{p:(sha(p),p.stat().st_mtime_ns) for p in prior})
        self.assertEqual(reviews,{p:p.read_bytes() for p in reviews})
        self.assertEqual(read_json(self.root/'house-plan/_room-extracts/manifest.json')['processed_floors'],['floor1','floor2','floor3'])
        groups=read_json(self.root/'house-plan/_room-extracts/floor3/rooms.json')['entities']
        group=next(r for r in groups if r['entity_id']=='F3-BB')
        self.assertEqual(group['component_ids'],['F3-BB-01','F3-BB-02'])
        self.assertEqual(group['geometry_px']['type'],'MultiPolygon')
        self.assertEqual(group['photograph_ids'],['EFTA00000016-000'])
        self.assertEqual(group['photograph_scope'],{'logical_room_id':'F3-BB','physical_space_id':None})
        component=next(r for r in groups if r['entity_id']=='F3-BB-02')
        self.assertEqual(component['photograph_scope'],group['photograph_scope'])
        box=group['bounding_box_px'];mask=Image.open(self.root/'house-plan/_room-extracts/floor3/F3-BB'/group['assets']['mask'])
        self.assertEqual(mask.getpixel((57-box[0],10-box[1])),0,'Gap between disconnected components stays transparent')
        mask.close()
        self.assertFalse(validate(self.root)['errors'])

    def test_fourth_floor_preserves_three_reviews_and_filename_association_scope(self):
        self.run_extract();self.add_second_floor();extract(self.root,'floor2')
        third=self.add_third_floor();extract(self.root,'floor3')
        for key,prefix in [('floor1','F1'),('floor2','F2'),('floor3','F3')]:
            entity=next(r for r in read_json(self.root/f'house-plan/_room-extracts/{key}/rooms.json')['entities'] if r['entity_id']==prefix+'-A-01')
            save_correction(self.root,{'floor':key,'space_id':entity['entity_id'],'basis_sha256':entity['basis_sha256'],
                'geometry_px':None,'review_status':'needs_correction','reviewer':'Owner','notes':'Retain this review'})
            extract(self.root,key)
        prior={p:(sha(p),p.stat().st_mtime_ns) for key in ['floor1','floor2','floor3']
               for p in (self.root/'house-plan/_room-extracts'/key).rglob('*') if p.is_file()}
        reviews={p:p.read_bytes() for p in (self.root/'house-plan/_room-corrections').glob('*.json')}
        fourth=copy.deepcopy(third)
        fourth.update(key='floor4',floor_id='F4',svg_to_source=[.7,0,0,.8,5,4])
        bindings=read_json(self.root/'house-plan/_spatial-reference/floor3-spaces.json')
        for s in bindings['spaces']:s['space_id']=s['space_id'].replace('F3-','F4-',1)
        bindings['spaces'][0]['source_description']='Stair hall; OPEN TO BELOW annotation'
        bindings['spaces'][0]['notes']=['Extraction region does not establish occupied floor coverage.']
        save_json(self.root/'house-plan/_spatial-reference/floor4-spaces.json',bindings)
        data=read_json(self.root/'house-plan/_spatial-reference/floors.json');data['floors'].append(fourth)
        save_json(self.root/'house-plan/_spatial-reference/floors.json',data)
        image=self.root/'house-plan/4th/EFTA00001114-000-A-to-BB.png';image.parent.mkdir(parents=True)
        shutil.copyfile(self.root/'house-plan/1st/A/EFTA00000014-000.png',image)
        catalogue=read_json(self.root/'assets/efta-catalog.json');catalogue['folders']['house-plan/4th']=[image.name]
        save_json(self.root/'assets/efta-catalog.json',catalogue)
        extract(self.root,'floor4')
        self.assertEqual(prior,{p:(sha(p),p.stat().st_mtime_ns) for p in prior})
        self.assertEqual(reviews,{p:p.read_bytes() for p in reviews})
        self.assertEqual(read_json(self.root/'house-plan/_room-extracts/manifest.json')['processed_floors'],['floor1','floor2','floor3','floor4'])
        entities=read_json(self.root/'house-plan/_room-extracts/floor4/rooms.json')['entities']
        room=next(r for r in entities if r['entity_id']=='F4-A-01')
        self.assertEqual(room['spatial_classification'],'unknown');self.assertIsNone(room['floor_elevation_m'])
        self.assertIn('Extraction region does not establish occupied floor coverage.',room['warnings'])
        self.assertEqual(room['photograph_scope'],{'logical_room_id':'F4-A','physical_space_id':None})
        photo=next(p for p in build_photos(self.root,inventory(self.root,config(self.root)[1]))['photographs'] if p['source_filename']==image.name)
        self.assertEqual({a['room_id'] for a in photo['associations']},{'F4-A','F4-BB'})
        self.assertEqual(set(photo['classifications']),{'corridor','inter_room_view'})
        self.assertIsNone(photo['camera_room_id']);self.assertIsNone(photo['visible_room_ids'])
        self.assertFalse(validate(self.root)['errors'])

    def test_fifth_floor_three_components_double_letters_and_unresolved_circular_figure(self):
        self.run_extract()
        prior={p:(sha(p),p.stat().st_mtime_ns) for p in (self.root/'house-plan/_room-extracts/floor1').rglob('*') if p.is_file()}
        fifth=copy.deepcopy(self.floor)
        fifth.update(key='floor5',floor_id='F5',svg='house-plan/_base-floorplans/floor5_plan.svg',
            trace_image='house-plan/_base-floorplans/floor5_trace_check.jpg',floor_elevation_m=None)
        svg='''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><g id="spaces">
        <path d="M5 5H20V20H5Z"/><path d="M35 5H50V20H35Z"/><path d="M65 5H80V20H65Z"/>
        <path d="M5 40H25V60H5Z"/><path d="M35 40H75V80H35Z"/></g>
        <ellipse cx="55" cy="60" rx="10" ry="10"/>
        <g id="labels"><text class="zcode" x="10" y="10">FF</text><text class="zcode" x="40" y="10">FF</text>
        <text class="zcode" x="70" y="10">FF</text><text class="zcode" x="10" y="50">BB</text></g></svg>'''
        path=self.root/fifth['svg'];path.write_text(svg,encoding='utf8')
        shutil.copyfile(self.root/self.floor['trace_image'],self.root/fifth['trace_image'])
        bindings=[];counts={}
        for s in read_svg(path)['spaces']:
            label=s['source_label'];counts[label]=counts.get(label,0)+1
            bindings.append({'space_id':f'F5-{label}-{counts[label]:02}' if label else 'F5-UNLABELLED-001',
                'source_index':s['source_index'],'source_label':label,'geometry_sha256':digest(s['geometry'].wkb),
                'spatial_classification':'unknown','classification_method':'existing_svg' if label is None else 'unresolved',
                'source_description':'Stair or skylight unresolved' if label is None else None,'confidence':'unknown',
                'notes':['Circular figure does not establish solid floor or void coverage.'] if label is None else []})
        save_json(self.root/'house-plan/_spatial-reference/floor5-spaces.json',{'svg_sha256':sha(path),'spaces':bindings})
        data=read_json(self.root/'house-plan/_spatial-reference/floors.json');data['floors'].append(fifth)
        save_json(self.root/'house-plan/_spatial-reference/floors.json',data)
        photo=self.root/'house-plan/5th/BB/EFTA00000291-000.png';photo.parent.mkdir(parents=True)
        shutil.copyfile(self.root/'house-plan/1st/A/EFTA00000014-000.png',photo)
        catalogue=read_json(self.root/'assets/efta-catalog.json');catalogue['folders']['house-plan/5th/BB']=[photo.name]
        save_json(self.root/'assets/efta-catalog.json',catalogue);extract(self.root,'floor5')
        records=read_json(self.root/'house-plan/_room-extracts/floor5/rooms.json')['entities']
        group=next(r for r in records if r['entity_id']=='F5-FF')
        self.assertEqual(group['component_ids'],['F5-FF-01','F5-FF-02','F5-FF-03'])
        self.assertEqual(len(group['geometry_px']['coordinates']),3)
        box=group['bounding_box_px']
        with Image.open(self.root/'house-plan/_room-extracts/floor5/F5-FF'/group['assets']['mask']) as mask:
            for x in [27,57]:self.assertEqual(mask.getpixel((x-box[0],10-box[1])),0)
        bb=next(r for r in records if r['entity_id']=='F5-BB-01')
        self.assertEqual(bb['source_label'],'BB');self.assertEqual(bb['photograph_scope'],{'logical_room_id':'F5-BB','physical_space_id':None})
        self.assertTrue(any(i.get('image_id')=='EFTA00000291-000' for i in bb['identification']))
        unknown=next(r for r in records if r['entity_id']=='F5-UNLABELLED-001')
        self.assertEqual(unknown['spatial_classification'],'unknown');self.assertIsNone(unknown['floor_elevation_m'])
        self.assertIsNone(unknown['inferred_room_function']);self.assertIn('Circular figure does not establish solid floor or void coverage.',unknown['warnings'])
        self.assertEqual(prior,{p:(sha(p),p.stat().st_mtime_ns) for p in prior})
        self.assertFalse(validate(self.root)['errors'])

    def test_sixth_floor_source_classes_preserve_void_terrace_and_three_components(self):
        self.run_extract()
        prior={p:(sha(p),p.stat().st_mtime_ns) for p in (self.root/'house-plan/_room-extracts/floor1').rglob('*') if p.is_file()}
        sixth=next(copy.deepcopy(f) for f in config(PROJECT)[1] if f['key']=='floor6')
        for key in ['svg','trace_image']:shutil.copyfile(PROJECT/sixth[key],self.root/sixth[key])
        save_json(self.root/'house-plan/_room-corrections/floor6.json',{'schema_version':'1.0.0','corrections':{}})
        data=read_json(self.root/'house-plan/_spatial-reference/floors.json');data['floors'].append(sixth)
        save_json(self.root/'house-plan/_spatial-reference/floors.json',data)
        photo=self.root/'house-plan/6th/HH/EFTA00000348-000.png';photo.parent.mkdir(parents=True)
        shutil.copyfile(self.root/'house-plan/1st/A/EFTA00000014-000.png',photo)
        catalogue=read_json(self.root/'assets/efta-catalog.json');catalogue['folders']['house-plan/6th/HH']=[photo.name]
        save_json(self.root/'assets/efta-catalog.json',catalogue);extract(self.root,'floor6')
        records=read_json(self.root/'house-plan/_room-extracts/floor6/rooms.json')['entities'];self.assertEqual(len(records),11)
        by_id={r['entity_id']:r for r in records};group=by_id['F6-II']
        self.assertEqual(group['component_ids'],['F6-II-01','F6-II-02','F6-II-03'])
        self.assertEqual(len(group['geometry_px']['coordinates']),3)
        box=group['bounding_box_px']
        with Image.open(self.root/'house-plan/_room-extracts/floor6/F6-II'/group['assets']['mask']) as mask:
            for x,y,value in [(1091,1999,0),(1224,2071,0),(634,1999,255),(1224,1999,255),(1224,2142,255)]:
                self.assertEqual(mask.getpixel((x-box[0],y-box[1])),value)
        self.assertEqual(by_id['F6-UNLABELLED-004']['spatial_classification'],'open_to_below')
        self.assertEqual(by_id['F6-UNLABELLED-005']['spatial_classification'],'exterior')
        self.assertTrue(any(i.get('image_id')=='EFTA00000348-000' for i in by_id['F6-HH']['identification']))
        for r in records:
            self.assertIsNone(r['floor_elevation_m']);self.assertIsNone(r['ceiling_height_m'])
            self.assertNotEqual(r['spatial_classification'],'occupied_floor_area')
        self.assertEqual(prior,{p:(sha(p),p.stat().st_mtime_ns) for p in prior})
        self.assertFalse(validate(self.root)['errors'])

    def test_cellar_keeps_metric_frame_null_and_unmapped_pp_association(self):
        self.run_extract()
        prior={p:(sha(p),p.stat().st_mtime_ns) for p in (self.root/'house-plan/_room-extracts/floor1').rglob('*') if p.is_file()}
        cellar=next(copy.deepcopy(f) for f in config(PROJECT)[1] if f['key']=='cellar')
        for key in ['svg','trace_image']:shutil.copyfile(PROJECT/cellar[key],self.root/cellar[key])
        variant = next(layer for layer in cellar['editor_layers'] if layer.get('room_layout'))
        for key in ['room_layout', 'image']:
            target = self.root / variant[key]
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(PROJECT / variant[key], target)
        save_json(self.root/'house-plan/_room-corrections/cellar.json',{'schema_version':'1.0.0','corrections':{}})
        data=read_json(self.root/'house-plan/_spatial-reference/floors.json');data['floors'].append(cellar)
        save_json(self.root/'house-plan/_spatial-reference/floors.json',data)
        photo=self.root/'house-plan/Cellar/PP/EFTA00001234-000.png';photo.parent.mkdir(parents=True)
        shutil.copyfile(self.root/'house-plan/1st/A/EFTA00000014-000.png',photo)
        catalogue=read_json(self.root/'assets/efta-catalog.json');catalogue['folders']['house-plan/Cellar/PP']=[photo.name]
        save_json(self.root/'assets/efta-catalog.json',catalogue);extract(self.root,'cellar')
        records=read_json(self.root/'house-plan/_room-extracts/cellar/rooms.json')['entities'];self.assertEqual(len(records),16)
        by_id={r['entity_id']:r for r in records}
        self.assertEqual(len(by_id['CELLAR-JJ']['component_ids']),3);self.assertEqual(len(by_id['CELLAR-NN']['component_ids']),2)
        self.assertNotIn('CELLAR-PP',by_id)
        unknown=by_id['CELLAR-UNLABELLED-001'];self.assertIsNone(unknown['source_label']);self.assertIsNone(unknown['logical_room_id'])
        for r in records:
            self.assertEqual(r['source_image_dimensions_px'],[1600,2800])
            self.assertEqual(r['source']['efta_document_id'],'EFTA00001491')
            self.assertIsNone(r['transforms']['source_to_floor']);self.assertIsNone(r['transforms']['floor_to_building'])
            self.assertEqual(r['transforms']['metric_status'],'unresolved');self.assertIsNone(r['floor_elevation_m'])
            self.assertIsNone(r['orientation']);self.assertIsNone(r['rear_true_bearing_deg'])
        imported=next(p for p in read_json(self.root/'house-plan/_room-extracts/photographs.json')['photographs'] if p['source_filename']==photo.name)
        self.assertEqual(imported['associations'][0]['room_id'],'CELLAR-PP')
        self.assertEqual(imported['associations'][0]['floorplan_link_status'],'unresolved')
        self.assertIsNone(imported['camera_room_id'])
        self.assertEqual(prior,{p:(sha(p),p.stat().st_mtime_ns) for p in prior})
        variant_index = self.root/'house-plan/_room-extracts/cellar'/variant['id']/'rooms.json'
        variant_records = {r['entity_id']:r for r in read_json(variant_index)['entities']}
        self.assertEqual(len(variant_records),27)
        self.assertEqual(variant_records['CELLAR-JJ']['component_ids'],
                         ['CELLAR-2019-KITCHEN','CELLAR-2019-SERVICE-BLOCK','CELLAR-2019-PANTRY'])
        corridor = variant_records['CELLAR-2019-CORRIDOR']
        self.assertEqual(corridor['source']['sha256']['trace_image'],by_id['CELLAR-JJ']['source']['sha256']['trace_image'])
        self.assertEqual(corridor['source']['extraction_image'],variant['image'])
        historical_corrections = self.root/'house-plan/_room-corrections/cellar.json'
        original = historical_corrections.read_bytes()
        save_correction(self.root, {'floor':'cellar', 'layout_id':variant['id'],
            'space_id':corridor['entity_id'], 'basis_sha256':corridor['basis_sha256'],
            'geometry_px':corridor['geometry_px'], 'review_status':'manually_corrected',
            'reviewer':'Test reviewer', 'notes':'Confirm that layout edits are scoped to 2019.'})
        extract(self.root,'cellar',layout_id=variant['id'])
        self.assertEqual(historical_corrections.read_bytes(),original)
        saved = next(r for r in read_json(variant_index)['entities'] if r['entity_id']==corridor['entity_id'])
        self.assertEqual(saved['review_records'][0]['reviewer'],'Test reviewer')
        self.assertFalse(validate(self.root)['errors'])

    def test_second_floor_preserves_first_floor_reviews_outputs_and_aggregate_reports(self):
        r=next(r for r in self.run_extract() if r['entity_id']=='F1-A-01')
        save_correction(self.root,{'floor':'floor1','space_id':r['entity_id'],'basis_sha256':r['basis_sha256'],
            'geometry_px':r['geometry_px'],'review_status':'verified','reviewer':'Owner','notes':'Fixture review'})
        self.run_extract()
        root=self.root/'house-plan/_room-extracts/floor1'
        before={p:(sha(p),p.stat().st_mtime_ns) for p in root.rglob('*') if p.is_file()}
        correction=self.root/'house-plan/_room-corrections/floor1.json';authored=correction.read_bytes()
        basis=source_basis(self.root,self.floor)
        second=self.add_second_floor()
        self.assertEqual(source_basis(self.root,self.floor),basis)
        extract(self.root,'floor2')
        self.assertEqual(before,{p:(sha(p),p.stat().st_mtime_ns) for p in before})
        self.assertEqual(correction.read_bytes(),authored)
        manifest=read_json(self.root/'house-plan/_room-extracts/manifest.json')
        self.assertEqual(manifest['processed_floors'],['floor1','floor2'])
        self.assertEqual([r['floor'] for r in read_json(self.root/'house-plan/_room-extracts/processing-report.json')['floors']],['floor1','floor2'])
        records=read_json(self.root/'house-plan/_room-extracts/floor2/rooms.json')['entities']
        a=next(r for r in records if r['entity_id']=='F2-A-01')
        self.assertEqual(a['bounding_box_px'],[12,12,36,34]);self.assertEqual(a['source_label'],'A')
        self.assertEqual(a['floor_elevation_m'],-3.0)
        self.assertEqual(a['transforms']['source_to_floor'],second['source_to_floor'])
        self.assertFalse(validate(self.root)['errors'])
        self.run_extract()
        self.assertEqual(read_json(self.root/'house-plan/_room-extracts/manifest.json')['processed_floors'],['floor1','floor2'])

    def test_explicit_legacy_basis_migration_preserves_geometry_review_and_history(self):
        r=next(r for r in self.run_extract() if r['entity_id']=='F1-A-01')
        record={'basis_sha256':legacy_source_basis(self.root,self.floor),'geometry_px':r['geometry_px'],
            'review_status':'verified','reviewer':'Owner','notes':'Legacy verified review'}
        path=self.root/'house-plan/_room-corrections/floor1.json'
        save_json(path,{'schema_version':'1.0.0','corrections':{r['entity_id']:record}})
        with self.assertRaisesRegex(ValueError,'Stale manual correction'):self.run_extract()
        audit=migrate_correction_basis(self.root,'floor1')
        self.assertEqual(audit['migrated_space_ids'],['F1-A-01'])
        migrated=read_json(path)['corrections']['F1-A-01']
        self.assertEqual(migrated['history'][-1],record)
        for key in ['geometry_px','review_status','reviewer','notes']:self.assertEqual(migrated[key],record[key])
        checksum=sha(path);migrate_correction_basis(self.root,'floor1');self.assertEqual(sha(path),checksum)
        self.run_extract();self.add_second_floor()
        self.assertFalse(validate(self.root,'floor1')['errors'])

    def test_stale_legacy_basis_cannot_be_migrated_or_overwritten(self):
        r=next(r for r in self.run_extract() if r['entity_id']=='F1-A-01')
        path=self.root/'house-plan/_room-corrections/floor1.json'
        save_json(path,{'schema_version':'1.0.0','corrections':{r['entity_id']:{
            'basis_sha256':legacy_source_basis(self.root,self.floor),'geometry_px':r['geometry_px'],
            'review_status':'verified','reviewer':'Owner','notes':'Legacy review'}}})
        original=path.read_bytes();self.add_second_floor()
        with self.assertRaisesRegex(ValueError,'Stale manual correction'):migrate_correction_basis(self.root,'floor1')
        self.assertEqual(path.read_bytes(),original)

    def test_exact_legacy_snapshot_allows_other_floor_changes_but_not_local_frame_changes(self):
        r=next(r for r in self.run_extract() if r['entity_id']=='F1-A-01')
        snapshot=self.root/'legacy-floors.json'
        snapshot.write_bytes((self.root/'house-plan/_spatial-reference/floors.json').read_bytes())
        path=self.root/'house-plan/_room-corrections/floor1.json'
        legacy={'schema_version':'1.0.0','corrections':{r['entity_id']:{
            'basis_sha256':legacy_source_basis(self.root,self.floor),'geometry_px':r['geometry_px'],
            'review_status':'verified','reviewer':'Owner','notes':'Legacy review'}}}
        save_json(path,legacy);self.add_second_floor()
        migrate_correction_basis(self.root,'floor1',snapshot)
        self.assertEqual(read_json(path)['basis_migrations'][-1]['legacy_floors_sha256'],sha(snapshot))
        self.run_extract()
        save_json(path,legacy);before=path.read_bytes()
        data=read_json(self.root/'house-plan/_spatial-reference/floors.json');data['floors'][0]['svg_to_source'][4]+=1
        save_json(self.root/'house-plan/_spatial-reference/floors.json',data)
        with self.assertRaisesRegex(ValueError,'Floor frame changed'):migrate_correction_basis(self.root,'floor1',snapshot)
        self.assertEqual(path.read_bytes(),before)

    def test_unknown_second_floor_elevation_and_local_staleness(self):
        self.run_extract();floor=self.add_second_floor(elevation=None);extract(self.root,'floor2')
        index=read_json(self.root/'house-plan/_room-extracts/floor2/rooms.json')
        r=next(r for r in index['entities'] if r['entity_id']=='F2-A-01')
        self.assertIsNone(r['floor_elevation_m'])
        self.assertTrue(any('Floor elevation unresolved' in w for w in r['warnings']))
        save_correction(self.root,{'floor':'floor2','space_id':r['entity_id'],'basis_sha256':r['basis_sha256'],
            'geometry_px':r['geometry_px'],'review_status':'needs_correction','reviewer':'Owner','notes':'F2 review'})
        data=read_json(self.root/'house-plan/_spatial-reference/floors.json');data['floors'][1]['svg_to_source'][4]+=1
        save_json(self.root/'house-plan/_spatial-reference/floors.json',data)
        with self.assertRaisesRegex(ValueError,'Stale manual correction'):extract(self.root,'floor2')
        self.assertFalse(validate(self.root,'floor1')['errors'])

    def test_groups_components_unlabelled_and_source_identity(self):
        records=self.run_extract();self.assertEqual(len(records),8)
        bb=next(r for r in records if r['entity_id']=='F1-BB')
        self.assertEqual(bb['component_ids'],['F1-BB-01','F1-BB-02']);self.assertEqual(bb['geometry_px']['type'],'MultiPolygon')
        component=next(r for r in records if r['entity_id']=='F1-BB-01')
        self.assertEqual(component['photograph_scope'],{'logical_room_id':'F1-BB','physical_space_id':None})
        self.assertEqual(next(r for r in records if r['entity_id']=='F1-UNLABELLED-001')['source_label'],None)
        self.assertEqual(self.before,{p:sha(p) for p in self.before})
        self.assertFalse(validate(self.root)['errors'])
        self.assertTrue((self.root/'house-plan/_room-extracts/floor1/contact-sheet.png').exists())
        self.assertTrue((self.root/'house-plan/_room-extracts/floor1/validation-overlay.png').exists())

    def test_scan_ingestion_non_destructive_and_revision_conflict(self):
        source=self.root/self.floor['trace_image'];before=sha(source)
        points=[{'scan_px':[x,y],'floor_local':[x/10,y/10],'landmark':'test','confidence':'possible'} for x,y in [(0,0),(90,0),(0,90),(90,90)]]
        file=self.root/'points.json';save_json(file,points)
        record=ingest(self.root,source,'owner-test-r1','floor1',file)
        self.assertEqual(sha(source),before);self.assertEqual(sha(self.root/record['original_path']),before)
        points[-1]['floor_local']=[9,8];save_json(file,points)
        with self.assertRaisesRegex(ValueError,'Registration exists'):ingest(self.root,source,'owner-test-r1','floor1',file)

    def test_architectural_feature_can_remain_uncertain(self):
        feature={'feature_id':'F1-A-01-FEATURE-001','feature_type':'door','floor_id':'F1','space_ids':['F1-A-01'],
            'geometry':None,'coordinate_frame':'floor_local','source_references':[],'interpretation_method':'manual_interpretation',
            'confidence':'possible','review_status':'manually_reviewed','supporting_evidence':[], 'alternative_interpretations':[],
            'temporal_qualifier':None,'notes':['Approximate location; swing and existence unresolved.'],
            'door':{key:None for key in ['exists','opening_width_m','hinge_position','swing_direction','door_type','present_in_photo_period']}}
        evidence_schema(self.root,'feature',feature)
        self.assertIsNone(feature['door']['swing_direction']);self.assertNotEqual(feature['confidence'],'confirmed')

    def test_transparency_crop_round_trip_and_native_dimensions(self):
        records=self.run_extract();r=next(r for r in records if r['entity_id']=='F1-UNLABELLED-001')
        folder=self.root/'house-plan/_room-extracts/floor1'/r['entity_id']
        im=Image.open(folder/r['assets']['trace']);self.assertEqual(im.size,(40,40));self.assertEqual(im.getpixel((35,35))[3],0)
        self.assertEqual(r['source_image_dimensions_px'],[100,100]);self.assertEqual(r['bounding_box_px'],[50,50,90,90])
        self.assertEqual(point(r['transforms']['crop_to_source'],[2,3]),[52,53])
        self.assertIsNone(r['transforms']['source_to_floor']);self.assertIsNone(r['dimensions_m'])
        self.assertNotIn('plan',r['assets'])

    def test_isolated_svg_uses_crop_coordinate_frame(self):
        records=self.run_extract()
        for r in records:
            if r['entity_type']!='physical_space':continue
            svg=ET.parse(self.root/'house-plan/_room-extracts/floor1'/r['entity_id']/r['assets']['geometry']).getroot()
            group=svg.find('{http://www.w3.org/2000/svg}g');element=list(group)[0]
            matrix=compose(svg_transform(group.get('transform')),svg_transform(element.get('transform')))
            actual=element_geometry(element,matrix)
            from shapely.geometry import shape
            expected=transform(shape(r['geometry_px']),r['transforms']['source_to_crop'])
            self.assertLess(actual.hausdorff_distance(expected),1e-6)

    def test_deterministic_idempotent_and_incremental(self):
        self.run_extract();files=list((self.root/'house-plan/_room-extracts').rglob('*.*'))
        first={p:(sha(p),p.stat().st_mtime_ns) for p in files};self.run_extract()
        self.assertEqual(first,{p:(sha(p),p.stat().st_mtime_ns) for p in files})

    def test_correction_survives_and_aggregates_refresh(self):
        records=self.run_extract();r=next(r for r in records if r['entity_id']=='F1-BB-01')
        g=mapping(Polygon([(46,6),(64,6),(64,24),(46,24)]))
        saved=save_correction(self.root,{'floor':'floor1','space_id':r['entity_id'],'basis_sha256':r['basis_sha256'],
            'geometry_px':g,'review_status':'verified','reviewer':'Owner','notes':'Synthetic reviewed correction'})
        self.assertEqual(saved['review_status'],'manually_corrected')
        path=self.root/'house-plan/_room-corrections/floor1.json';checksum=sha(path)
        self.assertTrue(any('regenerate' in error for error in validate(self.root)['errors']))
        new=self.run_extract();self.assertEqual(sha(path),checksum)
        corrected=next(r for r in new if r['entity_id']=='F1-BB-01');self.assertEqual(corrected['bounding_box_px'],[46,6,64,24])
        self.assertEqual(next(r for r in new if r['entity_id']=='F1-BB')['review_status'],'needs_correction')
        self.assertFalse(validate(self.root)['errors'])

    def test_stale_corrections_rejected(self):
        r=self.run_extract()[3]
        save_correction(self.root,{'floor':'floor1','space_id':r['entity_id'],'basis_sha256':r['basis_sha256'],
            'geometry_px':None,'review_status':'needs_correction','reviewer':'Owner','notes':'Review later'})
        building=read_json(self.root/'house-plan/_spatial-reference/building.json');building['rear_true_bearing_deg']=31
        save_json(self.root/'house-plan/_spatial-reference/building.json',building)
        with self.assertRaisesRegex(ValueError,'Stale manual correction'):self.run_extract()

    def test_documented_source_overlap_is_unresolved_and_cannot_excuse_changed_geometry(self):
        source=self.root/self.floor['svg']
        source.write_text(source.read_text().replace('M5 5H35V35H5Z','M5 5H50V35H5Z'),encoding='utf8')
        path=self.root/'house-plan/_spatial-reference/floor1-spaces.json'
        bindings=read_json(path);spaces=read_svg(source)['spaces']
        bindings['svg_sha256']=sha(source)
        bindings['spaces'][0]['geometry_sha256']=digest(spaces[0]['geometry'].wkb)
        save_json(path,bindings);self.run_extract()
        self.assertTrue(any('overlap' in e for e in validate(self.root)['errors']))
        intersection=spaces[0]['geometry'].intersection(spaces[1]['geometry'])
        bindings['source_overlap_observations']=[{'space_ids':['F1-A-01','F1-BB-01'],
            'source_intersection_sha256':digest(intersection.wkb),'rationale':'Original trace conflict; boundaries retained pending review.'}]
        save_json(path,bindings);records=self.run_extract();result=validate(self.root)
        self.assertFalse(result['errors']);self.assertTrue(any('unresolved source overlap' in w for w in result['warnings']))
        report=read_json(self.root/'house-plan/_room-extracts/floor1/processing-report.json')
        self.assertFalse(report['unexpected_overlaps'])
        self.assertEqual(report['unresolved_source_overlaps'][0]['status'],'unresolved_source_conflict')
        r=next(r for r in records if r['entity_id']=='F1-A-01')
        # Same intersection area, different footprint: an area-only exemption would miss this.
        changed=Polygon([(10,5),(55,5),(55,15),(10,15)])
        self.assertEqual(changed.intersection(spaces[1]['geometry']).area,intersection.area)
        save_correction(self.root,{'floor':'floor1','space_id':r['entity_id'],'basis_sha256':r['basis_sha256'],
            'geometry_px':mapping(changed),'review_status':'manually_corrected','reviewer':'Owner','notes':'Changed intersection'})
        self.run_extract();self.assertTrue(any('overlap' in e for e in validate(self.root)['errors']))
        bindings['source_overlap_observations'][0]['source_intersection_sha256']='0'*64
        save_json(path,bindings)
        save_json(self.root/'house-plan/_room-corrections/floor1.json',{'schema_version':'1.0.0','corrections':{}})
        with self.assertRaisesRegex(ValueError,'pinned SVG geometry'):self.run_extract()

    def test_unexpected_overlap_is_reported(self):
        r=next(r for r in self.run_extract() if r['entity_id']=='F1-A-01')
        save_correction(self.root,{'floor':'floor1','space_id':r['entity_id'],'basis_sha256':r['basis_sha256'],
            'geometry_px':mapping(Polygon([(30,5),(60,5),(60,35),(30,35)])),
            'review_status':'manually_corrected','reviewer':'Owner','notes':'Synthetic overlap'})
        self.run_extract()
        result=validate(self.root)
        self.assertTrue(any('overlap' in e for e in result['errors']))

    def test_schema_and_photo_manual_decisions(self):
        records=self.run_extract();r=copy.deepcopy(records[0]);r['source_label']=7
        with self.assertRaises(Exception):entity_schema(self.root,r)
        override={'schema_version':'1.0.0','photographs':{'EFTA00000014-000':{'associations':[{'room_id':'F1-BB','method':'project_owner_confirmed','source':'owner note','rationale':'Manual correction','confidence':'confirmed','review_status':'verified'}],'review_status':'verified'}}}
        save_json(self.root/'house-plan/_room-evidence/photograph-overrides.json',override)
        self.run_extract();photo=read_json(self.root/'house-plan/_room-extracts/photographs.json')['photographs'][0]
        self.assertEqual(photo['associations'][0]['room_id'],'F1-BB');self.assertIsNone(photo['camera_room_id']);self.assertIsNone(photo['visible_room_ids'])

    def test_owner_space_mapping_adds_photos_without_rebinding_source_geometry(self):
        bindings={'schema_version':'1.0.0','levels':[],'fallback_collection_id':None,
            'collections':[{'collection_id':'MEZZANINE','label':'Mezzanine','kind':'shared_space',
                'level_ids':['F1'],'space_ids':['F1-UNLABELLED-001'],'parent_id':None,'geometry_px':None,'notes':[]}],
            'folder_bindings':[{'folder':'house-plan/Stair-well-2nd-Mezzanine','collection_id':'MEZZANINE',
                'scope':'physical_space','space_ids':['F1-UNLABELLED-001'],
                'from_level':None,'to_level':None,'direction_hint':None}]}
        save_json(self.root/'house-plan/_room-evidence/collections.json',bindings)
        catalogue=read_json(self.root/'assets/efta-catalog.json')
        catalogue['folders']['house-plan/Stair-well-2nd-Mezzanine']=['EFTA00001234-000.png']
        save_json(self.root/'assets/efta-catalog.json',catalogue)
        basis=source_basis(self.root,self.floor)
        records=self.run_extract(); space=next(r for r in records if r['entity_id']=='F1-UNLABELLED-001')
        self.assertEqual(space['photograph_ids'],['EFTA00001234-000'])
        self.assertEqual(space['photograph_scope'],{'logical_room_id':None,'physical_space_id':'F1-UNLABELLED-001'})
        self.assertEqual(space['photograph_collection_ids'],['MEZZANINE'])
        self.assertEqual(basis,source_basis(self.root,self.floor))
        self.assertIsNone(read_json(self.root/'house-plan/_room-extracts/photographs.json')['photographs'][-1]['camera_room_id'])
        self.assertFalse(validate(self.root)['errors'])

    def test_sign_target_distinct_from_camera_and_visible_spaces(self):
        save_json(self.root/'assets/efta-catalog.json',{'folders':{'house-plan/2nd/J':['EFTA00000670-000.png']}})
        _,floors=config(self.root);photos=build_photos(self.root,inventory(self.root,floors))
        p=photos['photographs'][0];self.assertEqual(p['sign_room_id'],'F2-J');self.assertIsNone(p['camera_room_id']);self.assertIsNone(p['visible_room_ids'])
        self.assertIn('room_identification_sign',p['classifications']);self.assertFalse(p['observations'][0]['independently_reviewed'])

    def test_overlap_duplicate_missing_and_source_edit_errors(self):
        records=self.run_extract();indexpath=self.root/'house-plan/_room-extracts/floor1/rooms.json';index=read_json(indexpath)
        index['entities'].append(index['entities'][0]);save_json(indexpath,index)
        self.assertTrue(validate(self.root)['errors'])
        self.run_extract();r=records[0];(indexpath.parent/r['entity_id']/r['assets']['mask']).unlink()
        self.assertTrue(validate(self.root)['errors'])
        path=self.root/self.floor['svg'];path.write_text(path.read_text()+' ',encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'SVG changed'):self.run_extract()

    def test_photo_reassignment_persists_regenerates_and_undoes_without_changing_sources(self):
        self.run_extract()
        store=PhotoAssignmentStore(self.root)
        photo_id='EFTA00000014-000'
        original=store.snapshot()['photographs'][0]
        body={'image_id':photo_id,'floor':'floor1','entity_id':'F1-BB','expected_revision':0}
        result=store.write(body)
        reassigned=result['photographs'][0]
        self.assertEqual(reassigned['candidate_floor'],'F1')
        self.assertEqual([a['room_id'] for a in reassigned['associations']],['F1-BB'])
        for key in ['source_path','original_folder','sha256','camera','sign_room_id','observations','visible_room_ids']:
            self.assertEqual(reassigned[key],original[key])
        self.assertEqual(result['photo_assignments'][photo_id],{'revision':1,'can_undo':True})
        self.assertEqual(PhotoAssignmentStore(self.root).snapshot()['photographs'][0],reassigned)
        entities=self.run_extract()
        self.assertEqual(next(e for e in entities if e['entity_id']=='F1-A')['photograph_ids'],[])
        self.assertEqual(next(e for e in entities if e['entity_id']=='F1-BB')['photograph_ids'],[photo_id])
        restored=PhotoAssignmentStore(self.root).write({'image_id':photo_id,'expected_revision':1},'undo')
        self.assertEqual(restored['photographs'][0],original)
        self.assertFalse(restored['photo_assignments'][photo_id]['can_undo'])
        self.assertNotIn(photo_id,read_json(store.path)['photographs'])
        for path,checksum in self.before.items():self.assertEqual(sha(path),checksum)

    def test_photo_reassignment_cross_floor_unlettered_space_and_existing_override_undo(self):
        self.run_extract();self.add_second_floor();extract(self.root,'floor2')
        path=self.root/'house-plan/_room-evidence/photograph-overrides.json'
        previous={'candidate_floor':'F1','confidence':'possible','observations':[{'notes':'Preserve owner note'}]}
        save_json(path,{'schema_version':'1.0.0','photographs':{'EFTA00000014-000':previous}})
        store=PhotoAssignmentStore(self.root)
        body={'image_id':'EFTA00000014-000','floor':'floor2','entity_id':'F2-A-01','expected_revision':0}
        result=store.write(body)['photographs'][0]
        self.assertEqual(result['candidate_floor'],'F2')
        self.assertEqual(result['candidate_rooms'],['F2-A'])
        self.assertEqual(result['observations'],previous['observations'])
        result=store.write({**body,'floor':'floor1','entity_id':'F1-UNLABELLED-001','expected_revision':1})['photographs'][0]
        self.assertEqual(result['candidate_rooms'],['F1-UNLABELLED-001'])
        entities=self.run_extract()
        self.assertEqual(next(e for e in entities if e['entity_id']=='F1-UNLABELLED-001')['photograph_ids'],[body['image_id']])
        store.write({'image_id':body['image_id'],'expected_revision':2},'undo')
        self.assertEqual(store.snapshot()['photographs'][0]['candidate_floor'],'F2')
        store.write({'image_id':body['image_id'],'expected_revision':3},'undo')
        self.assertEqual(read_json(path)['photographs'][body['image_id']],previous)

    def test_photo_reassignment_rejects_invalid_and_conflicting_requests_atomically(self):
        self.run_extract();store=PhotoAssignmentStore(self.root)
        body={'image_id':'EFTA00000014-000','floor':'floor1','entity_id':'F1-BB','expected_revision':0}
        before=store.path.read_bytes()
        for changes in [{'image_id':'missing'},{'image_id':[]},{'floor':'../floor1'},{'entity_id':'F2-A'},
                        {'expected_revision':True},{'expected_revision':-1}]:
            with self.assertRaises(ValueError):store.write({**body,**changes})
            self.assertEqual(store.path.read_bytes(),before)
        with self.assertRaises(ValueError):store.write(body,'undo')
        store.write(body)
        saved=store.path.read_bytes()
        with self.assertRaises(AnnotationConflict):PhotoAssignmentStore(self.root).write(body)
        self.assertEqual(store.path.read_bytes(),saved)

    def test_room_names_persist_clear_conflict_and_survive_regeneration(self):
        self.run_extract()
        store=RoomNameStore(self.root)
        self.assertEqual(store.snapshot()['names'],{})
        body={'floor':'floor1','entity_id':'F1-A','name':'  Master Bedroom  ','expected_revision':0}
        self.assertEqual(store.save(body)['name'],'Master Bedroom')
        self.assertEqual(RoomNameStore(self.root).snapshot()['names']['F1-A']['revision'],1)
        with self.assertRaises(AnnotationConflict):store.save(body)
        for invalid in [{'floor':'../bad'},{'entity_id':'F2-A'},{'name':None},{'name':'x'*201},{'expected_revision':True}]:
            with self.assertRaises(ValueError):store.save({**body,**invalid})
        self.run_extract()
        self.assertEqual(store.snapshot()['names']['F1-A']['name'],'Master Bedroom')
        self.assertEqual(store.save({**body,'expected_revision':1,'name':''})['name'],'')
        self.assertEqual(RoomNameStore(self.root).snapshot()['names']['F1-A']['revision'],2)
        store.save({**body,'entity_id':'F1-A-01','name':'Shower'})
        self.assertEqual(store.snapshot()['names']['F1-A-01']['name'],'Shower')
        store.save({**body,'entity_id':'F1-UNLABELLED-001','name':'Service hall'})
        self.assertEqual(RoomNameStore(self.root).snapshot()['names']['F1-UNLABELLED-001']['name'],'Service hall')

    def test_review_http_and_cross_origin_rejection(self):
        records=self.run_extract();self.add_second_floor();extract(self.root,'floor2')
        (self.root/'tools').mkdir(exist_ok=True)
        shutil.copyfile(PROJECT/'tools/room-collections.js',self.root/'tools/room-collections.js')
        shutil.copyfile(PROJECT/'tools/room-annotations.js',self.root/'tools/room-annotations.js')
        for asset in ['room-review.html','room-review.css','review-actions.js']:
            shutil.copyfile(PROJECT/'tools'/asset,self.root/'tools'/asset)
        preview_path='.asset-work/building-reconstruction/index.html'
        preview=self.root/preview_path
        preview.parent.mkdir(parents=True)
        preview.write_bytes(b'<title>Building preview</title>')
        # A display replacement is picked up without regenerating the manifest,
        # and must not invalidate reviews or annotation coordinates.
        basis=source_basis(self.root,self.floor)
        display='house-plan/_base-floorplans/floor1_editor_base.png'
        Image.new('RGB',(200,200),'white').save(self.root/display)
        definitions=read_json(self.root/'house-plan/_spatial-reference/floors.json')
        definitions['floors'][0]['editor_image']=display
        definitions['floors'][0]['building_orientation_status']='unresolved'
        definitions['floors'][0]['display_rotation_clockwise_deg']=90
        layers=[{'id':'comparison','label':'Alternative comparison','image':display}]
        definitions['floors'][0]['editor_layers']=layers
        save_json(self.root/'house-plan/_spatial-reference/floors.json',definitions)
        self.assertEqual(source_basis(self.root,config(self.root)[1][0]),basis)
        server=ThreadingHTTPServer(('127.0.0.1',0),handler(self.root,'test-token',0))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        self.addCleanup(server.server_close);self.addCleanup(server.shutdown)
        origin=f'http://127.0.0.1:{server.server_port}'
        with urlopen(origin+'/') as response:
            page=response.read()
            self.assertIn(b'<title>9E71 room evidence review</title>',page)
            self.assertIn(b'href="/api/editor/auction-catalog" download="9E71-auction-catalog.html">Export Auction catalog',page)
        with urlopen(origin+'/'+preview_path) as response:
            self.assertEqual(response.read(),preview.read_bytes())
            self.assertEqual(response.headers['Cache-Control'],'no-store')
        with urlopen(origin+'/api/state') as response:
            state=json.load(response);self.assertEqual(state['token'],'test-token')
            self.assertIn('photo_collections',state)
            self.assertEqual(state['editor']['cameras'],[])
            self.assertEqual(state['app_version'],APP_VERSION)
            self.assertEqual(state['room_names']['names'],{})
            first=next(f for f in state['floors'] if f['key']=='floor1')
            second_floor=next(f for f in state['floors'] if f['key']=='floor2')
            self.assertEqual(first['editor_image'],display)
            self.assertEqual(first['building_orientation_status'],'unresolved')
            self.assertEqual(first['display_rotation_clockwise_deg'],90)
            self.assertEqual(first['editor_layers'],layers)
            self.assertEqual(first['dimensions_px'],[100,100])
            self.assertEqual(first['trace_sha256'],sha(self.root/self.floor['trace_image']))
            self.assertEqual(second_floor['editor_image'],second_floor['trace_image'])
            self.assertEqual(second_floor['editor_layers'],[])
        with urlopen(origin+'/'+display) as response:
            self.assertEqual(response.headers['Content-Type'],'image/png')
        with urlopen(origin+'/tools/room-collections.js') as response:
            self.assertIn(b'function selectPhotoCollection',response.read())
        for asset in ['room-review.css','review-actions.js']:
            with urlopen(origin+'/tools/'+asset) as response:
                self.assertEqual(response.status,200)
                self.assertIn('no-store',response.headers['Cache-Control'])
        data=json.dumps({'floor':'floor1','space_id':'F1-A-01','basis_sha256':records[0]['basis_sha256'],'geometry_px':None,'review_status':'needs_correction','reviewer':'Owner','notes':'Test review'}).encode()
        req=Request(origin+'/api/correction',data=data,headers={'Content-Type':'application/json','X-Review-Token':'test-token','Origin':origin})
        with urlopen(req) as response:self.assertEqual(json.load(response)['saved']['review_status'],'needs_correction')
        second=next(r for r in read_json(self.root/'house-plan/_room-extracts/floor2/rooms.json')['entities'] if r['entity_id']=='F2-A-01')
        second_body={'floor':'floor2','space_id':'F2-A-01','basis_sha256':second['basis_sha256'],'geometry_px':None,
                     'review_status':'needs_correction','reviewer':'Owner','notes':'Second-floor review'}
        headers={'Content-Type':'application/json','X-Review-Token':'test-token','Origin':origin}
        assignment={'image_id':'EFTA00000014-000','floor':'floor1','entity_id':'F1-BB','expected_revision':0}
        with urlopen(Request(origin+'/api/photo-assignments/save',data=json.dumps(assignment).encode(),headers=headers)) as response:
            self.assertEqual(json.load(response)['photo_assignments'][assignment['image_id']]['revision'],1)
        with urlopen(origin+'/api/state') as response:
            updated=json.load(response)
            assigned_floor=next(f for f in updated['floors'] if f['key']=='floor1')
            self.assertEqual(next(e for e in assigned_floor['entities'] if e['entity_id']=='F1-A')['photograph_ids'],[])
        with self.assertRaises(HTTPError) as stale_assignment:
            urlopen(Request(origin+'/api/photo-assignments/save',data=json.dumps(assignment).encode(),headers=headers))
        self.assertEqual(stale_assignment.exception.code,409)
        with self.assertRaises(HTTPError) as cross_site_assignment:
            urlopen(Request(origin+'/api/photo-assignments/save',data=json.dumps(assignment).encode(),headers={**headers,'Origin':'https://example.com'}))
        self.assertEqual(cross_site_assignment.exception.code,403)
        with urlopen(Request(origin+'/api/photo-assignments/undo',data=json.dumps({**assignment,'expected_revision':1}).encode(),headers=headers)) as response:
            self.assertFalse(json.load(response)['photo_assignments'][assignment['image_id']]['can_undo'])
        name={'floor':'floor1','entity_id':'F1-A','name':'Master Bedroom','expected_revision':0}
        with urlopen(Request(origin+'/api/room-names/save',data=json.dumps(name).encode(),headers=headers)) as response:
            self.assertEqual(json.load(response)['saved']['name'],'Master Bedroom')
        with self.assertRaises(HTTPError) as stale_name:
            urlopen(Request(origin+'/api/room-names/save',data=json.dumps(name).encode(),headers=headers))
        self.assertEqual(stale_name.exception.code,409)
        with self.assertRaises(HTTPError) as cross_site_name:
            urlopen(Request(origin+'/api/room-names/save',data=json.dumps(name).encode(),headers={**headers,'Origin':'https://example.com'}))
        self.assertEqual(cross_site_name.exception.code,403)
        with self.assertRaises(HTTPError) as test_only:
            urlopen(Request(origin+'/api/test/shutdown',data=b'{}',headers=headers))
        self.assertEqual(test_only.exception.code,404)
        camera={'kind':'camera','annotation_id':'EFTA00000014-000','expected_revision':0,
            'data':{'floor_key':'floor1','frame_sha256':sha(self.root/self.floor['trace_image']),
                    'x_px':80,'y_px':80,'heading_deg':90}}
        with urlopen(Request(origin+'/api/editor/save',data=json.dumps(camera).encode(),headers=headers)) as response:
            self.assertEqual(json.load(response)['saved']['revision'],1)
        with self.assertRaises(HTTPError) as conflict:
            urlopen(Request(origin+'/api/editor/save',data=json.dumps(camera).encode(),headers=headers))
        self.assertEqual(conflict.exception.code,409)
        with urlopen(origin+'/api/editor/export') as response:
            self.assertIn('attachment',response.headers['Content-Disposition'])
            self.assertEqual(len(json.load(response)['history']),1)
        with urlopen(origin+'/api/editor/catalog') as response:
            self.assertEqual(response.headers['Content-Type'],'text/html; charset=utf-8')
            self.assertIn('9E71-saved-catalog.html',response.headers['Content-Disposition'])
            self.assertEqual(response.headers['Cache-Control'],'no-store')
            catalog=response.read().decode('utf-8')
            self.assertIn('Saved review catalog',catalog)
            self.assertIn('Master Bedroom',catalog)
            self.assertIn('EFTA00000014-000',catalog)
            self.assertIn('data:image/png;base64,',catalog)
        lot={'kind':'furnishing','annotation_id':'OBJ-0123456789AB','expected_revision':0,
             'data':{'floor_key':'floor1','frame_sha256':camera['data']['frame_sha256'],'label':'Auction chair',
                     'shape_type':'rectangle','points_px':[[10,10],[30,10],[30,30],[10,30]],
                     'auction_ref':'#lot-15','photo_ids':['EFTA00000014-000']}}
        with urlopen(Request(origin+'/api/editor/save',data=json.dumps(lot).encode(),headers=headers)) as response:
            identity=json.load(response)['saved']['data']['object_id']
        with urlopen(origin+'/api/editor/auction-catalog') as response:
            self.assertEqual(response.headers['Content-Type'],'text/html; charset=utf-8')
            self.assertEqual(response.headers['Content-Disposition'],'attachment; filename="9E71-auction-catalog.html"')
            self.assertEqual(response.headers['Cache-Control'],'no-store')
            auction=response.read().decode('utf-8')
            self.assertIn('<td>#lot-15</td><td>Auction chair</td>',auction)
            self.assertIn(f'<td>{identity}</td><td>14</td>',auction)
        with urlopen(origin+'/api/editor/history?kind=camera&id=EFTA00000014-000') as response:
            self.assertEqual(len(json.load(response)['history']),1)
        with urlopen(Request(origin+'/api/editor/backup',data=b'{}',headers=headers)) as response:
            self.assertTrue((self.root/json.load(response)['backup']).is_file())
        with self.assertRaises(HTTPError) as private:
            urlopen(origin+'/house-plan/_REVIEW-DATA/latest-export.json')
        self.assertEqual(private.exception.code,404)
        with self.assertRaises(HTTPError) as cross_site:
            urlopen(Request(origin+'/api/editor/save',data=json.dumps(camera).encode(),headers={**headers,'Origin':'https://example.com'}))
        self.assertEqual(cross_site.exception.code,403)
        with urlopen(Request(origin+'/api/correction',data=json.dumps(second_body).encode(),headers=headers)) as response:
            self.assertEqual(json.load(response)['saved']['review_status'],'needs_correction')
        with urlopen(Request(origin+'/api/regenerate',data=b'{"floor":"floor2"}',headers=headers)) as response:
            self.assertEqual(json.load(response)['reports'][0]['floor'],'floor2')
        with urlopen(origin+'/api/editor') as response:self.assertEqual(json.load(response)['cameras'][0]['revision'],1)
        with self.assertRaises(HTTPError) as rejected:
            urlopen(Request(origin+'/api/regenerate',data=b'{"floor":"floor3"}',headers=headers))
        self.assertEqual(rejected.exception.code,400)
        self.assertEqual(read_json(self.root/'house-plan/_room-extracts/manifest.json')['processed_floors'],['floor1','floor2'])
        boundary={'floor':'floor1','basis_sha256':source_basis(self.root,self.floor),'expected_revision':0,
            'operation':'assign','space_id':'F1-UNLABELLED-001','room_label':'A',
            'reviewer':'Owner','notes':'Alternate plan identifies this component','evidence':'Plan PDF page 5'}
        with urlopen(Request(origin+'/api/boundaries/save',data=json.dumps(boundary).encode(),headers=headers)) as response:
            self.assertEqual(json.load(response)['space_id'],'F1-UNLABELLED-001')
        with self.assertRaises(HTTPError) as stale:
            urlopen(Request(origin+'/api/boundaries/save',data=json.dumps(boundary).encode(),headers=headers))
        self.assertEqual(stale.exception.code,409)
        with self.assertRaises(HTTPError) as cross_site_boundary:
            urlopen(Request(origin+'/api/boundaries/save',data=json.dumps(boundary).encode(),headers={**headers,'Origin':'https://example.com'}))
        self.assertEqual(cross_site_boundary.exception.code,403)
        req=Request(origin+'/api/correction',data=data,headers={'Origin':'https://example.com'})
        with self.assertRaises(HTTPError) as e:urlopen(req)
        self.assertEqual(e.exception.code,403)
        with self.assertRaises(HTTPError):urlopen(origin+'/.git/config')


if __name__=='__main__':unittest.main()
