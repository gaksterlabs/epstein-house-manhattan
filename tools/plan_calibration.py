"""Stage 0. Read saved trace geometry and build reversible metric adapters, without a renderer."""
from contextlib import closing
import json
import math
import sqlite3

import numpy as np
from PIL import Image

import rooms
from register_plan_scan import fit_registration
from room_geometry import compose, fit_axis_aligned_registration
from rooms import read_json, safe, sha


def affine(values):
    a, b, c, d, e, f = values
    return np.array([[a, c, e], [b, d, f], [0., 0., 1.]])


def project(matrix, xy):
    x, y, w = np.asarray(matrix) @ [*xy, 1.]
    if not math.isfinite(x+y+w) or abs(w) < 1e-10:
        raise ValueError("Point outside calibration domain")
    return [float(x/w), float(y/w)]


def corners(size):
    w, h = size
    return [[0, 0], [w, 0], [w, h], [0, h]]


def fit(pairs):
    controls = [dict(scan_px=p[:2], floor_local=p[2:]) for p in pairs]
    return np.array(fit_registration(controls, "homography")["matrix"])


def registration(pilot):
    controls, checks = pilot["control_pairs"], pilot["check_pairs"]
    if not checks or {tuple(r[:2]) for r in controls} & {tuple(r[:2]) for r in checks}:
        raise ValueError("Independent sheet checks required")
    sheet_to_trace = np.linalg.inv(fit(controls))
    def residual(pair):
        return math.dist(pair[:2], project(sheet_to_trace, pair[2:]))
    def rms(pairs):
        return math.sqrt(sum(residual(p)**2 for p in pairs)/len(pairs))
    return sheet_to_trace, {
        "controls": len(controls), "control_rms_px": rms(controls), "check_rms_px": rms(checks),
        "checks": [{"px": p[:2], "sheet_px": p[2:], "mapped_px": project(sheet_to_trace, p[2:]),
                    "error_px": residual(p)} for p in checks]}


def drawing(pilot):
    inches = pilot["drawing_inches"]
    depth = inches["front_segment"] + inches["rear_segment"]
    if depth + inches["front_offset"] + inches["rear_offset"] != inches["main_depth"]:
        raise ValueError("Drawing dimension chain does not close")
    metres = {k: v*.0254 for k, v in inches.items()}
    w, d = metres["width"], metres["main_depth"]
    marks = pilot["outer_dimension_intersections_px"]
    fl, fr, rr, rl = [marks[k] for k in ("front_left", "front_right", "rear_right", "rear_left")]
    matrix = fit([fl+[0, 0], fr+[w, 0], rr+[w, d], rl+[0, d]])
    chain = pilot["chain_marks_px"]
    spans = [
        ("Width", fl, fr, w, "width"), ("Overall depth", fr, rr, d, "main_depth"),
        ("F5 chain", chain["front"], chain["rear"], depth*.0254, "floor_depth"),
        ("Front offset", fr, chain["front"], metres["front_offset"], "setback"),
        ("Rear offset", chain["rear"], rr, metres["rear_offset"], None),
        ("Rear segment", chain["rear"], chain["centre"], metres["rear_segment"], None),
        ("Front segment", chain["centre"], chain["front"], metres["front_segment"], None)]
    return matrix, spans


def grid_check(pilot, floor, shared):
    """Recover dimensions from SVG construction lines, independently of the sheet."""
    svg = shared @ affine(floor["svg_to_source"])
    pts = {k: project(svg, p) for k, p in pilot["grid_svg_px"].items()}
    if math.dist(pts["origin"], [0, 0]) > 1e-6:
        raise ValueError("Shared grid origin disagrees with the SVG building line")
    spans = {"width": ("origin", "right"), "main_depth": ("origin", "rear"),
             "floor_depth": ("front", "rear"), "setback": ("origin", "front")}
    return {k: math.dist(pts[a], pts[b]) for k, (a, b) in spans.items()}


