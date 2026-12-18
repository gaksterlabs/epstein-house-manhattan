# 0045 Plan-view floor materials in the 3D previews

Accepted 2026-12-18. Extends decisions 0014 to 0016.

Floor-covering snips are perspective photographs. Tiled or stretched onto a
floor, a snip keeps the camera's foreshortening and lighting, so the 3D preview
looks wrong. The owner asked for each room's colour and pattern to show in the
3D previews with correct perspective.

Represent each snip in use by a material: a seamless plan-view tile with a
real-world size. `house-plan/_floor-coverings/floor-materials.json` holds the
material definitions (pattern, colours, tile size) and maps each snip to its
material. `tools/floor_materials.py` renders the tiles to
`house-plan/_floor-coverings/materials/` and places them in plan metres. The 3D
renderer then supplies the perspective. Colours come from the snip; patterns
are procedural approximations of what the snip shows.

Map by snip, not by room. A room takes the material of the snip the editor
assigned to it, so a later reassignment in the editor carries into 3D with no
second edit. `spaces` in the catalogue holds per-room or per-area overrides.

Two cases keep the snip itself. Roof regions use aerial snips that are already
in plan view. The Study rug is a one-off design. A snip with no material entry
also shows as the editor draws it, so new snips appear in 3D before anyone
authors a material.

Coverings are display data. The builders add them when they write a preview,
as they add photo URLs. `scene.json`, its checksum and the frozen snapshots do
not change. Each report records the checksums of the two catalogue files. A
changed trace image hides a covering, as in the editor.

The editor, its saved assignments, the snip images and schema 1.2.0 are
unchanged. Materials are approximate visual references. They do not establish
finishes, tile sizes or laying directions.
