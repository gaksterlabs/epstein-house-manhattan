"""Stage 2. Extrude one uncut exterior wall footprint with a clear interior."""
import math

from shapely import Polygon, constrained_delaunay_triangles, orient_polygons

from plan_calibration import project
from rooms import read_json, safe


def extrude(footprint, base, top):
    if not (math.isfinite(base) and math.isfinite(top) and base < top
            and footprint.is_valid and footprint.area > 0):
        raise ValueError("Invalid exterior footprint or elevations")
    poly = orient_polygons(footprint)
    rings = [list(r.coords)[:-1] for r in (poly.exterior, *poly.interiors)]
    xy = [p for ring in rings for p in ring]
    index = {p: i for i, p in enumerate(xy)}
    n = len(xy)
    if len(index) != n:
        raise ValueError("Exterior rings share a vertex")
    vertices = [[x, y, z] for z in (base, top) for x, y in xy]
    faces, edges = [], []
    for triangle in constrained_delaunay_triangles(poly).geoms:
        a,b,c = [index[p] for p in list(orient_polygons(triangle).exterior.coords)[:-1]]
        faces.extend([[a,c,b], [a+n,b+n,c+n]])
    for ring in rings:
        for a,b in zip(ring, ring[1:] + ring[:1]):
            i,j = index[a],index[b]
            faces.extend([[i,j,j+n], [i,j+n,i+n]])
            edges.extend([[i,j], [i+n,j+n], [i,i+n]])
    return dict(vertices_m=vertices, triangles=faces, edges=edges, rings_m=rings,
                top_m=top, bottom_m=base, area_m2=poly.area, volume_m3=poly.area*(top-base))


def build_exterior(root, pilot, scene):
    source = read_json(safe(root, pilot["exterior"]))
    slab = scene["slab"]
    if (source["floor_key"] != scene["floor"] or source["page_id"] != scene["page_id"]
            or source["slab_id"] != slab["id"] or slab["frame"] != "drawing"):
        raise ValueError("Exterior source does not match the approved slab")
    matrix = scene["frames"]["drawing"]["sheet_to_xy"]
    def metric(p):
        return project(matrix,p)

    # Sample the normal component only. Orthogonalize scan noise against the
    # approved axes without moving the underlying pixels or resizing the slab.
    width, front, rear = slab["width_m"], slab["front_m"], slab["rear_m"]
    thickness = {}
    for side, (a,b) in source["thickness_samples_px"].items():
        axis = 0 if side in ("left","right") else 1
        thickness[side] = round(abs(metric(a)[axis]-metric(b)[axis]), 3)
    l, r, f, back = (thickness[k] for k in ("left","right","front","rear"))
    if min(l,r,f,back) <= 0 or l+r >= width or f+back >= rear-front:
        raise ValueError("Invalid exterior thickness")
    left, right = [metric(source["end_returns_px"][s]) for s in ("left","right")]
    if not (0 < left[0] < right[0] < width and max(left[1], right[1]) < front):
        raise ValueError("Invalid front end returns")
    outer = [(0,left[1]), tuple(left), (left[0],front)]
    inner = [(l,front+f)]
    last = max(l,left[0])
    for marks in source["projections_px"]:
        pts = [metric(p) for p in marks]
        a,b,c,d = [p[0] for p in pts]
        tip = sum(p[1] for p in pts)/4
        if not (last < a < b < c < d < min(width-r,right[0]) and tip < front):
            raise ValueError("Invalid or overlapping exterior projections")
        outer.extend([(a,front),(a,tip),(d,tip),(d,front)])
        inner.extend([(b,front+f),(b,tip+f),(c,tip+f),(c,front+f)])
        last = d
    outer.extend([(right[0],front), tuple(right), (width,right[1]), (width,rear), (0,rear)])
    inner.extend([(width-r,front+f), (width-r,rear-back), (l,rear-back)])
    footprint = Polygon(outer,[inner])
    height = pilot["provisional_m"]["ceiling_height"]
    if not math.isfinite(height) or height <= 0:
        raise ValueError("Invalid provisional wall height")
    top = round(scene["elevation"]["z_m"] + height, 9)
    solid = extrude(footprint,slab["top_m"],top)
    return dict(solid, id=source["id"], floor_id=scene["floor_id"], source=source,
                source_file=pilot["exterior"], thickness_m=thickness, clear_height_m=height,
                height_m=round(top-slab["top_m"],9), material="Neutral", confidence="Provisional")
