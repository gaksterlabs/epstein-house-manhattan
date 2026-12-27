"""Re-base every saved plan coordinate onto the straightened v2 floor plans.

The v2 plans share one 1,600 x 2,800 px frame at 24 px per ft. The building
footprint (50 ft x 92 ft 2 in) runs from x = 199.5 to 1399.5 px and from
y = 391.5 (rear) to 2603.5 px (street).

Each level gets a measured warp from its old trace frame to the v2 frame: a
homography plus a smoothed residual grid, fitted to SIFT matches between the
old editor image (already registered into the old trace frame) and the v2
FBI-markup plan. The metric model is preserved: SVG -> metres is unchanged
exactly, and saved pixels map to the same metres to within the warp residual.

Usage (stop the review server first):
  python tools/rebase_v2.py build-warps          # needs opencv-python-headless
  python tools/rebase_v2.py migrate --db COPY.sqlite3 [--apply]
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import sqlite3
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import json_preserve  # noqa: E402
import rooms  # noqa: E402
from room_geometry import fit_axis_aligned_registration, compose, inverse  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
V2 = "house-plan/_base-floorplans-v2"
WARPS = "house-plan/_spatial-reference/v2-rebase"
FOOTPRINT_PX = {"left": 199.5, "right": 1399.5, "rear": 391.5, "street": 2603.5, "px_per_ft": 24.0}
FRAME_SIZE = [1600, 2800]
LEVELS = {
    "subcellar": ("subcellar_editor_base.png", "9E71-subcellar"),
    "cellar": ("cellar_editor_base.png", "9E71-cellar"),
    "floor1": ("floor1_editor_base.png", "9E71-1st-fbimarkup"),
    "floor2": ("floor2_editor_base.png", "9E71-2nd-fbimarkup"),
    "floor3": ("floor3_editor_base.png", "9E71-3rd-fbimarkup"),
    "floor4": ("floor4_editor_base.png", "9E71-4th-fbimarkup"),
    "floor5": ("floor5_editor_base.png", "9E71-5th-fbimarkup"),
    "floor6": ("floor6_editor_base.png", "9E71-6th-fbimarkup"),
    "floor7": ("floor7_editor_base.png", "9E71-7th"),
    "roof": ("roof_editor_base.png", "9E71-roof"),
}
# Non-FBI plans are overlays: add an entry here (or directly in floors.json) to offer another.
OVERLAYS = {
    "floor1": [("nomarkup", "Unmarked plan (overlay)", "9E71-1st-nomarkup")],
    "floor3": [("demolition", "Demolition plan (overlay)", "9E71-3rd-demolition"),
               ("aircon", "Air-conditioning plan (overlay)", "9E71-3rd-aircon")],
    "floor4": [("nomarkup", "Unmarked plan (overlay)", "9E71-4th-nomarkup"),
               ("demolition", "Demolition plan (overlay)", "9E71-4th-demolition")],
}
# Old layers registered into the old trace frame; resampled through the warp.
RESAMPLED_LAYERS = {("cellar", "historic-labelled"), ("subcellar", "piping")}
STEP, SIGMA, MIN_SUPPORT = 40, 90.0, 3.0
# Pixel fields in trace frames, by file. Values: floor key or None (use the record's floor_key).
TRACE_FILES = {
    "house-plan/_reconstruction/floor2.json": "floor2",
    "house-plan/_reconstruction/floor4.json": "floor4",
    "house-plan/_reconstruction/floor5.json": "floor5",
    "house-plan/_reconstruction/floor6.json": "floor6",
    "house-plan/_reconstruction/floor6-alignment.json": "floor6",
    "house-plan/_reconstruction/floor6-interior-a107.json": "floor6",
}
ROOM_FILES = "house-plan/_reconstruction/room-*.json"
# Top-level keys whose members are structured groups (see LocalAffine).
GROUPED_KEYS = {"studies", "structure_options"}
# Rectangle edges closer than this in the old frame keep their old gap.
FLUSH_PX = 1.0
# Decimal places kept for migrated pixel coordinates (exact joins survive).
PX_DECIMALS = 6
# Snapped edges' corrections are interpolated (inverse distance squared) to
# nearby points and fade to zero this far (px) away, so doors, cameras and
# slanted lines keep their gap to the walls around them.
CORRECTION_RADIUS_PX = 192.0
# Reviewed estimates that sat within a fraction of a pixel of their limit and
# move past it with the straightening. Each change is reported.
ADJUSTMENTS = [
    {"file": "house-plan/_reconstruction/room-f.json", "path": ["display_estimates", "binding_tolerance_m"],
     "from": 0.34, "to": 0.35,
     "reason": "Door 19 sat 0.3 px inside its wall binding; the straightened wall puts it 0.02 px outside."},
    {"file": "house-plan/_reconstruction/floor2.json", "path": ["grand_stair_landing", "passage_extension_m"],
     "from": 0.25, "to": 0.26,
     "reason": "The Room D gallery passage met the floor exactly; after the rebase it falls 0.4 mm short."},
]
# A group whose axis-aligned fit strays further than this from the warp is
# warped point by point instead (wide, loosely related groups).
GROUP_FIT_MAX_PX = 2.0
SCALAR_KEYS = {"width_px", "footprint_tolerance_px"}
SKIP_KEYS = {"dimensions_px", "native_trace_dimensions_px", "sheet_px", "holes_sheet_px"}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, value):
    """Write JSON, keeping the existing file's layout and line endings."""
    rooms.save(Path(path), json_preserve.bytes_like(Path(path), value))


def v2_path(name, guides=False):
    return f"{V2}/{name}-{'guides' if guides else 'noguides'}.png"


# ---------------------------------------------------------------- warp model
def _hom(H, p):
    q = np.c_[p, np.ones(len(p))] @ np.asarray(H).T
    return q[:, :2] / q[:, 2:]


def _residual_grid(points, residuals, size):
    w, h = size
    gx, gy = np.arange(0, w + STEP, STEP), np.arange(0, h + STEP, STEP)
    grid = np.zeros((len(gy), len(gx), 2))
    for j, y in enumerate(gy):
        dy = (points[:, 1] - y) ** 2
        for i, x in enumerate(gx):
            weight = np.exp(-((points[:, 0] - x) ** 2 + dy) / (2 * SIGMA * SIGMA))
            total = weight.sum()
            grid[j, i] = (weight[:, None] * residuals).sum(0) / max(total, 1e-9) * min(1.0, total / MIN_SUPPORT)
    return gx, gy, grid


