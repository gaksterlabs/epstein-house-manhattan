"""Refresh the viewer's self-contained room boundaries from the traced geometry."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
viewer = ROOT / "3d-models/9E71_3d_viewer_offline.html"
source = json.loads((ROOT / "house-plan/9E71_all_floors_geometry.json").read_text(encoding="utf-8"))
data = {}
for key, level in source["levels"].items():
    spaces = level["zones"] if key == "basement" else level["spaces"]
    data[key] = [
        {"code": s.get("code") or s.get("zone") or "",
         "name": s.get("label") or s.get("agent_label") or s.get("kind") or "Unlabelled area",
         "color": s.get("color") or s.get("marker_color") or "#777777",
         "polygon": s["polygon"]}
        for s in spaces if s.get("polygon")
    ]
start, end = "/* WALK_DATA_START */", "/* WALK_DATA_END */"
text = viewer.read_text(encoding="utf-8")
before, rest = text.split(start, 1)
_, after = rest.split(end, 1)
viewer.write_text(before + start + "\nconst WALK_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n" + end + after, encoding="utf-8", newline="\n")
print("Updated walkthrough boundaries for", len(data), "levels.")
