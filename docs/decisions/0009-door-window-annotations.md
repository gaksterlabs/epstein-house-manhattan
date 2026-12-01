# 0009: Parametric door and window markers

- Date: 2026-12-01
- Status: Accepted; annotation/export schema 1.1.0, unchanged SQLite schema version 1
- Extends: decision 0008

## Decision

Add `door` and `window` variants to the existing plan-object payload's `shape_type`. Keep the SQLite `furnishing` record kind and exported `furnishings` collection for compatibility with existing storage, IDs, revisions, evidence links and history. Camera, rectangle and polygon payloads retain their meanings and are not rewritten. Consumers of schema 1.1.0 must inspect `shape_type`; an opening has two endpoints rather than a polygon. No database-table migration is required.

An opening's ordered native-trace-pixel endpoints A and B are canonical. Their distance defines its width, and their direction defines rotation. Window rendering is a simple span with end marks. A door additionally stores `hinge_side` (`left` = A, `right` = B), `swing_side` (`in` or `out`) and `door_leaves` (1 or 2). All values remain owner estimates with the same reference-image checksum and optional supporting photographs as other annotations.

For A→B unit vector `(ux,uy)` in image coordinates, In opens toward `(uy,-ux)` and Out toward its negative. This is an explicit drawing convention, not an inference about which room is inside. Flipping hinge side leaves the opening fixed and changes which jamb is the single-leaf pivot. The quarter-circle arc radius equals the opening width. Paired equal leaves have hinges at both outer jambs, meet at the midpoint when closed, and use half-width radii. Hinge-side selection is disabled for the symmetric pair; swing-side selection still applies.

Render the closed opening, open leaves and swing arcs as unfilled dashed strokes. Compute paths from endpoint/door parameters at display time; do not store disconnected SVG paths or independently editable arc geometry. Endpoint resizing is constrained along the existing opening axis with the opposite jamb fixed. Numeric width changes expand/contract around the midpoint. Rotation moves the endpoints about their midpoint. Thus base width, swing geometry and rotation cannot drift apart.

## Consequences

These markers can anchor photographs taken through doorways without altering a source room polygon. They can be moved, named, linked to photos, saved, removed, restored and exported through the existing annotation controls. Validation rejects zero/too-short spans and invalid door options while retaining earlier annotation records exactly.

The symbols locate openings in two dimensions. They do not establish verified feet/metres, opening heights, wall thickness, historical door state or automatic 3D wall cut-outs/navigation. In particular, the example's printed dimensions are not imported as calibration. Subsequent reconstruction must retain the recorded evidence and uncertainty.