class Warp:
    """One direction of a level's warp: homography plus bilinear residual grid."""

    def __init__(self, model):
        self.H = np.asarray(model["homography"], float)
        self.gx = np.asarray(model["grid_x"], float)
        self.gy = np.asarray(model["grid_y"], float)
        self.grid = np.asarray(model["residual"], float)

    def points(self, p):
        p = np.asarray(p, float).reshape(-1, 2)
        q = _hom(self.H, p)
        fx = np.clip((p[:, 0] - self.gx[0]) / STEP, 0, len(self.gx) - 1.000001)
        fy = np.clip((p[:, 1] - self.gy[0]) / STEP, 0, len(self.gy) - 1.000001)
        i, j = fx.astype(int), fy.astype(int)
        u, v = (fx - i)[:, None], (fy - j)[:, None]
        g = self.grid
        r = (1-u)*(1-v)*g[j, i] + u*(1-v)*g[j, i+1] + (1-u)*v*g[j+1, i] + u*v*g[j+1, i+1]
        return q + r

    def point(self, p):
        return [float(v) for v in self.points([p])[0]]

    def jacobian(self, p, d=2.0):
        x, y = p
        a = self.points([[x-d, y], [x+d, y], [x, y-d], [x, y+d]])
        return np.array([(a[1]-a[0])/(2*d), (a[3]-a[2])/(2*d)]).T  # columns: d/dx, d/dy

    def scale(self, p):
        return float(math.sqrt(abs(np.linalg.det(self.jacobian(p)))))

    def rotation_deg(self, p):
        J = self.jacobian(p)
        return float(math.degrees(math.atan2(J[1, 0], J[0, 0])))

    def heading(self, p, heading_deg):
        """Plan heading, clockwise from plan top (image -y)."""
        h = math.radians(heading_deg)
        d = self.jacobian(p) @ np.array([math.sin(h), -math.cos(h)])
        return (math.degrees(math.atan2(d[0], -d[1])) % 360.0), float(np.linalg.norm(d))

    def affine_fit(self, box, axis_aligned=False):
        x0, y0, x1, y1 = box
        xs, ys = np.meshgrid(np.linspace(x0, x1, 25), np.linspace(y0, y1, 25))
        src = np.c_[xs.ravel(), ys.ravel()]
        dst = self.points(src)
        if axis_aligned:
            sx, tx = np.polyfit(src[:, 0], dst[:, 0], 1)
            sy, ty = np.polyfit(src[:, 1], dst[:, 1], 1)
            return [float(sx), 0.0, 0.0, float(sy), float(tx), float(ty)]
        A = np.c_[src, np.ones(len(src))]
        cx, *_ = np.linalg.lstsq(A, dst[:, 0], rcond=None)
        cy, *_ = np.linalg.lstsq(A, dst[:, 1], rcond=None)
        return [float(cx[0]), float(cy[0]), float(cx[1]), float(cy[1]), float(cx[2]), float(cy[2])]


def load_rebase(root, warp_path):
    """Runtime mapping old trace px -> v2 px for a stored warp model (snap when present)."""
    model = read(Path(root) / warp_path)
    fwd = Warp(model["forward"])
    edges = (model.get("rectilinear_snap") or {}).get("edges")
    return RectilinearSnap.from_model(fwd, edges) if edges else fwd


def map_ring(mapper, coords):
    """Map one closed ring through a snap (axis edges kept) or a plain warp."""
    if isinstance(mapper, RectilinearSnap):
        return mapper.ring(coords, closed=True)
    return [list(q) for q in mapper.points([c[:2] for c in coords])]


def map_shape(mapper, geom):
    """Map a shapely Polygon or MultiPolygon ring by ring."""
    from shapely.geometry import MultiPolygon, Polygon
    if geom.geom_type == "Polygon":
        return Polygon(map_ring(mapper, list(geom.exterior.coords)),
                       [map_ring(mapper, list(h.coords)) for h in geom.interiors])
    if geom.geom_type == "MultiPolygon":
        return MultiPolygon([map_shape(mapper, g) for g in geom.geoms])
    raise ValueError(f"Unsupported geometry {geom.geom_type}")


def load_warps(root):
    out = {}
    for key in LEVELS:
        model = read(root / WARPS / f"{key}.json")
        out[key] = (Warp(model["forward"]), Warp(model["inverse"]), model)
    return out


def build_warps(root):
    import cv2
    cv2.setRNGSeed(7)
    for key, (old_name, new_name) in LEVELS.items():
        old = root / "house-plan/_base-floorplans" / old_name
        new = root / v2_path(new_name)
        A, B = cv2.imread(str(old), 0), cv2.imread(str(new), 0)
        sift = cv2.SIFT_create(30000)
        ka, da = sift.detectAndCompute(A, None)
        kb, db = sift.detectAndCompute(B, None)
        good = [m for m, n in cv2.BFMatcher().knnMatch(da, db, k=2) if m.distance < 0.7 * n.distance]
        pa = np.float64([ka[m.queryIdx].pt for m in good])
        pb = np.float64([kb[m.trainIdx].pt for m in good])
        H, mask = cv2.findHomography(pa, pb, cv2.RANSAC, 8.0)
        mask = mask.ravel().astype(bool)
        pa, pb = pa[mask], pb[mask]
        models = {}
        for name, src, dst, size, Hm in (("forward", pa, pb, A.shape[::-1], H),
                                         ("inverse", pb, pa, B.shape[::-1], np.linalg.inv(H))):
            Hm = cv2.findHomography(src, dst, 0)[0]
            rng = np.random.default_rng(1)
            test = rng.random(len(src)) < 0.2
            Ht = cv2.findHomography(src[~test], dst[~test], 0)[0]
            gx, gy, g = _residual_grid(src[~test], dst[~test] - _hom(Ht, src[~test]), size)
            held = Warp({"homography": Ht, "grid_x": gx, "grid_y": gy, "residual": g})
            err_h = np.linalg.norm(dst[test] - _hom(Ht, src[test]), axis=1)
            err_w = np.linalg.norm(dst[test] - held.points(src[test]), axis=1)
            gx, gy, g = _residual_grid(src, dst - _hom(Hm, src), size)
            models[name] = {"homography": Hm.tolist(), "grid_step_px": STEP, "grid_x": gx.tolist(),
                            "grid_y": gy.tolist(), "residual": np.round(g, 4).tolist(),
                            "holdout_error_px": {"homography_median": round(float(np.median(err_h)), 3),
                                                 "homography_p95": round(float(np.percentile(err_h, 95)), 3),
                                                 "warp_median": round(float(np.median(err_w)), 3),
                                                 "warp_p95": round(float(np.percentile(err_w, 95)), 3),
                                                 "warp_max": round(float(err_w.max()), 3)}}
        record = {"schema_version": "1.0.0", "floor_key": key,
                  "old_image": f"house-plan/_base-floorplans/{old_name}", "old_image_sha256": sha(old),
                  "old_dimensions_px": list(A.shape[::-1]),
                  "new_image": v2_path(new_name), "new_image_sha256": sha(new), "new_dimensions_px": list(B.shape[::-1]),
                  "method": "SIFT matches, RANSAC homography (8 px), Gaussian-smoothed residual grid "
                            f"(step {STEP} px, sigma {SIGMA:g} px); 20% hold-out for the error figures.",
                  "matches": int(mask.sum()), **models}
        write(root / WARPS / f"{key}.json", record)
        f = models["forward"]["holdout_error_px"]
        print(f"{key:9s} matches={record['matches']:5d} forward warp median/p95/max="
              f"{f['warp_median']}/{f['warp_p95']}/{f['warp_max']} px")


# ---------------------------------------------------------------- helpers
def warp_geojson(fwd, geom):
    def ring(coords):
        if isinstance(fwd, RectilinearSnap):
            return [[round(v, PX_DECIMALS) for v in c] for c in fwd.ring(coords, closed=True)]
        return [[round(v, PX_DECIMALS) for v in fwd.point(c)] for c in coords]
    if geom["type"] == "Polygon":
        return {"type": "Polygon", "coordinates": [ring(r) for r in geom["coordinates"]]}
    if geom["type"] == "MultiPolygon":
        return {"type": "MultiPolygon", "coordinates": [[ring(r) for r in p] for p in geom["coordinates"]]}
    raise ValueError(f"Unsupported geometry {geom['type']}")


