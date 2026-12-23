"""Check the Floor 6 draft wall solids against the registered plan evidence."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

from shapely import LineString, Polygon, union_all

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))

from floor6_walls import build_wall_review
from reconstruct_floor6 import capture_floor
from review_annotations import DEFAULT_DATABASE
from room_geometry import compose, transform


def geometry(polygons):
    return union_all([Polygon(p["e"],p["h"]) for p in polygons])


class Floor6WallTests(unittest.TestCase):
    def test_drawing_walls_join_without_covering_authored_walls_or_clear_spans(self):
        database = ROOT/DEFAULT_DATABASE
        if not database.exists():
            self.skipTest("Install the local Floor 6 annotation database first")
        bundle = capture_floor(ROOT,database)
        before = deepcopy(bundle)
        model = build_wall_review(bundle)
        self.assertEqual(bundle,before)
        self.assertEqual(model["authored_count"],6)
        self.assertEqual(model["drawing_count"],22)
        self.assertEqual(len({r["id"] for r in model["footprints"]}),22)
        self.assertTrue(all(r["polygons_px"] for r in model["footprints"]))
        added = geometry(model["drawing"])
        authored = geometry(model["authored"])
        self.assertAlmostEqual(added.area,model["drawing_area_m2"])
        self.assertLess(added.intersection(authored).area,1e-8)
        frame = bundle["floor_entry"]["config"]
        matrix = compose(frame["floor_to_building"],frame["source_to_floor"])
        for ring in bundle["interior_wall_review"]["clear_areas_px"]:
            self.assertLess(added.intersection(transform(Polygon(ring),matrix)).area,1e-8)
        for r in bundle["annotations"]["furnishings"]:
            data = r["data"]
            if not r["deleted"] and data["floor_key"]=="floor6" and data["shape_type"] in ("door","window"):
                self.assertLess(added.intersection(transform(LineString(data["points_px"]),matrix)).length,1e-8)
