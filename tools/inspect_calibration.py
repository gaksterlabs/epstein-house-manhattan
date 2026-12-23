"""Build the offline calibration, slab and wall review from saved evidence."""
import argparse
import base64
from hashlib import sha256
import json
from pathlib import Path
import re

from plan_calibration import capture
from review_annotations import DEFAULT_DATABASE
from rooms import ROOT, read_json, save, save_json, safe
from slab_geometry import build_slab
from exterior_geometry import build_exterior
from interior_geometry import build_interior
from opening_geometry import build_openings
from opening_fittings import build_fittings
from plan_circulation import build_circulation


def build_scene(root, pilot, database, *, annotations=None, include_wall_bands=False):
    scene = capture(root, pilot, database, annotations=annotations)
    scene.update(schema_version="1.6.0", primary_frame=pilot["primary_frame"],
                 slab=build_slab(root, pilot, scene))
    scene["exterior"] = build_exterior(root, pilot, scene)
    drawing = read_json(safe(root,pilot["interior_drawing"])) if pilot.get("interior_drawing") else None
    scene["interior"] = build_interior(scene,read_json(safe(root,pilot["interior_checks"])),drawing)
    opening_config = read_json(safe(root,pilot["openings"])) if pilot.get("openings") else None
    scene["openings"] = build_openings(scene,opening_config,include_wall_bands=include_wall_bands)
    fitting_config = read_json(safe(root,pilot["fittings"])) if pilot.get("fittings") else None
    scene["fittings"] = build_fittings(scene,fitting_config)
    if pilot.get("circulation"):
        scene["circulation"] = build_circulation(root,scene,read_json(safe(root,pilot["circulation"])))
        scene["schema_version"] = "1.8.0" if "slab_with_openings" in scene["circulation"] else "1.7.0"
    return scene


def build(root, output, pilot, database):
    scene = build_scene(root,pilot,database)
    viewer = root/"3d-models/9E71_3d_viewer_offline.html"
    scripts = re.findall(r"<script[^>]*>(.*?)</script>", viewer.read_text(encoding="utf-8"), re.S)
    if len(scripts) != 3 or "THREE" not in scripts[0] or "OrbitControls" not in scripts[1]:
        raise ValueError("Missing local Three.js or OrbitControls")
    sources = {}
    for key, (name, checksum, _) in scene["images"].items():
        data = safe(root, name).read_bytes()
        if sha256(data).hexdigest() != checksum:
            raise ValueError(f"Image changed during capture: {name}")
        fmt = "jpeg" if name.endswith(".jpg") else "png"
        sources[key] = f"data:image/{fmt};base64," + base64.b64encode(data).decode("ascii")

    def asset(ext):
        return (root/f"tools/calibration.{ext}").read_text(encoding="utf-8")

    payload = json.dumps({**scene, "sources": sources}, allow_nan=False).replace("<", "\\u003c")
    html = asset("html").replace("/* STYLE */", asset("css"))
    js = [*scripts[:2], f"const calibration = {payload};", asset("js")]
    html = html.replace("<!-- VIEWER -->", "\n".join(f"<script>{code}</script>" for code in js))
    save_json(output/"calibration.json", scene)
    save(output/"index.html", html.encode("utf-8"))
    return scene


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT/"house-plan/_reconstruction/floor5-calibration.json")
    parser.add_argument("--database", type=Path, default=ROOT/DEFAULT_DATABASE)
    parser.add_argument("--output", type=Path, default=ROOT/".asset-work/floor5-calibration")
    args = parser.parse_args()
    data = build(ROOT, args.output, read_json(args.config), args.database)
    print(f"{data['floor_id']} | {data['slab']['id']} | {len(data['records'])} saved traces and camera marks | "
          f"sheet check RMS {data['registration']['check_rms_px']:.2f} px | {args.output/'index.html'}")