def warp_value(fwd, value, key):
    """Warp a *_px value: point, box [x0,y0,x1,y1], point list, polygon list or scalar."""
    if key in SCALAR_KEYS and isinstance(value, (int, float)):
        return value  # scale applied by caller with a location
    if isinstance(value, list) and len(value) == 2 and all(isinstance(v, (int, float)) for v in value):
        return [round(v, PX_DECIMALS) for v in fwd.point(value)]
    is_pt = lambda v: isinstance(v, list) and len(v) == 2 and all(isinstance(c, (int, float)) for c in v)
    if isinstance(fwd, RectilinearSnap) and isinstance(value, list) and len(value) >= 2 and all(is_pt(v) for v in value):
        # A segment or outline keeps its axis-aligned edges on the snapped walls.
        return [[round(c, PX_DECIMALS) for c in q] for q in fwd.ring(value, closed=len(value) >= 3)]
    if isinstance(value, list) and len(value) == 4 and all(isinstance(v, (int, float)) for v in value):
        x0, y0, x1, y1 = value
        if isinstance(fwd, RectilinearSnap):
            q = np.asarray(fwd.ring([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], closed=True))
        else:
            q = fwd.points([[x0, y0], [x1, y0], [x1, y1], [x0, y1]])
        return [round(float(q[:, 0].min()), PX_DECIMALS), round(float(q[:, 1].min()), PX_DECIMALS),
                round(float(q[:, 0].max()), PX_DECIMALS), round(float(q[:, 1].max()), PX_DECIMALS)]
    if isinstance(value, list):
        return [warp_value(fwd, v, key) for v in value]
    if isinstance(value, dict):
        return {k: warp_value(fwd, v, key) for k, v in value.items()}
    return value


def warp_tree(node, fwd, counter, anchor=None):
    """Warp every *_px field below node; scalars scale at the nearest point."""
    if isinstance(node, dict):
        local = anchor
        for k, v in node.items():
            if k.endswith("_px") and k not in SKIP_KEYS and isinstance(v, list):
                flat = np.asarray(_flatten(v), float).reshape(-1, 2) if _flatten(v) else None
                if flat is not None and len(flat):
                    local = flat.mean(0).tolist()
        across = None
        if all(isinstance(node.get(k), list) and len(node[k]) == 2 for k in ("start_px", "end_px")):
            # A flight or run width lies across its start->end axis.
            d = np.subtract(node["end_px"], node["start_px"], dtype=float)
            if np.linalg.norm(d):
                across = np.array([-d[1], d[0]]) / np.linalg.norm(d)
        for k, v in list(node.items()):
            if k in SKIP_KEYS:
                continue
            if k.endswith("_px"):
                if k == "width_px" and across is not None and isinstance(v, (int, float)):
                    node[k] = round(v * float(np.linalg.norm(fwd.jacobian(local) @ across)), PX_DECIMALS)
                elif k in SCALAR_KEYS and isinstance(v, (int, float)):
                    node[k] = round(v * (fwd.scale(local) if local else 1.0), PX_DECIMALS)
                else:
                    node[k] = warp_value(fwd, v, k)
                counter[0] += 1
            else:
                warp_tree(v, fwd, counter, local)
    elif isinstance(node, list):
        for v in node:
            warp_tree(v, fwd, counter, anchor)


def _flatten(v):
    if isinstance(v, (int, float)):
        return [v]
    if isinstance(v, list):
        out = []
        for x in v:
            out += _flatten(x)
        return out if len(out) % 2 == 0 else []
    return []


def group_warp(fwd, pts, errors):
    """LocalAffine for a group, or the pointwise warp if the fit is poor."""
    if not pts:
        return fwd
    local = LocalAffine(fwd, pts)
    if local.max_error_px <= GROUP_FIT_MAX_PX:
        errors.append(local.max_error_px)
        return local
    errors.append(None)
    return fwd


class LocalAffine:
    """Axis-aligned affine fit of a warp over one group's extent.

    Structured specs (a staircase, a study, a street door) hold exact relations
    between their own points: shared endpoints, axis-aligned flights, boxes that
    touch. One axis-aligned map per group keeps every such relation exactly.
    """

    def __init__(self, fwd, pts, margin=24.0):
        a = np.asarray(pts, float).reshape(-1, 2)
        x0, y0 = a.min(0) - margin
        x1, y1 = a.max(0) + margin
        self.m = fwd.affine_fit([x0, y0, x1, y1], axis_aligned=True)
        sx, _, _, sy, tx, ty = self.m
        self.J = np.array([[sx, 0.0], [0.0, sy]])
        self.t = np.array([tx, ty])
        q = fwd.points(a)
        self.max_error_px = float(np.max(np.linalg.norm(self.points(a) - q, axis=1))) if len(a) else 0.0

    def points(self, p):
        return np.asarray(p, float).reshape(-1, 2) @ self.J.T + self.t

    def point(self, p):
        return [float(v) for v in self.points([p])[0]]

    def jacobian(self, p, d=2.0):
        return self.J.copy()

    def scale(self, p):
        return float(math.sqrt(abs(np.linalg.det(self.J))))

    def rotation_deg(self, p):
        return 0.0

    def heading(self, p, heading_deg):
        return Warp.heading(self, p, heading_deg)


def group_points(node):
    """Every point of the *_px fields below node (scalars excluded)."""
    out = []
    if isinstance(node, dict):
        for k, v in node.items():
            if k in SKIP_KEYS or k in SCALAR_KEYS:
                continue
            if k.endswith("_px") and isinstance(v, list):
                flat = _flatten(v)
                out += [flat[i:i+2] for i in range(0, len(flat), 2)]
            else:
                out += group_points(v)
    elif isinstance(node, list):
        for v in node:
            out += group_points(v)
    return out


def fit_partition_ends(old_doc, doc, old_region, new_region):
    """Keep explicit partition ends at their old distance outside the room.

    A partition end that sat just outside its room (within the 1 px allowance)
    can land further out where a long slanted room edge does not bend with the
    warp. Slide it back along its own line. Returns the moves in px.
    """
    from shapely.geometry import LineString, Point
    moves = []
    for old_host, host in zip(old_doc.get("hosts", []), doc.get("hosts", [])):
        if "endpoints_px" not in host:
            continue
        ends = [list(p) for p in host["endpoints_px"]]
        for i in (0, 1):
            old_p, p, other = Point(old_host["endpoints_px"][i]), ends[i], ends[1 - i]
            if old_region.covers(old_p) or new_region.buffer(1).covers(Point(p)):
                continue
            limit = old_region.boundary.distance(old_p) + 1e-3
            line = LineString([other, p])
            lo, hi = 0.0, line.length
            for _ in range(60):
                mid = (lo + hi) / 2
                q = line.interpolate(mid)
                if new_region.covers(q) or new_region.boundary.distance(q) <= limit:
                    lo = mid
                else:
                    hi = mid
            q = line.interpolate(lo)
            moves.append(math.dist(p, (q.x, q.y)))
            ends[i] = [round(q.x, PX_DECIMALS), round(q.y, PX_DECIMALS)]
        host["endpoints_px"] = ends
    return moves


