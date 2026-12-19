"""A-106 wall envelope and closed indexed surface checks."""
from collections import Counter
from pathlib import Path
import sys
import unittest

import numpy as np
from shapely import Polygon, box

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))

from plan_calibration import drawing, elevation, read_json
from slab_geometry import build_slab
from exterior_geometry import build_exterior, extrude


class ExteriorTests(unittest.TestCase):
    def setUp(self):
        self.cfg = read_json(ROOT/"house-plan/_reconstruction/floor5-calibration.json")
        schedule = read_json(ROOT/"house-plan/_room-evidence/level-elevations.json")
        self.scene = dict(floor="floor5", floor_id="F5", sheet="A-106", page_id="EFTA00258225",
                          elevation=elevation(schedule,"fifth","ground"),
                          frames={"drawing":{"sheet_to_xy":drawing(self.cfg)[0]}})
        self.scene["slab"] = build_slab(ROOT,self.cfg,self.scene)
        self.wall = build_exterior(ROOT,self.cfg,self.scene)

    def test_main_runs_and_projections(self):
        w = self.wall
        self.assertEqual(w["thickness_m"],dict(left=.289,right=.303,rear=.305,front=.190))
        self.assertEqual(w["bottom_m"],self.scene["slab"]["top_m"])
        self.assertEqual(w["top_m"],22.9898)
        outer,inner = w["rings_m"]
        p = Polygon(outer,[inner])
        self.assertTrue(p.is_valid)
        self.assertAlmostEqual(p.area,23.2571262)
        self.assertEqual((p.bounds[0],p.bounds[2],p.bounds[3]),(0.,15.24,26.924))
        self.assertTrue(p.disjoint(box(.4,2.5,14.8,26.5)))
        # Three uncut street projections. The approved slab remains rectangular.
        tips = p.intersection(box(0,1.4,15.24,1.5))
        self.assertEqual(len(tips.geoms),3)
        self.assertEqual(self.scene["slab"]["front_m"],2.1844)
        self.assertEqual(self.scene["slab"]["area_m2"],377.031504)

    def test_closed_nonoverlapping_outward_mesh(self):
        w = self.wall
        v = np.array(w["vertices_m"])
        self.assertEqual(len(set(map(tuple,v))),len(v))
        self.assertEqual(len(set(tuple(sorted(t)) for t in w["triangles"])),len(w["triangles"]))
        edges = Counter()
        volume = area = 0.
        for tri in w["triangles"]:
            a,b,c = v[tri]
            normal = np.cross(b-a,c-a)
            self.assertGreater(np.linalg.norm(normal),1e-9)
            if normal[2]:
                self.assertEqual(normal[2]>0,a[2]==w["top_m"])
                if normal[2]>0:
                    area += normal[2]/2
            volume += np.dot(normal,a)/6
            edges.update(zip(tri,tri[1:]+tri[:1]))
        for (i,j),count in edges.items():
            self.assertEqual((count,edges[j,i]),(1,1))
        self.assertAlmostEqual(volume,w["volume_m3"])
        self.assertAlmostEqual(area,w["area_m2"])

    def test_regeneration_and_guards(self):
        self.assertEqual(build_exterior(ROOT,self.cfg,self.scene),self.wall)
        self.cfg["provisional_m"]["ceiling_height"]=2.85
        changed = build_exterior(ROOT,self.cfg,self.scene)
        self.assertEqual(changed["rings_m"],self.wall["rings_m"])
        self.assertEqual(changed["top_m"],22.8398)
        self.scene["slab"]["id"]="wrong"
        with self.assertRaises(ValueError):
            build_exterior(ROOT,self.cfg,self.scene)
        with self.assertRaises(ValueError):
            extrude(Polygon([(0,0),(1,1),(0,1),(1,0)]),0,1)
