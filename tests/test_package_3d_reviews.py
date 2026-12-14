"""Reject stale or escaping frozen inputs before publishing 3D reviews."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from package_3d_reviews import package, read_study
from reconstruct_room import digest, json_bytes


class ReviewPackageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.study = self.root / 'study'
        (self.study / 'snapshots').mkdir(parents=True)
        raw = json_bytes({'config': {'room_id': 'F1-A'}})
        (self.study / 'snapshots/input.json').write_bytes(raw)
        (self.study / 'scene.json').write_bytes(json_bytes({'title': 'Room A'}))
        self.report = {'snapshot_path': 'snapshots/input.json', 'input_snapshot_sha256': digest(raw),
                       'scene_sha256': digest((self.study / 'scene.json').read_bytes())}
        self.save_report()

    def save_report(self):
        (self.study / 'report.json').write_text(json.dumps(self.report))

    def test_exact_frozen_input_is_accepted(self):
        scene, _, bundle = read_study(self.study)
        self.assertEqual(scene['title'], 'Room A')
        self.assertEqual(bundle['config']['room_id'], 'F1-A')

    def test_changed_scene_or_snapshot_is_rejected(self):
        (self.study / 'scene.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'Stale'):
            read_study(self.study)
        (self.study / 'scene.json').write_bytes(json_bytes({'title': 'Room A'}))
        (self.study / 'snapshots/input.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'Stale'):
            read_study(self.study)

    def test_report_cannot_reach_outside_study_snapshots(self):
        self.report['snapshot_path'] = '../private.json'
        self.save_report()
        with self.assertRaisesRegex(ValueError, 'escapes'):
            read_study(self.study)

    def test_existing_release_is_never_overwritten(self):
        destination = self.root / '3d-models/reviews/2.19.0'
        destination.mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, 'already exists'):
            package(self.root, self.root, '2.19.0')


if __name__ == '__main__':
    unittest.main()
