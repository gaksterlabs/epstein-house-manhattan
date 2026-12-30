"""Deterministic, offline extraction of explicitly registered and enabled floors."""
import argparse
from collections import Counter
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sys
from xml.sax.saxutils import escape, quoteattr

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError
from PIL import Image, ImageDraw, ImageFont, ImageChops
from shapely.geometry import Polygon, mapping, shape
from shapely.ops import unary_union

from room_geometry import (read_svg, transform, valid_geometry, bbox, raster_mask,
                           geometry_path, point, inverse, IDENTITY)
from room_collections import (read_definitions, assign_memberships, validate_memberships,
                              collection_catalogue, related_photographs)

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = "house-plan/_room-extracts"
VERSION = "1.0.0"
APP_VERSION = "2.19.0"
PIPELINE_VERSION = "1.3.0"
REVIEW = {"unreviewed", "automatically_extracted", "needs_correction", "manually_corrected", "verified"}
FRAME_KEYS=("key","floor_id","svg","trace_image","svg_to_source","source_to_floor",
            "floor_to_building","metric_status","floor_elevation_m")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False)+"\n").encode("utf-8")


def save(path, data):
    """Content-stable replacement; unchanged runs preserve mtimes as well as bytes."""
    if path.exists() and path.read_bytes() == data:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name+".tmp")
    temp.write_bytes(data)
    temp.replace(path)
    return True


def save_json(path, value):
    return save(path, json_bytes(value))


def save_image(path, image):
    stream = io.BytesIO(); image.save(stream, format="PNG", compress_level=9)
    return save(path, stream.getvalue())


def image_size(path):
    with Image.open(path) as image:
        return list(image.size)


def safe(root, name):
    target = (root/name).resolve()
    if not target.is_relative_to(root.resolve()):
        raise ValueError("Path escapes project root")
    return target


def config(root):
    building = read_json(root/"house-plan/_spatial-reference/building.json")
    floors = read_json(root/"house-plan/_spatial-reference/floors.json")["floors"]
    rear=building["rear_true_bearing_deg"]
    if not isinstance(rear,(float,int)) or not math.isfinite(rear) or not 0<=rear<360:
        raise ValueError("Rear true bearing must be finite in [0,360)")
    if len({f["key"] for f in floors})!=len(floors) or len({f["floor_id"] for f in floors})!=len(floors):
        raise ValueError("Duplicate floor key/identifier")
    for floor in floors:
        for key in ("svg_to_source","source_to_floor","floor_to_building"):
            matrix=floor[key]
            if matrix is not None:
                if len(matrix)!=6 or not all(isinstance(n,(int,float)) and math.isfinite(n) for n in matrix):
                    raise ValueError(f"Invalid affine matrix {floor['key']}/{key}")
                inverse(matrix)
    return building, floors


def entity_schema(root, record):
    Draft202012Validator(read_json(root/"schemas/room.schema.json")).validate(json.loads(json_bytes(record)))


def evidence_schema(root, name, record):
    schema = read_json(root/"schemas/evidence.schema.json")
    Draft202012Validator({"$ref": f"#/$defs/{name}", "$defs": schema["$defs"]}).validate(record)


def inventory(root, floors):
    rows = []
    for floor in floors:
        record = {"key": floor["key"], "floor_id": floor["floor_id"],
                  "extraction_enabled": floor["extraction_enabled"], "warnings": list(floor["source_notes"])}
        svg, trace = safe(root, floor["svg"]), safe(root, floor["trace_image"])
        record.update(svg=floor["svg"], trace_image=floor["trace_image"],
                      registration_status="provisional" if floor["svg_to_source"] else "unresolved")
        if svg.exists():
            data = read_svg(svg)
            labels = Counter(s["source_label"] for s in data["spaces"] if s["source_label"])
            # Labels for rooms on plans outside the FBI set, offered for assignment before any space uses them.
            from room_boundaries import added_room_labels
            labels.update({label: 0 for label in added_room_labels(floor)})
            record.update(svg_sha256=sha(svg), view_box=data["view_box"],
                          labels=dict(sorted(labels.items())), physical_spaces=len(data["spaces"]),
                          unlabelled_spaces=sum(s["source_label"] is None for s in data["spaces"]))
            record["warnings"].extend(data["warnings"])
        else:
            record["warnings"].append("Missing SVG source")
        if trace.exists():
            with Image.open(trace) as im:
                record["dimensions_px"] = list(im.size)
            record["trace_sha256"] = sha(trace)
        else:
            record["warnings"].append("Missing trace-check source")
        rows.append(record)
    return rows


