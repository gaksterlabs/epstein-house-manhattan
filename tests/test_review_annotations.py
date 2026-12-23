"""Durable camera/object estimates use disposable SQLite files and synthetic plans."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import hashlib
import base64
import io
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

    def markup(self, shape='arrow', revision=0, **updates):
        data = {'floor_key':'floor1', 'frame_sha256':self.checksum, 'shape_type':shape,
                'points_px':[[-50, -20], [300, 200]], 'text':'Finding\nSecond line',
                'target_px':[400,-90], 'notes':'Research hypothesis', 'efta_refs':['EFTA00258226, page 1'],
                'rotation_deg':35, 'style':{'color':'#00aaff', 'dash':'dotted', 'stroke_width':4,
                    'font_size':30, 'bold':True, 'fill':'#112233', 'background':'#ffffff',
                    'opacity':.6, 'arrowhead':'open'}}
        data.update(updates)
        return {'kind':'markup', 'annotation_id':'MARK-'+'A'*32, 'expected_revision':revision, 'data':data}

    def test_markup_types_save_reload_export_and_delete_restore_without_changing_research(self):
        self.store.write(self.camera()); self.store.write(self.object())
        before = self.store.snapshot(history=True)
        for index, shape in enumerate(('arrow','text','callout','line','rectangle','ellipse')):
            body = self.markup(shape); body['annotation_id'] = 'MARK-' + str(index).zfill(32)
            saved = self.store.write(body)['saved']
            self.assertEqual(saved['data']['shape_type'], shape)
            self.assertEqual(saved['data']['points_px'], [[-50,-20],[300,200]])
            self.assertNotIn('object_id',saved['data'])
            self.assertEqual(saved['data']['efta_refs'],body['data']['efta_refs'])
            self.assertEqual(saved['data']['style'],body['data']['style'])
        after = AnnotationStore(self.root).snapshot(history=True)
        self.assertEqual(len(after['markups']),6)
        for key in ('cameras','furnishings','reference_images'):
            self.assertEqual(before[key],after[key])
        self.assertEqual(before['history'],[r for r in after['history'] if r['kind']!='markup'])
        exported = json.loads((self.store.path.parent/'latest-export.json').read_text(encoding='utf-8'))
        self.assertEqual(exported['markups'],after['markups'])
        record = after['markups'][0]
        request = {'kind':'markup','annotation_id':record['annotation_id'],'expected_revision':1}
        self.store.write(request,'delete')
        self.assertTrue(self.store.write({**request,'expected_revision':2,'target_revision':1},'restore')['saved']['data'])
        with self.assertRaises(AnnotationConflict):
            self.store.write({**self.markup(), 'annotation_id':record['annotation_id']})

    def test_markup_validation_rejects_invalid_geometry_styles_and_stale_frames(self):
        cases = [{'shape_type':'wall'},{'points_px':[[0,0]]},{'points_px':[[0,0],[float('nan'),2]]},
                 {'points_px':[[0,0],[0,0]]},{'style':{'opacity':2}}, {'style':{'color':'url(evil)'}},
                 {'style':{'dash':'other'}},{'style':{'stroke_width':0}}, {'style':{'bold':1}},
                 {'target_px':[1]}, {'efta_refs':'EFTA0001'}, {'efta_refs':[1]}]
        for updates in cases:
            with self.subTest(updates=updates), self.assertRaises(ValueError):
                self.store.write(self.markup(**updates))
        with self.assertRaises(AnnotationConflict): self.store.write(self.markup(frame_sha256='stale'))
        for shape in ('text','callout','rectangle','ellipse'):
            with self.assertRaises(ValueError): self.store.write(self.markup(shape,points_px=[[4,4],[1,1]]))
        self.assertEqual(self.store.snapshot()['markups'],[])

    def test_markup_text_preserves_whitespace_and_newlines(self):
        text = '\n  observation\n  indented detail\n'
        self.store.write(self.markup('text',text=text))
        self.assertEqual(AnnotationStore(self.root).snapshot()['markups'][0]['data']['text'],text)

    def test_version_three_upgrade_keeps_payloads_history_and_preupgrade_backup(self):
        self.store.write(self.camera()); self.store.write(self.object())
        before = self.store.snapshot(history=True)
        with self.store.connect() as db:
            rows = [tuple(r) for r in db.execute('SELECT * FROM annotations ORDER BY kind')]
            db.execute('PRAGMA user_version=3')
        upgraded = AnnotationStore(self.root)
        after = upgraded.snapshot(history=True)
        for key in ('cameras','furnishings','history','reference_images'): self.assertEqual(before[key],after[key])
        self.assertEqual(after['markups'],[])
        with upgraded.connect() as db:
            self.assertEqual(rows,[tuple(r) for r in db.execute('SELECT * FROM annotations ORDER BY kind')])
        backup = next((self.store.path.parent/'backups').glob('manual-*.sqlite3'))
        with closing(sqlite3.connect(backup)) as db: self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0],3)
        upgraded.write(self.markup())

    def object(self,revision=0,**updates):
        data={'floor_key':'floor1','frame_sha256':self.checksum,'label':'Sofa_01','shape_type':'rectangle',
              'points_px':[[10,10],[50,10],[50,30],[10,30]],'photo_ids':['EFTA00000001-000'],
              'confidence':'possible','notes':'Estimated from overview','annotator':'Owner'}
        data.update(updates)
        return {'kind':'furnishing','annotation_id':'OBJ-0123456789AB','expected_revision':revision,'data':data}

    def test_optional_auction_ref_persists_clears_and_restores(self):
        first = self.store.write(self.object())['saved']
        self.assertNotIn('auction_ref', first['data'])
        ref = '#millea-select-1340'
        saved = self.store.write(self.object(revision=1, auction_ref=f'  {ref}  '))['saved']
        self.assertEqual(saved['data'], {**first['data'], 'auction_ref': ref})
        store = AnnotationStore(self.root)
        self.assertEqual(store.snapshot()['furnishings'], [saved])
        exported = json.loads((store.path.parent / 'latest-export.json').read_text(encoding='utf-8'))
        self.assertEqual(exported['furnishings'], [saved])
        cleared = store.write(self.object(revision=2, auction_ref='  '))['saved']
        self.assertEqual(cleared['data'], first['data'])
        restored = store.write({**self.object(revision=3), 'target_revision': 2}, 'restore')['saved']
        self.assertEqual(restored['data'], saved['data'])

    def test_invalid_auction_refs_do_not_change_the_saved_object(self):
        saved = self.store.write(self.object(auction_ref='#millea-estate-1234'))['saved']
        for value in (1234, 'a' * 101, 'two\nlines'):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'Invalid auction ref'):
                self.store.write(self.object(revision=1, auction_ref=value))
        self.assertEqual(self.store.snapshot()['furnishings'], [saved])

    def test_photo_relevance_persists_restores_exports_and_preserves_annotations(self):
        self.store.write(self.camera()); self.store.write(self.object())
        before = self.store.snapshot(history=True)
        body = {'image_id': 'EFTA00000002-000', 'irrelevant': True, 'expected_revision': 0}
        saved = self.store.set_photo_relevance(body)['saved']
        self.assertTrue(saved['irrelevant']); self.assertEqual(saved['revision'], 1)
        fresh = AnnotationStore(self.root).snapshot(history=True)
        self.assertEqual(fresh['photo_relevance'], [saved])
        for key in ('cameras', 'furnishings', 'history'):
            self.assertEqual(before[key], fresh[key])
        self.assertEqual(self.store.set_photo_relevance({**body, 'expected_revision': 1})['saved'], saved)
        with self.assertRaises(AnnotationConflict): self.store.set_photo_relevance(body)
        result = self.store.set_photo_relevance({**body, 'irrelevant': False, 'expected_revision': 1})
        self.assertEqual(result['saved']['revision'], 2); self.assertFalse(result['saved']['irrelevant'])
        exported = json.loads((self.store.path.parent/'latest-export.json').read_text(encoding='utf-8'))
        self.assertEqual(exported['photo_relevance'], [result['saved']])
        backup = self.store.backup()
        with closing(sqlite3.connect(self.root/backup)) as db:
            self.assertEqual(db.execute('SELECT irrelevant,revision FROM photo_relevance').fetchone(), (0, 2))

    def test_photo_relevance_rejects_invalid_requests_without_changes(self):
        body = {'image_id': 'EFTA00000001-000', 'irrelevant': True, 'expected_revision': 0}
        for update in ({'image_id':'unknown'}, {'image_id':[]}, {'irrelevant':1}, {'irrelevant':'false'},
                       {'expected_revision':True}, {'expected_revision':-1}):
            with self.assertRaises(ValueError): self.store.set_photo_relevance({**body, **update})
        self.assertEqual(self.store.snapshot()['photo_relevance'], [])

    def test_version_two_upgrade_backs_up_without_changing_annotations(self):
        self.store.write(self.camera()); self.store.write(self.object())
        before = self.store.snapshot(history=True)
        with self.store.connect() as db:
            db.execute('DROP TABLE photo_relevance'); db.execute('PRAGMA user_version=2')
        upgraded = AnnotationStore(self.root)
        after = upgraded.snapshot(history=True)
        for key in ('cameras', 'furnishings', 'history', 'reference_images'):
            self.assertEqual(before[key], after[key])
        self.assertEqual(after['photo_relevance'], [])
        backups = list((upgraded.path.parent/'backups').glob('manual-*.sqlite3'))
        self.assertEqual(len(backups), 1)
        with closing(sqlite3.connect(backups[0])) as db:
            self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0], 2)
        with upgraded.connect() as db:
            self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0], 5)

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
        self.assertEqual(restored['schema_version'],'1.11.0')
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
        with self.store.connect() as db:self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0],5)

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
        self.assertEqual(exported['schema_version'],'1.11.0')
        self.assertEqual(next(r for r in exported['furnishings'] if r['annotation_id']==wall['annotation_id']),saved)
        wall['expected_revision']=1
        wall['data']['points_px']=[[10,10],[50,50],[40,60],[0,20]]
        self.store.write(wall)
        self.store.write({**wall,'expected_revision':2},'delete')
        restored=self.store.write({**wall,'expected_revision':3,'target_revision':1},'restore')['saved']
        self.assertEqual(restored['data'],saved['data'])
        self.assertFalse(restored['deleted']);self.assertEqual(restored['revision'],4)
        with self.store.connect() as db:self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0],5)

    def test_overlapping_wall_rectangles_save_as_separate_objects(self):
        a=self.object(shape_type='wall',label='Wall A',points_px=[[10,10],[70,10],[70,20],[10,20]])
        b=self.object(shape_type='wall',label='Wall B',points_px=[[65,12],[110,12],[110,22],[65,22]])
        b['annotation_id']='OBJ-333333333333'
        for wall in (a,b):
            self.store.write(wall)
        saved={r['annotation_id']:r['data']['points_px'] for r in self.store.snapshot()['furnishings']}
        self.assertEqual(saved,{r['annotation_id']:r['data']['points_px'] for r in (a,b)})

    def test_wall_requires_a_valid_rectangle(self):
        for points in [[[0,0],[20,0],[20,20]],[[0,0],[40,0],[30,20],[0,20]],
                       [[0,0],[20,20],[0,20],[20,0]],[[0,0],[0,0],[0,0],[0,0]]]:
            with self.subTest(points=points):
                with self.assertRaises(ValueError):self.store.write(self.object(shape_type='wall',points_px=points))
        self.assertEqual(self.store.snapshot()['furnishings'],[])

    def test_polygon_wall_conversion_keeps_identity_geometry_evidence_and_history(self):
        points = [[10,10],[50,10],[50,20],[30,20],[30,40],[10,40]]
        reference, _ = self.reference()
        fields = {'label': 'L-shaped partition', 'points_px': points, 'reference_image_id': reference}
        body = self.object(shape_type='polygon', **fields)
        original = self.store.write(body)['saved']
        converted = self.store.write(self.object(1, shape_type='wall_polygon', **fields))['saved']
        self.assertEqual(converted['data'], {**original['data'], 'shape_type': 'wall_polygon'})
        store = AnnotationStore(self.root)
        snapshot = store.snapshot(history=True)
        self.assertEqual(snapshot['schema_version'], '1.11.0')
        self.assertEqual(snapshot['furnishings'], [converted])
        self.assertEqual([r['data']['shape_type'] for r in snapshot['history']], ['polygon', 'wall_polygon'])
        self.assertIn(reference, snapshot['reference_images'])
        restored = store.write({**body, 'expected_revision': 2, 'target_revision': 1}, 'restore')['saved']
        self.assertEqual(restored['data'], original['data'])

    def test_polygon_wall_uses_polygon_validation(self):
        for points in ([[0,0],[20,20],[0,20],[20,0]], [[0,0],[2,0],[4,0]], [[0,0],[2,0]]):
            with self.subTest(points=points), self.assertRaises(ValueError):
                self.store.write(self.object(shape_type='wall_polygon', points_px=points))
        with self.assertRaisesRegex(ValueError, 'Invalid on_benchtop'):
            self.store.write(self.object(shape_type='wall_polygon', on_benchtop=True))
        self.assertEqual(self.store.snapshot()['furnishings'], [])


    def test_plan_symbols_preserve_type_evidence_history_and_existing_records(self):
        self.store.write(self.camera());self.store.write(self.object());self.store.write(self.opening())
        before=self.store.snapshot()
        for index,shape in enumerate(['toilet','sink','bidet','stairs','closet','benchtop'],4):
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
        self.assertEqual(exported['schema_version'],'1.11.0')
        with self.store.connect() as db:self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0],5)

    def test_plan_symbols_require_rectangular_footprints(self):
        for shape in ['toilet','sink','bidet','stairs','open_space','closet','benchtop']:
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
        self.assertEqual(after['schema_version'],'1.11.0')
        self.assertEqual(before['cameras'],after['cameras'])
        self.assertEqual(before['furnishings'],[r for r in after['furnishings'] if r['annotation_id']!=body['annotation_id']])
        self.assertEqual(json.loads((self.store.path.parent/'latest-export.json').read_text(encoding='utf-8')),after)
        with self.store.connect() as db:self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0],5)

    def test_public_object_ids_survive_rename_delete_restore_and_restart(self):
        first = self.store.write(self.object())['saved']
        self.assertEqual(first['data']['object_id'], 'Object_0001')
        renamed = self.store.write(self.object(1, label='Renamed statue'))['saved']
        self.assertEqual(renamed['data']['object_id'], 'Object_0001')
        self.store.write({**self.object(), 'expected_revision': 2}, 'delete')
        second = self.object(label='Another object'); second['annotation_id'] = 'OBJ-AAAAAAAAAAAA'
        self.assertEqual(self.store.write(second)['saved']['data']['object_id'], 'Object_0002')
        store = AnnotationStore(self.root)
        restored = store.write({**self.object(), 'expected_revision': 3, 'target_revision': 1}, 'restore')['saved']
        self.assertEqual(restored['data']['object_id'], 'Object_0001')
        self.assertEqual({r['data']['object_id'] for r in store.history('furnishing', first['annotation_id'])}, {'Object_0001'})
        with self.assertRaisesRegex(ValueError, 'permanent'):
            store.write(self.object(4, object_id='Object_0002'))
        self.assertEqual(store.snapshot()['furnishings'][0]['revision'], 4)

    def test_public_ids_allocate_safely_across_concurrent_objects_and_grow_past_four_digits(self):
        def save(index):
            body = self.object(label=f'Object {index}'); body['annotation_id'] = f'OBJ-{index:012X}'
            return self.store.write(body)['saved']['data']['object_id']
        with ThreadPoolExecutor(max_workers=4) as pool:
            ids = list(pool.map(save, range(8)))
        self.assertEqual(set(ids), {f'Object_{i:04d}' for i in range(1, 9)})
        with self.store.connect() as db:
            db.execute("UPDATE sqlite_sequence SET seq=9999 WHERE name='object_ids'")
        self.assertEqual(save(9), 'Object_10000')

    def test_legacy_migration_backs_up_and_preserves_payloads_revisions_and_tombstones(self):
        self.store.write(self.object()); self.store.write(self.object(1, label='Renamed'))
        body = self.object(label='Deleted'); body['annotation_id'] = 'OBJ-AAAAAAAAAAAA'
        self.store.write(body); self.store.write({**body, 'expected_revision': 1}, 'delete')
        with self.store.connect() as db:
            # A real version-1 file has neither identity nor image tables/fields.
            for table in ('annotations', 'revisions'):
                for row in db.execute(f'SELECT rowid AS row_number,payload FROM {table}').fetchall():
                    data = json.loads(row['payload']); data.pop('object_id', None)
                    db.execute(f'UPDATE {table} SET payload=? WHERE rowid=?', (json.dumps(data), row['row_number']))
            db.execute('DROP TABLE object_ids'); db.execute('DROP TABLE object_reference_images')
            db.execute('PRAGMA user_version=1')
            before = [tuple(r) for r in db.execute('SELECT * FROM revisions ORDER BY event_id')]
        upgraded = AnnotationStore(self.root)
        with upgraded.connect() as db:
            self.assertEqual(before, [tuple(r) for r in db.execute('SELECT * FROM revisions ORDER BY event_id')])
        records = upgraded.snapshot()['furnishings']
        self.assertEqual([(r['data']['object_id'], r['revision'], r['deleted']) for r in records],
                         [('Object_0001', 2, False), ('Object_0002', 2, True)])
        self.assertEqual(upgraded.history('furnishing', self.object()['annotation_id'])[1]['data']['object_id'], 'Object_0001')
        backups = list((upgraded.path.parent / 'backups').glob('manual-*.sqlite3'))
        self.assertEqual(len(backups), 1)
        with closing(sqlite3.connect(backups[0])) as db:
            self.assertEqual(db.execute('PRAGMA user_version').fetchone()[0], 1)
        self.assertEqual(AnnotationStore(self.root).snapshot(), upgraded.snapshot())
        # Saving the unchanged legacy payload adds no artificial revision.
        self.assertEqual(upgraded.write(self.object(2, label='Renamed'))['saved']['revision'], 2)

    def reference(self, color='red', size=(900, 600)):
        stream = io.BytesIO(); Image.new('RGB', size, color).save(stream, format='PNG')
        original = stream.getvalue()
        image = self.store.import_reference_image({'image_base64': base64.b64encode(original).decode('ascii')})
        return image['image_id'], original

    def test_convert_rectangle_to_closet_preserves_identity_evidence_and_history(self):
        reference, original = self.reference()
        saved = self.store.write(self.object(reference_image_id=reference))['saved']
        self.store.write(self.camera())
        before_camera = self.store.snapshot()['cameras']
        converted = self.store.write(self.object(1, shape_type='closet', reference_image_id=reference))['saved']
        self.assertEqual(converted['annotation_id'], saved['annotation_id'])
        self.assertEqual(converted['data'], {**saved['data'], 'shape_type': 'closet'})
        restarted = AnnotationStore(self.root)
        self.assertEqual(restarted.snapshot()['furnishings'], [converted])
        self.assertEqual(restarted.snapshot()['cameras'], before_camera)
        self.assertEqual(restarted.reference_image(reference), (original, 'image/png'))
        exported = restarted.snapshot(history=True)
        self.assertEqual(exported['schema_version'], '1.11.0')
        self.assertEqual(exported['furnishings'], [converted])
        self.assertIn(reference, exported['reference_images'])
        restored = restarted.write({**self.object(), 'expected_revision': 2, 'target_revision': 1}, 'restore')['saved']
        self.assertEqual(restored['data'], saved['data'])
        restored = restarted.write({**self.object(), 'expected_revision': 3, 'target_revision': 2}, 'restore')['saved']
        self.assertEqual(restored['data'], converted['data'])

    def test_furnishing_types_validate_and_reclassify_the_same_saved_rectangle(self):
        types = ('curtain', 'lamp', 'table', 'side_table', 'picture_painting', 'shower_bath',
                 'chair_single', 'chair_couch', 'sculpture', 'cabinet', 'bed', 'telephone', 'fireplace', 'mirror')
        reference, _ = self.reference()
        fields = {'reference_image_id': reference, 'auction_ref': '#millea-select-1340', 'on_benchtop': True,
                  'points_px': [[10, 10], [50, 50], [40, 60], [0, 20]]}
        original = self.store.write(self.object(shape_type='rectangle', **fields))['saved']
        saved = original
        for kind in types:
            with self.subTest(kind=kind):
                revision = saved['revision']
                invalid = {**fields, 'points_px': [[0, 0], [40, 0], [30, 20], [0, 20]]}
                with self.assertRaises(ValueError):
                    self.store.write(self.object(revision, shape_type=kind, **invalid))
                saved = self.store.write(self.object(revision, shape_type=kind, **fields))['saved']
                self.assertEqual(saved['annotation_id'], original['annotation_id'])
                self.assertEqual(saved['data'], {**original['data'], 'shape_type': kind})

        reopened = AnnotationStore(self.root)
        exported = reopened.snapshot(history=True)
        self.assertEqual(exported['schema_version'], '1.11.0')
        self.assertEqual(exported['furnishings'], [saved])
        self.assertEqual([entry['data']['shape_type'] for entry in exported['history']], ['rectangle', *types])
        restored = reopened.write({**self.object(saved['revision']), 'target_revision': 3}, 'restore')['saved']
        self.assertEqual(restored['data'], {**original['data'], 'shape_type': 'lamp'})

    def test_benchtop_options_validate_and_round_trip(self):
        for values in ({'shape_type': 'benchtop', 'upper_cupboards': 'true'},
                       {'shape_type': 'benchtop', 'on_benchtop': True},
                       {'shape_type': 'sink', 'upper_cupboards': True}):
            with self.subTest(values=values), self.assertRaises(ValueError):
                self.store.write(self.object(**values))
        original = self.store.write(self.object(shape_type='rectangle', on_benchtop=True))['saved']
        converted = self.store.write(self.object(1, shape_type='benchtop', upper_cupboards=True))['saved']
        self.assertEqual(converted['data']['object_id'], original['data']['object_id'])
        self.assertNotIn('on_benchtop', converted['data'])
        self.assertIs(converted['data']['upper_cupboards'], True)
        restarted = AnnotationStore(self.root)
        self.assertEqual(restarted.snapshot()['furnishings'], [converted])
        restored = restarted.write({**self.object(), 'expected_revision': 2, 'target_revision': 1}, 'restore')['saved']
        self.assertEqual(restored['data'], original['data'])

    def test_reference_image_replacement_removal_history_export_and_backup(self):
        red, original = self.reference()
        self.assertEqual(self.reference()[0], red, 'identical bytes reuse an image')
        saved = self.store.write(self.object(reference_image_id=red))['saved']
        blue, _ = self.reference('blue')
        self.store.write(self.object(1, reference_image_id=blue))
        self.store.write(self.object(2))  # Removing only the reference keeps the object.
        self.store.write({**self.object(), 'expected_revision': 3, 'target_revision': 1}, 'restore')
        store = AnnotationStore(self.root)
        self.assertEqual(store.snapshot()['furnishings'][0]['data'], saved['data'])
        self.assertEqual(store.reference_image(red), (original, 'image/png'))
        preview, media = store.reference_image(red, thumbnail=True)
        self.assertEqual(media, 'image/png')
        with Image.open(io.BytesIO(preview)) as image:self.assertEqual(image.size, (320, 213))
        exported = store.snapshot(history=True)
        self.assertEqual(set(exported['reference_images']), {red, blue})
        self.assertEqual(base64.b64decode(exported['reference_images'][red]['image_base64']), original)
        backup = self.root / store.backup()
        with closing(sqlite3.connect(backup)) as db:
            self.assertEqual(db.execute('SELECT original FROM object_reference_images WHERE image_id=?', (red,)).fetchone()[0], original)
            self.assertEqual(db.execute('SELECT sequence FROM object_ids').fetchone()[0], 1)

    def test_invalid_references_leave_saved_image_and_annotation_unchanged(self):
        red, _ = self.reference(); self.store.write(self.object(reference_image_id=red))
        before = self.store.snapshot(history=True)
        for reference in ['../escape', 'a' * 64, 1]:
            with self.subTest(reference=reference):
                with self.assertRaises(ValueError):self.store.write(self.object(1, reference_image_id=reference))
        for body in [{'image_base64':'not base64'}, {'image_base64':base64.b64encode(b'not an image').decode()}, {}]:
            with self.assertRaises((ValueError, OSError)):self.store.import_reference_image(body)
        self.assertEqual(self.store.snapshot(history=True), before)

if __name__=='__main__':unittest.main()