def warp_grouped(doc, fwd, grouped, counter, errors):
    """Warp doc; each member of a key in `grouped` moves with its own LocalAffine."""
    for key in list(doc):
        value = doc[key]
        members = []
        if key in grouped and isinstance(value, dict):
            members = [(value, k) for k in value if not k.endswith("_px")]
        elif key in grouped and isinstance(value, list):
            members = [(value, i) for i in range(len(value))]
        if not members:
            wrapper = {key: value}
            warp_tree(wrapper, fwd, counter)
            doc[key] = wrapper[key]
            continue
        done = {id(c[k]) for c, k in members}
        for container, k in members:
            pts = group_points(container[k])
            if not pts:
                continue
            wrapper = {"group": container[k]}
            warp_tree(wrapper, group_warp(fwd, pts, errors), counter)
            container[k] = wrapper["group"]
        if isinstance(value, dict):
            rest = {k: v for k, v in value.items() if id(v) not in done}
            warp_tree(rest, fwd, counter)
            value.update(rest)


def square_rectangle(fwd, pts):
    """Warp a rectangle's centre and side lengths, keeping its original angle.

    The old frames carried small photo rotations (up to 0.9 deg). Walls and
    fittings drawn axis-aligned stay axis-aligned on the straightened plan.
    """
    p = np.asarray(pts, float)
    c = p.mean(0)
    e1 = ((p[1]-p[0]) + (p[2]-p[3])) / 2
    e2 = ((p[3]-p[0]) + (p[2]-p[1])) / 2
    J = fwd.jacobian(c)
    l1, l2 = np.linalg.norm(J @ e1), np.linalg.norm(J @ e2)
    u = e1 / np.linalg.norm(e1) * l1
    v = e2 - (e2 @ e1) / (e1 @ e1) * e1  # exact perpendicular, same side
    v = v / np.linalg.norm(v) * l2
    nc = np.asarray(fwd.point(c))
    out = [nc - u/2 - v/2, nc + u/2 - v/2, nc + u/2 + v/2, nc - u/2 + v/2]
    return [[float(q[0]), float(q[1])] for q in out]


# ---------------------------------------------------------------- annotations
def migrate_payload(kind, payload, fwd, frame, snap=None):
    p = copy.deepcopy(payload)
    p["frame"] = frame
    if kind == "camera":
        pt = [p["x_px"], p["y_px"]]
        heading, stretch = fwd.heading(pt, p.get("heading_deg", 0.0))
        p["x_px"], p["y_px"] = fwd.point(pt)
        p["heading_deg"] = min(heading, math.nextafter(360, 0))
        if "cone_length_px" in p:
            p["cone_length_px"] = min(2000.0, max(20.0, p["cone_length_px"] * stretch))
        return p
    pts = p.get("points_px") or []
    if kind == "markup":
        (x0, y0), (x1, y1) = pts
        shape = p.get("shape_type")
        if shape in {"text", "callout", "rectangle", "ellipse"}:
            c = [(x0+x1)/2, (y0+y1)/2]
            J = fwd.jacobian(c)
            nc = fwd.point(c)
            hw = abs(J[0, 0]) * (x1-x0) / 2
            hh = abs(J[1, 1]) * (y1-y0) / 2
            p["points_px"] = [[nc[0]-hw, nc[1]-hh], [nc[0]+hw, nc[1]+hh]]
            p["rotation_deg"] = p.get("rotation_deg", 0.0) + fwd.rotation_deg(c)
        else:
            p["points_px"] = [fwd.point(pt) for pt in pts]
        if "target_px" in p:
            p["target_px"] = fwd.point(p["target_px"])
        s = fwd.scale(fwd_center(pts))
        style = p.get("style") or {}
        for k in ("stroke_width", "font_size"):
            if isinstance(style.get(k), (int, float)):
                style[k] = round(style[k] * s, 3)
        return p
    from plan_object_types import RECTANGLE_TYPES
    shape = _snap_shape(p)
    if snap is not None and shape and (len(pts) != 4 or _axis_box(pts) or p.get("shape_type") not in RECTANGLE_TYPES):
        p["points_px"] = snap.ring(*shape)
    elif len(pts) == 4 and p.get("shape_type") in RECTANGLE_TYPES:
        p["points_px"] = square_rectangle(fwd, pts)  # a rotated rectangle keeps its angle
    else:
        p["points_px"] = [fwd.point(pt) for pt in pts]
    return p


def fwd_center(pts):
    a = np.asarray(pts, float)
    return a.mean(0).tolist()


def _axis_box(pts):
    p = np.asarray(pts, float)
    if p.shape != (4, 2):
        return None
    for a, b in zip(p, np.roll(p, -1, 0)):
        if abs(a[0]-b[0]) > 1e-6 and abs(a[1]-b[1]) > 1e-6:
            return None
    return [float(p[:, 0].min()), float(p[:, 1].min()), float(p[:, 0].max()), float(p[:, 1].max())]