def build_photos(root, floor_inventory, overrides=None):
    """Import owner folder placements, without image recognition or forced camera-room labels."""
    catalogue = read_json(root/"assets/efta-catalog.json")
    definitions = read_definitions(root, floor_inventory)
    folders = {"1st":"F1", "2nd":"F2", "3rd":"F3", "4th":"F4", "5th":"F5", "6th":"F6", "Cellar":"CELLAR"}
    known = {f["floor_id"]: set(f.get("labels", {})) for f in floor_inventory}
    signs = {"EFTA00000670-000":"F2-J", "EFTA00000348-000":"F6-HH",
             "EFTA00000291-000":"F5-BB", "EFTA00000179-000":"F3-R"}
    if overrides is None:
        overrides = read_json(root/"house-plan/_room-evidence/photograph-overrides.json")["photographs"]
    acquisition_path=root/"assets/reference-manifest.json"
    acquisition=read_json(acquisition_path) if acquisition_path.exists() else {"documents":[]}
    source_pages={};source_urls={}
    for doc in acquisition["documents"]:
        source_urls[doc["id"]]=doc.get("official_url")
        by_target={im["target"]:im.get("page") for im in doc.get("images",[])}
        source_pages.update(by_target)
        for derivative in doc.get("transforms",[]):
            source_pages[derivative["target"]]=by_target.get(derivative.get("source"))
    records = []
    ids = set()
    schema=read_json(root/"schemas/evidence.schema.json")
    photo_validator=Draft202012Validator({"$ref":"#/$defs/photograph","$defs":schema["$defs"]})
    cache_path=root/".asset-work/rooms-photo-hashes.json"
    cache=read_json(cache_path) if cache_path.exists() else {}
    for folder, filenames in sorted(catalogue["folders"].items()):
        folder_path=safe(root,folder)
        folder_available=folder_path.is_dir()
        parts = Path(folder).parts
        floor_id = folders.get(parts[1]) if len(parts) > 1 else None
        designation = parts[2] if len(parts) > 2 and re.fullmatch(r"[A-Z]{1,4}", parts[2]) else None
        if folder == "house-plan/Stair-well-(D)":
            floor_id, designation = "F1", "D"
        room_id = f"{floor_id}-{designation}" if floor_id and designation else None
        for name in sorted(filenames):
            if not re.fullmatch(r"EFTA\d{8}[^/\\]*\.png", name):
                continue
            image_id = Path(name).stem
            if image_id in ids:
                raise ValueError(f"Duplicate photo ID {image_id}; preserve placements explicitly before import")
            ids.add(image_id)
            # Validate the directory once, then use the already basename-validated filename.
            # A plans-only checkout may legitimately lack most photo directories.
            path = f"{folder}/{name}"; file = folder_path/name
            source_exists=folder_available and file.is_file()
            checksum=None
            if source_exists:
                file=safe(root,path)  # also reject a file symlink escaping the project
                stat=file.stat();stamp=[stat.st_size,stat.st_mtime_ns]
                previous=cache.get(path,{})
                checksum=previous.get("sha256") if previous.get("stamp")==stamp else sha(file)
                cache[path]={"stamp":stamp,"sha256":checksum}
            associations = []
            if room_id:
                associations.append({"room_id":room_id, "method":"project_owner_confirmed", "source":folder,
                    "rationale":"Existing project-owner folder placement; imported without independent photo analysis. Does not establish camera or visible room.",
                    "confidence":"unknown", "review_status":"unreviewed",
                    "floorplan_link_status":"svg_label_present" if designation in known.get(floor_id,set()) else "unresolved"})
            filename_labels=[label for label in re.findall(r"(?:^|-)([A-Z]{1,4})(?=-|$)",Path(name).stem[12:])
                             if label in known.get(floor_id,set())]
            for label in filename_labels:
                associations.append({"room_id":f"{floor_id}-{label}","method":"project_owner_confirmed","source":name,
                    "rationale":"Existing owner filename references this designation; its camera/viewing interpretation remains unparsed.",
                    "confidence":"unknown","review_status":"unreviewed","floorplan_link_status":"svg_label_present"})
            record = {"schema_version":VERSION,"image_id":image_id,"efta_document_id":name[:12],
                "source_path":path,"source_filename":name,"sha256":checksum,
                "source_page":source_pages.get(path),"original_url":source_urls.get(name[:12]),
                "candidate_floor":floor_id,"candidate_rooms":[],"confirmed_room_id":None,
                "classifications":["corridor"] if "corridor" in folder.lower() else ["unclassified"],
                "associations":associations,"sign_room_id":None,"camera_room_id":None,"visible_room_ids":None,
                "visible_wall_ids":[],"matched_feature_ids":[],"architectural_feature_annotations":[],
                "camera":{key:None for key in ["position_building_m","yaw_building_deg","viewing_true_bearing_deg",
                    "pitch_deg","roll_deg","horizontal_fov_deg","uncertainty","projection_matrix"]},
                "observations":[],"interpretations":[],"confidence":"unknown","review_status":"unreviewed",
                "temporal_qualifier":None,"derivatives":[],"missing_source":not source_exists,
                "placement_source":"assets/efta-catalog.json","original_folder":folder}
            if filename_labels:
                record["classifications"]=["corridor","inter_room_view"]
                record["observations"].append({"type":"owner_filename_annotation","text":name,
                    "notes":"Preserved source annotation; no camera position or viewing direction inferred."})
            if image_id in signs:
                sign = signs[image_id]
                record.update(sign_room_id=sign,classifications=["room_identification_sign"])
                record["observations"].append({"type":"room_identification_sign","room_id":sign,
                    "reported_by":"project_owner","source":"User Addendum 02, 2026-11-30",
                    "independently_reviewed":False,"notes":"Sign identifies designation only; camera room, boundaries and view remain unknown."})
                record["associations"].append({"room_id":sign,"method":"direct_photographic",
                    "source":"User Addendum 02, 2026-11-30","rationale":"Owner reports a legible physical room identification sign in this original photograph.",
                    "confidence":"confirmed","review_status":"unreviewed","reported_by":"project_owner"})
            record["collection_memberships"] = assign_memberships(record, definitions, floor_inventory)
            # Authored decisions overlay imported associations, never the reverse.
            if image_id in overrides:
                override = overrides[image_id]
                protected = {"image_id","source_path","source_filename","efta_document_id","sha256"}
                if protected.intersection(override):
                    raise ValueError(f"Photo override changes source identity: {image_id}")
                record.update(override)
                record["manual_override"] = True
            photo_validator.validate(record)
            validate_memberships(record, definitions)
            records.append(record)
            if len(records)%250==0:
                print(json.dumps({"event":"photo_placements_imported","count":len(records)}),flush=True)
    unknown_overrides = set(overrides)-ids
    if unknown_overrides:
        raise ValueError(f"Photo overrides lack catalogue sources: {sorted(unknown_overrides)}")
    save_json(cache_path,cache)
    return {"schema_version":VERSION,"catalogue_sha256":sha(root/"assets/efta-catalog.json"),
            "photographs":records,"notes":["Folder placement is an owner association, not camera localization.",
                "No bulk photographic analysis performed; source images unchanged."]}


def legacy_source_basis(root, floor, floors_snapshot=None):
    """1.0 checksum, retained solely for explicit audited correction migration."""
    paths = [floor["svg"], floor["trace_image"], "house-plan/_spatial-reference/building.json",
             "house-plan/_spatial-reference/floors.json",f"house-plan/_spatial-reference/{floor['key']}-spaces.json"]
    return digest(json_bytes({p:sha(floors_snapshot if floors_snapshot is not None and p=="house-plan/_spatial-reference/floors.json" else safe(root,p)) for p in paths}))


