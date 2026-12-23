"""Build the local A-107 review and compare four regions with Floor 5."""
import argparse
import base64
from io import BytesIO
import json
from pathlib import Path

import numpy as np
from PIL import Image
from shapely import LineString, Polygon

import rooms
from inspect_calibration import build_scene
from plan_calibration import affine, elevation, project
from plan_circulation import transformed_polygon
from review_annotations import DEFAULT_DATABASE
from room_geometry import compose


def floor6_reference(root, floor, config):
    ref = rooms.read_json(rooms.safe(root,config["editor_reference"]))
    if ref["floor_id"]!=floor["floor_id"] or ref["editor_image_sha256"]!=config["editor_image_sha256"]:
        raise ValueError("Floor 6 plan samples need the registered editor frame")
    spaces, basis, size = rooms.load_spaces(root,floor)
    frame = ref["coordinate_frame"]
    if (frame["basis_sha256"]!=basis or frame["dimensions_px"]!=size
            or frame["trace_image"]!=floor["trace_image"]):
        raise ValueError("Floor 6 plan samples need the registered editor frame")
    for name, digest in ((ref["editor_image"],ref["editor_image_sha256"]),
                         (frame["trace_image"],frame["trace_sha256"])):
        path = rooms.safe(root,name)
        with Image.open(path) as image:
            if list(image.size)!=size or rooms.sha(path)!=digest:
                raise ValueError(f"Floor 6 reference has changed: {name}")
    return ref, {s["space_id"]:s["geometry"] for s in spaces}, size


def outline(points, role, label, closed=True):
    return dict(points=list(points), role=role, label=label, closed=closed)


def compare_features(config, floor5, spaces, to_f5):
    from_f5 = np.linalg.inv(to_f5)
    guides = {r["id"]:r["guides"][0] for r in floor5["circulation"]["features"]}
    slab = floor5["slab"]
    front = slab["front_m"]
    footprint = Polygon([v[:2] for v in slab["vertices_m"][4:]])
    results = []
    for feature in config["features"]:
        sample = Polygon(feature["trace_px"])
        if not sample.is_valid or sample.area<=0:
            raise ValueError(f"Invalid Floor 6 plan sample {feature['id']}")
        projected = transformed_polygon(sample,to_f5)
        saved = spaces[feature["space_id"]]
        overlays = [outline(sample.exterior.coords[:-1],"upper",config["sheet"]+" sample"),
                    outline(saved.exterior.coords[:-1],"trace","Saved Floor 6 outline")]
        if feature.get("approach_id"):
            route = spaces[feature["approach_id"]]
            overlays.append(outline(route.exterior.coords[:-1],"trace","Saved stair approach"))
        result = dict(feature, polygons=overlays, area_m2=projected.area)
        results.append(result)
        if feature.get("floor5_feature"):
            below = guides[feature["floor5_feature"]]
            if feature.get("floor5_context"):
                context = guides[feature["floor5_context"]]
                overlays.append(outline([project(from_f5,p) for p in context["xy_m"]],
                                        "context",context["label"],context["closed"]))
            lower_plan = Polygon(below["xy_m"])
            outlines = {"stair":"Floor 5 stair opening", "lift":"Floor 5 shaft opening",
                        "court":"Floor 5 court roof outline"}
            overlays.append(outline([project(from_f5,p) for p in below["xy_m"]],"lower",outlines[feature["id"]]))
            shift = projected.centroid.distance(lower_plan.centroid)
            result.update(overlap_fraction=projected.intersection(lower_plan).area/projected.area,
                          offset_m=shift,
                          offset_xy_m=[projected.centroid.x-lower_plan.centroid.x,
                                       projected.centroid.y-lower_plan.centroid.y])
        else:
            # Terrace point order starts with the two ends of the set-back room wall.
            rear_edge = LineString([project(to_f5,p) for p in feature["trace_px"][:2]])
            overlays.append(outline([project(from_f5,p) for p in [(0,front),(slab["width_m"],front)]],
                                    "lower","Floor 5 main slab front edge",False))
            result.update(overlap_fraction=projected.intersection(footprint).area/projected.area,
                          setback_m=rear_edge.centroid.y-front,
                          terrace_front_offset_m=projected.bounds[1]-front)
    outside = [project(from_f5,p) for p in floor5["exterior"]["rings_m"][0]]
    return results, outline(outside,"context","Floor 5 exterior")


