"""Stage 0 invariants and checks against saved F5 sources."""
from copy import deepcopy
import json
import math
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
import plan_calibration as cal
from rooms import read_json

HP = ROOT/"house-plan"
PILOT = read_json(HP/"_reconstruction/floor5-calibration.json")
FLOOR = next(f for f in cal.rooms.config(ROOT)[1] if f["key"] == PILOT["floor_key"])
DATABASE = HP/"_review-data/annotations.sqlite3"


class PlanCalibrationTests(unittest.TestCase):
    def test_grid_is_recovered_from_svg_not_input_measurements(self):
        shared = cal.affine(cal.compose(FLOOR["floor_to_building"], FLOOR["source_to_floor"]))
        pilot = dict(PILOT, reference_m={})
        grid = cal.grid_check(pilot, FLOOR, shared)
        for key, value in dict(width=15.24, main_depth=28.194, floor_depth=26.3652, setback=1.8288).items():
            self.assertAlmostEqual(grid[key], value)
        shared[0, 2] += .1
        with self.assertRaisesRegex(ValueError, "origin"):
            cal.grid_check(pilot, FLOOR, shared)

    def test_sheet_is_independent_of_checks_and_targets(self):
        fit, report = cal.registration(PILOT)
        self.assertEqual((report["controls"], len(report["checks"])), (25, 14))
        # v2 frame: the warped trace side fits the sheet homography less well (was 3.0974 px RMS, max 7.24 px).
        self.assertAlmostEqual(report["check_rms_px"], 3.4470, places=4)
        self.assertLess(max(c["error_px"] for c in report["checks"]), 10.1)
        pilot = deepcopy(PILOT)
        pilot["check_pairs"][0][2] += 50
        altered, worse = cal.registration(pilot)
        np.testing.assert_array_equal(fit, altered)
        self.assertGreater(worse["check_rms_px"], 10)
        pilot["check_pairs"][0] = pilot["control_pairs"][0]
        with self.assertRaisesRegex(ValueError, "Independent"):
            cal.registration(pilot)

    def test_sheet_dimensions_and_landmarks(self):
        sheet, spans = cal.drawing(PILOT)
        self.assertAlmostEqual(spans[2][3], 24.7396)
        self.assertAlmostEqual(spans[3][3], 2.1844)
        self.assertLess(abs(math.dist(*(cal.project(sheet, p) for p in spans[2][1:3]))-24.7396), .005)
        # A-106 reads rear to left, street to right, across towards top.
        centre = cal.project(sheet, [1494, 1105])
        self.assertGreater(cal.project(sheet, [1494, 500])[0], centre[0])
        self.assertGreater(cal.project(sheet, [700, 1105])[1], centre[1])
        pilot = deepcopy(PILOT)
        pilot["drawing_inches"]["front_offset"] += 1
        with self.assertRaisesRegex(ValueError, "chain"):
            cal.drawing(pilot)

    def test_reject_bad_transforms_and_elevation(self):
        for m in (np.eye(3), np.diag([-1., -1., 1.]), np.array([[1,0,0],[0,-1,0],[-1,0,1]])):
            with self.assertRaises(ValueError):
                cal.validate(m, [100, 200])
        with self.assertRaises(ValueError):
            cal.project(np.zeros((3, 3)), [10,20])
        schedule = read_json(HP/"_room-evidence/level-elevations.json")
        schedule["datum"]["ground_elevation_inches"] = 0
        with self.assertRaisesRegex(ValueError, "elevation"):
            cal.elevation(schedule, "fifth", "ground")

    def test_scope_identifiers_and_stale_frame(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp)/"saved.sqlite3"
            frame = dict(trace_sha256="expected", dimensions_px=[90,80], floor_key="floor5",
                         floor_id="F5", coordinate_frame="native_trace_pixels")
            payload = json.dumps(dict(frame=frame, shape_type="wall_polygon", confidence="possible",
                                      label="Partition", points_px=[[0,0],[1,0],[0,1]], photo_ids=["evidence"]))
            with sqlite3.connect(db) as cx:
                cx.executescript("""
                    CREATE TABLE object_ids(annotation_id,sequence);
                    CREATE TABLE annotations(annotation_id,kind,revision,payload,floor_key,deleted);
                    INSERT INTO object_ids VALUES('OBJ-id',15);
                    INSERT INTO annotations VALUES('gone','furnishing',3,'invalid','floor5',1);
                    INSERT INTO annotations VALUES('foreign','furnishing',1,'invalid','other',0);
                """)
                cx.execute("INSERT INTO annotations VALUES('OBJ-id','furnishing',2,?,'floor5',0)", (payload,))
            cx.close()
            before = db.read_bytes()
            obj, = cal.saved_objects(db, FLOOR, [90,80], "expected")
            self.assertEqual((obj["id"],obj["object_id"],obj["layer"]), ("OBJ-id","Object_0015","walls"))
            self.assertEqual(obj["evidence"], ["evidence"])
            with self.assertRaisesRegex(ValueError, "Stale"):
                list(cal.saved_objects(db, FLOOR, [90,80], "changed"))
            self.assertEqual(db.read_bytes(), before)

    @unittest.skipUnless(DATABASE.is_file() and (HP/"_blueprints/EFTA00258225.png").is_file(),
                         "Needs local F5 sources and saved annotations")
    def test_live_capture_roundtrip_and_no_generated_solids(self):
        data = cal.capture(ROOT, PILOT, DATABASE)
        self.assertEqual(data["elevation"]["z_m"], 19.9898)
        self.assertEqual(data["elevation"]["source"], "EFTA00258229")
        self.assertEqual(data["size"], [1600,2800])
        self.assertTrue(any(r["kind"]=="region · corrected" for r in data["records"]))
        self.assertEqual(len({r["id"] for r in data["records"]}), len(data["records"]))
        self.assertTrue(all(r["layer"] in {"rooms","walls","openings","objects","cameras"} for r in data["records"]))
        shared, drawing = data["frames"]["shared"], data["frames"]["drawing"]
        self.assertAlmostEqual(shared["distances"][2]["measured_m"], 26.346, places=3)  # was 26.484; printed 26.365
        self.assertAlmostEqual(drawing["distances"][2]["measured_m"], 24.742, places=3)
        for frame in (shared, drawing):
            for r in data["records"]:
                for path in r["paths"]:
                    for px in path:
                        xy = cal.project(frame["trace_to_xy"], px)
                        sheet = cal.project(frame["xy_to_sheet"], xy)
                        self.assertLess(math.dist(xy, cal.project(frame["sheet_to_xy"], sheet)), 1e-8)
                        self.assertLess(math.dist(px, cal.project(frame["xy_to_trace"], xy)), 1e-8)
            # Sampled at the v2 canvas corners, beyond the building; inside the footprint it is 0.88 deg.
            self.assertLess(frame["max_skew_deg"], 1.2)
            self.assertLess(abs(frame["axis_rotation_deg"]), .2)
        self.assertFalse({"slab","mesh","walls"} & data.keys())


if __name__ == "__main__":
    unittest.main()
