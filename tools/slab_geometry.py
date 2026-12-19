"""Stage 1. One closed metric solid from an approved plan dimension chain."""
import math

from plan_calibration import project
from rooms import read_json, safe


def rectangular_slab(width, front, rear, top, thickness):
    """Return a Z-up indexed solid. Each ring starts at front left, CCW from above."""
    if (not all(math.isfinite(v) for v in (width, front, rear, top, thickness))
            or width <= 0 or front >= rear or thickness <= 0):
        raise ValueError("Invalid slab dimensions")
    bottom = round(top - thickness, 9)
    if bottom >= top:
        raise ValueError("Degenerate slab thickness")
    ring = [[0., front], [width, front], [width, rear], [0., rear]]
    vertices = [[x, y, z] for z in (bottom, top) for x, y in ring]
    triangles = [[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7]]
    edges = []
    for i in range(4):
        j = (i+1) % 4
        triangles.extend([[i, j, j+4], [i, j+4, i+4]])
        edges.extend([[i, j], [i+4, j+4], [i, i+4]])
    depth = round(rear - front, 9)
    return dict(vertices_m=vertices, triangles=triangles, edges=edges,
                width_m=width, depth_m=depth, front_m=front, rear_m=rear,
                thickness_m=thickness, top_m=top, bottom_m=bottom,
                area_m2=round(width*depth, 9), volume_m3=round(width*depth*thickness, 9))


def build_slab(root, pilot, calibration):
    config = pilot["slab"]
    if (pilot["primary_frame"] != "drawing" or config["footprint"] != "dimension_chain_rectangle"
            or pilot["floor_key"] != calibration["floor"] or pilot["page_id"] != calibration["page_id"]):
        raise ValueError("A matching approved drawing and footprint are required")
    dims = pilot["drawing_inches"]
    depth = dims["front_segment"] + dims["rear_segment"]
    front = dims["front_offset"]
    if front + depth + dims["rear_offset"] != dims["main_depth"]:
        raise ValueError("Slab dimension chain does not close")
    levels = read_json(safe(root, config["section_evidence"]))
    matches = [r for r in levels["finished_floor_levels"]
               if r.get("candidate_project_floor_key") == calibration["floor"]]
    if len(matches) != 1 or not matches[0].get("top_structural_slab"):
        raise ValueError("A unique structural slab level is required")
    level = matches[0]
    datum = calibration["elevation"]
    top_inches = level["top_structural_slab"]["elevation_inches"]
    if (level["finished_floor"]["elevation_inches"] != datum["inches"]
            or level["stamped_page_id"] != datum["source"] or top_inches > datum["inches"]):
        raise ValueError("Section and floor elevation schedule disagree")

    def metres(inches):
        return round(inches*.0254, 9)

    solid = rectangular_slab(metres(dims["width"]), metres(front), metres(front+depth),
                             metres(top_inches - datum["datum_inches"]), pilot["provisional_m"]["slab_thickness"])
    # Compare the printed dimensions to raster marks. Never stretch the mesh to the scan.
    right, left = pilot["chain_marks_px"], config["left_chain_marks_px"]
    marks = [left["front"], right["front"], right["rear"], left["rear"]]
    mapping = calibration["frames"]["drawing"]["sheet_to_xy"]
    checks = []
    for label, px, vertex in zip(("Front left", "Front right", "Rear right", "Rear left"),
                                 marks, solid["vertices_m"][4:]):
        observed = project(mapping, px)
        checks.append(dict(label=label, sheet_px=px, xy_m=observed,
                           error_m=math.dist(observed, vertex[:2])))
    return dict(solid, id=config["id"], floor_id=calibration["floor_id"], frame=pilot["primary_frame"],
                footprint=config["footprint"], source_sheet=calibration["sheet"], source_page=pilot["page_id"],
                section=level["stamped_page_id"], section_record=levels["evidence_id"],
                finish_offset_m=metres(datum["inches"]-top_inches),
                rear_offset_m=metres(dims["rear_offset"]), corner_checks=checks,
                material="Neutral", thickness_status="provisional", footprint_status="interpreted")