def validate(matrix, size):
    """Check handedness, axes, scale variation and inverse across the entire trace."""
    inverse = np.linalg.inv(matrix)
    pixels = corners(size) + [[size[0]/2, size[1]/2]]
    if min((matrix @ [*p, 1])[2] for p in pixels) <= 0:
        raise ValueError("Projection crosses infinity")
    samples = []
    for u, v in pixels:
        p = np.array(project(matrix, [u, v]))
        dx = project(matrix, [u+1, v]) - p
        dy = project(matrix, [u, v-1]) - p
        if dx[0] <= 0 or dy[1] <= 0 or np.linalg.det([dx, dy]) <= 0:
            raise ValueError("Mirrored or reversed plan axes")
        samples.append([math.hypot(*dx), math.hypot(*dy), math.degrees(math.atan2(dx[1], dx[0])),
                        math.degrees(math.atan2(dy[1], dy[0]) - math.atan2(dx[1], dx[0]))-90,
                        math.dist([u, v], project(inverse, p))])
    sx, sy, angle, skew, errors = zip(*samples)
    if max(errors) > 1e-6:
        raise ValueError("Unstable metric inverse")
    return {"centre_m_per_px": [sx[-1], sy[-1]], "axis_rotation_deg": angle[-1],
            "max_skew_deg": max(map(abs, skew)), "roundtrip_px": max(errors),
            "scale_range_m_per_px": [min(*sx, *sy), max(*sx, *sy)]}


def frame(matrix, size, sheet_to_trace, spans, references):
    matrix = matrix/matrix[2, 2]
    result = validate(matrix, size)
    sheet = matrix @ sheet_to_trace
    result.update(trace_to_xy=matrix.tolist(), xy_to_trace=np.linalg.inv(matrix).tolist(),
                  xy_to_sheet=np.linalg.inv(sheet).tolist(), sheet_to_xy=sheet.tolist(), distances=[])
    for label, a, b, printed, key in spans:
        ends = [project(sheet, p) for p in (a, b)]
        result["distances"].append(dict(label=label, ends=ends, measured_m=math.dist(*ends),
                                        printed_m=printed, reference_m=references.get(key)))
    return result


def elevation(schedule, level_id, ground_id):
    levels = {r["level_id"]: r for r in schedule["levels"]}
    level, ground = levels[level_id], levels[ground_id]
    inches = ground["elevation_inches"]
    z = (level["elevation_inches"] - inches)*.0254
    if inches != schedule["datum"]["ground_elevation_inches"] or not math.isclose(z, level["ground_relative_m"]):
        raise ValueError("Inconsistent floor elevation or ground datum")
    return {"z_m": round(z, 8), "source": level["stamped_page_id"], "ground": ground["stamped_page_id"],
            "inches": level["elevation_inches"], "datum_inches": inches}