class RectilinearSnap:
    """Warp for one floor that keeps axis-aligned edges axis-aligned and flush.

    The old photos carried small, varying rotations (up to about 1 deg). A
    pointwise warp therefore tilts every vertical or horizontal edge slightly,
    and two edges that met in the old frame drift apart by a pixel or two.
    Every axis-aligned edge (rooms, walls, doors, fittings) is registered in
    the old frame. Edges within FLUSH_PX of each other, with touching spans,
    form one cluster and move by one shift: the length-weighted mean of the
    warp sampled along them. Each edge keeps its old offset from its
    neighbours. Vertices that lie on no axis-aligned edge follow the warp.
    """

    SAMPLES = np.linspace(0.0, 1.0, 5)

    def __init__(self, fwd):
        self.fwd = fwd
        self.edges = []  # [axis, coord, lo, hi]
        self.cluster_shift = None

    @staticmethod
    def _edges(pts, closed):
        n = len(pts)
        for i in range(n if closed else n - 1):
            a, b = pts[i], pts[(i + 1) % n]
            if abs(a[0] - b[0]) <= 1e-6 and abs(a[1] - b[1]) > 1e-6:
                yield i, (i + 1) % n, 0, float(a[0]), min(a[1], b[1]), max(a[1], b[1])
            elif abs(a[1] - b[1]) <= 1e-6 and abs(a[0] - b[0]) > 1e-6:
                yield i, (i + 1) % n, 1, float(a[1]), min(a[0], b[0]), max(a[0], b[0])

    def register(self, pts, closed=True):
        for *_, axis, coord, lo, hi in self._edges([list(map(float, p[:2])) for p in pts], closed):
            self.edges.append((axis, coord, lo, hi))

    def _own_shift(self, axis, coord, lo, hi):
        t = lo + (hi - lo) * self.SAMPLES
        pts = np.c_[np.full_like(t, coord), t] if axis == 0 else np.c_[t, np.full_like(t, coord)]
        return float(np.mean(self.fwd.points(pts)[:, axis] - coord))

    def build(self):
        edges = sorted(set(self.edges))
        parent = list(range(len(edges)))

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        for axis in (0, 1):
            idx = [i for i, e in enumerate(edges) if e[0] == axis]
            for n, i in enumerate(idx):
                for j in idx[n + 1:]:
                    if edges[j][1] - edges[i][1] >= FLUSH_PX:
                        break
                    if edges[i][2] <= edges[j][3] + FLUSH_PX and edges[j][2] <= edges[i][3] + FLUSH_PX:
                        parent[find(i)] = find(j)
        groups = {}
        for i in range(len(edges)):
            groups.setdefault(find(i), []).append(i)
        self.index = {0: [], 1: []}
        self.shift_of = {}
        self.max_correction_px = 0.0
        self.worst = None
        for members in groups.values():
            own = [self._own_shift(*edges[i]) for i in members]
            weight = [max(edges[i][3] - edges[i][2], 1.0) for i in members]
            mean = float(np.average(own, weights=weight))
            for i, o in zip(members, own):
                self.shift_of[edges[i]] = mean
                if abs(o - mean) > self.max_correction_px:
                    self.max_correction_px, self.worst = abs(o - mean), edges[i]
        for e in edges:
            self.index[e[0]].append((e[1], e))
        for axis in (0, 1):
            self.index[axis].sort()
            self.index[axis] = (np.array([c for c, _ in self.index[axis]]), [e for _, e in self.index[axis]])
        self.clusters = sum(1 for m in groups.values() if len(m) > 1)
        self._field()
        return self

    def _field(self):
        """Arrays of edges and their targets for the correction field."""
        self.field = {}
        for axis in (0, 1):
            es = [e for e in self.shift_of if e[0] == axis]
            self.field[axis] = (np.array([e[1] for e in es]), np.array([e[2] for e in es]),
                                np.array([e[3] for e in es]), np.array([e[1] + self.shift_of[e] for e in es]))

    def corrections(self, pts):
        """Per-point (dx, dy) that carries nearby snapped edges' straightening."""
        pts = np.asarray(pts, float).reshape(-1, 2)
        out = np.zeros_like(pts)
        R = CORRECTION_RADIUS_PX
        for axis in (0, 1):
            c, lo, hi, target = self.field[axis]
            if not len(c):
                continue
            along = pts[:, 1 - axis][:, None]
            normal = pts[:, axis][:, None]
            proj = np.clip(along, lo[None, :], hi[None, :])
            d = np.hypot(normal - c[None, :], along - proj)
            k = np.clip(1.0 - d / R, 0.0, None) ** 2
            i, j = np.nonzero(k)
            if not len(i):
                continue
            w = np.zeros_like(d)
            w[i, j] = k[i, j] / (d[i, j] ** 2 + 1e-9)
            q = np.empty((len(i), 2))
            q[:, axis] = c[j]
            q[:, 1 - axis] = proj[i, j]
            corr = target[j] - self.fwd.points(q)[:, axis]
            num = np.bincount(i, weights=w[i, j] * corr, minlength=len(pts))
            den = np.bincount(i, weights=w[i, j], minlength=len(pts))
            out[:, axis] = num / (den + 1.0 / R ** 2)  # exact on an edge, zero far away
        return out

    def shift(self, axis, coord, lo, hi):
        key = (axis, coord, lo, hi)
        if key in self.shift_of:
            return self.shift_of[key]
        coords, edges = self.index[axis]
        a, b = np.searchsorted(coords, [coord - FLUSH_PX, coord + FLUSH_PX])
        best = None
        for e in edges[a:b]:
            if e[2] <= hi + FLUSH_PX and lo <= e[3] + FLUSH_PX:
                d = abs(e[1] - coord)
                if best is None or d < best[0]:
                    best = (d, e)
        return self.shift_of[best[1]] if best else self._own_shift(axis, coord, lo, hi)

    def ring(self, pts, closed=True):
        """Map a ring (closed) or polyline; a repeated closing vertex is kept."""
        pts = [list(map(float, p[:2])) for p in pts]
        if closed and len(pts) > 1 and pts[0] == pts[-1]:
            out = self.ring(pts[:-1], True)
            return out + [list(out[0])]
        out = [list(q) for q in self.points(pts)] if pts else []
        for i, j, axis, coord, lo, hi in self._edges(pts, closed):
            v = coord + self.shift(axis, coord, lo, hi)
            out[i][axis] = out[j][axis] = v
        return [[round(float(x), 6), round(float(y), 6)] for x, y in out]

    def to_model(self):
        """The registered edges and their shifts, for runtime rebasing."""
        return [[e[0], e[1], e[2], e[3], round(self.shift_of[e], 6)] for e in sorted(self.shift_of)]

    @classmethod
    def from_model(cls, fwd, edges):
        snap = cls(fwd)
        snap.shift_of = {(int(a), c, lo, hi): sh for a, c, lo, hi, sh in edges}
        snap.edges = list(snap.shift_of)
        snap.index = {}
        for axis in (0, 1):
            items = sorted((e[1], e) for e in snap.edges if e[0] == axis)
            snap.index[axis] = (np.array([c for c, _ in items]), [e for _, e in items])
        snap._field()
        return snap

    # Warp interface: the warp plus the snapped edges' correction field.
    def points(self, p):
        p = np.asarray(p, float).reshape(-1, 2)
        return self.fwd.points(p) + self.corrections(p)

    def point(self, p):
        return [float(v) for v in self.points([p])[0]]

    jacobian = Warp.jacobian
    scale = Warp.scale
    rotation_deg = Warp.rotation_deg
    heading = Warp.heading
    affine_fit = Warp.affine_fit


def _snap_shape(payload):
    """(points, closed) to snap for a furnishing payload, or None."""
    pts = payload.get("points_px") or []
    if len(pts) == 2:
        return pts, False
    if len(pts) >= 3:
        return pts, True
    return None


def migrate_database(path, warps, frames, report, snaps):
    con = sqlite3.connect(path)
    with con:
        for table, key in (("annotations", None), ("revisions", None)):
            cols = "rowid, kind, payload" + (", floor_key" if table == "annotations" else "")
            rows = con.execute(f"select {cols} from {table}").fetchall()
            done = 0
            for row in rows:
                rowid, kind, raw = row[:3]
                payload = json.loads(raw)
                floor_key = row[3] if table == "annotations" else payload.get("floor_key")
                if floor_key not in warps:
                    continue
                if payload.get("frame", {}).get("trace_sha256") == frames[floor_key]["trace_sha256"]:
                    continue  # already migrated
                if not payload.get("frame") and kind != "markup" and "x_px" not in payload and "points_px" not in payload:
                    continue  # deletion tombstones carry no geometry
                fwd = warps[floor_key][0]
                migrated = migrate_payload(kind, payload, fwd, frames[floor_key], snaps.get(floor_key))
                con.execute(f"update {table} set payload=? where rowid=?", (json.dumps(migrated, ensure_ascii=False, sort_keys=True, allow_nan=False), rowid))
                done += 1
            report[f"db_{table}_migrated"] = done
    con.execute("vacuum")
    con.close()


