import base64
from contextlib import closing
import io
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from uuid import uuid4

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from building_issues import list_issues, save_issue
from reconstruct_room import read_annotations
from review_annotations import AnnotationConflict, AnnotationStore


class BuildingIssuesTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.store = AnnotationStore(self.root)
        self.body = {'id': str(uuid4()), 'floor': 'floor2', 'point': [6, 1.2, -13],
                     'snapshot': 'a' * 64, 'note': 'Check the landing partition.',
                     'view': {'floor': 'floor2', 'selection': 'all', 'exploded': False, 'cutaway': False,
                              'hidden': ['roof'], 'position': [7, 1.65, -15], 'target': [6, 1.65, -15],
                              'fov': 68, 'walk': {'offset': 0, 'pitch': 0, 'yaw': 1.57}}}

    def test_save_reopen_and_retry_with_optional_photo(self):
        original = io.BytesIO()
        Image.new('RGB', (20, 40), 'blue').save(original, 'PNG')
        self.body['photos'] = [{'name': 'Landing', 'image_base64': base64.b64encode(original.getvalue()).decode()}]
        issue = save_issue(self.store, self.body)
        self.assertEqual(self.body['view'], issue['view'])
        self.assertEqual(self.body['point'], issue['point'])
        self.assertEqual(issue, save_issue(self.store, self.body))
        reopened = AnnotationStore(self.root)
        self.assertEqual([issue], list_issues(reopened))
        self.assertEqual((original.getvalue(), 'image/png'), reopened.reference_image(issue['photos'][0]['image_id']))
        self.assertEqual(reopened.snapshot()['markups'], [])
        backup = AnnotationStore(self.root, self.root / reopened.backup())
        self.assertEqual([issue], list_issues(backup))
        with self.assertRaises(AnnotationConflict):
            save_issue(self.store, {**self.body, 'note': 'A different report'})

    def test_invalid_issue_leaves_database_unchanged(self):
        for invalid in ({'note': '   '}, {'floor': 'floor8'}, {'point': [0, float('nan'), 2]},
                        {'view': {**self.body['view'], 'position': self.body['view']['target']}},
                        {'photos': [{'name': 'Invalid', 'image_base64': '###'}]}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                save_issue(self.store, {**self.body, **invalid})
        self.assertEqual([], list_issues(self.store))
        with self.store.connect() as db:
            self.assertEqual(0, db.execute('SELECT count(*) FROM object_reference_images').fetchone()[0])
        self.assertEqual([], save_issue(self.store, self.body)['photos'])

    def test_migration_preserves_reconstruction_input_and_backs_up_v4(self):
        with self.store.connect() as db:
            db.execute('DROP TABLE building_issues')
            db.execute('PRAGMA user_version=4')
        before = read_annotations(self.store.path)
        upgraded = AnnotationStore(self.root)
        self.assertEqual(before, read_annotations(upgraded.path))
        self.assertEqual([], list_issues(upgraded))
        [backup] = list(upgraded.path.parent.glob('backups/*.sqlite3'))
        with closing(sqlite3.connect(backup)) as db:
            self.assertEqual(4, db.execute('PRAGMA user_version').fetchone()[0])