def source_basis(root, floor):
    """A floor's reviews depend on that floor's frame, never other floor registrations."""
    sources=[floor["svg"],floor["trace_image"],f"house-plan/_spatial-reference/{floor['key']}-spaces.json"]
    if floor.get("room_layout"):
        sources.append(floor["room_layout"])
    payload={"basis_scheme":"floor-scoped-v2","building":config(root)[0],
             "floor_frame":{key:floor[key] for key in FRAME_KEYS},
             "source_checksums":{p:sha(safe(root,p)) for p in sources}}
    return digest(json.dumps(payload,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8"))


def migrate_correction_basis(root, selected, floors_snapshot=None):
    """Run before editing legacy floors.json. Stale legacy reviews are never guessed valid."""
    floor=next((f for f in config(root)[1] if selected in (f["key"],f["floor_id"])),None)
    if not floor or not floor["extraction_enabled"] or not floor["svg_to_source"]:
        raise ValueError("Select a registered, enabled floor to migrate")
    path=root/f"house-plan/_room-corrections/{floor['key']}.json"
    data=read_json(path) if path.exists() else {"schema_version":VERSION,"corrections":{}}
    if floors_snapshot is not None:
        historical=next((f for f in read_json(floors_snapshot)["floors"] if f["key"]==floor["key"]),None)
        if historical is None or any(historical.get(key)!=floor[key] for key in FRAME_KEYS):
            raise ValueError("Floor frame changed; reconcile reviewed geometry before migrating its basis")
    old_basis=legacy_source_basis(root,floor,floors_snapshot);new_basis=source_basis(root,floor)
    dimensions=image_size(safe(root,floor["trace_image"]))
    bindings=read_json(root/f"house-plan/_spatial-reference/{floor['key']}-spaces.json")
    if bindings["svg_sha256"]!=sha(safe(root,floor["svg"])):
        raise ValueError("Source SVG changed; review bindings before basis migration")
    known={s["space_id"] for s in bindings["spaces"]}
    migrated=[]
    for eid,record in data["corrections"].items():
        if eid not in known:raise ValueError(f"Unknown corrected space {eid}")
        if record.get("basis_sha256")==new_basis:
            validate_correction(record,new_basis,dimensions);continue
        validate_correction(record,old_basis,dimensions)
        previous={key:value for key,value in record.items() if key!="history"}
        record["history"]=record.get("history",[])+[previous]
        record["basis_sha256"]=new_basis
        record["basis_migration"]={"from":old_basis,"to":new_basis,"scheme":"floor-scoped-v2",
            "reason":"Explicit migration after matching current source/configuration checksums; geometry and review unchanged."}
        migrated.append(eid)
    audit={"floor":floor["key"],"from":old_basis,"to":new_basis,"scheme":"floor-scoped-v2","migrated_space_ids":migrated,
           "legacy_floors_sha256":sha(floors_snapshot if floors_snapshot is not None else root/"house-plan/_spatial-reference/floors.json")}
    if not data.get("basis_migrations") or data["basis_migrations"][-1]["to"]!=new_basis:
        data.setdefault("basis_migrations",[]).append(audit)
    # Check pinned geometry/labels as well as review checksums before accepting the migration.
    load_spaces(root,floor,data["corrections"])
    save_json(path,data)
    print(json.dumps({"event":"correction_basis_migrated",**audit}))
    return audit


def layout_floors(floor):
    """Reconstructed room sets share the base floor's stable annotation frame."""
    for layer in floor.get("editor_layers", []):
        if layer.get("room_layout"):
            yield {**floor, "layout_id": layer["id"], "room_layout": layer["room_layout"],
                   "extraction_image": layer["image"]}


def review_floor(root, key, layout_id=None):
    floor = next((floor for floor in config(root)[1] if floor["key"] == key), None)
    if floor and layout_id:
        floor = next((layout for layout in layout_floors(floor) if layout["layout_id"] == layout_id), None)
    return floor


def floor_output(root, floor):
    folder = root / OUTPUT / floor["key"]
    return folder / floor["layout_id"] if floor.get("layout_id") else folder


def authored_floor_key(floor):
    return f'{floor["key"]}-{floor["layout_id"]}' if floor.get("layout_id") else floor["key"]


def reconstructed_spaces(root, floor, dimensions):
    layout = read_json(safe(root, floor["room_layout"]))
    frame = layout["trace_frame"]
    if list(frame["dimensions_px"]) != list(dimensions) or image_size(safe(root, floor["extraction_image"])) != list(dimensions):
        raise ValueError("Reconstructed room layout must use the saved trace frame")
    ox, oy = frame["origin_px"]
    sx, sy = frame["px_per_ft"]
    labels = {s["source_label"] for s in read_json(root/f"house-plan/_spatial-reference/{floor['key']}-spaces.json")["spaces"]}
    records = []
    for room in layout["rooms"]:
        geometry = valid_geometry(Polygon([(ox + sx*x, oy + sy*y) for x,y in room["polygon"]]), dimensions)
        confidence = {"confirmed": "confirmed", "probable": "probable", "approximate": "possible", "unseen": "unknown"}[room["confidence"]]
        records.append({"space_id": f'{floor["floor_id"]}-2019-{room["id"]}', "source_index": None,
            "source_label": room["fbi"] if room["fbi"] in labels else None, "source_geometry": None,
            "geometry": geometry, "correction": None, "reconstruction": room,
            "spatial_classification": "unknown", "source_description": room["name"],
            "classification_method": "floorplan_derived", "confidence": confidence,
            "notes": [room["note"]] if room.get("note") else []})
    return records


def svg_spaces(root, floor, dimensions):
    data = read_svg(safe(root,floor["svg"]))
    bindings = read_json(root/f"house-plan/_spatial-reference/{floor['key']}-spaces.json")
    if bindings["svg_sha256"] != sha(safe(root,floor["svg"])):
        raise ValueError("SVG changed since stable space bindings were established; review bindings before extraction")
    if len(bindings["spaces"]) != len(data["spaces"]):
        raise ValueError("Unbound or missing source spaces")
    records = []
    ids = set()
    for binding, space in zip(bindings["spaces"],data["spaces"]):
        if binding["source_index"] != space["source_index"] or binding["source_label"] != space["source_label"] or binding["geometry_sha256"] != digest(space["geometry"].wkb):
            raise ValueError("Source geometry or SVG label conflicts with stable binding")
        eid = binding["space_id"]
        if eid in ids:
            raise ValueError(f"Duplicate stable space ID: {eid}")
        ids.add(eid)
        g = valid_geometry(transform(space["geometry"],floor["svg_to_source"]),dimensions)
        records.append({**binding, "geometry":g,"source_geometry":space,"correction":None})
    return records


def load_spaces(root, floor, correction_data=None):
    basis = source_basis(root,floor)
    correction_path = root/f"house-plan/_room-corrections/{authored_floor_key(floor)}.json"
    corrections = correction_data if correction_data is not None else (read_json(correction_path)["corrections"] if correction_path.exists() else {})
    dimensions = image_size(safe(root,floor["trace_image"]))
    records = reconstructed_spaces(root, floor, dimensions) if floor.get("room_layout") else svg_spaces(root, floor, dimensions)
    from room_boundaries import apply_boundaries
    records = apply_boundaries(root, floor, records, dimensions)
    ids = {s['space_id'] for s in records}
    if len(ids) != len(records):
        raise ValueError("Duplicate stable physical space IDs")
    for record in records:
        eid = record['space_id']
        correction = corrections.get(eid)
        if correction:
            validate_correction(correction, basis, dimensions)
            if correction.get("geometry_px") is not None:
                record['geometry'] = valid_geometry(correction["geometry_px"],dimensions)
        record['correction'] = correction
    if set(corrections)-ids:
        raise ValueError("Corrections reference missing space IDs")
    return records, basis, list(dimensions)


def validate_correction(record, basis, dimensions):
    if record.get("basis_sha256") != basis:
        raise ValueError("Stale manual correction: source/configuration changed; re-review explicitly")
    if record.get("review_status") not in REVIEW:
        raise ValueError("Invalid review status")
    if not isinstance(record.get("reviewer"),str) or not record["reviewer"].strip():
        raise ValueError("A reviewer is required")
    if not isinstance(record.get("notes"),str) or not record["notes"].strip():
        raise ValueError("A review note is required")
    if record.get("geometry_px") is not None:
        valid_geometry(record["geometry_px"],dimensions)


def geometry_svg(entity, floor, box):
    w,h = box[2]-box[0], box[3]-box[1]
    # Keep native SVG commands for original components, with explicit source/crop transforms.
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
             f'<title>{escape(entity["entity_id"])} boundary; source orientation retained</title>',
             f'<g transform="translate({-box[0]} {-box[1]})" fill="none" stroke="#007e92" stroke-width="1">']
    for s in entity["spaces"]:
        if s.get('authored_boundary') or s.get("reconstruction") or (s["correction"] and s["correction"].get("geometry_px") is not None):
            parts.append(f'<path d={quoteattr(geometry_path(s["geometry"]))} fill-rule="evenodd"/>')
        else:
            source = s["source_geometry"]; element=source["element"]
            from room_geometry import compose
            m = compose(floor["svg_to_source"],source["matrix"])
            attrs = " ".join(f'{key}={quoteattr(value)}' for key,value in element.attrib.items()
                             if key in {"d","points","x","y","width","height","cx","cy","r","rx","ry","fill-rule"})
            tag = element.tag.rsplit("}",1)[-1]
            parts.append(f'<{tag} {attrs} transform="matrix({" ".join(map(str,m))})"/>')
    return ("\n".join(parts)+"\n</g></svg>\n").encode("utf-8")


def entities(spaces, floor_id):
    groups = {}
    physical = []
    for s in spaces:
        label = s.get("room_label", s["source_label"])
        parent = f"{floor_id}-{label}" if label else None
        physical.append({"entity_id":s["space_id"],"entity_type":"physical_space","logical_room_id":parent,
                         "source_label":s["source_label"],"spaces":[s],"geometry":s["geometry"]})
        if parent:
            groups.setdefault(parent,[]).append(s)
    logical = [{"entity_id":key,"entity_type":"logical_room","logical_room_id":key,
                "source_label":key.removeprefix(floor_id+'-'),"spaces":members,
                "geometry":valid_geometry(unary_union([s["geometry"] for s in members]))}
               for key,members in sorted(groups.items())]
    return logical+physical


def annotations(root):
    data = read_json(root/"house-plan/_room-evidence/features.json")
    data["scan_registrations"]+= [read_json(p) for p in sorted((root/"house-plan/_room-evidence/scan-registrations").glob("*.json"))]
    for field, definition in [("features","feature"),("scan_registrations","scan_registration"),("surfaces","surface")]:
        seen = set()
        for record in data[field]:
            evidence_schema(root,definition,record)
            key = record[{"features":"feature_id","scan_registrations":"scan_id","surfaces":"surface_id"}[field]]
            if key in seen:
                raise ValueError(f"Duplicate {definition} identifier {key}")
            seen.add(key)
    return data


def metadata(root, entity, floor, building, dimensions, basis, photos, annotation_data, margin):
    eid = entity["entity_id"]; g = entity["geometry"]; box=bbox(g,dimensions)
    x0,y0,x1,y1=box
    context = [max(0,x0-margin),max(0,y0-margin),min(dimensions[0],x1+margin),min(dimensions[1],y1+margin)]
    parent = entity["logical_room_id"]
    related = related_photographs(photos["photographs"], eid, parent)
    warnings = ["Source SVG is a hand trace, not verified architectural geometry.",
                "Architectural features may cross the mask; inspect the context crop.",
                "Original architectural photo registration unresolved; no aligned plan PNG generated.",
                ("Metric scale/registration estimated; dimensions and heights are not verified." if floor["metric_status"]=="estimated"
                 else "Metric transformation unresolved; native pixel coordinates are retained.")]
    warnings.extend(floor["source_notes"])
    for space in entity["spaces"]:
        warnings.extend(space.get("notes",[]))
    if floor["floor_elevation_m"] is None:
        warnings.append("Floor elevation unresolved; no building Z position has been inferred.")
    if floor["key"]=="floor1" and entity["source_label"] == "B":
        warnings.append("Round room B and its claimed window bay are approximate in the source trace.")
    statuses = [s["correction"]["review_status"] if s["correction"] else
                'manually_corrected' if s.get('authored_boundary') else 'automatically_extracted' for s in entity["spaces"]]
    status = statuses[0] if len(set(statuses))==1 else "needs_correction"
    identities = [{"method":"svg_derived" if any(s['source_label'] for s in entity['spaces']) else "unresolved", "source":floor["svg"],
                   "notes":"Source identifier read from SVG labels; internal component suffix is not an EFTA label."}]
    authored_boundaries = [{"space_id":s['space_id'], **s['authored_boundary']} for s in entity['spaces'] if s.get('authored_boundary')]
    room_assignments = [{"space_id":s['space_id'], **s['room_assignment']} for s in entity['spaces'] if s.get('room_assignment')]
    for assignment in room_assignments:
        identities.append({'method':'floorplan_derived', 'source':assignment['evidence'], **assignment})
    for p in related:
        for a in p["associations"]:
            if a["room_id"]==parent and a["method"]=="direct_photographic":
                identities.append({**a,"image_id":p["image_id"]})
    original = safe(root,floor["original_image"]) if floor["original_image"] else None
    original_exists = original and original.exists()
    if original and not original_exists:
        warnings.append("Missing original architectural source photo")
    feature_ids = [f["feature_id"] for f in annotation_data["features"] if set(f["space_ids"]) & {s["space_id"] for s in entity["spaces"]} or parent in f.get("room_ids",[])]
    record = {"schema_version":VERSION,"entity_id":eid,"room_id":parent,"entity_type":entity["entity_type"],
        "floor_id":floor["floor_id"],"source_label":entity["source_label"],"logical_room_id":parent,
        "component_ids":[s["space_id"] for s in entity["spaces"]],"room_name":None,"historical_room_name":None,
        "inferred_room_function":None,"alternative_names":[],"spatial_classification":entity["spaces"][0]["spatial_classification"] if len(entity["spaces"])==1 else "unknown",
        "classification_evidence":[{"space_id":s["space_id"],"method":s["classification_method"],"source":floor["svg"],"description":s["source_description"],"confidence":s["confidence"]} for s in entity["spaces"]],
        "source":{"trace_image":floor["trace_image"],"geometry_svg":floor["svg"],"original_image":floor["original_image"],
            "efta_document_id":floor["efta_document_id"],"original_registration":"unresolved",
            "original_image_dimensions_px":image_size(original) if original_exists else None,
            "sha256":{"trace_image":sha(safe(root,floor["trace_image"])),"geometry_svg":sha(safe(root,floor["svg"])),"original_image":sha(original) if original_exists else None}},
        "source_image_dimensions_px":dimensions,"svg_view_box":read_svg(safe(root,floor["svg"]))["view_box"],
        "bounding_box_px":box,"bbox_convention":"left,top,right,bottom; right/bottom exclusive for crops",
        "geometry_px":mapping(g),"coordinate_transform_id":floor["key"]+"-trace-v1",
        "transforms":{"crop_to_source":[1,0,0,1,x0,y0],"source_to_crop":[1,0,0,1,-x0,-y0],
            "svg_to_source":floor["svg_to_source"],"source_to_svg":inverse(floor["svg_to_source"]),
            "source_to_floor":floor["source_to_floor"],"floor_to_building":floor["floor_to_building"],
            "metric_status":floor["metric_status"]},
        "orientation":building["orientation"] if floor["floor_to_building"] else None,
        "rear_true_bearing_deg":building["rear_true_bearing_deg"] if floor["floor_to_building"] else None,
        "dimensions_m":None,"floor_elevation_m":floor["floor_elevation_m"],"ceiling_height_m":None,
        "walls":[],"architectural_features":feature_ids,"adjacent_rooms":[],"photograph_ids":[p["image_id"] for p in related],
        "photograph_scope":{"logical_room_id":parent,"physical_space_id":eid if any(
            m["scope"]=="physical_space" and eid in m["space_ids"]
            for p in related for m in p.get("collection_memberships",[])) else None},
        "photograph_collection_ids":sorted({m["collection_id"] for p in related
            for m in p.get("collection_memberships",[]) if eid in m["space_ids"]}),
        "identification":identities,"review_status":status,"confidence":"unknown",
        "review_records":[s["correction"] for s in entity["spaces"] if s["correction"]],
        "basis_sha256":basis,"context":{"bounding_box_px":context,"requested_margin_px":margin,
            "crop_to_source":[1,0,0,1,context[0],context[1]],"source":"trace_image"},
        "assets":{kind:f"{eid}_{kind}.{('svg' if kind=='geometry' else 'png')}" for kind in ["trace","geometry","mask","context"]},
        "provenance":[{"method":"existing_svg","source":floor["svg"],"source_indices":[s["source_index"] for s in entity["spaces"] if s['source_index'] is not None],
            "curve_flattening_tolerance_px":0.2,"mask_rasterization":"Pillow polygon scan conversion at native resolution; binary; no source resampling"}],
        "warnings":warnings,"notes":["Feature absence is not established by an empty annotation list."]}
    if floor.get("room_layout"):
        reconstructed = [s for s in entity["spaces"] if s.get("reconstruction")]
        record["source"]["extraction_image"] = floor["extraction_image"]
        record["source"]["sha256"]["extraction_image"] = sha(safe(root, floor["extraction_image"]))
        record["context"]["source"] = "extraction_image"
        record["warnings"] = [
            "Approximate 2019 reconstruction from photographs and Despont drawings. Expected position errors are 2 to 3 ft.",
            *dict.fromkeys(n for s in reconstructed for n in s["notes"])]
        record["classification_evidence"] = [
            {"space_id": s["space_id"], "method": "floorplan_derived", "source": floor["room_layout"],
             "description": s["source_description"], "confidence": s["confidence"]} for s in reconstructed]
        record["identification"] = [
            {"method": "floorplan_derived", "source": floor["room_layout"],
             "layout_room_id": s["reconstruction"]["id"], "evidence": s["reconstruction"]["evidence"]}
            for s in reconstructed] + [i for i in identities if i["method"] != "svg_derived" and i["method"] != "unresolved"]
        record["provenance"] = [{"method": "reconstructed_layout", "source": floor["room_layout"]}]
        if len(reconstructed) == 1:
            record["room_name"] = reconstructed[0]["source_description"]
            record["confidence"] = reconstructed[0]["confidence"]
    if authored_boundaries:
        record['authored_boundaries'] = authored_boundaries
        record['provenance'] = [p for p in record['provenance'] if p.get('source_indices') or p['method']!='existing_svg']
        record['provenance'].append({'method':'owner_drawn_boundary', 'source':f"house-plan/_room-boundaries/{authored_floor_key(floor)}.json"})
        record['warnings'].append('Includes owner-drawn geometry; inspect its cited evidence before verification.')
    if room_assignments:
        record['room_assignments'] = room_assignments
    return record


def contact_sheet(root, floor, records, physical=False):
    rows = [r for r in records if (r["entity_type"]=="physical_space") == physical]
    tilew,tileh,cols = 280,350,3
    im = Image.new("RGB",(cols*tilew,70+math.ceil(len(rows)/cols)*tileh),"#edf1f2")
    draw=ImageDraw.Draw(im)
    draw.text((16,12),f'{floor["floor_id"]} | {"physical spaces" if physical else "logical room groups"}',fill="#162b38")
    rear=config(root)[0]["rear_true_bearing_deg"]
    caption=(f"Top NE (approx. {rear:05.1f} deg) | Street SW at bottom | Hand-traced / awaiting review"
             if floor["floor_to_building"] else "Source orientation retained | Building alignment/bearings unresolved | Awaiting review")
    draw.text((16,34),caption,fill="#354957")
    for n,r in enumerate(rows):
        x,y=(n%cols)*tilew,(n//cols)*tileh+70
        draw.rectangle((x+7,y+7,x+tilew-7,y+tileh-7),fill="white")
        draw.text((x+16,y+16),r["entity_id"],fill="#162b38")
        draw.text((x+16,y+34),r["review_status"],fill="#695400")
        crop=Image.open(floor_output(root,floor)/r["entity_id"]/r["assets"]["trace"]).convert("RGBA")
        crop.thumbnail((tilew-40,tileh-85),Image.Resampling.LANCZOS)  # presentation only
        im.paste(crop,(x+(tilew-crop.width)//2,y+63),crop)
    save_image(floor_output(root,floor)/("spaces-contact-sheet.png" if physical else "contact-sheet.png"),im)


def rebased_source_geometry(root, floor, geometry):
    """Map SVG geometry into the trace frame, through the v2 rebase warp when the floor has one."""
    rebase=floor.get("v2_rebase")
    if not rebase or not rebase.get("from_svg_to_source"):
        return transform(geometry,floor["svg_to_source"])
    from rebase_v2 import load_rebase, map_shape
    old=transform(geometry,rebase["from_svg_to_source"])
    return map_shape(load_rebase(root,rebase["warp"]),old)


def classify_overlaps(root, floor, spaces, overlaps):
    """Document pinned source conflicts without excusing new or edited intersections."""
    if floor.get("room_layout"):
        return [], overlaps
    bindings=read_json(root/f"house-plan/_spatial-reference/{floor['key']}-spaces.json")
    observations=bindings.get("source_overlap_observations",[])
    by_id={s["space_id"]:s for s in spaces};documented={}
    for observation in observations:
        ids=observation["space_ids"];key=frozenset(ids)
        if len(ids)!=2 or len(key)!=2 or key in documented or not key<=by_id.keys():
            raise ValueError("Invalid or duplicate source-overlap observation")
        if not observation.get("rationale","").strip():
            raise ValueError("Source-overlap observation requires a rationale")
        first,second=(by_id[eid] for eid in ids)
        original=first["source_geometry"]["geometry"].intersection(second["source_geometry"]["geometry"])
        if original.is_empty or digest(original.wkb)!=observation["source_intersection_sha256"]:
            raise ValueError("Source-overlap observation does not match pinned SVG geometry")
        if floor.get("v2_rebase"):
            # Carry the pinned conflict through the rebase the way the rooms themselves moved.
            original=rebased_source_geometry(root,floor,first["source_geometry"]["geometry"]).intersection(
                rebased_source_geometry(root,floor,second["source_geometry"]["geometry"]))
        else:
            original=transform(original,floor["svg_to_source"])
        documented[key]=(original,observation)
    unresolved=[];unexpected=[]
    for overlap in overlaps:
        key=frozenset(overlap["space_ids"]);pinned=documented.get(key)
        first,second=(by_id[eid] for eid in overlap["space_ids"])
        actual=first["geometry"].intersection(second["geometry"])
        # Re-based outlines are stored rounded, so their intersection agrees to within edge rounding.
        tolerance=1e-6 if not floor.get("v2_rebase") else 1e-3
        if pinned and actual.symmetric_difference(pinned[0]).area<tolerance:
            unresolved.append({**overlap,"status":"unresolved_source_conflict","source":floor["svg"],
                "rationale":pinned[1]["rationale"],"source_intersection_sha256":pinned[1]["source_intersection_sha256"]})
        else:
            unexpected.append(overlap)
    return unresolved,unexpected


def floor_artifacts(root, floor, source, records):
    physical = [r for r in records if r["entity_type"]=="physical_space"]
    reconstruction = Image.new("RGBA",source.size)
    overlay=source.copy().convert("RGBA")
    tint=Image.new("RGBA",source.size)
    colors=["#006fba","#c65427","#2a8f54","#873fb8","#b78c00"]
    polygons=[]
    for n,r in enumerate(physical):
        box=r["bounding_box_px"]; folder=floor_output(root,floor)/r["entity_id"]
        crop=Image.open(folder/r["assets"]["trace"]).convert("RGBA")
        reconstruction.alpha_composite(crop,(box[0],box[1]))
        mask=Image.open(folder/r["assets"]["mask"]).convert("L")
        layer=Image.new("RGBA",crop.size,colors[n%len(colors)])
        layer.putalpha(mask.point(lambda v:80 if v else 0));tint.alpha_composite(layer,(box[0],box[1]))
        polygons.append((r["entity_id"],shape(r["geometry_px"])))
    overlay=Image.alpha_composite(overlay,tint)
    draw=ImageDraw.Draw(overlay)
    for eid,g in polygons:
        polys=list(g.geoms) if g.geom_type=="MultiPolygon" else [g]
        for p in polys:
            draw.line(list(p.exterior.coords),fill="#00bda4",width=2)
        label=g.representative_point();draw.text((label.x,label.y),eid,fill="#000000",stroke_width=2,stroke_fill="white")
    save_image(floor_output(root,floor)/"validation-overlay.png",overlay)
    save_image(floor_output(root,floor)/"reconstruction.png",reconstruction)
    # Exact byte comparison beneath the assembled masks, independent of alpha outside them.
    difference=ImageChops.difference(source.convert("RGB"),reconstruction.convert("RGB"))
    difference=ImageChops.multiply(difference,Image.merge("RGB",(reconstruction.getchannel("A"),)*3))
    if difference.getbbox():
        raise ValueError("Repositioned extracts do not match their parent raster")
    overlaps=[]
    for i,(first,a) in enumerate(polygons):
        for second,b in polygons[i+1:]:
            area=a.intersection(b).area
            if area>0.25:
                overlaps.append({"space_ids":[first,second],"area_px2":round(area,4)})
    return overlaps


def extract(root, selected=None, margin=32, layout_id=None):
    if margin < 0:
        raise ValueError("Context margin must be nonnegative")
    building,floors=config(root)
    if selected and not any(selected in (f["key"],f["floor_id"]) or selected.startswith(f["floor_id"]+"-") for f in floors):
        raise ValueError("Unknown floor/room identifier")
    if selected and any((selected in (f["key"],f["floor_id"]) or selected.startswith(f["floor_id"]+"-")) and not f["extraction_enabled"] for f in floors):
        raise ValueError("Extraction gated pending floor-specific registration and review")
    inv=inventory(root,floors)
    photos=build_photos(root,inv)
    collections=collection_catalogue(root,read_definitions(root,inv),photos["photographs"])
    annotation_data=annotations(root)
    save_json(root/OUTPUT/"photographs.json",photos)
    save_json(root/OUTPUT/"collections.json",collections)
    manifest={"schema_version":VERSION,"pipeline_version":PIPELINE_VERSION,"floors":inv,
              "photo_catalogue":"photographs.json","collection_catalogue":"collections.json",
              "bulk_extraction_status":"paused_at_per_floor_review_gates",
              "gated_floors":[f["key"] for f in floors if not f["extraction_enabled"]]}
    reports=[]
    candidates = [f for base in floors for f in (base, *layout_floors(base))]
    if layout_id:
        candidates = [f for f in candidates if f.get("layout_id") == layout_id]
    if selected and "-" in selected and not layout_id:
        candidates = [f for f in candidates if selected.startswith(f'{f["floor_id"]}-')
                      and (selected.startswith(f'{f["floor_id"]}-2019-') == bool(f.get("layout_id")))]
    for floor in candidates:
        if selected and selected not in (floor["key"],floor["floor_id"]) and not selected.startswith(floor["floor_id"]+"-"):
            continue
        if not floor["extraction_enabled"]:
            if selected:
                raise ValueError(f"{floor['key']} extraction gated pending independent registration and review")
            continue
        if not floor["svg_to_source"]:
            raise ValueError("Source SVG registration unresolved")
        spaces,basis,dimensions=load_spaces(root,floor)
        output = floor_output(root, floor)
        source=Image.open(safe(root,floor.get("extraction_image",floor["trace_image"]))).convert("RGBA")
        items=entities(spaces,floor["floor_id"])
        if selected and "-" in selected and selected not in {e["entity_id"] for e in items}:
            raise ValueError(f"Unknown room/space ID {selected}")
        # Reconcile all floor indexes/aggregates after edits; unchanged asset bytes/mtimes are skipped.
        records=[];changed=0
        state_path=output/"generation-state.json"
        previous=read_json(state_path) if state_path.exists() else {}
        current={}
        code_basis=digest(json_bytes({name:sha(Path(__file__).parent/name) for name in ("rooms.py","room_geometry.py","room_collections.py")}))
        for entity in items:
            r=metadata(root,entity,floor,building,dimensions,basis,photos,annotation_data,margin)
            entity_schema(root,r)
            folder=output/r["entity_id"]
            fingerprint=digest(json_bytes({"metadata":r,"code":code_basis}))
            old=previous.get(r["entity_id"],{})
            if old.get("fingerprint")==fingerprint and old.get("files") and all((folder/name).exists() and sha(folder/name)==checksum for name,checksum in old["files"].items()):
                current[r["entity_id"]]=old;records.append(r);continue
            mask=raster_mask(entity["geometry"],r["bounding_box_px"])
            crop=source.crop(r["bounding_box_px"]);crop.putalpha(mask)
            changed+=save_image(folder/r["assets"]["trace"],crop)
            changed+=save_image(folder/r["assets"]["mask"],mask)
            changed+=save_image(folder/r["assets"]["context"],source.crop(r["context"]["bounding_box_px"]))
            changed+=save(folder/r["assets"]["geometry"],geometry_svg(entity,floor,r["bounding_box_px"]))
            changed+=save_json(folder/"room.json",r)
            current[r["entity_id"]]={"fingerprint":fingerprint,"files":{name:sha(folder/name) for name in [*r["assets"].values(),"room.json"]}}
            records.append(r)
        save_json(state_path,current)
        overlap=floor_artifacts(root,floor,source,records)
        source_overlaps,overlap=classify_overlaps(root,floor,spaces,overlap)
        contact_sheet(root,floor,records);contact_sheet(root,floor,records,physical=True)
        save_json(output/"rooms.json",{"schema_version":VERSION,"floor":floor,"basis_sha256":basis,"entities":records})
        report={"floor":floor["key"],"successful_extractions":[r["entity_id"] for r in records],"logical_rooms":sum(r["entity_type"]=="logical_room" for r in records),
                "physical_spaces":len(spaces),"recomposition_pixel_exact":True,"unexpected_overlaps":overlap,
                "errors":[],"warnings":sorted(set(w for r in records for w in r["warnings"])),
                "requires_manual_review":[r["entity_id"] for r in records if r["review_status"]!="verified"]}
        if source_overlaps:
            report["unresolved_source_overlaps"]=source_overlaps
        if floor.get("layout_id"):
            report["layout_id"] = floor["layout_id"]
        save_json(output/"processing-report.json",report);reports.append(report)
        print(json.dumps({"event":"floor_extracted","floor":floor["key"],"entities":len(records),"changed_entity_files":changed,"review_required":len(report["requires_manual_review"])}))
    if not reports:
        raise ValueError("No enabled floor matched the requested scope")
    # Selected-floor regeneration must preserve every previously processed floor's index/report.
    all_reports=[]
    for floor in floors:
        report_path=root/OUTPUT/floor["key"]/"processing-report.json"
        if report_path.exists() and (root/OUTPUT/floor["key"]/"rooms.json").exists():
            all_reports.append(read_json(report_path))
    manifest["processed_floors"]=[r["floor"] for r in all_reports]
    save_json(root/OUTPUT/"manifest.json",manifest)
    save_json(root/OUTPUT/"processing-report.json",{"schema_version":VERSION,"floors":all_reports,"photo_count":len(photos["photographs"]),
        "missing_photographs":[p["image_id"] for p in photos["photographs"] if p["missing_source"]],
        "unresolved_photo_floorplan_links":[p["image_id"] for p in photos["photographs"] if any(a.get("floorplan_link_status")=="unresolved" for a in p["associations"])],
        "unassociated_photographs":[p["image_id"] for p in photos["photographs"] if not p["associations"]],
        "uncollected_photographs":[p["image_id"] for p in photos["photographs"] if not p["associations"] and not p.get("collection_memberships")]} )
    return reports


def validate(root, selected=None, layout_id=None):
    building,floors=config(root);errors=[];warnings=[];count=0
    for floor in [f for base in floors for f in (base, *layout_floors(base))]:
        if layout_id and floor.get("layout_id") != layout_id:
            continue
        if selected and selected not in (floor["key"],floor["floor_id"]) and not selected.startswith(floor["floor_id"]+"-"):
            continue
        if not floor["extraction_enabled"]:
            warnings.append(f"{floor['key']}: unresolved registration / extraction gated")
            continue
        try:
            output = floor_output(root, floor)
            spaces,basis,dimensions=load_spaces(root,floor)
            index=read_json(output/"rooms.json")
            expected_entities={e["entity_id"]:e for e in entities(spaces,floor["floor_id"])}
            expected=set(expected_entities)
            ids=[r["entity_id"] for r in index["entities"]]
            if set(ids)!=expected or len(ids)!=len(set(ids)):
                errors.append("Missing/duplicate entity identifiers in generated index")
            for r in index["entities"]:
                if selected and "-" in selected and r["entity_id"]!=selected:
                    continue
                count+=1;entity_schema(root,r)
                g=valid_geometry(r["geometry_px"],dimensions)
                current=expected_entities.get(r["entity_id"])
                if current and r.get('logical_room_id') != current['logical_room_id']:
                    errors.append(f"{r['entity_id']}: room assignment changed; regenerate outputs")
                expected_assignments=[{'space_id':s['space_id'], **s['room_assignment']} for s in current['spaces'] if s.get('room_assignment')] if current else []
                if json_bytes(r.get('room_assignments',[])) != json_bytes(expected_assignments):
                    errors.append(f"{r['entity_id']}: authored assignment changed; regenerate outputs")
                if current and not g.equals_exact(current["geometry"],1e-8):
                    errors.append(f"{r['entity_id']}: correction/source geometry changed; regenerate outputs")
                expected_reviews=[s["correction"] for s in current["spaces"] if s["correction"]] if current else []
                if json_bytes(r["review_records"])!=json_bytes(expected_reviews):
                    errors.append(f"{r['entity_id']}: authored review changed; regenerate outputs")
                if r["basis_sha256"]!=basis:
                    errors.append(f"{r['entity_id']}: stale generation basis")
                folder=output/r["entity_id"]
                if read_json(folder/"room.json")!=r:
                    errors.append(f"{r['entity_id']}: inconsistent metadata")
                box=r["bounding_box_px"];size=(box[2]-box[0],box[3]-box[1])
                for kind,path in r["assets"].items():
                    file=folder/path
                    if not file.exists():
                        errors.append(f"{r['entity_id']}: missing {kind}");continue
                    if kind in ("trace","mask"):
                        if tuple(image_size(file))!=size: errors.append(f"{r['entity_id']}: wrong native crop dimensions")
                mask=Image.open(folder/r["assets"]["mask"]).convert("L")
                if set(mask.getdata())-{0,255}: errors.append(f"{r['entity_id']}: nonbinary mask")
                if ImageChops.difference(mask,raster_mask(g,box)).getbbox(): errors.append(f"{r['entity_id']}: mask/geometry mismatch")
                trace=Image.open(folder/r["assets"]["trace"]).convert("RGBA")
                if ImageChops.difference(trace.getchannel("A"),mask).getbbox(): errors.append(f"{r['entity_id']}: alpha/mask mismatch")
                if r["source_image_dimensions_px"]!=dimensions: errors.append(f"{r['entity_id']}: source dimensions changed")
                sources = {"trace_image": floor["trace_image"], "geometry_svg": floor["svg"]}
                if floor.get("extraction_image"):
                    sources["extraction_image"] = floor["extraction_image"]
                for key,path in sources.items():
                    if r["source"]["sha256"].get(key)!=sha(safe(root,path)): errors.append(f"{r['entity_id']}: source checksum mismatch")
            source=Image.open(safe(root,floor.get("extraction_image",floor["trace_image"]))).convert("RGBA")
            overlaps=floor_artifacts(root,floor,source,index["entities"])
            source_overlaps,overlaps=classify_overlaps(root,floor,spaces,overlaps)
            warnings.extend(f"{floor['key']}: unresolved source overlap: {o['space_ids']}; {o['rationale']}" for o in source_overlaps)
            if overlaps: errors.append(f"{floor['key']}: unexpected physical-space overlaps: {overlaps}")
            warnings.extend(read_json(output/"processing-report.json")["warnings"])
        except (ValueError,OSError,KeyError,ValidationError) as exc:
            errors.append(str(exc))
    if selected and "-" in selected and count==0: errors.append("Unknown room/space identifier")
    if layout_id and not count and not errors: errors.append("No room extracts matched the selected plan layout")
    result={"schema_version":VERSION,"validated_entities":count,"errors":errors,"warnings":sorted(set(warnings))}
    save_json(root/OUTPUT/"validation-report.json",result)
    print(json.dumps({"event":"validation","entities":count,"errors":errors,"warnings":len(result["warnings"])}))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=ROOT)
    commands=parser.add_subparsers(dest="command",required=True)
    for name in ("extract","validate","contact-sheet"):
        sub=commands.add_parser(name);scope=sub.add_mutually_exclusive_group()
        scope.add_argument("--all",action="store_true");scope.add_argument("--floor");scope.add_argument("--room")
        sub.add_argument("--layout",help="Limit processing to a configured room layout")
        if name=="extract":sub.add_argument("--context-margin",type=int,default=32)
    review=commands.add_parser("review");review.add_argument("--port",type=int,default=8765)
    review.add_argument("--annotations-db",type=Path,help="Optional SQLite annotation file; defaults to house-plan/_review-data/annotations.sqlite3")
    review.add_argument("--floor-coverings-dir",type=Path,help="Optional isolated floor-covering directory; defaults to house-plan/_floor-coverings")
    review.add_argument("--room-names-file",type=Path,help="Optional isolated room-name JSON file; defaults to house-plan/_room-names.json")
    review.add_argument("--photo-overrides-file",type=Path,help="Optional isolated photograph override JSON file for review/testing")
    review.add_argument("--test-shutdown",action="store_true",help=argparse.SUPPRESS)
    commands.add_parser("annotations-validate")
    migration=commands.add_parser("migrate-correction-basis",help="Explicitly migrate legacy reviews before editing floors.json")
    migration.add_argument("--floor",required=True)
    migration.add_argument("--legacy-floors",type=Path,help="Exact older floors.json snapshot; selected floor frame must match current configuration")
    args=parser.parse_args();root=args.root.resolve()
    try:
        selected=getattr(args,"floor",None) or getattr(args,"room",None)
        if args.command=="extract":extract(root,selected,args.context_margin,args.layout)
        elif args.command=="validate":return int(bool(validate(root,selected,args.layout)["errors"]))
        elif args.command=="contact-sheet":
            _,floors=config(root)
            for floor in [f for base in floors for f in (base, *layout_floors(base))]:
                if args.layout and floor.get("layout_id") != args.layout:
                    continue
                if floor["extraction_enabled"] and (not selected or selected in (floor["key"],floor["floor_id"])):
                    records=read_json(floor_output(root,floor)/"rooms.json")["entities"]
                    contact_sheet(root,floor,records);contact_sheet(root,floor,records,True)
        elif args.command=="annotations-validate":
            data=annotations(root)
            print(json.dumps({"event":"annotations_validated",**{key:len(value) for key,value in data.items() if isinstance(value,list)}}))
        elif args.command=="migrate-correction-basis":
            migrate_correction_basis(root,args.floor,args.legacy_floors)
        else:
            from room_review import serve
            serve(root,args.port,args.annotations_db,args.test_shutdown,args.floor_coverings_dir,args.room_names_file,args.photo_overrides_file)
    except Exception as exc:
        print(json.dumps({"event":"error","type":type(exc).__name__,"message":str(exc)}),file=sys.stderr)
        return 1
    return 0


if __name__=="__main__":
    raise SystemExit(main())
