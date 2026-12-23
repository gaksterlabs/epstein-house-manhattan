"""Verify that fifth-floor circulation checks retain the approved geometry."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

from shapely import Polygon, union_all

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from plan_circulation import build_circulation
from opening_geometry import footprint
from rooms import read_json
from test_plan_openings import check_mesh


class CirculationTests(unittest.TestCase):
    def test_fifth_floor_alignment_review(self):
        path = ROOT/".asset-work/floor5-calibration/calibration.json"
        if not path.exists():
            self.skipTest("Build the local review first")
        scene = read_json(path)
        config = read_json(ROOT/"house-plan/_reconstruction/floor5-circulation.json")
        baseline = deepcopy(scene)
        result = build_circulation(ROOT,scene,config)
        self.assertEqual(scene,baseline)
        self.assertEqual(json.loads(json.dumps(result)),scene["circulation"])
        features = {r["id"]:r for r in result["features"]}
        stair = features["F5-SERVICE-ROUTE"]
        lift = features["F5-LIFT-SHAFT"]
        for candidate in (stair,lift):
            self.assertAlmostEqual(candidate["area_m2"],candidate["slab_overlap_m2"])
            self.assertEqual(candidate["wall_overlap_m2"],0.)
            self.assertGreater(candidate["original_wall_overlap_m2"],.1)
            self.assertAlmostEqual(candidate["slab_overlap_m3"],candidate["area_m2"]*scene["slab"]["thickness_m"])
        slab = scene["slab"]
        cut = result["slab_with_openings"]
        check_mesh(self,cut)
        self.assertEqual(len(cut["rings_m"]),3)
        self.assertAlmostEqual(slab["volume_m3"]-cut["volume_m3"],stair["slab_overlap_m3"]+lift["slab_overlap_m3"])
        walls = union_all([footprint(s) for group in scene["openings"]["walls"].values() for s in group])
        for ring in cut["rings_m"][1:]:
            self.assertLess(walls.intersection(Polygon(ring)).area,1e-8)
        landing = features["F5-SERVICE-LANDING"]
        self.assertEqual(landing["wall_overlap_m2"],0.)
        self.assertLess(Polygon(landing["guides"][0]["xy_m"]).difference(footprint(cut)).area,1e-8)
        self.assertGreater(stair["study_outside_sample_m2"],2.)
        self.assertTrue(all(r["centroid_offset_m"]>.3 for r in stair["adjacent"]))
        self.assertTrue(all(r["centroid_offset_m"]<1e-6 for r in lift["adjacent"]))
        threshold = features["F5-LIFT-THRESHOLD"]
        self.assertAlmostEqual(threshold["span_m"],1.166,places=3)
        self.assertEqual(threshold["wall_overlap_m"],0.)
        self.assertGreater(threshold["passage_offset_m"],2.)
        self.assertEqual(sum(f.get("flue_count",0) for f in features.values()),3)
        for flue in (f for f in features.values() if f.get("flue_count")):
            self.assertAlmostEqual(flue["area_m2"],flue["slab_overlap_m2"])
            for guide in flue["guides"]:
                self.assertTrue(footprint(cut).covers(Polygon(guide["xy_m"])))
        lower, upper = result["connections"]
        self.assertAlmostEqual(lower["rise_m"],3.8481)
        self.assertAlmostEqual(upper["rise_m"],3.508375)
        self.assertEqual([lower["risers"],upper["risers"]],[[12,12],[11,11]])
        with self.assertRaisesRegex(ValueError,"registered sheet"):
            build_circulation(ROOT,scene,dict(config,image_sha256="different"))
