"""Stage 3. Source-only partitions, junctions and inspection findings."""
from collections import Counter
from pathlib import Path
import sys
import unittest

import numpy as np
from shapely import Point, Polygon, union_all

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
from interior_geometry import build_interior
from plan_calibration import project
from plan_calibration import read_json


def wall(key, points, kind="wall"):
    return dict(id=key, kind=kind, paths=[points])


class InteriorTests(unittest.TestCase):
    def setUp(self):
        identity = np.eye(3).tolist()
        self.scene = dict(floor="test",page_id="sample",primary_frame="drawing",
                          frames={"drawing":dict(trace_to_xy=identity,sheet_to_xy=identity)},
                          slab=dict(top_m=4),exterior=dict(top_m=7,bottom_m=4,
                          rings_m=[[],[[0,0],[20,0],[20,20],[0,20]]]))
        self.cfg = dict(floor_key="test",page_id="sample",gap_limit_m=.05,
                        coverage_tolerance_m=.2,checks=[dict(label="check",sheet_px=[[1,6],[5,6]])])
        self.a = wall("A",[[1,1],[4,1],[4,2],[1,2]])

    def model(self,*records):
        return build_interior(dict(self.scene,records=records),self.cfg)

    def test_only_authored_walls_and_no_cuts(self):
        result=self.model(self.a,wall("room",self.a["paths"][0],"region"),
                          wall("door",[[2,1],[3,1]],"door"))
        self.assertEqual(result["area_m2"],3)
        self.assertEqual(result["solids"][0]["ids"],["A"])
        self.assertEqual(result["issues"][0]["kind"],"coverage")
        self.assertEqual(self.model()["solids"],[])

    def test_duplicate_overlapping_angled_polygon_and_determinism(self):
        b=wall("B",[[2,1.5],[3,1.5],[4,4],[3,4],[2,3]],"wall_polygon")
        c=wall("C",self.a["paths"][0])
        result=self.model(self.a,b,c)
        self.assertEqual(result,self.model(c,b,self.a))
        self.assertEqual(len(result["solids"]),1)
        self.assertEqual(result["solids"][0]["ids"],["A","B","C"])
        self.assertEqual(result["area_m2"],Polygon(b["paths"][0]).union(Polygon(self.a["paths"][0])).area)
        self.assertIn("duplicate",[i["kind"] for i in result["issues"]])

    def test_imperfect_overlap_joins_without_a_finding_or_source_edit(self):
        b=wall("B",[[3.8,1.04],[7,1.04],[7,2.02],[3.8,2.02]])
        points_before=[row["paths"][0].copy() for row in (self.a,b)]
        result=self.model(self.a,b)
        self.assertEqual(result["merged_overlaps"],[["A","B"]])
        self.assertEqual([i["kind"] for i in result["issues"]],["coverage"])
        solid,=result["solids"]
        self.assertEqual(solid["ids"],["A","B"])
        expected=Polygon(points_before[0]).union(Polygon(points_before[1]))
        self.assertAlmostEqual(solid["volume_m3"],expected.area*3)
        self.assertTrue(Polygon(solid["rings_m"][0]).equals(expected))
        self.assertEqual([row["paths"][0] for row in (self.a,b)], points_before)

    def test_gaps_remain_and_invalid_objects_are_reported(self):
        b=wall("B",[[4.02,1],[6,1],[6,2],[4.02,2]])
        c=wall("C",[[1,1],[3,3],[1,3],[3,1]],"wall_polygon")
        x=wall("X",[[-2,1],[1,1],[1,2],[-2,2]])
        result=self.model(self.a,b,c,x)
        self.assertEqual(len(result["solids"]),2)
        self.assertEqual({i["kind"] for i in result["issues"]},{"gap","invalid","conflict","coverage"})
        self.assertAlmostEqual(result["area_m2"],4.98)

    def test_drawing_fills_only_unclaimed_interior(self):
        self.scene["images"]={"sheet":["sheet.png","hash",[20,20]]}
        scene=dict(self.scene,records=[self.a])
        source=dict(floor_key="test",page_id="sample",image_sha256="hash",runs=[
            dict(id="D1",label="drawing",sheet_px=[[-1,1.5],[5,1.5],[5,2.5],[-1,2.5]]),
            dict(id="D2",label="return",sheet_px=[[2,2],[3,2],[3,5],[2,5]])])
        before=build_interior(scene,self.cfg)
        after=build_interior(scene,self.cfg,source)
        self.assertEqual(before["solids"],after["solids"])
        self.assertEqual(before["footprints_m"],after["footprints_m"])
        drawn=union_all([Polygon(s["rings_m"][0],s["rings_m"][1:]) for s in after["drawing"]["solids"]])
        authored=Polygon(self.a["paths"][0])
        self.assertEqual(authored.intersection(drawn).area,0)
        self.assertEqual(drawn.bounds,(0.,1.5,5.,5.))
        self.assertAlmostEqual(drawn.area,6.)
        self.assertEqual(after["drawing"]["solids"][0]["ids"],["D1","D2"])
        with self.assertRaisesRegex(ValueError,"registered sheet"):
            build_interior(scene,self.cfg,dict(source,image_sha256="wrong"))

    def test_saved_f5_mesh(self):
        path=ROOT/".asset-work/floor5-calibration/calibration.json"
        if not path.exists():
            self.skipTest("Build the local review first")
        data=read_json(path)
        result=build_interior(data,read_json(ROOT/"house-plan/_reconstruction/floor5-interior-checks.json"),
                              read_json(ROOT/"house-plan/_reconstruction/floor5-interior-a106.json"))
        self.assertEqual(result["source_count"],sum(r["layer"]=="walls" for r in data["records"]))
        expected=union_all([Polygon(r) for r in result["footprints_m"].values()])
        self.assertAlmostEqual(sum(s["area_m2"] for s in result["solids"]),expected.area)
        self.assertCountEqual([k for s in result["solids"] for k in s["ids"]],result["footprints_m"].keys())
        derived=[Polygon(s["rings_m"][0],s["rings_m"][1:]) for s in result["drawing"]["solids"]]
        self.assertLess(expected.intersection(union_all(derived)).area,1e-8)
        self.assertAlmostEqual(sum(p.area for p in derived),result["drawing"]["area_m2"])
        self.assertEqual({i for s in result["drawing"]["solids"] for i in s["ids"]},
                         {r["id"] for r in result["drawing"]["records"] if r["area_m2"]>0})
        walls = union_all(derived)
        frame = data["frames"]["drawing"]["sheet_to_xy"]
        for sample in ([1820,1395],[1915,1395]):
            self.assertFalse(walls.covers(Point(project(frame,sample))),sample)
        for sample in ([1820,1437],[1987,1304],[1984,1100],[1980,878],[1860,840]):
            self.assertTrue(walls.covers(Point(project(frame,sample))),sample)
        for s in result["solids"]+result["drawing"]["solids"]:
            edges=Counter()
            volume=0
            vertices=np.array(s["vertices_m"])
            for tri in s["triangles"]:
                edges.update(zip(tri,tri[1:]+tri[:1]))
                a,b,c=vertices[tri]
                n=np.cross(b-a,c-a)
                self.assertGreater(np.linalg.norm(n),0)
                volume+=a.dot(n)/6
            self.assertAlmostEqual(volume,s["volume_m3"])
            for (i,j),n in edges.items():
                self.assertEqual((n,edges[j,i]),(1,1))

    def test_fifth_floor_chimney_flues_stay_open_in_the_wall_union(self):
        path = ROOT/".asset-work/floor5-calibration/calibration.json"
        if not path.exists():
            self.skipTest("Build the local review first")
        scene = read_json(path)
        drawing = scene["interior"]["drawing"]
        covered = union_all([Polygon(outer,holes)
                             for group in scene["openings"]["walls"].values() for solid in group
                             for outer,*holes in [solid["rings_m"]]])
        sheet_to_xy = scene["frames"]["drawing"]["sheet_to_xy"]
        expected = {"F5-A106-TOP-WEST-CHIMNEY":2,"F5-A106-TOP-EAST-CHIMNEY":1}
        chimneys = {r["id"]:r for r in drawing["records"] if r.get("holes_sheet_px")}
        self.assertEqual(set(chimneys),set(expected))
        for key,count in expected.items():
            with self.subTest(chimney=key):
                rings, = drawing["footprints_m"][key]
                self.assertEqual(len(rings)-1,count)
                self.assertEqual(chimneys[key]["owner_review"],"5thfloor-topv2.jpg")
                component, = [s for s in drawing["solids"] if key in s["ids"]]
                outer = Polygon(component["rings_m"][0])
                for ring in chimneys[key]["holes_sheet_px"]:
                    flue = Polygon([project(sheet_to_xy,p) for p in ring])
                    self.assertTrue(outer.covers(flue))
                    self.assertLess(covered.intersection(flue).area,1e-10)