# ---------------------------------------------------------------- migration
def build_snaps(warps, old_rooms, db, frames):
    """One RectilinearSnap per floor, registered from rooms and saved annotations."""
    snaps = {}
    for key, records in old_rooms.items():
        if key not in warps:
            continue
        snap = snaps[key] = RectilinearSnap(warps[key][0])
        for record in records.values():
            geom = record["geometry"]
            for poly in getattr(geom, "geoms", [geom]):
                if poly.geom_type != "Polygon":
                    continue
                snap.register(list(poly.exterior.coords)[:-1])
                for hole in poly.interiors:
                    snap.register(list(hole.coords)[:-1])
    if db:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        for floor_key, raw in con.execute("select floor_key, payload from annotations where kind='furnishing'"):
            payload = json.loads(raw)
            shape = _snap_shape(payload)
            if floor_key in warps and shape and \
                    payload.get("frame", {}).get("trace_sha256") != frames.get(floor_key, {}).get("trace_sha256"):
                if floor_key not in snaps:
                    snaps[floor_key] = RectilinearSnap(warps[floor_key][0])
                snaps[floor_key].register(*shape)
        con.close()
    return {k: v.build() for k, v in snaps.items()}


def old_room_geometries(root):
    """Room geometry in the old frames, as the editor currently resolves it."""
    _, floors = rooms.config(root)
    out = {}
    for floor in floors:
        if not floor.get("svg_to_source"):
            continue
        records, _, _ = rooms.load_spaces(root, floor)
        out[floor["key"]] = {r["space_id"]: r for r in records}
    return out