def build_alignment(root, config, database):
    _, floors = rooms.config(root)
    floor = next(f for f in floors if f["key"]==config["floor_key"])
    ref, spaces, size = floor6_reference(root,floor,config)
    floor5 = build_scene(root,rooms.read_json(rooms.safe(root,config["floor5_pilot"])),database)
    building = rooms.read_json(root/"house-plan/_reconstruction/building.json")
    ids = building["elevation_level_ids"]
    schedule = rooms.read_json(rooms.safe(root,building["elevation_schedule"]))
    floor6_z = elevation(schedule,ids[floor["key"]],ids["floor1"])
    shared = affine(compose(floor["floor_to_building"],floor["source_to_floor"]))
    to_f5_trace = np.array(floor5["frames"]["shared"]["xy_to_trace"]) @ shared
    to_f5 = np.array(floor5["frames"]["drawing"]["trace_to_xy"]) @ to_f5_trace
    to_f5_sheet = np.array(floor5["frames"]["drawing"]["xy_to_sheet"]) @ to_f5
    features, exterior = compare_features(config,floor5,spaces,to_f5)
    lower_z = floor5["elevation"]
    return dict(schema_version="1.0.0", floor_id=floor["floor_id"], size=size, features=features,
                floor5_exterior=exterior, source=ref["source_pdf"], sheet=config["sheet"],
                upper_z_m=floor6_z["z_m"], lower_z_m=lower_z["z_m"],
                rise_m=floor6_z["z_m"]-lower_z["z_m"], section=floor6_z["source"],
                upper_plan=ref["editor_image"], upper_trace=ref["coordinate_frame"]["trace_image"],
                lower_sheet=floor5["images"]["sheet"][0], to_floor5_sheet=to_f5_sheet.tolist())


def jpeg_url(image):
    buffer = BytesIO()
    image.convert("RGB").save(buffer, "JPEG", quality=90)
    return "data:image/jpeg;base64,"+base64.b64encode(buffer.getvalue()).decode("ascii")


def write_review(root, output, data):
    with Image.open(rooms.safe(root,data["upper_plan"])) as image:
        upper = jpeg_url(image)
    with Image.open(rooms.safe(root,data["upper_trace"])) as image:
        trace = jpeg_url(image)
    matrix = np.array(data["to_floor5_sheet"])
    coefficients = (matrix/matrix[2,2]).ravel()[:8]
    with Image.open(rooms.safe(root,data["lower_sheet"])) as image:
        registered = image.convert("RGB").transform(tuple(data["size"]),Image.Transform.PERSPECTIVE,
                        coefficients,Image.Resampling.BICUBIC,fillcolor="white")
        lower = jpeg_url(registered)
    template = (root/"tools/floor6-alignment.html").read_text(encoding="utf-8")
    payload = json.dumps(dict(data,backgrounds=dict(upper=upper,trace=trace,lower=lower)),allow_nan=False)
    rooms.save_json(output/"alignment.json",data)
    rooms.save(output/"index.html",template.replace("/* REVIEW */",payload.replace("<","\\u003c")).encode("utf-8"))


if __name__=="__main__":
    root = rooms.ROOT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database",type=Path,default=root/DEFAULT_DATABASE)
    parser.add_argument("--output",type=Path,default=root/".asset-work/floor6-alignment")
    args = parser.parse_args()
    config = rooms.read_json(root/"house-plan/_reconstruction/floor6-alignment.json")
    data = build_alignment(root,config,args.database)
    write_review(root,args.output,data)
    print(f"{len(data['features'])} Floor 6 features | {data['rise_m']:.3f} m above Floor 5 | {args.output/'index.html'}")
