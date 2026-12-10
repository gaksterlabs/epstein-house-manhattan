# Independent floor plan annotations

Version: 1.0.0. Application: 2.17.0. Updated: 2026-12-11.

Research graphics are floor-scoped objects with unique `MARK-` UUID identifiers
and persistence kind `markup`. They have no room, photograph, covering or
architectural membership. Coordinates are native trace pixels using the existing
frame hash and shared plan display transform. Negative and outside-image
coordinates are valid. A changed reference hash prevents saving stale graphics.

Supported shapes: arrow, text, callout, line, rectangle and ellipse (equal axes
produce a circle). Arrows/lines store two independent endpoints. Box shapes store
opposite unrotated corners and a rotation in degrees around the box centre.
Callouts additionally store an independent target point in the native frame.

The compact toolbar provides Select and each drawing type. Text uses click
placement; other types use a drag. Arrow/line body drags translate both endpoints;
endpoint drags change only that endpoint. Box bodies move; corner handles resize
while fixing the opposite corner, including when rotated. A handle rotates boxes;
the rotation field also rotates any selected type. Callout text body drags move
only the text box, its target handle moves only the target, and its leader moves
the whole callout. Double-click text/callout bodies to edit multiline text in the
properties textarea. Duplicate creates a fresh identifier and offset geometry.

Properties: RGB colour, stroke width, solid/dashed/dotted pattern, font size,
bold, optional text background, optional shape fill, opacity and filled/open/no
arrowhead. Shape-specific fields affect only applicable rendering. Line widths
and fonts scale with the plan. Last-used styles are remembered per browser;
project object styles remain authoritative. Research note and multiple free-text
EFTA references are optional properties, separate from displayed text.

The Annotations flag appears alongside existing display flags. Lock annotations
prevents edits independently of visibility; neither changes persisted objects.
The shared SVG content group hosts markups above all existing layers. While
annotation tools are active, exclusive pointer capture and keyboard routing
prevent selection or mutation of underlying research objects. Empty-space drags
pan the existing view without selecting rooms. Existing tools explicitly leave
annotation editing. A flooring/boundary gesture must finish or be cancelled
before entering annotation mode. Image pastes/drops in annotation mode cannot
change floor coverings. Escape cancels the active gesture/creation tool, then
deselects on a subsequent press when idle.

Arrow keys move annotations; Shift increases the step. Ctrl/Cmd+D duplicates;
Delete removes the selected annotation. Undo/redo uses a bounded current-floor
history for creation, editing, duplication and removal, including across saves.
Ctrl/Cmd+Z undoes; Ctrl/Cmd+Shift+Z or Ctrl/Cmd+Y redoes. Text fields retain native
text-edit shortcuts. Switching floors or reloading resets this in-memory history.

Save annotation and existing Save all use the same revision-checked transactions,
failure-retaining drafts, export and backups as camera/object annotations.
Reload saved explicitly refreshes the saved revision/baseline, retaining differing
local edits for inspection and retry after a conflict.
Ctrl/Cmd+S in annotation mode saves all drafts. Removal is staged until saved;
undoing a saved removal restores the object on the next save. Export version
1.7.0 adds `markups`; database version 4 extends the annotation kind constraint.
Upgrade backs up recognized existing databases before transactionally retaining
all existing payloads, identifiers, revisions and auxiliary tables. Old projects
start with an empty markup list and require no authored-data migration.

Acceptance: create text and an arrow; move the arrow tip; change its length and
colour; save; restart/reload; hide and reveal annotations. Markups retain geometry
and styling, while cameras, rooms, photographs, objects and coverings remain
unchanged. Automated validation covers persistence/migration/validation and real
Chromium input, including rotated and zoomed views, floor changes, and lock/undo.
