import json
import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / 'tools'))

import prepare_cellar_2019_plan as plan  # noqa: E402


class Cellar2019PlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.layout = json.loads(plan.LAYOUT.read_text(encoding='utf-8'))

    def test_geometry_stays_inside_the_recorded_interior(self):
        wide, deep = self.layout['interior_ft']
        ids = set()
        for group in ['rooms', 'partitions']:
            for item in self.layout[group]:
                self.assertNotIn(item['id'], ids)
                ids.add(item['id'])
                self.assertIn(item['confidence'], self.layout['confidence_levels'])
                self.assertGreaterEqual(len(item['polygon']), 4)
                for x, y in item['polygon']:
                    self.assertTrue(0 <= x <= wide and 0 <= y <= deep, item['id'])
        for item in self.layout['doors'] + self.layout['wall_art']:
            x1, y1, x2, y2 = item['at']
            self.assertTrue(x1 == x2 or y1 == y2, f"{item['id']} is not axis-aligned")
            self.assertTrue(0 <= min(x1, x2) and max(x1, x2) <= wide and 0 <= min(y1, y2) and max(y1, y2) <= deep)
        for item in self.layout['fixtures']:
            x1, y1, x2, y2 = item['rect']
            self.assertTrue(0 <= x1 < x2 <= wide and 0 <= y1 < y2 <= deep, item['id'])

    def test_unseen_rooms_cite_no_photograph_and_seen_rooms_cite_one(self):
        for room in self.layout['rooms']:
            if room['confidence'] == 'unseen':
                self.assertEqual(room['evidence'], [], room['id'])
            else:
                self.assertTrue(room['evidence'], room['id'])
            for image_id in room['evidence']:
                self.assertRegex(image_id, r'^EFTA\d{8}$')

    def test_aligned_layer_matches_the_saved_annotation_frame(self):
        floors = json.loads((PROJECT / 'house-plan/_spatial-reference/floors.json').read_text(encoding='utf-8'))
        cellar = next(floor for floor in floors['floors'] if floor['key'] == 'cellar')
        # The 2019 layout is the Cellar's room set and base plan; the detailed plan is an overlay.
        self.assertEqual(Path(cellar['room_layout']), plan.LAYOUT.relative_to(PROJECT))
        self.assertEqual(Path(cellar['trace_image']), plan.EDITOR_BASE.relative_to(PROJECT))
        self.assertEqual(cellar['extraction_image'], cellar['trace_image'])
        base = plan.render_editor_base(self.layout)
        self.assertEqual(list(base.size), [1600, 2800])
        layer = next(entry for entry in cellar['editor_layers'] if entry['id'] == 'layout-2019-detail')
        self.assertEqual(Path(layer['image']), plan.ALIGNED.relative_to(PROJECT))
        self.assertEqual(Path(layer['original_image']), plan.SHEET.relative_to(PROJECT))
        self.assertIn('not a survey', layer['note'])
        aligned = plan.render_aligned(self.layout)
        self.assertEqual(list(aligned.size), self.layout['trace_frame']['dimensions_px'])
        self.assertEqual(list(aligned.size), [1600, 2800])
        # The service stair must land on the stair drawn in the saved frame.
        frame = plan.Frame(self.layout['trace_frame']['origin_px'], self.layout['trace_frame']['px_per_ft'])
        stair = next(item for item in self.layout['fixtures'] if item['id'] == 'SERVICE-STAIR')['rect']
        x, y = frame.pt((stair[0] + stair[2]) / 2, (stair[1] + stair[3]) / 2)
        self.assertTrue(1211 <= x <= 1363 and 1142 <= y <= 1308, (x, y))

    def test_kitchen_fit_out_sits_in_the_kitchen_and_has_a_layer(self):
        from shapely.geometry import Polygon, box
        kitchen = Polygon(next(room for room in self.layout['rooms'] if room['id'] == 'KITCHEN')['polygon'])
        items = [item for item in self.layout['fixtures'] if 'kitchen_no' in item]
        numbers = {item['kitchen_no'] for item in items if item['kitchen_no']}
        self.assertEqual(numbers, set(range(1, 18)))  # items 1 to 17 of docs/cellar-kitchen-dimensions.md
        for item in items:
            self.assertIn(item['kind'], plan.KITCHEN_STYLE, item['id'])
            self.assertGreater(item['height_ft'], item.get('bottom_ft', 0), item['id'])
            footprint = box(*item['rect'])
            self.assertGreater(footprint.intersection(kitchen).area / footprint.area, 0.99, item['id'])
        floors = json.loads((PROJECT / 'house-plan/_spatial-reference/floors.json').read_text(encoding='utf-8'))
        cellar = next(floor for floor in floors['floors'] if floor['key'] == 'cellar')
        layer = next(entry for entry in cellar['editor_layers'] if entry['id'] == 'kitchen-2019')
        self.assertEqual(Path(layer['image']), plan.KITCHEN.relative_to(PROJECT))
        self.assertEqual(list(plan.render_kitchen(self.layout).size), [1600, 2800])
        # Kitchen items stay off the base plan, so its SHA-256 (pinned by saved objects) does not change.
        self.assertEqual(plan.render_editor_base(self.layout).tobytes(),
                         plan.Image.open(plan.EDITOR_BASE).convert('RGB').tobytes())


if __name__ == '__main__':
    unittest.main()