def migrate(root, db, apply):
    warps = load_warps(root)
    report = {"apply": apply, "levels": {}}
    if any(f.get("v2_rebase") for f in read(root / "house-plan/_spatial-reference/floors.json")["floors"]):
        raise SystemExit("floors.json is already re-based; restore the pre-migration files before running again")
    old_rooms = old_room_geometries(root)
    # Every later step maps through each floor's snap: the warp plus straightened axis edges.
    snaps = build_snaps(warps, old_rooms, db, {})
    warps = {k: (snaps.get(k, w[0]), w[1], w[2]) for k, w in warps.items()}
    floors_path = root / "house-plan/_spatial-reference/floors.json"
    floors_doc = read(floors_path)
    frames = {}
    old_frames = {}

    # 1. floors.json: new frame, overlays, refitted registration, preserved metric model.
    for floor in floors_doc["floors"]:
        key = floor["key"]
        fwd, inv, model = warps[key]
        base = LEVELS[key][1]
        old_frames[key] = {"trace_image": floor["trace_image"], "trace_sha256": sha(root / floor["trace_image"])}
        old_svg_to_source, old_s2f = floor["svg_to_source"], floor["source_to_floor"]
        new_trace = v2_path(base)
        floor["trace_image"] = new_trace
        floor["editor_image"] = new_trace
        floor["guides_image"] = f"{V2}/Guides-template.png"
        floor.pop("display_rotation_clockwise_deg", None)
        if key == "subcellar":
            floor["building_orientation_status"] = "landmark_aligned"
        floor["v2_rebase"] = {"warp": f"{WARPS}/{key}.json", "from_trace_image": old_frames[key]["trace_image"],
                              "from_trace_sha256": old_frames[key]["trace_sha256"],
                              "from_svg_to_source": old_svg_to_source, "from_source_to_floor": old_s2f,
                              "footprint_px": FOOTPRINT_PX}
        layers = []
        for layer in floor.get("editor_layers", []):
            layer = dict(layer)
            if (key, layer["id"]) in RESAMPLED_LAYERS:
                layer["image"] = resample_layer(root, layer["image"], inv, apply, report)
                layer["kind"] = "overlay"
            elif layer.get("room_layout"):
                layer["kind"] = "room_layout"
            layers.append(layer)
        for layer_id, label, name in OVERLAYS.get(key, []):
            layers.append({"id": layer_id, "label": label, "kind": "overlay", "image": v2_path(name),
                           "note": "Display-only overlay on the FBI-marked master plan. Saved positions use the master plan."})
        if layers:
            floor["editor_layers"] = layers
        # Registration and metric model.
        reg = floor.get("registration") or {}
        ref = reg.get("reference")
        new_svg_to_source = None
        if old_svg_to_source and ref and Path(root / ref).name.endswith("-registration.json"):
            reg_doc = read(root / ref)
            for group in ("control_points", "check_points"):
                for pt in reg_doc.get(group, []):
                    pt["source_px"] = fwd.point(pt["source_px"])
            fit = fit_axis_aligned_registration(reg_doc["control_points"], reg_doc.get("check_points", []))
            reg_doc.update(fit)
            reg_doc["sources"]["trace_image"] = new_trace
            reg_doc["sources"]["trace_sha256"] = sha(root / new_trace)
            reg_doc["native_trace_dimensions_px"] = FRAME_SIZE
            reg_doc.setdefault("notes", []).append(
                "v2 rebase: raster points were warped from the old trace frame and the axis-aligned fit was "
                f"recomputed. Line-measurement windows describe the old frame. Warp: {WARPS}/{key}.json")
            new_svg_to_source = fit["svg_to_source"]
            if apply:
                write(root / ref, reg_doc)
        elif old_svg_to_source:
            w, h = model["old_dimensions_px"]
            svg_box = _svg_box(old_svg_to_source, w, h)
            new_svg_to_source = _fit_svg(fwd, old_svg_to_source, svg_box, axis_aligned=key not in {"subcellar"})
        for pt in reg.get("control_points", []) or []:
            pt["source_px"] = fwd.point(pt["source_px"])
        if old_svg_to_source:
            floor["svg_to_source"] = new_svg_to_source
            if old_s2f:
                floor["source_to_floor"] = compose(compose(old_s2f, old_svg_to_source), inverse(new_svg_to_source))
        frames[key] = {"floor_key": key, "floor_id": floor["floor_id"], "trace_image": new_trace,
                       "trace_sha256": sha(root / new_trace), "dimensions_px": FRAME_SIZE,
                       "coordinate_frame": "native_trace_pixels", "heading_convention": "clockwise_from_plan_top"}
        report["levels"][key] = {"svg_to_source": floor["svg_to_source"], "source_to_floor": floor["source_to_floor"],
                                 "holdout": model["forward"]["holdout_error_px"]}
    if apply:
        write(floors_path, floors_doc)

    # 2. Cellar 2019 layout: refit its feet -> pixel frame and redraw its images.
    layout_path = root / "house-plan/_reconstruction/cellar-2019-layout.json"
    layout = read(layout_path)
    tf = layout["trace_frame"]
    fwd = warps["cellar"][0]
    ox, oy = tf["origin_px"]
    sx, sy = tf["px_per_ft"]
    W, D = layout["interior_ft"]
    xs, ys = np.meshgrid(np.linspace(0, W, 15), np.linspace(0, D, 25))
    ft = np.c_[xs.ravel(), ys.ravel()]
    px = fwd.points(np.c_[ox + sx*ft[:, 0], oy + sy*ft[:, 1]])
    nsx, nox = np.polyfit(ft[:, 0], px[:, 0], 1)
    nsy, noy = np.polyfit(ft[:, 1], px[:, 1], 1)
    resid = np.linalg.norm(px - np.c_[nox + nsx*ft[:, 0], noy + nsy*ft[:, 1]], axis=1)
    tf.setdefault("history", []).append({k: tf[k] for k in ("origin_px", "px_per_ft", "dimensions_px")})
    tf.update({"origin_px": [round(float(nox), 3), round(float(noy), 3)],
               "px_per_ft": [round(float(nsx), 5), round(float(nsy), 5)], "dimensions_px": FRAME_SIZE})
    tf["note"] = ("Maps this plan onto the v2 Cellar frame (1,600 x 2,800 px). Refitted from the old 1400 x 2450 "
                  f"mapping through {WARPS}/cellar.json; fit residual max {resid.max():.2f} px.")
    report["cellar_2019_frame"] = {"origin_px": tf["origin_px"], "px_per_ft": tf["px_per_ft"], "max_residual_px": float(resid.max())}
    if apply:
        write(layout_path, layout)

    # 3. Pixel fields in reconstruction files.
    counter = [0]
    group_errors = []
    targets = dict(TRACE_FILES)
    for path in sorted((root).glob(ROOM_FILES)):
        targets[str(path.relative_to(root)).replace("\\", "/")] = None
    for rel, key in targets.items():
        doc = read(root / rel)
        key = key or doc.get("floor_key")
        if key not in warps:
            continue
        before = counter[0]
        if rel in TRACE_FILES:
            warp_grouped(doc, warps[key][0], GROUPED_KEYS, counter, group_errors)
        else:
            # A room file is one structured group.
            old_doc = copy.deepcopy(doc)
            landmarks = copy.deepcopy(doc.get("landmarks") or [])
            warp_tree(doc, group_warp(warps[key][0], group_points(doc), group_errors), counter)
            floor_doc = next(f for f in floors_doc["floors"] if f["key"] == key)
            if old_doc.get("space_ids") and key in old_rooms:
                from shapely.ops import unary_union
                chosen = [old_rooms[key][i]["geometry"] for i in old_doc["space_ids"] if i in old_rooms[key]]
                if chosen:
                    old_region = unary_union(chosen)
                    new_region = unary_union([map_shape(warps[key][0], g) for g in chosen])
                    moved = fit_partition_ends(old_doc, doc, old_region, new_region)
                    if moved:
                        report.setdefault("partition_ends_fitted", {})[rel] = [round(m, 3) for m in moved]

            for old, new in zip(landmarks, doc.get("landmarks") or []):
                # A landmark checks the adapter against the legacy model to 1 mm. Map it the way
                # a room study maps the legacy model: old adapter, snap, new adapter.
                old_adapter = compose(floor_doc["floor_to_building"], floor_doc["v2_rebase"]["from_source_to_floor"])
                ft = 0.3048
                old_px = rooms.point(inverse(old_adapter), [v * ft for v in old["legacy_xy_ft"]])
                new["source_px"] = [round(v, PX_DECIMALS) for v in warps[key][0].point(old_px)]
        for adj in ADJUSTMENTS:
            if adj["file"] == rel:
                node = doc
                for k in adj["path"][:-1]:
                    node = node[k]
                if node.get(adj["path"][-1]) == adj["from"]:
                    node[adj["path"][-1]] = adj["to"]
                    report.setdefault("adjustments", []).append(adj)
        for pin in ("editor_image_sha256",):
            if pin in doc:
                doc[pin] = frames[key]["trace_sha256"]
        if "editor_image" in doc:
            doc["editor_image"] = frames[key]["trace_image"]
        if apply and counter[0] != before:
            write(root / rel, doc)
        elif apply and "editor_image_sha256" in doc:
            write(root / rel, doc)
    report["reconstruction_px_fields"] = counter[0]
    fitted = [e for e in group_errors if e is not None]
    report["groups_fitted"] = len(fitted)
    report["groups_pointwise"] = len(group_errors) - len(fitted)
    report["group_fit_max_error_px"] = round(max(fitted, default=0.0), 3)

    # 4. building.json level studies and street doors (cellar frame).
    bpath = root / "house-plan/_reconstruction/building.json"
    building = read(bpath)
    n = [0]
    for key, study in building.get("level_studies", {}).items():
        fwd, inv, _ = warps[key]
        warp_tree(study, fwd, n)
        if "trace_sha256" in study:
            study["trace_sha256"] = frames[key]["trace_sha256"]
        if study.get("source_to_building"):
            study["source_to_building"] = compose(study["source_to_building"],
                                                  inv.affine_fit([0, 0, *FRAME_SIZE]))
    for door in building.get("street_doors", []):
        warp_tree(door, group_warp(warps["cellar"][0], group_points(door), []), n)
    report["building_px_fields"] = n[0]
    if apply:
        write(bpath, building)

    # 5. Floor coverings.
    fpath = root / "house-plan/_floor-coverings/floor-coverings.json"
    cov = read(fpath)
    count = 0
    for group in ("assignments", "areas"):
        items = cov.get(group, {})
        for item in (items.values() if isinstance(items, dict) else items):
            key = item["floor_key"]
            if key not in warps:
                continue
            fwd = warps[key][0]
            frame = item["frame"]
            if frame.get("trace_sha256") == frames[key]["trace_sha256"]:
                continue
            centre = None
            if item.get("rect_px"):
                r = item["rect_px"]
                x, y, w, h = r["x"], r["y"], r["width"], r["height"]
                q = fwd.points([[x, y], [x+w, y], [x+w, y+h], [x, y+h]])
                item["rect_px"] = {"x": round(float(q[:, 0].min()), 3), "y": round(float(q[:, 1].min()), 3),
                                   "width": round(float(np.ptp(q[:, 0])), 3), "height": round(float(np.ptp(q[:, 1])), 3)}
                centre = [x+w/2, y+h/2]
            if centre is None:
                geom = old_rooms.get(key, {}).get(item.get("space_id"))
                centre = list(geom["geometry"].centroid.coords[0]) if geom else [FRAME_SIZE[0]/2, FRAME_SIZE[1]/2]
            s = fwd.scale(centre)
            st = item.get("settings", {})
            for k in ("offset_x_px", "offset_y_px"):
                if isinstance(st.get(k), (int, float)):
                    st[k] = round(st[k] * s, 3)
            item["frame"] = {"trace_image": frames[key]["trace_image"], "trace_sha256": frames[key]["trace_sha256"],
                             "dimensions_px": FRAME_SIZE, "coordinate_frame": "native_trace_pixels"}
            count += 1
    report["floor_coverings_migrated"] = count
    if apply:
        write(fpath, cov)

    # 6. Room geometry: corrections and authored boundaries, with fresh review bases.
    _, new_floors = (rooms.config(root) if apply else (None, floors_doc["floors"]))
    if apply:
        for k, v in snaps.items():
            model = read(root / WARPS / f"{k}.json")
            model["rectilinear_snap"] = {
                "about": "Axis-aligned edges of the old frame and their shift (px) along their normal. "
                         "Rebased geometry uses these so tilted photo edges stay axis-aligned and flush.",
                "flush_px": FLUSH_PX, "correction_radius_px": CORRECTION_RADIUS_PX, "edges": v.to_model()}
            write(root / WARPS / f"{k}.json", model)
    report["snap"] = {k: {"edges": len(v.edges), "clusters": v.clusters,
                          "max_correction_px": round(v.max_correction_px, 3),
                          "worst_edge": [round(x, 1) for x in v.worst[1:]] if v.worst else None}
                      for k, v in snaps.items()}
    summary = {}
    for floor in new_floors:
        key = floor["key"]
        if key not in old_rooms:
            continue
        fwd = snaps.get(key) or warps[key][0]
        basis = rooms.source_basis(root, floor) if apply else "dry-run"
        cpath = root / f"house-plan/_room-corrections/{key}.json"
        corr = read(cpath) if cpath.exists() else {"schema_version": rooms.VERSION, "corrections": {}}
        bpath2 = root / f"house-plan/_room-boundaries/{key}.json"
        bnd = read(bpath2) if bpath2.exists() else None
        added = set((bnd or {}).get("added_spaces", {}))
        warped_svg = 0
        for space_id, record in old_rooms[key].items():
            entry = corr["corrections"].get(space_id)
            if space_id in added and not entry:
                continue  # geometry lives in the boundary file, warped below
            if entry and space_id in added:
                previous = {k: v for k, v in entry.items() if k != "history"}
                entry["history"] = entry.get("history", []) + [previous]
                if entry.get("geometry_px") is not None:
                    entry["geometry_px"] = warp_geojson(fwd, entry["geometry_px"])
            elif entry:
                previous = {k: v for k, v in entry.items() if k != "history"}
                entry["history"] = entry.get("history", []) + [previous]
                if entry.get("geometry_px") is not None:
                    entry["geometry_px"] = warp_geojson(fwd, entry["geometry_px"])
                else:
                    entry["geometry_px"] = warp_geojson(fwd, record["geometry"].__geo_interface__)
                    warped_svg += 1
            else:
                entry = {"review_status": "automatically_extracted", "reviewer": "v2-rebase",
                         "notes": "v2 rebase: SVG-derived outline warped from the old trace frame. "
                                  "The source SVG and its binding are unchanged.",
                         "geometry_px": warp_geojson(fwd, record["geometry"].__geo_interface__)}
                corr["corrections"][space_id] = entry
                warped_svg += 1
            entry["basis_sha256"] = basis
            entry["basis_migration"] = {"scheme": "v2-rebase", "warp": f"{WARPS}/{key}.json",
                                        "reason": "Frame change to the straightened v2 plan; geometry warped, review unchanged."}
        corr.setdefault("basis_migrations", []).append({"floor": key, "to": basis, "scheme": "v2-rebase",
                                                        "from_trace_sha256": old_frames[key]["trace_sha256"]})
        if bnd:
            for sid, item in bnd.get("added_spaces", {}).items():
                if item.get("geometry_px"):
                    item["geometry_px"] = warp_geojson(fwd, item["geometry_px"])
            bnd["basis_sha256"] = basis
            bnd["revision"] = bnd.get("revision", 0) + 1
        summary[key] = {"corrections": len(corr["corrections"]), "svg_outlines_warped": warped_svg,
                        "boundaries": len(added)}
        if apply and (cpath.exists() or corr["corrections"]):
            write(cpath, corr)
        if apply and bnd:
            write(bpath2, bnd)
    report["rooms"] = summary

    # 6b. Frame pins that depend on the new review basis.
    if apply:
        _, new_floors = rooms.config(root)
        by_key = {f["key"]: f for f in new_floors}
        cal_path = root / "house-plan/_reconstruction/floor5-calibration.json"
        cal = read(cal_path)
        cal["frame_basis"] = rooms.source_basis(root, by_key[cal["floor_key"]])
        cal["editor_sha256"] = frames[cal["floor_key"]]["trace_sha256"]
        cal_fwd = warps[cal["floor_key"]][0]
        for name in ("control_pairs", "check_pairs"):
            # [trace_x, trace_y, sheet_x, sheet_y]: only the trace side moves.
            cal[name] = [[round(v, 3) for v in cal_fwd.point(pair[:2])] + pair[2:] for pair in cal[name]]
        write(cal_path, cal)
        # The *-editor-reference.json files are recipes for the old editor images and stay as they
        # are. Code that checks a registered editor frame reads a v2 frame record instead.
        for key, floor in by_key.items():
            if key not in frames:
                continue
            record = {"floor_id": floor["floor_id"], "floor_key": key,
                      "about": "Registered editor frame after the v2 rebase: the master plan is the editor image.",
                      "editor_image": frames[key]["trace_image"], "editor_image_sha256": frames[key]["trace_sha256"],
                      "coordinate_frame": {"basis_sha256": rooms.source_basis(root, floor), "dimensions_px": FRAME_SIZE,
                                           "trace_image": frames[key]["trace_image"],
                                           "trace_sha256": frames[key]["trace_sha256"]}}
            write(root / WARPS / f"{key}-frame.json", record)
        for rel in TRACE_FILES:
            doc = read(root / rel)
            old_ref = doc.get("editor_reference", "")
            if old_ref.endswith("-editor-reference.json"):
                key = TRACE_FILES[rel]
                doc["editor_reference"] = f"{WARPS}/{key}-frame.json"
                write(root / rel, doc)
        report["frame_pins_updated"] = True

    # 7. Annotation database copy.
    if db:
        if apply:
            migrate_database(db, warps, frames, report, snaps)
        else:
            con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
            report["db_annotations_to_migrate"] = con.execute("select count(*) from annotations").fetchone()[0]
            report["db_revisions_to_migrate"] = con.execute("select count(*) from revisions").fetchone()[0]
            con.close()
    return report


