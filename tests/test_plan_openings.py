"""Stage 4. Host validation, mesh subtraction and preservation of Stage 3."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import unittest

import numpy as np
from shapely import Polygon, box

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
from exterior_geometry import extrude
from opening_geometry import build_openings, cut_profile, cut_solid, footprint
from plan_calibration import read_json


def check_mesh(case,mesh):
    edges = Counter()
    vertices = np.array(mesh["vertices_m"])
    volume = 0.
    for face in mesh["triangles"]:
        a,b,c = vertices[face]
        normal = np.cross(b-a,c-a)
        case.assertGreater(np.linalg.norm(normal),1e-14)
        volume += a.dot(normal)/6
        edges.update(zip(face,face[1:]+face[:1]))
    for (a,b),count in edges.items():
        case.assertEqual((count,edges[b,a]),(1,1))
    case.assertAlmostEqual(volume,mesh["volume_m3"],places=7)


class OpeningsTests(unittest.TestCase):
    def test_sill_head_and_through_door(self):
        wall = extrude(box(0,0,10,.3),0,3)
        door = dict(profile=box(1,-.05,2,.35),bottom=0,top=2)
        window = dict(profile=box(4,-.05,6,.35),bottom=.75,top=2.5)
        cut = cut_solid(wall,[door,window])
        check_mesh(self,cut)
        self.assertAlmostEqual(cut["volume_m3"],9-.3*2-.6*1.75)
        # Sample horizontal triangles at the sill/head. Both face directions
        # and extents must match the physical width and depth.
        v = np.array(cut["vertices_m"])
        for height,sign,area in [(.75,1,.6),(2,-1,.3),(2.5,-1,.6)]:
            normal = sum(float(np.cross(b-a,c-a)[2])/2 for a,b,c in
                         (v[face] for face in cut["triangles"]) if a[2]==b[2]==c[2]==height)
            self.assertAlmostEqual(normal,sign*area)

    def test_reject_unbounded_or_disjoint_host(self):
        with self.assertRaisesRegex(ValueError,"wall face"):
            cut_profile(box(0,-1,8,1),0,1,2,0,.45,.02)
        with self.assertRaisesRegex(ValueError,"jambs"):
            cut_profile(box(0,0,2,.3),0,1,3,.15,.45,.02)

    def test_a106_binding_keeps_uncut_wall_and_drawing_provenance(self):
        path=ROOT/".asset-work/floor5-calibration/calibration.json"
        if not path.exists():
            self.skipTest("Build the local review first")
        scene=read_json(path)
        config=read_json(ROOT/"house-plan/_reconstruction/floor5-openings.json")
        original=deepcopy(scene)
        result=build_openings(scene,config)
        self.assertEqual(scene,original)
        counts=Counter(r["status"] for r in result["records"])
        saved_ids = {r["id"] for r in scene["records"] if r["kind"] in ("door","window")}
        self.assertEqual({r["id"] for r in result["records"]} - saved_ids, {"F5-A106-S13-SHOWER-DOOR"})
        self.assertEqual(sum(counts.values()),len(saved_ids)+1)
        self.assertEqual(counts["unresolved"],1)
        self.assertGreater(counts["cut"],0)
        self.assertTrue(any(r["kind"]=="door" and r["status"]=="cut" for r in result["records"]))
        removed = 0.
        for key,cut_group in result["walls"].items():
            group = ({"exterior":[scene["exterior"]],"authored":scene["interior"]["solids"],
                      "drawing":scene["interior"]["drawing"]["solids"]})[key]
            for cut,uncut in zip(cut_group,group):
                if cut==uncut:
                    continue
                check_mesh(self,cut)
                self.assertEqual(footprint(cut),footprint(uncut))
                removed+=uncut["volume_m3"]-cut["volume_m3"]
        self.assertAlmostEqual(removed,sum(r["removed_volume_m3"] for r in result["records"] if r["status"]=="cut"))
        reviewed = {r["label"]:r for r in result["records"]}
        self.assertEqual((reviewed["Door_03"]["status"],reviewed["Door_14"]["status"]),("passage","passage"))
        self.assertEqual(reviewed["Window_17"]["status"],"unresolved")
        self.assertEqual(reviewed["Window_08"]["status"],"cut")
        self.assertEqual(reviewed["Window_15"]["status"],"cut")
        shower = reviewed["Door_18"]
        self.assertEqual((shower["status"],shower["removed_volume_m3"]),("cut",0))
        self.assertIn("5thfloor-bathroom.jpg",shower["note"])
        self.assertNotIn("mark_width_m",shower)
        self.assertEqual(reviewed["Door_07"]["status"],"shared")
        self.assertEqual(reviewed["Door_06"]["companion"],reviewed["Door_07"]["id"])
        self.assertNotIn("F5-A106-ANTEROOM-REAR", scene["interior"]["drawing"]["footprints_m"])
        changed=next(r for r in scene["records"] if any(a["id"]==r["id"] and a["status"]=="cut" and not a.get("reviewed_gap")
                                                       for a in result["records"]))
        changed["paths"][0]=[[x+1000,y+1000] for x,y in changed["paths"][0]]
        moved=next(r for r in build_openings(scene,config)["records"] if r["id"]==changed["id"])
        self.assertEqual(moved["status"],"unresolved")
        self.assertIn("disagree",moved["note"])
