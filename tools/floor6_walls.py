"""Join the A-107 interior wall footprints for the Floor 6 review."""
from shapely import LineString, Polygon, union_all

from reconstruct_room import serialize_polygons
from room_geometry import compose, inverse, transform


def build_wall_review(bundle):
    source = bundle["interior_wall_review"]
    matrix = compose(bundle["floor_entry"]["config"]["floor_to_building"],
                     bundle["floor_entry"]["config"]["source_to_floor"])
    to_trace = inverse(matrix)
    saved = []
    apertures = []
    for record in bundle["annotations"]["furnishings"]:
        data = record["data"]
        if record["deleted"] or data["floor_key"]!=source["floor_key"]:
            continue
        kind = data["shape_type"]
        if kind in ("wall","wall_polygon"):
            saved.append((record["annotation_id"],transform(Polygon(data["points_px"]),matrix)))
        if kind in ("door","window"):
            span = transform(LineString(data["points_px"]),matrix)
            apertures.append(span.buffer(.06,cap_style="flat"))

    authored = union_all([shape for _,shape in saved])
    # The A-107 alignment samples are intentional clear areas at this stage.
    clear = union_all([transform(Polygon(ring),matrix) for ring in source["clear_areas_px"]]+apertures)
    drawing, footprints = [], []
    for run in source["runs"]:
        shape = transform(Polygon(run["trace_px"]),matrix)
        if not shape.is_valid or shape.area<=0:
            raise ValueError(f"Invalid Floor 6 wall footprint {run['id']}")
        part = shape.difference(clear).difference(authored)
        drawing.append(part)
        footprints.append({**run,"polygons_px":serialize_polygons(transform(part,to_trace))})
    drawing = union_all(drawing)
    return dict(source=source["source"], notes=source["review_notes"],
                height_m=bundle["studies"][bundle["template_code"]]["config"]["display_estimates"]["wall_height_m"],
                authored_count=len(saved), drawing_count=len(footprints), footprints=footprints,
                authored=serialize_polygons(authored),drawing=serialize_polygons(drawing),
                authored_area_m2=authored.area,drawing_area_m2=drawing.area)
