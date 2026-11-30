"""Loopback-only evidence review. Corrections are authored inputs, never generated outputs."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import threading
from urllib.parse import urlsplit, unquote

from rooms import (OUTPUT, read_json, save_json, config, source_basis, load_spaces,
                   validate_correction, safe, extract, annotations)
from room_geometry import mapping, valid_geometry


def save_correction(root, body):
    _,floors=config(root)
    floor=next((f for f in floors if f["key"]==body.get("floor")),None)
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
    path=root/f"house-plan/_room-corrections/{floor['key']}.json"
    data=read_json(path) if path.exists() else {"schema_version":"1.0.0","corrections":{}}
    old=data["corrections"].get(space["space_id"])
    if old and {k:v for k,v in old.items() if k!="history"}!=record:
        record["history"]=old.get("history",[])+[{k:v for k,v in old.items() if k!="history"}]
    elif old and old.get("history"):
        record["history"]=old["history"]
    data["corrections"][space["space_id"]]=record
    save_json(path,data)
    return record


def handler(root, token, port):
    mutation_lock=threading.RLock()
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,directory=str(root),**kwargs)

        def reply(self,status,value):
            data=json.dumps(value,ensure_ascii=False,allow_nan=False).encode("utf-8")
            self.send_response(status);self.send_header("Content-Type","application/json; charset=utf-8")
            self.send_header("Content-Length",str(len(data)));self.send_header("Cache-Control","no-store")
            self.end_headers();self.wfile.write(data)

        def do_GET(self):
            if self.headers.get("Host")!=f"127.0.0.1:{self.server.server_port}":
                return self.reply(403,{"error":"Use the displayed loopback URL"})
            path=unquote(urlsplit(self.path).path)
            if path=="/api/state":
                try:
                    with mutation_lock:
                        manifest=read_json(root/OUTPUT/"manifest.json")
                        floors=[]
                        for f in manifest["floors"]:
                            index=root/OUTPUT/f["key"]/"rooms.json"
                            floors.append({**f,"entities":read_json(index)["entities"] if index.exists() else []})
                        return self.reply(200,{"token":token,"building":config(root)[0],"floors":floors,
                            "photographs":read_json(root/OUTPUT/"photographs.json")["photographs"],
                            "annotations":annotations(root)})
                except (OSError,ValueError) as exc:
                    return self.reply(409,{"error":f"Run rooms.py extract first: {exc}"})
            if path=="/":
                self.path="/tools/room-review.html"
            elif path.startswith("/tools/"):
                if path!="/tools/room-review.html":return self.reply(404,{"error":"Not served"})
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
                if not 0<length<=2_000_000:raise ValueError("Invalid request size")
                body=json.loads(self.rfile.read(length))
                route=urlsplit(self.path).path
                if route=="/api/correction":
                    with mutation_lock:
                        return self.reply(200,{"saved":save_correction(root,body),"regeneration_required":True})
                if route=="/api/regenerate":
                    floor=next((f for f in config(root)[1] if f["key"]==body.get("floor")),None)
                    if not floor or not floor["extraction_enabled"] or not floor["svg_to_source"]:
                        raise ValueError("Select a registered, explicitly enabled floor")
                    with mutation_lock:
                        return self.reply(200,{"reports":extract(root,floor["key"],body.get("context_margin",32))})
                return self.reply(404,{"error":"Unknown operation"})
            except Exception as exc:
                return self.reply(400,{"error":str(exc)})

        def log_message(self,fmt,*args):
            print(json.dumps({"event":"review_http","message":fmt%args}))
    return Handler


def serve(root,port=8765):
    token=secrets.token_urlsafe(32)
    with ThreadingHTTPServer(("127.0.0.1",port),handler(root,token,port)) as server:
        print(f"Review: http://127.0.0.1:{server.server_port}/ (Ctrl+C to stop)",flush=True)
        server.serve_forever()
