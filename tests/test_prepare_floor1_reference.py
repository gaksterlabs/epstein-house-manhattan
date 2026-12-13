"""F1 reference registration and supported source-image rotation."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw


PROJECT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    'prepare_floor1_reference', PROJECT / 'tools/prepare_floor1_reference.py')
reference = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reference)


class Floor1ReferenceTest(unittest.TestCase):
    def test_restored_reference_matches_previous_registered_image(self):
        record = json.loads(reference.RECORD.read_text(encoding='utf-8'))
        self.assertEqual(record['source_pdf'], 'docs/_other-floorplans/F1--EFTA00171107-652.pdf')
        self.assertEqual(record['rotation_clockwise_deg'], 90)
        self.assertEqual(record['coordinate_frame']['dimensions_px'], [1344, 2400])
        self.assertEqual(record['editor_image_sha256'], 'aa5523996ddd8fcb1acddaa4abcfc0fe09996da7ffabbce9bc36d9b90d72c5ed')
        self.assertEqual(hashlib.sha256((PROJECT / record['editor_image']).read_bytes()).hexdigest(), record['editor_image_sha256'])

    def test_opposite_facing_scan_preserves_frame_and_landmark_positions(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = Image.new('RGB', (64, 96), 'white')
            draw = ImageDraw.Draw(source)
            draw.rectangle((0, 0, 31, 47), fill='red')
            draw.rectangle((32, 48, 63, 95), fill='blue')
            source.save(root / 'source.pdf')
            Image.new('RGB', (64, 96), 'white').save(root / 'trace.png')
            trace_bytes = (root / 'trace.png').read_bytes()
            record = {
                'source_pdf': 'source.pdf',
                'source_pdf_sha256': hashlib.sha256((root / 'source.pdf').read_bytes()).hexdigest(),
                'coordinate_frame': {
                    'trace_image': 'trace.png',
                    'trace_sha256': hashlib.sha256(trace_bytes).hexdigest(),
                    'dimensions_px': [64, 96],
                },
                'page_number': 1, 'embedded_image_index': 0,
                'embedded_dimensions_px': [64, 96], 'rotation_clockwise_deg': 180,
                'trace_to_upright_homography': [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
                'editor_image': 'editor.png',
            }
            record_path = root / 'record.json'
            record_path.write_text(json.dumps(record), encoding='utf-8')
            with patch.object(reference, 'ROOT', root), patch.object(reference, 'RECORD', record_path):
                reference.rebuild()
            with Image.open(root / 'editor.png') as result:
                self.assertEqual(result.size, (64, 96))
                self.assertGreater(result.getpixel((16, 24))[2], 240, 'blue front landmark rotates to the rear')
                self.assertGreater(result.getpixel((48, 72))[0], 240, 'red rear landmark rotates to the front')
                self.assertLess(result.getpixel((16, 24))[0], 15)
                self.assertLess(result.getpixel((48, 72))[2], 15)
            self.assertEqual((root / 'trace.png').read_bytes(), trace_bytes)


if __name__ == '__main__':
    unittest.main()