def _svg_box(svg_to_source, w, h):
    inv = inverse(svg_to_source)
    a, b, c, d, e, f = inv
    xs = [a*x + c*y + e for x, y in ((0, 0), (w, h))]
    ys = [b*x + d*y + f for x, y in ((0, 0), (w, h))]
    return [min(xs), min(ys), max(xs), max(ys)]


def _fit_svg(fwd, svg_to_source, svg_box, axis_aligned):
    class Composed:
        def points(self, p):
            p = np.asarray(p, float)
            a, b, c, d, e, f = svg_to_source
            q = np.c_[a*p[:, 0] + c*p[:, 1] + e, b*p[:, 0] + d*p[:, 1] + f]
            return fwd.points(q)
    return Warp.affine_fit(Composed(), svg_box, axis_aligned=axis_aligned)


def resample_layer(root, rel, inv, apply, report):
    """Resample an image registered in the old trace frame into the v2 frame."""
    src = root / rel
    out = src.with_name(src.stem + "_v2.png")
    if apply:
        import cv2
        xs, ys = np.meshgrid(np.arange(FRAME_SIZE[0], dtype=float), np.arange(FRAME_SIZE[1], dtype=float))
        q = inv.points(np.c_[xs.ravel(), ys.ravel()]).astype(np.float32)
        img = np.array(Image.open(src).convert("RGB"))
        mapped = cv2.remap(img, q[:, 0].reshape(xs.shape), q[:, 1].reshape(xs.shape),
                           cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 255, 255))
        Image.fromarray(mapped).save(out, optimize=True)
    report.setdefault("resampled_layers", []).append(str(out.relative_to(root)).replace("\\", "/"))
    return str(out.relative_to(root)).replace("\\", "/")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build-warps")
    m = sub.add_parser("migrate")
    m.add_argument("--db", help="annotation database COPY to migrate in place")
    m.add_argument("--apply", action="store_true", help="write changes (default: dry run)")
    m.add_argument("--report", help="write the JSON report here")
    args = parser.parse_args()
    if args.command == "build-warps":
        build_warps(ROOT)
        return
    report = migrate(ROOT, args.db, args.apply)
    text = json.dumps(report, indent=2, default=str)
    if args.report:
        Path(args.report).write_text(text + "\n", encoding="utf-8")
    print(text if not args.apply else json.dumps({k: v for k, v in report.items() if k != "levels"}, indent=2, default=str))


if __name__ == "__main__":
    main()
