"""Stage 5 checks for reveal fit, reusable handing and approved opening scope."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

from shapely import Polygon, box

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
from opening_fittings import build_fittings, fit_opening
from opening_geometry import footprint
from plan_calibration import read_json


class FittingTests(unittest.TestCase):
    def setUp(self):
        self.config = read_json(ROOT/"house-plan/_reconstruction/floor5-fittings.json")
        self.void = dict(kind="door",span_m=[[0.,0.],[2.,0.]],points_m=[[0.,0.],[2.,0.]],
                         void_m=[[0.,-.15],[2.,-.15],[2.,.15],[0.,.15]],
                         bottom_m=2.,top_m=4.2)
        self.mark = dict(door_leaves=2,hinge_side="left",swing_side="in")

    def test_double_leaf_opening_and_endpoint_order(self):
        result = fit_opening(self.void,self.mark,self.config["door"],.002,2.1)
        closed = [p for p in result["parts"] if p["state"]=="closed"]
        opened = [p for p in result["parts"] if p["state"]=="open"]
        self.assertEqual({p["component"] for p in closed},{"Leaf A","Leaf B"})
        self.assertEqual(len(opened),2)
        self.assertGreater(closed[1]["rings_m"][0][0][0]-closed[0]["rings_m"][0][1][0],0)
        for leaf in opened:
            self.assertGreater(footprint(leaf).bounds[3],.5)
            self.assertGreater(leaf["bottom_m"],2.1)
        reverse = dict(self.void,points_m=self.void["points_m"][::-1])
        flipped = fit_opening(reverse,dict(self.mark,door_leaves=1),self.config["door"],.002,2.1)
        leaf = next(p for p in flipped["parts"] if p["state"]=="open")
        self.assertLess(footprint(leaf).bounds[1],-.5)
        self.assertGreater(footprint(leaf).bounds[0],.8)

    def test_guard_invalid_frame_and_report_swing_collision(self):
        oversize = dict(self.config["door"],frame_depth_m=.5)
        with self.assertRaisesRegex(ValueError,"Reveal"):
            fit_opening(self.void,self.mark,oversize,.002,2.1)
        with self.assertRaisesRegex(ValueError,"handing"):
            fit_opening(self.void,dict(self.mark,swing_side=None),self.config["door"],.002,2.1)
        result = fit_opening(self.void,self.mark,self.config["door"],.002,2.1,box(0,.4,2,.75))
        self.assertFalse(result["sweep_clear"])

    def test_f5_fittings_bound_to_approved_voids(self):
        path = ROOT/".asset-work/floor5-calibration/calibration.json"
        if not path.exists():
            self.skipTest("Build the local review first")
        scene = read_json(path)
        before = deepcopy(scene["openings"])
        result = build_fittings(scene,self.config)
        self.assertEqual(json.loads(json.dumps(result)),scene["fittings"])
        self.assertEqual(scene["openings"],before)
        cuts = {p["id"]:p for p in before["records"] if p["status"]=="cut"}
        self.assertEqual({p["id"] for p in result["items"]},set(cuts))
        self.assertEqual(result["review"],[])
        self.assertEqual({i["label"] for i in result["items"] if i.get("leaf_count")==2},{"Door_02","Door_06"})
        door15=next(i for i in result["items"] if i["label"]=="Door_15")
        self.assertTrue(door15["sweep_clear"])
        self.assertEqual((door15["hinge_side"],door15["swing_side"]),("left","out"))
        for item in result["items"]:
            cut = cuts[item["id"]]
            void = Polygon(cut["void_m"]).buffer(1e-8)
            self.assertEqual(item["host_id"],cut["host_id"])
            self.assertEqual(item["evidence"],cut["evidence"])
            for p in item["parts"]:
                self.assertGreater(p["volume_m3"],0)
                self.assertLessEqual(cut["bottom_m"],p["bottom_m"])
                self.assertGreaterEqual(cut["top_m"],p["top_m"])
                if p["state"]!="open":
                    self.assertTrue(void.covers(footprint(p)))
            if item["kind"]=="window":
                self.assertEqual([p["role"] for p in item["parts"]].count("glass"),1)
            elif item["label"]=="Door_11":
                self.assertEqual((item["hinge_side"],item["swing_side"]),("left","out"))
                self.assertAlmostEqual(cut["width_m"],.888,places=3)
                self.assertAlmostEqual(item["frame_width_m"],.884,places=3)
                self.assertEqual(item["open_angle_deg"],90)
                self.assertTrue(item["sweep_clear"])
            elif item["label"]=="Door_18":
                self.assertEqual((item["hinge_side"],item["swing_side"]),("left","in"))
                self.assertEqual(item["open_angle_deg"],90)
                self.assertTrue(item["sweep_clear"])
                closed = next(footprint(p) for p in item["parts"] if p["state"]=="closed")
                opened = next(footprint(p) for p in item["parts"] if p["state"]=="open")
                self.assertGreater(opened.bounds[3] - closed.bounds[3],.7)
                self.assertLess(opened.centroid.x,closed.centroid.x)
