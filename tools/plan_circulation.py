"""Stage 6 alignment checks in the approved A-106 drawing frame."""
import numpy as np
from shapely import LineString, Polygon, get_parts, union_all

import rooms
from exterior_geometry import extrude
from opening_geometry import footprint
from plan_calibration import affine, elevation, project
from room_geometry import compose
from service_stairs import plan as service_plan


def transformed_polygon(polygon, matrix):
    rings = [[project(matrix,p) for p in ring.coords[:-1]]
             for ring in (polygon.exterior,*polygon.interiors)]
    return Polygon(rings[0],rings[1:])


def guide(label, shape, role):
    closed = shape.geom_type=="Polygon"
    path = shape.exterior.coords[:-1] if closed else shape.coords[:]
    return dict(label=label, xy_m=list(path), closed=closed, role=role)


def compare_adjacent(root, building, scene, config, drawing_from_shared):
    _, floors = rooms.config(root)
    spec = building["service_reconstruction"]
    ids = building["elevation_level_ids"]
    schedule = rooms.read_json(rooms.safe(root,building["elevation_schedule"]))
    shapes, levels = {}, {}
    for floor in floors:
        key = floor["key"]
        if key not in ("floor4","floor5","floor6"):
            continue
        levels[key] = elevation(schedule,ids[key],ids["floor1"])
        spaces = {s["space_id"]:s["geometry"] for s in rooms.load_spaces(root,floor)[0]}
        to_shared = affine(compose(floor["floor_to_building"],floor["source_to_floor"]))
        refs = {"stair":building["stairs"]["service"]["spaces"][key],
                "lift":config["lift_spaces"][key]}
        shapes[key] = {kind:(sid,transformed_polygon(spaces[sid],to_shared)) for kind,sid in refs.items()}
    if levels["floor5"]!=scene["elevation"]:
        raise ValueError("Circulation and drawing elevation references disagree")

    comparisons = {}
    for kind in ("stair","lift"):
        current = shapes["floor5"][kind][1]
        comparisons[kind] = []
        for key in ("floor4","floor6"):
            sid, polygon = shapes[key][kind]
            label = "Floor 4 trace" if key=="floor4" else "Floor 6 trace"
            comparisons[kind].append(dict(floor=key, source_id=sid,
                centroid_offset_m=current.centroid.distance(polygon.centroid),
                overlap_fraction=current.intersection(polygon).area/current.area,
                guide=guide(label,transformed_polygon(polygon,drawing_from_shared),key)))

    connections = []
    for lower, upper in (("floor4","floor5"),("floor5","floor6")):
        if spec["levels"][lower]["target"]!=upper:
            raise ValueError("Unexpected service stair flight connection")
        lower_z, upper_z = levels[lower]["z_m"],levels[upper]["z_m"]
        rise = upper_z-lower_z
        counts = spec["levels"][lower]["risers"]
        connections.append(dict(lower=lower, upper=upper, rise_m=rise, risers=counts,
                                riser_m=rise/sum(counts), section=levels[upper]["source"]))
    return comparisons, connections


