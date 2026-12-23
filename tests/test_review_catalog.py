"""Portable catalog behavior with synthetic saved records and image assets."""
import base64
from copy import deepcopy
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from review_catalog import render_auction_catalog, render_catalog, room_label, catalog_image


class CatalogParser(HTMLParser):
    def __init__(self, table_id='object-catalog'):
        super().__init__()
        self.table_id = table_id
        self.rows, self.in_objects, self.in_cell, self.script = [], False, False, None
        self.headers, self.in_header = [], False
        self.assets, self.links = '', []
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'table':
            self.in_objects = attrs.get('id') == self.table_id
        if tag == 'tr' and self.in_objects:
            self.rows.append([])
        if tag == 'td' and self.in_objects:
            self.in_cell = True
            self.rows[-1].append('')
        if tag == 'th' and self.in_objects:
            self.in_header = True
            self.headers.append('')
        if tag == 'a' and self.in_cell:
            self.links.append(attrs['href'])
        if tag == 'script':
            self.script = attrs.get('id', '')
            self.scripts.append(attrs)

    def handle_endtag(self, tag):
        if tag == 'table': self.in_objects = False
        if tag == 'td': self.in_cell = False
        if tag == 'th': self.in_header = False
        if tag == 'script': self.script = None

    def handle_data(self, value):
        if self.in_objects and self.in_cell: self.rows[-1][-1] += value
        if self.in_header: self.headers[-1] += value
        if self.script == 'catalog-assets': self.assets += value


class ReviewCatalogTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        stream = io.BytesIO()
        Image.new('RGB', (17, 23), '#246789').save(stream, format='PNG')
        self.image = stream.getvalue()
        (self.root / 'photo.png').write_bytes(self.image)
        self.floors = [{'key': 'floor1', 'floor_id': 'F1', 'trace_sha256': 'frame', 'entities': [
            {'entity_id': 'F1-A-01', 'logical_room_id': 'F1-A', 'entity_type': 'physical_space',
             'geometry_px': {'type': 'Polygon', 'coordinates': [[[0, 0], [100, 0], [100, 100], [0, 100], [0, 0]]]}}]}]
        self.names = {'names': {'F1-A': {'name': 'Library'}}}
        self.photos = {'photographs': [{'image_id': 'EFTA00000002-000', 'source_path': 'photo.png'}]}
        self.editor = {'furnishings': [], 'cameras': [], 'markups': [], 'history': [],
                       'reference_images': {'a' * 64: {'image_base64': base64.b64encode(self.image).decode(), 'media_type': 'image/png'}}}
        self.coverings = {'assets': {}, 'assignments': {}, 'areas': {}}

    def record(self, number, **updates):
        data = {'object_id': f'Object_{number:04d}', 'floor_key': 'floor1', 'frame': {'trace_sha256': 'frame'},
                'label': 'Chair', 'notes': 'Two lines\nOwner note', 'points_px': [[10, 10], [20, 10], [20, 20], [10, 20]],
                'reference_image_id': 'a' * 64, 'photo_ids': ['EFTA00000002-000']}
        data.update(updates)
        return {'annotation_id': f'OBJ-{number}', 'deleted': False, 'data': data}

    def render(self):
        text = render_catalog(self.root, self.editor, self.floors, self.coverings, self.names,
                              self.photos, lambda name: self.root / name).decode()
        parser = CatalogParser()
        parser.feed(text)
        return text, parser

    def test_numeric_identity_order_saved_rows_and_offline_original_images(self):
        self.editor['furnishings'] = [self.record(10000), self.record(10), self.record(2), {**self.record(3), 'deleted': True}]
        before = deepcopy(self.editor)
        text, parser = self.render()
        rows = [r for r in parser.rows if r]
        self.assertEqual([r[0] for r in rows], ['Object_0002', 'Object_0010', 'Object_10000'])
        self.assertEqual(rows[0][3], 'F1-A · Library')
        self.assertEqual(rows[0][5], 'Two lines\nOwner note')
        assets = json.loads(parser.assets)
        self.assertEqual(len(assets), 2, 'shared original images embedded once per asset key')
        for data_uri in assets.values():
            self.assertEqual(base64.b64decode(data_uri.split(',')[1]), self.image)
        self.assertNotIn('src="http', text)
        self.assertNotIn('src="/api', text)
        self.assertEqual(self.editor, before, 'render is read-only')

    def test_missing_images_deleted_rows_and_other_saved_records(self):
        self.editor['furnishings'] = [self.record(1, reference_image_id='missing', photo_ids=['unknown'])]
        self.editor['cameras'] = [{'annotation_id': 'EFTA00000002-000', 'deleted': False,
                                  'data': {'floor_key': 'floor1', 'notes': 'Camera evidence'}}]
        self.editor['markups'] = [{'annotation_id': 'MARK-1', 'deleted': False,
                                  'data': {'floor_key': 'floor1', 'text': 'Markup evidence'}}]
        self.editor['history'] = [{**self.record(4), 'operation': 'delete'}]
        self.coverings = {'assets': {'sample': {'path': 'sample.png', 'media_type': 'image/png'}},
                          'assignments': {'F1-A-01': {'asset_id': 'sample'}}, 'areas': {}}
        text, _ = self.render()
        for expected in ['Export warnings', 'Image unavailable: Object_0001 reference', 'Image unavailable: unknown',
                         'Image unavailable: F1-A-01 sample', 'Camera evidence', 'Markup evidence', 'Object_0004', 'Room names']:
            self.assertIn(expected, text)

    def test_authored_html_and_script_delimiters_are_inert(self):
        hostile = '</script><script>alert(1)</script><img src=x onerror=alert(2)> @@ASSETS@@'
        self.editor['furnishings'] = [self.record(1, label=hostile, notes=hostile)]
        # Also exercise the JSON script payload independently of validated photo IDs.
        self.photos['photographs'][0]['image_id'] = hostile
        self.editor['furnishings'][0]['data']['photo_ids'] = [hostile]
        text, parser = self.render()
        self.assertEqual(len(parser.scripts), 2)
        self.assertNotIn('<script>alert(1)', text)
        self.assertIn(hostile, [r for r in parser.rows if r][0][1])
        self.assertIn('photo:' + hostile, json.loads(parser.assets))

    def test_room_estimation_respects_holes_and_changed_frames(self):
        data = self.record(1)['data']
        self.assertEqual(room_label(data, self.floors[0], self.names['names']), 'F1-A · Library')
        self.floors[0]['entities'][0]['geometry_px']['coordinates'].append([[5, 5], [30, 5], [30, 30], [5, 30], [5, 5]])
        self.assertEqual(room_label(data, self.floors[0], self.names['names']), 'Outside mapped rooms')
        data['frame']['trace_sha256'] = 'changed'
        self.assertEqual(room_label(data, self.floors[0], {}), 'Reference changed — room unresolved')

    def test_empty_catalog(self):
        text, parser = self.render()
        self.assertIn('0 objects', text)
        self.assertIn('No saved items.', text)
        self.assertEqual(parser.rows, [])

    def test_auction_catalog_filters_sorts_and_embeds_matching_objects(self):
        floors = [{'key': 'subcellar', 'floor_id': 'SUBCELLAR', 'trace_sha256': 'frame'}, *self.floors]
        floors[1]['entities'].append({
            'entity_id': 'F1-B-01', 'logical_room_id': 'F1-B', 'entity_type': 'physical_space',
            'geometry_px': {'type': 'Polygon', 'coordinates': [[[100, 0], [150, 0], [150, 50], [100, 50], [100, 0]]]},
        })
        records = [
            self.record(1, auction_ref='#lot-1', points_px=[[105, 10], [115, 10], [115, 20], [105, 20]]),
            self.record(2, auction_ref='#lot-10'),
            self.record(9, auction_ref='#lot-2', label='Chair <set>', notes='Two lines\nA & B',
                        photo_ids=['EFTA00000010-000', 'EFTA00000002-000', 'efta00000002-001', 'other']),
            self.record(4, auction_ref='#lot-20', floor_key='subcellar', reference_image_id=None),
            self.record(5, auction_ref='  ', label='Blank reference', reference_image_id='b' * 64),
            self.record(6, label='No auction reference', reference_image_id='c' * 64),
            {**self.record(7, auction_ref='#lot-3', label='Deleted item', reference_image_id='d' * 64),
             'deleted': True},
        ]
        before = deepcopy(records)
        loaded = []

        def reference_image(image_id):
            loaded.append(image_id)
            return self.image, 'image/png'

        text = render_auction_catalog(records, floors, self.names['names'], reference_image).decode()
        parser = CatalogParser('auction-catalog')
        parser.feed(text)
        self.assertEqual(parser.headers,
                         ['Floor', 'Room', 'Auction Ref', 'Object Name', 'Object Notes', 'Object ID', 'EFTA', 'Object Image'])
        rows = [row for row in parser.rows if row]
        self.assertEqual([row[:3] for row in rows], [
            ['SUBCELLAR', 'Outside mapped rooms', '#lot-20'],
            ['F1', 'F1-A · Library', '#lot-2'],
            ['F1', 'F1-A · Library', '#lot-10'],
            ['F1', 'F1-B', '#lot-1'],
        ])
        self.assertEqual(rows[1][3:], ['Chair <set>', 'Two lines\nA & B', 'Object_0009', '2; 10', 'Object_0009 reference'])
        self.assertIn('No reference image.', rows[0][7])
        self.assertIn('Chair &lt;set&gt;', text)
        self.assertNotIn('<section id="cameras">', text)
        for excluded in ['Blank reference', 'No auction reference', 'Deleted item']:
            self.assertNotIn(excluded, text)
        key = 'reference:' + 'a' * 64
        self.assertEqual(loaded, ['a' * 64])
        assets = json.loads(parser.assets)
        self.assertEqual(list(assets), [key])
        self.assertEqual(base64.b64decode(assets[key].split(',')[1]), self.image)
        self.assertEqual(records, before)

    def test_auction_catalog_without_matching_objects(self):
        html = render_auction_catalog([self.record(1)], self.floors, self.names['names'],
                                      lambda _: self.fail('An excluded image was loaded')).decode()
        parser = CatalogParser('auction-catalog')
        parser.feed(html)
        self.assertEqual(len(parser.headers), 8)
        self.assertFalse(any(parser.rows))
        self.assertIn('No saved objects have an auction reference.', html)

    def test_auction_catalog_links_https_urls_in_table_cells(self):
        ref = 'https://auctions.example.test/lot/15?view=full&image=2'
        source = 'HTTPS://example.test/catalog/(pair)#lot'
        notes = f'Source ({source}).\nSee https://example.test/archive, <b>row 2</b>.\nhttp://example.test/plain'
        record = self.record(1, auction_ref=ref, notes=notes, reference_image_id=None)
        text = render_auction_catalog([record], self.floors, self.names['names'], None).decode()
        parser = CatalogParser('auction-catalog')
        parser.feed(text)
        self.assertEqual(parser.links, [ref, source, 'https://example.test/archive'])
        self.assertEqual(parser.rows[1][2:5], [ref, 'Chair', notes])
        self.assertIn('view=full&amp;image=2', text)
        self.assertIn('&lt;b&gt;row 2&lt;/b&gt;', text)

    def test_large_images_are_bounded_and_original_bytes_untouched(self):
        stream = io.BytesIO()
        Image.effect_noise((2400, 1800), 80).convert('RGB').save(stream, 'PNG')
        original = stream.getvalue()
        copy, media = catalog_image(original, 'image/png')
        self.assertEqual(media, 'image/jpeg')
        self.assertLess(len(copy), len(original))
        with Image.open(io.BytesIO(copy)) as image:
            self.assertEqual(image.size, (1600, 1200))
        with Image.open(io.BytesIO(original)) as image:
            self.assertEqual(image.size, (2400, 1800))


if __name__ == '__main__':
    unittest.main()
