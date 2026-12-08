"""Batching previews are inert; applied/resumed batches preserve file bytes."""
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from split_files import make_plan, split_files


class SplitFilesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def run_split(self, apply=False):
        with contextlib.redirect_stdout(io.StringIO()):
            split_files(self.root, 2, apply)

    def test_preview_then_apply_preserves_names_and_bytes(self):
        original = {f'{i}.txt': str(i).encode() for i in range(5)}
        for name, data in original.items():
            (self.root / name).write_bytes(data)
        self.run_split()
        self.assertEqual({p.name for p in self.root.iterdir()}, set(original))
        self.run_split(True)
        self.assertEqual(sorted(len(list(p.iterdir())) for p in self.root.iterdir()), [1, 2, 2])
        self.assertEqual({p.name: p.read_bytes() for p in self.root.rglob('*.txt')}, original)
        self.assertEqual(make_plan(self.root, 2), ([], []))

    def test_resume_fills_existing_batch_before_creating_next(self):
        batch = self.root / 'batch_0001'
        batch.mkdir()
        (batch / 'a.txt').write_text('a')
        for name in ['b.txt', 'c.txt']:
            (self.root / name).write_text(name)
        self.run_split(True)
        self.assertEqual(sorted(p.name for p in batch.iterdir()), ['a.txt', 'b.txt'])
        self.assertEqual((self.root / 'batch_0002/c.txt').read_text(), 'c.txt')

    def test_collision_rejected_before_any_move(self):
        batch = self.root / 'batch_0001'
        batch.mkdir()
        (batch / 'a.txt').write_text('existing')
        (self.root / 'a.txt').write_text('loose')
        with self.assertRaises(FileExistsError):
            self.run_split(True)
        self.assertEqual((batch / 'a.txt').read_text(), 'existing')
        self.assertEqual((self.root / 'a.txt').read_text(), 'loose')
