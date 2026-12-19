"""Stage 1 printed dimensions, section datum and mesh invariants."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))

from plan_calibration import drawing, elevation, read_json
from slab_geometry import build_slab, rectangular_slab


class SlabTests(unittest.TestCase):
    def setUp(self):
        self.pilot = read_json(ROOT/"house-plan/_reconstruction/floor5-calibration.json")
        schedule = read_json(ROOT/"house-plan/_room-evidence/level-elevations.json")
        self.calibration = dict(floor="floor5", floor_id="F5", sheet="A-106", page_id="EFTA00258225",
                                elevation=elevation(schedule, "fifth", "ground"),
                                frames={"drawing": {"sheet_to_xy": drawing(self.pilot)[0]}})
        self.slab = build_slab(ROOT, self.pilot, self.calibration)

    def test_a106_chain_datum_and_provenance(self):
        s = self.slab
        self.assertEqual((s["id"], s["source_sheet"], s["section"]), ("F5-SLAB-001", "A-106", "EFTA00258229"))
        self.assertEqual((s["width_m"], s["depth_m"]), (15.24, 24.7396))
        self.assertEqual(s["vertices_m"][4], [0., 2.1844, 19.8882])
        self.assertEqual(s["vertices_m"][6], [15.24, 26.924, 19.8882])
        self.assertEqual((s["top_m"], s["bottom_m"], s["finish_offset_m"]), (19.8882, 19.5882, .1016))
        self.assertAlmostEqual(s["rear_m"] + s["rear_offset_m"], 28.0924)
        self.assertAlmostEqual(s["area_m2"], 377.031504)
        self.assertEqual(len(s["corner_checks"]), 4)
        self.assertLess(max(c["error_m"] for c in s["corner_checks"]), .022)

    def test_closed_outward_single_solid(self):
        s = self.slab
        vertices = np.array(s["vertices_m"])
        self.assertEqual(len(set(map(tuple, vertices))), 8)
        self.assertEqual(len(s["triangles"]), 12)
        self.assertEqual(len(set(tuple(sorted(e)) for e in s["edges"])), 12)
        center = vertices.mean(axis=0)
        edges = Counter()
        volume = 0.
        for tri in s["triangles"]:
            a,b,c = vertices[tri]
            normal = np.cross(b-a, c-a)
            self.assertGreater(np.dot(normal, a-center), 0)
            volume += np.dot(a-center, normal)/6
            edges.update(zip(tri, tri[1:] + tri[:1]))
        self.assertEqual(len(edges), 36)
        for (a,b), count in edges.items():
            self.assertEqual(count, 1)
            self.assertEqual(edges[b,a], 1)
        self.assertAlmostEqual(volume, 113.1094512)
        self.assertAlmostEqual(volume, s["volume_m3"])

    def test_determinism_and_configurable_thickness(self):
        original = deepcopy(self.pilot)
        self.assertEqual(self.slab, build_slab(ROOT, self.pilot, self.calibration))
        self.assertEqual(original, self.pilot)
        self.pilot["provisional_m"]["slab_thickness"] = .22
        self.pilot["reference_m"]["floor_depth"] = 100
        changed = build_slab(ROOT, self.pilot, self.calibration)
        self.assertEqual(changed["vertices_m"][4:], self.slab["vertices_m"][4:])
        self.assertAlmostEqual(changed["bottom_m"], 19.6682)
        self.assertEqual(changed["id"], self.slab["id"])

    def test_reject_missing_approval_inconsistent_chain_or_datum(self):
        for key,value in (("primary_frame","shared"), ("floor_key","other")):
            with self.assertRaises(ValueError):
                build_slab(ROOT, {**self.pilot,key:value}, self.calibration)
        altered = deepcopy(self.pilot)
        altered["drawing_inches"]["rear_offset"] += 1
        with self.assertRaisesRegex(ValueError, "chain"):
            build_slab(ROOT, altered, self.calibration)
        self.calibration["elevation"]["inches"] += 1
        with self.assertRaisesRegex(ValueError, "disagree"):
            build_slab(ROOT, self.pilot, self.calibration)

    def test_rectangular_builder_is_floor_independent(self):
        other = rectangular_slab(8, -3, 10, -4, .2)
        self.assertEqual(other["vertices_m"][0], [0., -3, -4.2])
        self.assertEqual(other["area_m2"], 104)
        for dims in ((8,3,3,0,.2), (8,0,3,0,0), (float("nan"),0,3,0,.2)):
            with self.assertRaises(ValueError):
                rectangular_slab(*dims)
