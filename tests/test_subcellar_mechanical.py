"""Placement of the traced Subcellar mechanical layer in building metres."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from subcellar_mechanical import TRACE, building_layer, convert


class SubcellarMechanicalTests(unittest.TestCase):
    def trace(self):
        return {'title': 'T', 'note': 'N', 'px_per_ft': 10, 'origin_px': [0, 0], 'extent_px': [0, 0, 100, 100],
                'editor_crop_origin_px': [10, 20], 'frame_offset_px': {'D': [0, 0], 'P': [-5, 0]},
                'ceiling_ft': 10, 'walls_px': [[0, 0], [100, 0], [100, 100]],
                'systems': {'duct': {'label': 'Ducts', 'color': '#888'}, 'chw': {'label': 'CHW', 'color': '#08f'},
                            'equip': {'label': 'Equipment', 'color': '#555'}},
                'equipment': [{'id': 'AC', 'box': [10, 20, 30, 40], 'h': 6}, {'id': 'Silencer', 'diamond': [50, 50, 10], 'h': 2, 'z': 9}],
                'tanks': [{'id': 'ET', 'frame': 'P', 'c': [25, 30], 'r': 5, 'h': 4}],
                'ducts': [{'id': '24x12', 'size': [24, 12], 'z': 8, 'pts': [[10, 20], [110, 20], [110, 20, 12]]}],
                'pipes': [{'id': '4 in CHS', 'sys': 'chw', 'dia': 4, 'z': 7, 'pts': [[15, 20], [15, 120]]}]}

    def test_layer_uses_the_study_transform_frames_and_ceiling_cap(self):
        layer = building_layer(self.trace(), [0, -.02, -.02, 0, 17, 31], 3.0)
        duct, pipe = layer['ducts'][0], layer['pipes'][0]
        self.assertEqual(duct['pts'][0], [17.0, 31.0, 2.438])
        self.assertEqual(duct['pts'][1], [17.0, 29.0, 2.438])
        self.assertEqual(duct['pts'][2][2], 3.0)  # A riser stops at the preview ceiling.
        self.assertEqual((duct['w_m'], duct['h_m']), (.61, .305))
        self.assertEqual(pipe['pts'][0][:2], [17.0, 31.0])  # The piping sheet is shifted onto the duct sheet.
        self.assertEqual(pipe['d_m'], .102)
        self.assertEqual(layer['metres_per_source_px'], .02)
        box, silencer, tank = layer['solids']
        self.assertEqual(box['polygons'][0]['e'][2], [16.6, 30.6])
        self.assertEqual((box['bottom_m'], box['top_m']), (0, 1.829))
        self.assertEqual(silencer['top_m'], 3.0)
        self.assertEqual(len(tank['polygons'][0]['e']), 20)
        self.assertEqual(len({s['id'] for s in layer['solids']} | {duct['id'], pipe['id']}), 5)

    def test_saved_trace_converts_for_both_viewers(self):
        trace = json.loads((ROOT / TRACE).read_text(encoding='utf-8'))
        layer = building_layer(trace, [0, -.022359154929577466, -.022359154929577466, 0, 17.22699606996284, 31.13837793474], 3.0)
        standalone = convert(trace)
        self.assertEqual(layer['counts'], {'ducts': len(trace['ducts']), 'pipes': len(trace['pipes']),
                                           'equipment': len(trace['equipment']) + len(trace['tanks'])})
        self.assertEqual(len(standalone['ducts']), len(trace['ducts']))
        for run in [*layer['ducts'], *layer['pipes']]:
            self.assertIn(run['sys'], trace['systems'])
            self.assertTrue(all(0 <= p[2] <= 3.0 for p in run['pts']))


    def test_v2_warp_places_the_plant_inside_the_footprint(self):
        # The trace stays in the old M-101 editor frame; the v2 rebase warp carries it
        # onto the upright Subcellar plan, so the plant spans the house, not one corner.
        trace = json.loads((ROOT / TRACE).read_text(encoding='utf-8'))
        config = json.loads((ROOT / 'house-plan/_reconstruction/building.json').read_text(encoding='utf-8'))
        warp = json.loads((ROOT / config['subcellar_mechanical']['warp']).read_text(encoding='utf-8'))['forward']
        # v2 frame to building metres: 24 px per ft, footprint left 199.5 px, street 2603.5 px.
        ft = .3048 / 24
        matrix = [ft, 0, 0, -ft, -199.5 * ft, 2603.5 * ft]
        layer = building_layer(trace, matrix, 3.0, warp)
        xs = [p[0] for run in layer['ducts'] + layer['pipes'] for p in run['pts']]
        ys = [p[1] for run in layer['ducts'] + layer['pipes'] for p in run['pts']]
        self.assertGreater(min(xs), -1.0)
        self.assertLess(max(xs), 16.3)
        self.assertGreater(max(xs) - min(xs), 10.0)
        self.assertGreater(max(ys) - min(ys), 20.0)

if __name__ == '__main__':
    unittest.main()
