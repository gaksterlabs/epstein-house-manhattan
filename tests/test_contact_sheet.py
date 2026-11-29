"""Synthetic contact-sheet checks; no reference images or network required."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

from PIL import Image
from pypdf import PdfReader

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from asset_pipeline import AssetError
from build_efta_contact_sheet import build


class ContactSheetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.catalog = self.root / 'catalog.json'
        self.output = self.root / 'output/contact-sheet.pdf'

    def tearDown(self):
        self.tmp.cleanup()

    def write_catalog(self, folders):
        self.catalog.write_text(json.dumps({'schema_version': 1, 'snapshot_date': '2026-11-29',
                                            'folders': folders}), encoding='utf-8')

    def image(self, relative, size=(80, 50)):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.new('RGBA', size, (30, 90, 150, 160)).save(path)

    def test_searchable_captions_folder_bookmarks_and_pdf_listing(self):
        a = 'EFTA00001114-000-W-to-X.png'
        b = 'EFTA00001210-000-HH-look-to-II.png'
        self.write_catalog({'4th/Corridors': [a], '6th/Corridors': [b, 'EFTA00000777.pdf']})
        self.image('4th/Corridors/' + a)
        self.image('6th/Corridors/' + b, (40, 90))
        result = build(self.catalog, self.root, self.output)
        reader = PdfReader(self.output)
        self.assertEqual((result['images'], result['missing'], len(reader.pages)), (2, 0, 4))
        text = ''.join(p.extract_text() for p in reader.pages)
        self.assertIn(a, text)
        self.assertIn(b, text)
        self.assertIn('6th/Corridors/EFTA00000777.pdf', text)
        self.assertEqual([item.title for item in reader.outline], ['4th/Corridors/', '6th/Corridors/'])
        self.assertEqual(len(reader.pages[1]['/Annots']), 2)

    def test_missing_images_fail_without_creating_output(self):
        self.write_catalog({'Outside': ['EFTA00000001-000.png']})
        with self.assertRaises(FileNotFoundError):
            build(self.catalog, self.root, self.output)
        self.assertFalse(self.output.exists())

    def test_partial_sheet_reports_and_labels_missing_image(self):
        self.write_catalog({'Outside': ['EFTA00000001-000.png']})
        result = build(self.catalog, self.root, self.output, allow_missing=True)
        self.assertEqual(result['missing'], 1)
        self.assertIn('Not fetched', PdfReader(self.output).pages[2].extract_text())

    def test_folder_overflows_to_second_sheet_without_dropping_names(self):
        names = [f'EFTA{i:08d}-000.png' for i in range(1, 14)]
        self.write_catalog({'Outside': names})
        result = build(self.catalog, self.root, self.output, allow_missing=True)
        reader = PdfReader(self.output)
        self.assertEqual(result['pages'], 4)
        self.assertIn(names[11], reader.pages[2].extract_text())
        self.assertIn(names[12], reader.pages[3].extract_text())

    def test_existing_output_is_preserved(self):
        self.write_catalog({'Outside': ['EFTA00000001-000.png']})
        self.output.parent.mkdir()
        self.output.write_bytes(b'original')
        with self.assertRaises(FileExistsError):
            build(self.catalog, self.root, self.output, allow_missing=True)
        self.assertEqual(self.output.read_bytes(), b'original')

    def test_unsafe_catalogue_folder_is_rejected(self):
        self.write_catalog({'../outside': ['EFTA00000001-000.png']})
        with self.assertRaises(AssetError):
            build(self.catalog, self.root, self.output, allow_missing=True)
        self.assertFalse(self.output.exists())


if __name__ == '__main__':
    unittest.main()
