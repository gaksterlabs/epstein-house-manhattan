# 0010: Rectangular internal wall annotations

- Date: 2026-12-02
- Status: Accepted; annotation/export schema 1.2.0, unchanged SQLite schema version 1
- Extends: decisions 0008 and 0009

## Decision

Add `wall` to the existing plan-object `shape_type` variants. A wall is an explicitly classified rectangular footprint with four ordered, unclosed vertices in native trace pixels. Reuse rectangle drawing, movement, rotation and constrained corner resizing, including server validation of perpendicular corners. Default names use `Wall_01`, etc.; classification remains independent of the editable name and is shown in the editor.

Keep the SQLite `furnishing` record kind and exported `furnishings` collection, preserving IDs, revisions, photo links, confidence, notes, recoverable deletion and history. No database migration or rewrite of existing camera, rectangle, polygon, door or window records is required. Export schema 1.2.0 identifies the additional variant; consumers must recognize `wall` before interpreting wall records.

Render walls with a dark grey `#3f3f3f` outline and medium grey `#808080` fill at 40% opacity. Use the same colours in the drawing preview. Draw walls before other objects regardless of creation or database order, so door/window strokes and hit targets remain above them.

## Consequences

Owners can annotate internal structures separately from furnishings and position opening markers over them. Wall geometry remains an estimate with the existing reference-image checksum and evidence links. This does not change source room boundaries, establish metric thickness/height, cut door openings, or generate 3D wall meshes.