def saved_objects(database, floor, size, checksum):
    """Query just this floor, excluding revisions, deleted rows and photo bytes."""
    with closing(sqlite3.connect(database.resolve().as_uri()+"?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA query_only=ON")
        rows = db.execute("""
            SELECT a.kind, a.annotation_id, a.revision, a.payload, o.sequence
            FROM annotations a LEFT JOIN object_ids o ON o.annotation_id=a.annotation_id
            WHERE a.floor_key=? AND a.deleted=0 AND a.kind IN ('furnishing','camera')
            ORDER BY a.annotation_id""", (floor["key"],))
        for row in rows:
            data = json.loads(row["payload"])
            if row["sequence"]:
                data["object_id"] = f"Object_{row['sequence']:04d}"
            yield object_record(dict(row, data=data), floor, size, checksum)


def object_record(row, floor, size, checksum):
    data = row["data"]
    source = data["frame"]
    if (source["trace_sha256"] != checksum or source["dimensions_px"] != size
            or source["floor_key"] != floor["key"] or source["floor_id"] != floor["floor_id"]
            or source["coordinate_frame"] != "native_trace_pixels"):
        raise ValueError(f"Stale trace frame for {row['annotation_id']}")
    info = dict(id=row["annotation_id"], revision=row["revision"], confidence=data["confidence"])
    if row["kind"] == "camera":
        if source["heading_convention"] != "clockwise_from_plan_top":
            raise ValueError("Unknown camera heading convention")
        return dict(info, kind="camera", layer="cameras", label=data["image_id"],
                    paths=[[[data["x_px"], data["y_px"]]]], evidence=[data["image_id"]],
                    heading=data["heading_deg"])
    kind = data["shape_type"]
    layer = {"wall": "walls", "wall_polygon": "walls", "door": "openings",
             "window": "openings", "open_space": "openings"}.get(kind, "objects")
    door = ({key: data.get(key) for key in ("hinge_side", "swing_side", "door_leaves")}
            if kind == "door" else {})
    return dict(info, kind=kind, label=data["label"], layer=layer, paths=[data["points_px"]],
                object_id=data.get("object_id"), evidence=data.get("photo_ids", []), **door)


def space_record(space, names):
    geom = space["geometry"]
    polygons = geom.geoms if geom.geom_type == "MultiPolygon" else [geom]
    paths = [list(ring.coords)[:-1] for poly in polygons for ring in [poly.exterior, *poly.interiors]]
    sid = space["space_id"]
    authored = space.get("authored_boundary") or {}
    correction = space.get("correction") or {}
    source = correction or authored
    origin = "corrected" if space.get("correction") else "added" if space.get("authored_boundary") else "SVG"
    return dict(id=sid, label=names.get(sid, {}).get("name") or space.get("source_description") or sid,
                layer="rooms", kind=f"region · {origin}", paths=paths,
                evidence=list(dict.fromkeys(r["evidence"] for r in (authored, correction) if r.get("evidence"))),
                confidence=source.get("review_status", "traced"))


def capture(root, pilot, database, *, annotations=None):
    building, floors = rooms.config(root)
    key = pilot["floor_key"]
    floor = next(f for f in floors if f["key"] == key)
    spaces, basis, size = rooms.load_spaces(root, floor)
    if basis != pilot["frame_basis"] or building["units"] != "metres" or building["first_floor_z_m"] != 0:
        raise ValueError("Review changed coordinate basis before recalibrating")
    reg = read_json(safe(root, floor["registration"]["reference"]))
    fitted = fit_axis_aligned_registration(reg["control_points"], reg["check_points"])
    if (reg["floor_id"] != floor["floor_id"] or sha(safe(root, floor["svg"])) != reg["sources"]["svg_sha256"]
            or not np.allclose(fitted["svg_to_source"], floor["svg_to_source"], rtol=0, atol=1e-9)):
        raise ValueError("SVG registration disagrees with the saved frame")
    config = read_json(root/"house-plan/_reconstruction/building.json")
    ids = config["elevation_level_ids"]
    z = elevation(read_json(safe(root, config["elevation_schedule"])), ids[key], ids["floor1"])
    if floor["floor_elevation_m"] is not None and not math.isclose(z["z_m"], floor["floor_elevation_m"]):
        raise ValueError("Conflicting elevations")
    inventory = read_json(root/"house-plan/_room-evidence/blueprints-inventory.json")
    page = next(p for pdf in inventory["sources"] for p in pdf["pages"] if p["stamped_page_id"] == pilot["page_id"])
    trace_sha = reg["sources"]["trace_sha256"]
    images = {"sheet": [page["page_image"], page["image_sha256"], page["dimensions_px"]],
              "trace": [floor["trace_image"], trace_sha, size],
              "editor": [floor["editor_image"], pilot["editor_sha256"], size]}
    for name, checksum, dims in images.values():
        path = safe(root, name)
        if sha(path) != checksum:
            raise ValueError(f"Registration source changed: {name}")
        with Image.open(path) as image:
            if list(image.size) != dims:
                raise ValueError(f"Unexpected image dimensions: {name}")
    sheet_to_trace, report = registration(pilot)
    report["svg_check_rms_px"] = fitted["check_rms_error_px"]
    shared = affine(compose(floor["floor_to_building"], floor["source_to_floor"]))
    grid_m = grid_check(pilot, floor, shared)
    observed, spans = drawing(pilot)
    adapters = {"shared": shared, "drawing": observed @ np.linalg.inv(sheet_to_trace)}
    frames = {k: frame(m, size, sheet_to_trace, spans, pilot["reference_m"]) for k, m in adapters.items()}
    names = read_json(root/"house-plan/_room-names.json")["names"]
    records = [space_record(s, names) for s in spaces]
    if annotations is None:
        records.extend(saved_objects(database, floor, size, trace_sha))
    else:
        saved = sorted(annotations["furnishings"] + annotations["cameras"], key=lambda row: row["annotation_id"])
        records.extend(object_record(row, floor, size, trace_sha) for row in saved
                       if not row["deleted"] and row["data"]["floor_key"] == key)
    return dict(schema_version="1.0.0", floor=key, floor_id=floor["floor_id"], basis=basis,
                sheet=pilot["sheet"], page_id=pilot["page_id"], images=images, size=size,
                origin=building["origin"], bearing=building["rear_true_bearing_deg"],
                elevation=z, grid_m=grid_m, registration=report, frames=frames, records=records)