def build_circulation(root, scene, config):
    if (config["floor_key"]!=scene["floor"] or config["page_id"]!=scene["page_id"]
            or config["image_sha256"]!=scene["images"]["sheet"][1]):
        raise ValueError("Circulation samples do not match the registered sheet")
    slab = scene["slab"]
    slab_plan = Polygon([p[:2] for p in slab["vertices_m"][4:]])
    uncut = [scene["exterior"],*scene["interior"]["solids"],*scene["interior"]["drawing"]["solids"]]
    walls = union_all([footprint(s) for s in uncut])
    frames = scene["frames"]
    sheet_to_xy = frames["drawing"]["sheet_to_xy"]
    trace_to_xy = frames["drawing"]["trace_to_xy"]
    drawing_from_shared = np.asarray(trace_to_xy) @ np.asarray(frames["shared"]["xy_to_trace"])
    records = {r["id"]:r for r in scene["records"]}
    openings = {r["id"]:r for r in scene["openings"]["records"]}
    building = rooms.read_json(root/"house-plan/_reconstruction/building.json")
    study = service_plan(building["service_reconstruction"])
    stack, connections = compare_adjacent(root,building,scene,config,drawing_from_shared)
    items = []
    cuts = []
    drawing_footprints = scene["interior"]["drawing"]["footprints_m"]

    for feature in config["features"]:
        points = [project(sheet_to_xy,p) for p in feature["sheet_px"]]
        closed = len(points)>2
        shape = Polygon(points) if closed else LineString(points)
        if not shape.is_valid or shape.length<=0:
            raise ValueError(f"Invalid A-106 circulation outline {feature['id']}")
        item = dict(feature, guides=[])
        items.append(item)
        if feature.get("fit_wall_ids"):
            sample = shape
            blockers = union_all([Polygon(outer,holes) for key in feature["fit_wall_ids"]
                                  for outer,*holes in drawing_footprints[key]])
            shape = sample.difference(blockers)
            if (shape.geom_type!="Polygon" or shape.is_empty or shape.interiors
                    or not slab_plan.contains_properly(shape) or walls.intersection(shape).area>1e-8):
                raise ValueError(f"Cannot fit slab opening {feature['id']} to the named wall faces")
            cuts.append(shape)
            item["guides"].extend([guide("Fitted opening",shape,"sheet"),guide("A-106 sample",sample,"sample")])
            item["original_wall_overlap_m2"] = sample.intersection(walls).area
        else:
            item["guides"].append(guide("A-106 sample",shape,"sheet"))
        clash = shape.intersection(walls)
        if closed:
            item.update(area_m2=shape.area, wall_overlap_m2=0. if clash.area<1e-8 else clash.area)
        else:
            item.update(span_m=shape.length, wall_overlap_m=0. if clash.length<1e-8 else clash.length)
        item["guides"].extend(guide("Wall overlap",part,"clash") for part in get_parts(clash)
                              if part.geom_type==shape.geom_type and (part.area if closed else part.length)>1e-8)
        if feature.get("penetration"):
            covered = slab_plan.intersection(shape).area
            item.update(slab_overlap_m2=covered, slab_overlap_m3=covered*slab["thickness_m"])

        if "compare_space" in feature:
            trace = records[feature["compare_space"]]
            saved = Polygon([project(trace_to_xy,p) for p in trace["paths"][0]])
            item["guides"].append(guide("Saved F5 trace",saved,"trace"))
            item["outside_trace_m2"] = shape.difference(saved).area
        if "compare_opening" in feature:
            opening = openings[feature["compare_opening"]]
            other = LineString(opening["span_m"])
            item["guides"].append(guide(opening["label"],other,"trace"))
            item["passage_offset_m"] = shape.centroid.distance(other.centroid)
        if "study_profile" in feature:
            estimate = transformed_polygon(study[feature["study_profile"]],drawing_from_shared)
            item["guides"].append(guide("Existing stair estimate",estimate,"study"))
            item["study_outside_sample_m2"] = estimate.difference(shape).area
        if feature.get("stack"):
            item["adjacent"] = [{k:v for k,v in comparison.items() if k!="guide"}
                                for comparison in stack[feature["stack"]]]
            item["guides"].extend(row["guide"] for row in stack[feature["stack"]])

    drawing_runs = {r["id"]:r for r in scene["interior"]["drawing"]["records"]}
    for key in config["chimney_ids"]:
        chimney = drawing_runs[key]
        flues = [Polygon([project(sheet_to_xy,p) for p in ring]) for ring in chimney["holes_sheet_px"]]
        covered = sum(slab_plan.intersection(flue).area for flue in flues)
        items.append(dict(id=chimney["id"], label=chimney["label"]+" flues", status="Slab alignment unresolved",
            flue_count=len(flues), area_m2=sum(flue.area for flue in flues), slab_overlap_m2=covered,
            slab_overlap_m3=covered*slab["thickness_m"],
            note="The approved inset sets the flue outlines through the F5 masonry. The slab below covers their footprints. The floor-to-floor route still needs independent evidence.",
            guides=[guide("Reviewed flue",flue,"sheet") for flue in flues],
            owner_review=chimney.get("owner_review")))

    result = dict(sheet=scene["sheet"],page_id=scene["page_id"],features=items, connections=connections)
    if cuts:
        net = slab_plan.difference(union_all(cuts))
        if net.geom_type!="Polygon" or len(net.interiors)!=len(cuts):
            raise ValueError("Coordinated slab openings must be separate internal holes")
        result["slab_with_openings"] = extrude(net,slab["bottom_m"],slab["top_m"])
    return result
