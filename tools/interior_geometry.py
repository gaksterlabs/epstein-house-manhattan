"""Stage 3. Build uncut walls with authored footprints taking precedence."""
from itertools import combinations
import math

from shapely import LineString, Polygon, get_parts, remove_repeated_points, union_all
from shapely.ops import nearest_points

from exterior_geometry import extrude
from plan_calibration import project


def drawing_walls(scene, source, domain, authored, base, top):
    if source is None:
        return dict(solids=[], records=[], footprints_m={}, area_m2=0), union_all([])
    if (source["floor_key"] != scene["floor"] or source["page_id"] != scene["page_id"]
            or source["image_sha256"] != scene["images"]["sheet"][1]):
        raise ValueError("Drawing-derived wall samples do not match the registered sheet")
    sheet_to_xy = scene["frames"]["drawing"]["sheet_to_xy"]
    shapes, records, footprints = {}, [], {}
    for run in source["runs"]:
        key = run["id"]
        outline = [project(sheet_to_xy,p) for p in run["sheet_px"]]
        holes = [[project(sheet_to_xy,p) for p in ring] for ring in run.get("holes_sheet_px",[])]
        poly = Polygon(outline,holes)
        if key in shapes or not poly.is_valid or poly.area <= 0:
            raise ValueError(f"Invalid or duplicate drawing-derived wall {key}")
        shapes[key] = poly
        clipped = poly.intersection(domain).difference(authored)
        footprints[key] = [[list(r.coords)[:-1] for r in (p.exterior,*p.interiors)]
                           for p in get_parts(clipped) if p.geom_type == "Polygon" and p.area > 0]
        records.append(dict(run, area_m2=clipped.area, original_area_m2=poly.area,
                            page_id=source["page_id"], layer="derived",
                            removed_m2=max(0,poly.area-clipped.area)))

    merged = union_all(list(shapes.values())).intersection(domain).difference(authored)
    solids = []
    for part in get_parts(merged):
        if part.geom_type != "Polygon" or part.area <= 0:
            continue
        ids = [key for key, shape in shapes.items() if part.intersection(shape).area > 0]
        # Intersections of projected edges can repeat a vertex at floating-point precision.
        clean = remove_repeated_points(part, tolerance=1e-9)
        solids.append(dict(extrude(clean,base,top), ids=ids))
    return dict(solids=solids, records=records, footprints_m=footprints, area_m2=merged.area), merged


def build_interior(scene, config, source=None):
    if (scene["floor"] != config["floor_key"] or scene["page_id"] != config["page_id"]
            or scene["primary_frame"] != "drawing"):
        raise ValueError("Interior review requires the matching drawing frame")
    frame = scene["frames"]["drawing"]
    exterior = scene["exterior"]
    base, top = scene["slab"]["top_m"], exterior["top_m"]
    if base != exterior["bottom_m"]:
        raise ValueError("Inconsistent wall datum")
    domain = Polygon(exterior["rings_m"][1])
    gap, tolerance = config["gap_limit_m"], config["coverage_tolerance_m"]
    if not (math.isfinite(gap) and math.isfinite(tolerance) and min(gap,tolerance)>0):
        raise ValueError("Invalid review distances")
    shapes, issues, merged_overlaps = {}, [], []

    def flag(kind, ids, message, points):
        issues.append(dict(kind=kind, ids=ids, message=message, points_m=points))

    records = sorted((r for r in scene["records"] if r["kind"] in ("wall","wall_polygon")),
                     key=lambda r:r["id"])
    for record in records:
        key = record["id"]
        if key in shapes:
            raise ValueError("Duplicate wall ID")
        rings = [[project(frame["trace_to_xy"],p) for p in path] for path in record["paths"]]
        if not rings or any(len(path)<3 or any(a==b for a,b in zip(path,path[1:]+path[:1]))
                            for path in rings):
            flag("invalid",[key],"Missing vertices or zero-length edge",rings[0] if rings else [])
            continue
        poly = Polygon(rings[0],rings[1:])
        if not poly.is_valid or poly.area <= 0:
            flag("invalid",[key],"Invalid or self-intersecting footprint",rings[0])
            continue
        if not domain.covers(poly):
            flag("conflict",[key],"Crosses the exterior. Solid withheld.",rings[0])
            continue
        if 0 < poly.distance(domain.boundary) <= gap:
            between = nearest_points(poly,domain.boundary)
            flag("gap",[key],"Clearance to exterior %.1f mm" % (1000*poly.distance(domain.boundary)),
                 [p.coords[0] for p in between])
        shapes[key] = poly

    for (a,x),(b,y) in combinations(shapes.items(),2):
        distance = x.distance(y)
        if 0 < distance <= gap:
            flag("gap",[a,b],"Possible gap %.1f mm" % (distance*1000),
                 [p.coords[0] for p in nearest_points(x,y)])
        elif distance == 0:
            common = x.intersection(y)
            if x.equals(y):
                flag("duplicate",[a,b],"Duplicate footprint",[x.centroid.coords[0]])
            elif common.area > 1e-10:
                merged_overlaps.append([a,b])
            elif common.geom_type in ("Point","MultiPoint") and not common.is_empty:
                flag("contact",[a,b],"Point contact only",[common.centroid.coords[0]])

    # Overlap is an allowed authored junction. Extrude its union once.
    merged = union_all(list(shapes.values()))
    solids = []
    for part in get_parts(merged):
        if part.is_empty:
            continue
        ids = [key for key, shape in shapes.items() if part.contains(shape.representative_point())]
        solids.append(dict(extrude(part,base,top),ids=ids))

    drawing, supplementary = drawing_walls(scene, source, domain, merged, base, top)
    # Audit observations never participate in the union or generate walls.
    nearby = union_all([merged,supplementary]).buffer(tolerance)
    for check in config["checks"]:
        points = [project(frame["sheet_to_xy"],p) for p in check["sheet_px"]]
        line = LineString(points)
        missing = line.difference(nearby).length
        if missing > 1e-6:
            flag("coverage",[],f"{check['label']} · {missing:.2f} m without nearby wall",points)
    if source:
        for mark in source.get("review",[]):
            flag("uncertain",[],mark["label"],[project(frame["sheet_to_xy"],p) for p in mark["sheet_px"]])
    if not records:
        flag("missing",[],"No saved wall objects",[])
    return dict(solids=solids, drawing=drawing, issues=issues, merged_overlaps=merged_overlaps,
                source_count=len(records), checks=config,
                bottom_m=base, top_m=top, area_m2=merged.area,
                footprints_m={key:list(poly.exterior.coords)[:-1] for key,poly in shapes.items()})
