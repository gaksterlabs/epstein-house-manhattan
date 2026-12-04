"""Durable camera/object estimates use disposable SQLite files and synthetic plans."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from review_annotations import AnnotationStore, AnnotationConflict


class AnnotationStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.trace=self.root/'house-plan/_base-floorplans/floor1_trace_check.jpg'
        self.trace.parent.mkdir(parents=True)
        Image.new('RGB',(200,120),'white').save(self.trace)
        self.checksum=hashlib.sha256(self.trace.read_bytes()).hexdigest()
        def write(name,value):
            p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value),encoding='utf-8')
        write('house-plan/_spatial-reference/floors.json',{'floors':[{'key':'floor1','floor_id':'F1',
            'svg_to_source':[1,0,0,1,0,0],'trace_image':str(self.trace.relative_to(self.root)).replace('\\','/')} ]})
        write('house-plan/_spatial-reference/floor1-spaces.json',{'spaces':[{'space_id':'F1-A-01'}]})
        write('house-plan/_room-extracts/photographs.json',{'photographs':[
            {'image_id':'EFTA00000001-000','sha256':'a'*64}, {'image_id':'EFTA00000002-000','sha256':'b'*64}]})
        self.store=AnnotationStore(self.root)

    def camera(self,revision=0,**updates):
        data={'floor_key':'floor1','frame_sha256':self.checksum,'x_px':25,'y_px':70,'heading_deg':45,
              'fov_deg':60,'cone_length_px':120,'camera_space_id':None,'notes':'At doorway, looking toward window',
              'confidence':'possible','annotator':'Owner'}
        data.update(updates)
        return {'kind':'camera','annotation_id':'EFTA00000001-000','expected_revision':revision,'data':data}

    def object(self,revision=0,**updates):
        data={'floor_key':'floor1','frame_sha256':self.checksum,'label':'Sofa_01','shape_type':'rectangle',
              'points_px':[[10,10],[50,10],[50,30],[10,30]],'photo_ids':['EFTA00000001-000'],
              'confidence':'possible','notes':'Estimated from overview','annotator':'Owner'}
        data.update(updates)
        return {'kind':'furnishing','annotation_id':'OBJ-0123456789AB','expected_revision':revision,'data':data}

    def test_camera_survives_new_store_and_does_not_require_a_room(self):
        result=self.store.write(self.camera(x_px=-15))
        self.assertEqual(result['warnings'],[])
        saved=AnnotationStore(self.root).snapshot()['cameras'][0]
        self.assertEqual(saved['revision'],1);self.assertEqual(saved['data']['x_px'],-15)
        self.assertIsNone(saved['data']['camera_space_id'])
        self.assertEqual(saved['data']['frame']['dimensions_px'],[200,120])
        self.assertEqual(saved['data']['frame']['heading_convention'],'clockwise_from_plan_top')
        self.assertEqual(saved['data']['photo_sha256'],'a'*64)
        self.assertEqual(hashlib.sha256(self.trace.read_bytes()).hexdigest(),self.checksum)

    def test_conflicting_tabs_cannot_silently_overwrite(self):
        self.store.write(self.camera())
        self.store.write(self.camera(1,heading_deg=90))
        with self.assertRaises(AnnotationConflict):self.store.write(self.camera(1,heading_deg=270))
        self.assertEqual(self.store.snapshot()['cameras'][0]['data']['heading_deg'],90)
        self.assertEqual(len(self.store.history('camera','EFTA00000001-000')),2)

    def test_unchanged_save_does_not_create_duplicate_history(self):
        self.store.write(self.camera())
        result=self.store.write(self.camera(1))
        self.assertEqual(result['saved']['revision'],1)
        self.assertEqual(len(self.store.history('camera','EFTA00000001-000')),1)

    def test_concurrent_expected_revision_has_one_winner(self):
        self.store.write(self.camera())
        def save(angle):
            try:self.store.write(self.camera(1,heading_deg=angle));return 'saved'
            except AnnotationConflict:return 'conflict'
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(save,[90,180]))
        self.assertEqual(sorted(results),['conflict','saved'])
        self.assertEqual(self.store.snapshot()['cameras'][0]['revision'],2)

    def test_removal_is_recoverable_and_restore_creates_a_new_revision(self):
        self.store.write(self.camera())
        self.store.write(self.camera(1,heading_deg=90))
        removed=self.store.write({'kind':'camera','annotation_id':'EFTA00000001-000','expected_revision':2},'delete')['saved']
        self.assertTrue(removed['deleted']);self.assertEqual(removed['revision'],3)
        restored=self.store.write({'kind':'camera','annotation_id':'EFTA00000001-000','expected_revision':3,'target_revision':1},'restore')['saved']
        self.assertFalse(restored['deleted']);self.assertEqual(restored['revision'],4)
        self.assertEqual(restored['data']['heading_deg'],45)
        self.assertEqual(len(self.store.history('camera','EFTA00000001-000')),4)

    def test_stale_reference_and_invalid_camera_values_leave_no_records(self):
        for data in [self.camera(frame_sha256='0'*64),self.camera(heading_deg=360),self.camera(x_px=float('nan')),
                     self.camera(x_px=True),self.camera(fov_deg=0),self.camera(camera_space_id='F2-A-01')]:
            with self.subTest(data=data):
                with self.assertRaises(ValueError):self.store.write(data)
        bad=self.camera();bad['annotation_id']='MISSING'
        with self.assertRaises(ValueError):self.store.write(bad)
        self.assertEqual(self.store.snapshot()['cameras'],[])

    def test_object_geometry_photo_links_and_name_collision(self):
        self.store.write(self.object())
        saved=self.store.snapshot()['furnishings'][0]
        self.assertEqual(saved['data']['photo_sources'],[{'image_id':'EFTA00000001-000','sha256':'a'*64}])
        duplicate=self.object(label='sofa_01');duplicate['annotation_id']='OBJ-ABCDEF012345'
        with self.assertRaisesRegex(ValueError,'name'):self.store.write(duplicate)
        for update in [{'points_px':[[0,0],[20,20],[0,20],[20,0]]},{'photo_ids':['MISSING']},
                       {'points_px':[[0,0],[40,0],[30,20],[0,20]]},
                       {'shape_type':'rectangle','points_px':[[0,0],[20,0],[20,20]]}]:
            with self.assertRaises(ValueError):self.store.write(self.object(1,**update))
        self.assertEqual(len(self.store.snapshot()['furnishings']),1)
        self.assertEqual(len(self.store.history('furnishing','OBJ-0123456789AB')),1)

    def test_backup_and_export_include_committed_history(self):
        self.store.write(self.camera());self.store.write(self.camera(1,heading_deg=90))
        self.store.write(self.object())
        automatic=list((self.store.path.parent/'backups').glob('daily-*.sqlite3'))
        self.assertEqual(len(automatic),1)
        backup=self.root/self.store.backup()
        with closing(sqlite3.connect(backup)) as db:
            self.assertEqual(db.execute('PRAGMA integrity_check').fetchone()[0],'ok')
            self.assertEqual(db.execute('SELECT COUNT(*) FROM revisions').fetchone()[0],3)
        exported=json.loads((self.store.path.parent/'latest-export.json').read_text(encoding='utf-8'))
        self.assertEqual(len(exported['history']),3)
        self.assertEqual(exported['cameras'][0]['data']['heading_deg'],90)

    def test_future_or_unrecognized_database_is_preserved(self):
        unknown=self.root/'unknown.sqlite3'
        with closing(sqlite3.connect(unknown)) as db:db.execute('CREATE TABLE important(value TEXT)')
        with self.assertRaisesRegex(ValueError,'recognized'):AnnotationStore(self.root,unknown)
        with closing(sqlite3.connect(unknown)) as db:self.assertIsNotNone(db.execute("SELECT name FROM sqlite_master WHERE name='important'").fetchone())
        future=self.root/'future.sqlite3'
        with closing(sqlite3.connect(future)) as db:db.execute('PRAGMA user_version=99')
        with self.assertRaisesRegex(ValueError,'version'):AnnotationStore(self.root,future)

    def opening(self,shape='door',revision=0,**updates):
        body=self.object(revision,shape_type=shape,label='Door_01' if shape=='door' else 'Window_01',
            points_px=[[20,50],[120,50]])
        body['annotation_id']='OBJ-111111111111' if shape=='door' else 'OBJ-222222222222'
        body['data'].update(updates)
        return body

    def test_door_and_window_roundtrip_preserve_swing_and_source_links(self):
        self.store.write(self.opening(hinge_side='right',swing_side='out',door_leaves=2))
        self.store.write(self.opening('window'))
        restored=AnnotationStore(self.root).snapshot()
        self.assertEqual(restored['schema_version'],'1.4.0')
        door=next(r for r in restored['furnishings'] if r['data']['shape_type']=='door')['data']
        self.assertEqual((door['hinge_side'],door['swing_side'],door['door_leaves']),('right','out',2))
        self.assertEqual(door['photo_ids'],['EFTA00000001-000'])
        window=next(r for r in restored['furnishings'] if r['data']['shape_type']=='window')['data']
        self.assertEqual(len(window['points_px']),2);self.assertNotIn('hinge_side',window)
        self.store.write(self.opening(revision=1,points_px=[[0,50],[200,50]],hinge_side='left',swing_side='in',door_leaves=1))
        self.store.write({'kind':'furnishing','annotation_id':'OBJ-111111111111','expected_revision':2,'target_revision':1},'restore')
        door=next(r for r in self.store.snapshot()['furnishings'] if r['annotation_id']=='OBJ-111111111111')
        self.assertEqual(door['revision'],3);self.assertEqual(door['data']['points_px'],[[20,50],[120,50]])
        self.assertEqual(door['data']['door_leaves'],2)

    def test_invalid_opening_geometry_and_door_options_are_rejected(self):
        cases=[{'points_px':[[1,1]]},{'points_px':[[0,0],[20,0],[20,20]]},
               {'points_px':[[0,0],[0,0]]},{'points_px':[[0,0],[1,0]]},
               {'hinge_side':'middle'},{'swing_side':'up'},{'door_leaves':3},{'door_leaves':True}]
        for values in cases:
            with self.subTest(values=values):
                with self.assertRaises(ValueError):self.store.write(self.opening(**values))
        self.assertEqual(self.store.snapshot()['furnishings'],[])

    def test_opening_extension_does_not_rewrite_existing_cameras_or_footprints(self):
        self.store.write(self.camera());self.store.write(self.object())
        before=self.store.snapshot()
        self.store.write(self.opening())
        after=AnnotationStore(self.root).snapshot()
        self.assertEqual(before['cameras'],after['cameras'])
        old=next(r for r in after['furnishings'] if r['annotation_id']==before['furnishings'][0]['annotation_id'])
        self.assertEqual(before['furnishings'][0],old)
        with self.store.connect() as db:self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0],1)

    def test_wall_roundtrip_export_history_and_existing_records(self):
        self.store.write(self.camera());self.store.write(self.object())
        before=self.store.snapshot()
        wall=self.object(shape_type='wall',label='Wall_01')
        wall['annotation_id']='OBJ-333333333333'
        self.store.write(wall)
        after=AnnotationStore(self.root).snapshot()
        saved=next(r for r in after['furnishings'] if r['annotation_id']==wall['annotation_id'])
        self.assertEqual(saved['data']['shape_type'],'wall')
        self.assertEqual(saved['data']['photo_ids'],['EFTA00000001-000'])
        self.assertEqual(before['cameras'],after['cameras'])
        self.assertEqual(before['furnishings'],[r for r in after['furnishings'] if r['annotation_id']!=wall['annotation_id']])
        exported=json.loads((self.store.path.parent/'latest-export.json').read_text(encoding='utf-8'))
        self.assertEqual(exported['schema_version'],'1.4.0')
        self.assertEqual(next(r for r in exported['furnishings'] if r['annotation_id']==wall['annotation_id']),saved)
        wall['expected_revision']=1
        wall['data']['points_px']=[[10,10],[50,50],[40,60],[0,20]]
        self.store.write(wall)
        self.store.write({**wall,'expected_revision':2},'delete')
        restored=self.store.write({**wall,'expected_revision':3,'target_revision':1},'restore')['saved']
        self.assertEqual(restored['data'],saved['data'])
        self.assertFalse(restored['deleted']);self.assertEqual(restored['revision'],4)
        with self.store.connect() as db:self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0],1)

    def test_wall_requires_a_valid_rectangle(self):
        for points in [[[0,0],[20,0],[20,20]],[[0,0],[40,0],[30,20],[0,20]],
                       [[0,0],[20,20],[0,20],[20,0]],[[0,0],[0,0],[0,0],[0,0]]]:
            with self.subTest(points=points):
                with self.assertRaises(ValueError):self.store.write(self.object(shape_type='wall',points_px=points))
        self.assertEqual(self.store.snapshot()['furnishings'],[])


    def test_plan_symbols_preserve_type_evidence_history_and_existing_records(self):
        self.store.write(self.camera());self.store.write(self.object());self.store.write(self.opening())
        before=self.store.snapshot()
        for index,shape in enumerate(['toilet','sink','bidet','stairs'],4):
            with self.subTest(shape=shape):
                body=self.object(shape_type=shape,label=shape.title()+'_01')
                body['annotation_id']=f'OBJ-{index:012X}'
                saved=self.store.write(body)['saved']
                body['expected_revision']=1;body['data']['points_px']=[[10,10],[50,50],[40,60],[0,20]]
                self.store.write(body)
                self.store.write({**body,'expected_revision':2},'delete')
                restored=self.store.write({**body,'expected_revision':3,'target_revision':1},'restore')['saved']
                self.assertEqual(restored['data'],saved['data'])
                self.assertEqual(restored['data']['shape_type'],shape)
                self.assertEqual(restored['data']['photo_ids'],['EFTA00000001-000'])
                self.assertFalse(restored['deleted']);self.assertEqual(restored['revision'],4)
        after=AnnotationStore(self.root).snapshot(history=True)
        self.assertEqual(before['cameras'],after['cameras'])
        old_ids={r['annotation_id'] for r in before['furnishings']}
        self.assertEqual(before['furnishings'],[r for r in after['furnishings'] if r['annotation_id'] in old_ids])
        exported=json.loads((self.store.path.parent/'latest-export.json').read_text(encoding='utf-8'))
        self.assertEqual(exported,after)
        self.assertEqual(exported['schema_version'],'1.4.0')
        with self.store.connect() as db:self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0],1)

    def test_plan_symbols_require_rectangular_footprints(self):
        for shape in ['toilet','sink','bidet','stairs','open_space']:
            for points in [[[0,0],[20,0],[20,20]],[[0,0],[40,0],[30,20],[0,20]],
                           [[0,0],[0,0],[0,0],[0,0]],[[0,0],[float('nan'),0],[20,20],[0,20]]]:
                with self.subTest(shape=shape,points=points):
                    with self.assertRaises(ValueError):self.store.write(self.object(shape_type=shape,points_px=points))
        self.assertEqual(self.store.snapshot()['furnishings'],[])

    def test_open_space_roundtrip_export_history_preserves_existing_records(self):
        self.store.write(self.camera());self.store.write(self.object());self.store.write(self.opening())
        before=self.store.snapshot()
        body=self.object(shape_type='open_space',label='OpenSpace_01',notes='Photo shows a clear passage')
        body['annotation_id']='OBJ-444444444444'
        saved=self.store.write(body)['saved']
        self.assertEqual(saved['data']['shape_type'],'open_space')
        self.assertEqual(saved['data']['photo_ids'],['EFTA00000001-000'])
        body['expected_revision']=1;body['data']['points_px']=[[10,10],[50,50],[40,60],[0,20]]
        self.store.write(body)
        self.store.write({**body,'expected_revision':2},'delete')
        restored=self.store.write({**body,'expected_revision':3,'target_revision':1},'restore')['saved']
        self.assertEqual(restored['data'],saved['data']);self.assertEqual(restored['revision'],4)
        after=AnnotationStore(self.root).snapshot(history=True)
        self.assertEqual(after['schema_version'],'1.4.0')
        self.assertEqual(before['cameras'],after['cameras'])
        self.assertEqual(before['furnishings'],[r for r in after['furnishings'] if r['annotation_id']!=body['annotation_id']])
        self.assertEqual(json.loads((self.store.path.parent/'latest-export.json').read_text(encoding='utf-8')),after)
        with self.store.connect() as db:self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0],1)

if __name__=='__main__':unittest.main()
