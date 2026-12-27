"""Check registered F6 samples against the coordinated Floor 5 geometry."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

import numpy as np
from shapely import Polygon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))

from inspect_calibration import build_scene
from inspect_floor6 import compare_features, floor6_reference
from plan_calibration import affine, project
from room_geometry import compose
from review_annotations import DEFAULT_DATABASE
import rooms


class Floor6AlignmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        database = ROOT/DEFAULT_DATABASE
        if not database.exists():
            raise unittest.SkipTest("Install the local Floor 5 annotation database first")
        cls.config = rooms.read_json(ROOT/"house-plan/_reconstruction/floor6-alignment.json")
        cls.f5 = build_scene(ROOT,rooms.read_json(ROOT/cls.config["floor5_pilot"]),database)
        cls.floor = next(f for f in rooms.config(ROOT)[1] if f["key"]=="floor6")
        _, cls.spaces, _ = floor6_reference(ROOT,cls.floor,cls.config)
        shared = affine(compose(cls.floor["floor_to_building"],cls.floor["source_to_floor"]))
        frames = cls.f5["frames"]
        cls.to_f5 = np.array(frames["drawing"]["trace_to_xy"]) @ np.array(frames["shared"]["xy_to_trace"]) @ shared

    def test_compares_registered_samples_to_coordinated_floor5(self):
        before = deepcopy(self.f5)
        rows, perimeter = compare_features(self.config,self.f5,self.spaces,self.to_f5)
        self.assertEqual(before,self.f5)
        features = {f["id"]:f for f in rows}
        self.assertEqual(set(features),{"stair","lift","terrace","court"})
        self.assertEqual(perimeter["label"],"Floor 5 exterior")
        # v2 frame (docs/v2-floorplan-rebase.md); before the rebase: stair .239/.827, lift .065/.888, court .270/.972.
        for key,offset,fraction in (("stair",.2037,.8288),("lift",.1101,.8975),("court",.2791,.9605)):
            with self.subTest(feature=key):
                row = features[key]
                self.assertAlmostEqual(row["offset_m"],offset,places=3)
                self.assertAlmostEqual(row["overlap_fraction"],fraction,places=3)
                fitted = next(p for p in row["polygons"] if p["role"]=="lower")
                guide = next(f["guides"][0] for f in self.f5["circulation"]["features"]
                             if f["id"]==row["floor5_feature"])
                restored = Polygon([project(self.to_f5,p) for p in fitted["points"]])
                self.assertLess(restored.symmetric_difference(Polygon(guide["xy_m"])).area,1e-8)
        terrace = features["terrace"]
        self.assertAlmostEqual(terrace["setback_m"],2.31,places=2)
        self.assertAlmostEqual(terrace["terrace_front_offset_m"],.32,places=2)
        self.assertAlmostEqual(terrace["overlap_fraction"],1.)

    def test_samples_require_the_reviewed_reference_and_valid_geometry(self):
        with self.assertRaisesRegex(ValueError,"registered editor frame"):
            floor6_reference(ROOT,dict(self.floor,floor_id="different"),self.config)
        changed = deepcopy(self.config)
        changed["features"][0]["trace_px"] = [[0,0],[5,5],[0,5],[5,0]]
        with self.assertRaisesRegex(ValueError,"Invalid Floor 6 plan sample"):
            compare_features(changed,self.f5,self.spaces,self.to_f5)
