"""Subcellar sources rebuild reproducibly without replacing an altered frame."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageDraw
from pypdf import PdfReader

PROJECT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    'prepare_subcellar_reference', PROJECT / 'tools/prepare_subcellar_reference.py')
reference = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reference)


def png(image):
    stream = io.BytesIO()
    image.save(stream, format='PNG', optimize=True)
    return stream.getvalue()


def sha(data):
    return hashlib.sha256(data).hexdigest()


class SubcellarReferenceTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        folder = self.root / 'house-plan/_spatial-reference'
        folder.mkdir(parents=True)
        crop = (8, 4, 56, 44)
        images = []
        for i, color in enumerate(['red', 'blue']):
            image = Image.new('RGB', (64, 48), 'white')
            ImageDraw.Draw(image).rectangle((8, 4, 31, 23), fill=color)
            source = self.root / f'source{i}.pdf'
            image.save(source)
            images.append(PdfReader(source).pages[0].images[0].image.convert('RGB'))
        primary, piping = images
        self.outputs = {
            'base.png': png(primary.crop(crop)),
            'aligned.png': png(piping.crop(crop)),
            'source.png': png(piping),
        }
        common = {'page_number': 1, 'embedded_image_index': 0,
                  'embedded_dimensions_px': [64, 48]}
        base = {**common, 'source_pdf': 'source0.pdf',
                'source_pdf_sha256': sha((self.root / 'source0.pdf').read_bytes()),
                'native_crop_box_px': list(crop), 'editor_image': 'base.png',
                'coordinate_frame': {'dimensions_px': [48, 40], 'sha256': sha(self.outputs['base.png'])}}
        other = {**common, 'source_pdf': 'source1.pdf',
                 'source_pdf_sha256': sha((self.root / 'source1.pdf').read_bytes()),
                 'trace_to_upright_homography': [[1, 0, 8], [0, 1, 4], [0, 0, 1]],
                 'editor_image': 'aligned.png', 'editor_image_sha256': sha(self.outputs['aligned.png']),
                 'source_image': 'source.png', 'source_image_sha256': sha(self.outputs['source.png'])}
        for name, record in [('subcellar-editor-reference.json', base), ('subcellar-piping-reference.json', other)]:
            (folder / name).write_text(json.dumps(record), encoding='utf-8')

    def test_crop_and_comparison_share_frame_without_rotation(self):
        reference.rebuild(self.root)
        for name, expected in self.outputs.items():
            self.assertEqual((self.root / name).read_bytes(), expected)
        with Image.open(self.root / 'base.png') as image:
            self.assertEqual(image.size, (48, 40))
            self.assertGreater(image.getpixel((8, 8))[0], 240)
            self.assertLess(image.getpixel((8, 8))[2], 15)
        with Image.open(self.root / 'aligned.png') as image:
            self.assertGreater(image.getpixel((8, 8))[2], 240)
        reference.rebuild(self.root)
        self.assertEqual((self.root / 'base.png').read_bytes(), self.outputs['base.png'])

    def test_source_mismatch_leaves_every_existing_output_untouched(self):
        reference.rebuild(self.root)
        source = self.root / 'source1.pdf'
        source.write_bytes(source.read_bytes() + b'changed source')
        with self.assertRaisesRegex(ValueError, 'Source PDF hash mismatch'):
            reference.rebuild(self.root)
        for name, expected in self.outputs.items():
            self.assertEqual((self.root / name).read_bytes(), expected)

    def test_existing_changed_frame_is_never_overwritten(self):
        reference.rebuild(self.root)
        (self.root / 'base.png').write_bytes(b'changed annotation frame')
        with self.assertRaisesRegex(ValueError, 'Existing annotation frame changed'):
            reference.rebuild(self.root)
        self.assertEqual((self.root / 'base.png').read_bytes(), b'changed annotation frame')
        self.assertEqual((self.root / 'aligned.png').read_bytes(), self.outputs['aligned.png'])


if __name__ == '__main__':
    unittest.main()
