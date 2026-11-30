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
    point, compose, inverse, valid_geometry, raster_mask, bbox, building_bearing)
from rooms import (extract, validate, sha, digest, save_json, read_json, source_basis,
                   build_photos, inventory, config, evidence_schema, entity_schema)
from room_review import save_correction, handler
from register_plan_scan import fit_registration, ingest

PROJECT=Path(__file__).resolve().parents[1]


class GeometryTests(unittest.TestCase):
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
        floor=config(self.root)[1][1]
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

    def test_groups_components_unlabelled_and_source_identity(self):
        records=self.run_extract();self.assertEqual(len(records),8)
        bb=next(r for r in records if r['entity_id']=='F1-BB')
        self.assertEqual(bb['component_ids'],['F1-BB-01','F1-BB-02']);self.assertEqual(bb['geometry_px']['type'],'MultiPolygon')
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

    def test_review_http_and_cross_origin_rejection(self):
        records=self.run_extract();server=ThreadingHTTPServer(('127.0.0.1',0),handler(self.root,'test-token',0))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        self.addCleanup(server.server_close);self.addCleanup(server.shutdown)
        origin=f'http://127.0.0.1:{server.server_port}'
        with urlopen(origin+'/api/state') as response:self.assertEqual(json.load(response)['token'],'test-token')
        data=json.dumps({'floor':'floor1','space_id':'F1-A-01','basis_sha256':records[0]['basis_sha256'],'geometry_px':None,'review_status':'needs_correction','reviewer':'Owner','notes':'Test review'}).encode()
        req=Request(origin+'/api/correction',data=data,headers={'Content-Type':'application/json','X-Review-Token':'test-token','Origin':origin})
        with urlopen(req) as response:self.assertEqual(json.load(response)['saved']['review_status'],'needs_correction')
        req=Request(origin+'/api/correction',data=data,headers={'Origin':'https://example.com'})
        with self.assertRaises(HTTPError) as e:urlopen(req)
        self.assertEqual(e.exception.code,403)
        with self.assertRaises(HTTPError):urlopen(origin+'/.git/config')


if __name__=='__main__':unittest.main()
