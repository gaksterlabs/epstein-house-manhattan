"""Loopback-only evidence review. Corrections are authored inputs, never generated outputs."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import secrets
import socket
import threading
from urllib.parse import urlsplit, unquote, parse_qs
from review_annotations import AnnotationStore, AnnotationConflict
from floor_coverings import FloorCoveringStore, MAX_IMAGE_BYTES
from room_boundaries import boundary_snapshot, save_boundary
from room_names import RoomNameStore
from photo_assignments import PhotoAssignmentStore
from room_collections import related_photographs
from review_catalog import build_auction_catalog, build_catalog
from building_issues import list_issues, save_issue

from rooms import (APP_VERSION, OUTPUT, read_json, save_json, config, source_basis, load_spaces,
                   validate_correction, safe, extract, annotations, authored_floor_key,
                   floor_output, layout_floors, review_floor)
from room_geometry import compose, mapping, valid_geometry


_display_roles_cache = {}


def object_display_roles(root):
    """3D style per annotation ID from the reconstruction configs, for front arrows on the plan.

    A role is 'detailed' when its config (or an enclosing one) has a presentation block,
    which is when the 3D build uses the styled furnishing builders.
    """
    paths = sorted((root/"house-plan/_reconstruction").glob("*.json"))
    key = tuple((p.name, p.stat().st_mtime_ns) for p in paths)
    if _display_roles_cache.get('key') == key:
        return _display_roles_cache['roles']
    roles = {}

    def walk(node, detailed):
        if isinstance(node, dict):
            detailed = detailed or 'presentation' in node
            objects = node.get('objects')
            if isinstance(objects, dict):
                for aid, role in objects.items():
                    if isinstance(role, dict) and isinstance(role.get('style'), str):
                        previous = roles.get(aid, {})
                        roles[aid] = {"style": role['style'], "detailed": detailed or previous.get('detailed', False)}
            for value in node.values():
                walk(value, detailed)
        elif isinstance(node, list):
            for value in node:
                walk(value, detailed)

    for path in paths:
        walk(read_json(path), False)
    _display_roles_cache.update(key=key, roles=roles)
    return roles


def plan_metric(root, definition, trace_sha256):
    """The plan-pixel to building-metre matrix the 3D build uses for this floor, if any."""
    path = root/"house-plan/_reconstruction/building.json"
    studies = read_json(path).get('level_studies', {}) if path.exists() else {}
    study = studies.get(definition['key'], {})
    if study.get('source_to_building') and study.get('trace_sha256') == trace_sha256:
        return {"source_to_building": study['source_to_building'],
                "basis": f"Level study · {study.get('status', 'provisional')}"}
    if definition.get('source_to_floor') and definition.get('floor_to_building'):
        return {"source_to_building": compose(definition['floor_to_building'], definition['source_to_floor']),
                "basis": f"Floor registration · {definition.get('metric_status', 'estimated')}"}
    return None


class ReviewHTTPServer(ThreadingHTTPServer):
    # Windows SO_REUSEADDR permits competing listeners, mixing old/new handlers.
    allow_reuse_address=False
    # Gallery loads and reloads can briefly exceed Python 3.12's five-slot queue.
    request_queue_size=128

    def server_bind(self):
        if hasattr(socket,'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        super().server_bind()


def save_correction(root, body):
    floor=review_floor(root, body.get("floor"), body.get("layout_id"))
    if not floor or not floor["extraction_enabled"]:
        raise ValueError("Only explicitly enabled floors can be corrected")
    if not floor["svg_to_source"]:
        raise ValueError("Floor registration is unresolved")
    spaces,basis,dimensions=load_spaces(root,floor)
    space=next((s for s in spaces if s["space_id"]==body.get("space_id")),None)
    if not space:
        raise ValueError("Correct physical spaces; logical-room unions are regenerated")
    record={k:body.get(k) for k in ("basis_sha256","geometry_px","review_status","reviewer","notes")}
    validate_correction(record,basis,dimensions)
    if record["geometry_px"] is not None:
        new=valid_geometry(record["geometry_px"],dimensions)
        if not new.equals_exact(space["geometry"],1e-8) and record["review_status"]=="verified":
            record["review_status"]="manually_corrected"
            record["notes"]+=" [Changed boundary saved as manually corrected; verify in a separate review.]"
    path=root/f"house-plan/_room-corrections/{authored_floor_key(floor)}.json"
    data=read_json(path) if path.exists() else {"schema_version":"1.0.0","corrections":{}}
    old=data["corrections"].get(space["space_id"])
    if old and {k:v for k,v in old.items() if k!="history"}!=record:
        record["history"]=old.get("history",[])+[{k:v for k,v in old.items() if k!="history"}]
    elif old and old.get("history"):
        record["history"]=old["history"]
    data["corrections"][space["space_id"]]=record
    save_json(path,data)
    return record


def handler(root, token, port, annotations_db=None, test_shutdown=False, floor_coverings_dir=None, room_names_file=None, photo_overrides_file=None):
    mutation_lock=threading.RLock()
    annotation_store=AnnotationStore(root,annotations_db)
    covering_store=FloorCoveringStore(root,floor_coverings_dir)
    name_store=RoomNameStore(root,room_names_file)
    photo_store=PhotoAssignmentStore(root,photo_overrides_file)
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,directory=str(root),**kwargs)

        def end_headers(self):
            if urlsplit(self.path).path=='/' or urlsplit(self.path).path.startswith(('/tools/','/.asset-work/')):
                self.send_header('Cache-Control','no-store')
            super().end_headers()

        def reply(self,status,value,download=None):
            data=json.dumps(value,ensure_ascii=False,allow_nan=False).encode("utf-8")
            self.send_response(status);self.send_header("Content-Type","application/json; charset=utf-8")
            self.send_header("Content-Length",str(len(data)));self.send_header("Cache-Control","no-store")
            if download:self.send_header('Content-Disposition',f'attachment; filename="{download}"')
            self.end_headers();self.wfile.write(data)

        def do_GET(self):
            if self.headers.get("Host")!=f"127.0.0.1:{self.server.server_port}":
                return self.reply(403,{"error":"Use the displayed loopback URL"})
            path=unquote(urlsplit(self.path).path)
            if path=='/api/building-issues':
                return self.reply(200,{'token':token,'issues':list_issues(annotation_store)})
            image_prefix='/api/editor/reference-images/'
            if path.startswith(image_prefix):
                try:
                    parts=path[len(image_prefix):].split('/')
                    if len(parts)>2 or (len(parts)==2 and parts[1]!='thumbnail'):
                        raise ValueError('Unknown object image operation')
                    data,media=annotation_store.reference_image(parts[0],len(parts)==2)
                    self.send_response(200);self.send_header('Content-Type',media)
                    self.send_header('Content-Length',str(len(data)))
                    self.send_header('Cache-Control','public, max-age=31536000, immutable')
                    self.send_header('X-Content-Type-Options','nosniff')
                    self.end_headers();self.wfile.write(data)
                    return
                except ValueError as exc:return self.reply(404,{'error':str(exc)})
            if path.startswith('/api/floor-coverings'):
                try:
                    if path=='/api/floor-coverings':
                        with mutation_lock:return self.reply(200,covering_store.snapshot())
                    prefix='/api/floor-coverings/assets/'
                    if path.startswith(prefix):
                        asset=covering_store.asset_path(path[len(prefix):])
                        data=asset.read_bytes()
                        media={'.png':'image/png','.jpg':'image/jpeg','.webp':'image/webp'}[asset.suffix]
                        self.send_response(200);self.send_header('Content-Type',media)
                        self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','public, max-age=31536000, immutable')
                        self.end_headers();self.wfile.write(data)
                        return
                    return self.reply(404,{'error':'Unknown floor-covering operation'})
                except (OSError,ValueError) as exc:return self.reply(400,{'error':str(exc)})
            if path.startswith('/api/editor'):
                try:
                    if path=='/api/editor':return self.reply(200,annotation_store.snapshot())
                    if path=='/api/editor/export':
                        return self.reply(200,annotation_store.snapshot(history=True),'9E71-annotations.json')
                    if path in {'/api/editor/catalog','/api/editor/auction-catalog'}:
                        with mutation_lock:
                            if path=='/api/editor/auction-catalog':
                                data=build_auction_catalog(root,annotation_store,name_store)
                                filename='9E71-auction-catalog.html'
                            else:
                                data=build_catalog(root,annotation_store,covering_store,name_store,photo_store)
                                filename='9E71-saved-catalog.html'
                        self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8')
                        self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store')
                        self.send_header('Content-Disposition',f'attachment; filename="{filename}"')
                        self.send_header('X-Content-Type-Options','nosniff')
                        self.end_headers();self.wfile.write(data)
                        return
                    if path=='/api/editor/history':
                        query=parse_qs(urlsplit(self.path).query)
                        return self.reply(200,{'history':annotation_store.history(query.get('kind',[''])[0],query.get('id',[''])[0])})
                    return self.reply(404,{'error':'Unknown annotation operation'})
                except Exception as exc:return self.reply(409,{'error':str(exc)})
            if path=="/api/state":
                try:
                    with mutation_lock:
                        manifest=read_json(root/OUTPUT/"manifest.json")
                        photo_state=photo_store.snapshot()
                        def review_rooms(definition):
                            index = floor_output(root, definition) / 'rooms.json'
                            entities = read_json(index)['entities'] if index.exists() else []
                            for entity in entities:
                                entity['photograph_ids'] = [p['image_id'] for p in related_photographs(
                                    photo_state['photographs'], entity['entity_id'], entity['logical_room_id'])]
                            return {'entities': entities,
                                    'boundary_edits': boundary_snapshot(root, definition) if definition['extraction_enabled'] else None}

                        floors=[]
                        for f in manifest["floors"]:
                            definition=next(d for d in config(root)[1] if d['key']==f['key'])
                            layouts = {layout['layout_id']: review_rooms(layout) for layout in layout_floors(definition)}
                            floors.append({**f,"editor_image":definition.get('editor_image',f['trace_image']),
                                "editor_layers":definition.get('editor_layers',[]),"guides_image":definition.get('guides_image'),
                                "default_editor_layer":definition.get('default_editor_layer'),"base_layer_label":definition.get('base_layer_label'),
                                "room_layouts":layouts,
                                "building_orientation_status":definition.get('building_orientation_status','assumed'),
                                "display_rotation_clockwise_deg":definition.get('display_rotation_clockwise_deg',0),
                                "plan_metric":plan_metric(root,definition,f.get('trace_sha256')),
                                **review_rooms(definition)})
                        return self.reply(200,{"token":token,"app_version":APP_VERSION,"room_names":name_store.snapshot(),"building":config(root)[0],"floors":floors,
                            **photo_state,
                            "annotations":annotations(root),"editor":annotation_store.snapshot(),
                            "object_display_roles":object_display_roles(root),
                            "floor_coverings":covering_store.snapshot(),"floor_covering_areas":True,"floor_covering_stretch":True})
                except (OSError,ValueError) as exc:
                    return self.reply(409,{"error":f"Run rooms.py extract first: {exc}"})
            if path=="/":
                self.path="/tools/room-review.html"
            elif path.startswith("/tools/"):
                if path not in {"/tools/room-review.html","/tools/room-review.css","/tools/review-actions.js","/tools/room-collections.js","/tools/room-annotations.js","/tools/plan-markups.js","/tools/photo-assignments.js","/tools/floor-coverings.js","/tools/room-boundaries.js","/tools/room-labels.js"}:return self.reply(404,{"error":"Not served"})
            elif path.casefold().startswith('/house-plan/_review-data/'):
                return self.reply(404,{'error':'Use the annotation export control'})
            elif re.fullmatch(r'/\.asset-work/[a-z0-9-]+-reconstruction/(index\.html|report\.json|scene\.json)',path):
                # Built 3D previews; their ../../house-plan and ../../docs evidence links resolve on this origin.
                if not (root/path.lstrip('/')).is_file():
                    return self.reply(404,{'error':'This 3D preview is not built. Run tools/reconstruct_building.py, then retry.'})
            elif path.startswith('/docs/') and Path(path).suffix.lower() in {'.png','.jpg','.jpeg','.webp','.pdf'}:
                pass
            elif not path.startswith("/house-plan/") or Path(path).suffix.lower() not in {".png",".jpg",".svg",".json"}:
                return self.reply(404,{"error":"Not served"})
            try:
                safe(root,unquote(urlsplit(self.path).path).lstrip("/"))
            except ValueError as exc:
                return self.reply(403,{"error":str(exc)})
            return super().do_GET()

        def do_POST(self):
            # Reject cross-site requests and DNS rebinding; the session token is issued only to this origin.
            expected=f"127.0.0.1:{self.server.server_port}"
            if self.headers.get("Host")!=expected or self.headers.get("Origin")!=f"http://{expected}" or self.headers.get("X-Review-Token")!=token:
                return self.reply(403,{"error":"Open the loopback review page and retry"})
            try:
                length=int(self.headers.get("Content-Length","0"))
                route=urlsplit(self.path).path
                limit=MAX_IMAGE_BYTES*4//3+65536 if route=='/api/building-issues/save' else (
                    MAX_IMAGE_BYTES*4//3+4096 if route in {'/api/floor-coverings/import','/api/editor/reference-images/import'} else 2_000_000)
                if not 0<length<=limit:raise ValueError("Invalid request size")
                body=json.loads(self.rfile.read(length))
                if route=='/api/building-issues/save':
                    return self.reply(200,save_issue(annotation_store,body))
                if route in {'/api/photo-assignments/save','/api/photo-assignments/undo'}:
                    with mutation_lock:
                        return self.reply(200,photo_store.write(body,route.rsplit('/',1)[-1]))
                if route=='/api/editor/reference-images/import':
                    with mutation_lock:return self.reply(200,annotation_store.import_reference_image(body))
                if route in {'/api/floor-coverings/import','/api/floor-coverings/save','/api/floor-coverings/remove'}:
                    with mutation_lock:
                        result=covering_store.import_image(body) if route.endswith('/import') else covering_store.write(body,route.rsplit('/',1)[-1])
                        return self.reply(200,result)
                if route=='/api/test/shutdown' and test_shutdown:
                    self.reply(200,{'stopping':True})
                    threading.Thread(target=self.server.shutdown,daemon=True).start()
                    return
                if route=='/api/editor/photo-relevance':
                    with mutation_lock:
                        return self.reply(200,annotation_store.set_photo_relevance(body))
                if route in {'/api/editor/save','/api/editor/delete','/api/editor/restore'}:
                    with mutation_lock:
                        return self.reply(200,annotation_store.write(body,route.rsplit('/',1)[-1]))
                if route=='/api/editor/backup':
                    with mutation_lock:
                        return self.reply(200,{'backup':annotation_store.backup()})
                if route=="/api/correction":
                    with mutation_lock:
                        return self.reply(200,{"saved":save_correction(root,body),"regeneration_required":True})
                if route=='/api/boundaries/save':
                    with mutation_lock:
                        return self.reply(200,save_boundary(root,body))
                if route=='/api/room-names/save':
                    with mutation_lock:
                        return self.reply(200,{'saved':name_store.save(body)})
                if route=="/api/regenerate":
                    floor=review_floor(root, body.get("floor"), body.get("layout_id"))
                    if not floor or not floor["extraction_enabled"] or not floor["svg_to_source"]:
                        raise ValueError("Select a registered, explicitly enabled floor")
                    with mutation_lock:
                        return self.reply(200,{"reports":extract(root,floor["key"],body.get("context_margin",32),floor.get("layout_id"))})
                return self.reply(404,{"error":"Unknown operation"})
            except AnnotationConflict as exc:
                return self.reply(409,{'error':str(exc),'conflict':True})
            except Exception as exc:
                return self.reply(400,{"error":str(exc)})

        def log_message(self,fmt,*args):
            print(json.dumps({"event":"review_http","message":fmt%args}))
    return Handler


def serve(root,port=8765,annotations_db=None,test_shutdown=False,floor_coverings_dir=None,room_names_file=None,photo_overrides_file=None):
    token=secrets.token_urlsafe(32)
    with ReviewHTTPServer(("127.0.0.1",port),handler(root,token,port,annotations_db,test_shutdown,floor_coverings_dir,room_names_file,photo_overrides_file)) as server:
        print(f"Review: http://127.0.0.1:{server.server_port}/ (Ctrl+C to stop)",flush=True)
        server.serve_forever()
