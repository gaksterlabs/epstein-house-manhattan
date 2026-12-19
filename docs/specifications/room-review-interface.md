# Room review interface contract

Version: 1.12.0. Updated: 2026-12-19.

**Draw closet** adds an explicit rectangular hollow fixture. Existing furnishing
rectangles expose **Footprint type**, allowing an undoable in-place conversion
to Closet / built-in cupboard and back with identity and evidence preserved.
Separate ordinary door markers remain editable on its perimeter. Closets use
Plan objects visibility and unlocked fixture manipulation. See [Closets](closets.md)
for annotation schema 1.8.0, reconstruction assumptions and verification.

**Footprint type** also classifies a generic or already typed furnishing
rectangle. Sort the dropdown alphabetically by its visible labels.
The [furnishing types](../room-annotation-editor.md#furnishing-footprint-types), including Mirror,
use the existing unlocked rectangle controls and **Plan objects** visibility.
Conversion preserves the geometry, ID, name and evidence. **On benchtop** is
retained when the target type supports it. Persist the selected value as
`shape_type` in annotation exports and reconstruction snapshots.

The chevron at the right edge of Floor context and the **P** workspace shortcut
toggle the complete reference panel. Desktop collapse removes its grid column;
small screens hide the stacked panel. Keep the toggle visible in both states,
with an action-specific accessible name, `aria-controls`, `aria-expanded` and
shortcut tooltip/reference. Hidden controls leave the tab order; move focus to
the toggle if it would otherwise be hidden. Remember the boolean preference in
browser local storage, defaulting to expanded if unavailable or invalid. Preserve
the selected reference, photo zoom, plan viewBox and all drafts. **P** follows
existing workspace, typing, modal and active-gesture shortcut guards.

**Page Up** and **Page Down** select the floor above and below in the floor
selector's order, wrapping at either end. Use the normal floor selection flow
and return focus to the plan. Pause these shortcuts in editable controls,
dialogs, active plan gestures and unfinished polygon drawings.

**Arch objects** displays `wall`, `wall_polygon`, `door`, `window` and `open_space` annotations.
**Plan objects** displays every other furnishing shape. Both start enabled.
Object selection/creation reveals its own category without changing the other.
The O shortcut operates on Plan objects. Hidden layers cannot intercept gestures.

**Plan object settings** supplies global wall fill/outline colour and overall
opacity (0–100%), a labelled percentage and reset. Persist validated values in
browser local storage with safe defaults if storage is disabled or malformed.
Render existing walls and new drawing previews with the same style; preserve
wall-first stacking. This changes no authored geometry or annotation revisions.

For a current editable `polygon`, expose **Convert to wall**. This changes
the draft's type to `wall_polygon`, clears `on_benchtop` and reveals
**Arch objects**. Preserve the ordered vertices, identity, name and evidence.
**Convert to furnishing polygon** reverses the classification.
Conversion uses the existing undo, save and revision history.

Wall, door and window pointer movement/resizing requires Ctrl throughout the
gesture immediately after creation, including unsaved and existing objects.
Unmodified pointer-down selects the object and allows the ordinary plan pan
handler to operate, without adding undo entries. Releasing Ctrl cancels the
gesture and restores its original geometry. Other furnishing shapes remain
unlocked. Explicit keyboard/numeric controls and deletion keep their behavior.

Alt plus physical `KeyboardEvent.code` Numpad 7/8/9, 4/6, 1/2/3 aligns the selected
orientable object NW/N/NE, W/E, SW/S/SE in screen coordinates. Subtract view
rotation before updating native geometry; never use top-row digit `key` values
or infer alignment from Num Lock navigation names. Preserve centres, lengths,
angles, metadata and undo/save semantics. Camera headings and fixture/furniture
local tops follow the direction; architectural spans use first→second vertex.
Polygon orientation uses its first edge as local right. Research graphics use
their independent lock and undo history, preserving callout anchors; line/arrow
start→end points follow the direction. Ignore typing, extra modifiers, repeat,
active drawings/gestures, busy saves, hidden selections, stale frames and other
floors. Numpad 5 has no action. Existing shortcuts and boundary gestures remain.
Decision: [0027](../decisions/0027-plan-object-editing-controls.md).

With **Show draggable vertices** enabled for a selected physical space,
Ctrl+primary-click or Cmd+primary-click within eight screen pixels of its
boundary inserts a vertex projected onto the closest segment. Search all rings
of Polygon/MultiPolygon geometry, including holes and closing segments, in
screen coordinates so hit tolerance survives zoom and plan rotation. Insert in
perimeter order, retain ring closure and suppress duplicates near existing
vertices. Update the outline, draggable handles and GeoJSON immediately without
panning, reselecting the space or saving. The new point uses the existing vertex
drag and authored-correction save/regeneration workflow. Unmodified clicks,
disabled vertex editing and logical groups do not insert points. Existing
drawing tools retain gesture priority. Inline help explains the modifier and save
step. Browser checks cover insertion, projection, ring preservation, drag,
modifier/gating behavior, zoom and rotation without writing authored corrections.

The separate [Independent floor plan annotations contract](plan-markups.md)
specifies the research-graphics toolbar, properties disclosure and independent
Annotations display/lock controls. It reuses this workspace's plan transforms
and save pipeline without changing camera or architectural-object editing.

The supplied photo-editor and thumbnail mockups specify a compact review workspace that reduces page scrolling. Routine help moves out of the primary flow; action buttons use icons, including combined icons where needed. Hover labels and accessible names identify every action.

The **Thumbnail size** range control appears in Thumbnails and Remaining photos.
It adjusts the target tile width from 100 to 600 px in 25 px steps (default 125),
reflowing both grids immediately without recreating photos or changing selections,
filters, queues, drafts or plan coordinates. Tiles fit the available pane width,
including narrow screens. Image areas scale at 4:3 with `object-fit: contain` so
the complete source image remains visible. Both grids load the original sources.
The shared preference persists in browser local storage; unavailable storage or
invalid saved values fall back safely to the default. Native keyboard range input
and a labelled pixel readout are available. The control hides in photo/Object Index
views. This is an additive change for the next minor application release.

**Reassign room** is a disclosure beneath the selected photograph. Its floor
defaults to the photo's candidate floor, falling back to the current reference
plan. Destinations list logical rooms and unlettered physical spaces, including
saved room names. Reassign replaces room/collection associations and updates
galleries, collection indexes, room photo IDs and remaining counts immediately.
It retains the open image, plan view, camera/object drafts, source identity,
sign observations, camera estimates and object links. Reassign & next follows
the captured photo queue even after the moved image leaves its source gallery.

`/api/photo-assignments/save` and `/undo` use the existing loopback origin/token
checks, catalogue image validation, destination validation and expected revisions.
Only success changes the client catalogue; failures retain destination choices.
Reload saved assignment refreshes assignment data without resetting annotation
drafts. Concurrent mutation controls are disabled while saving. A revisioned
undo stack and history are stored alongside existing authored photo overrides;
undo restores the exact previous override or original imported associations.
Existing overrides need no migration. Regeneration applies the same overrides;
exported room artifacts are regenerated separately from the live editor view.

**Remaining photos** is an optional passive plan overlay and a fourth reference
view. Clicking the floor's remaining count opens this view and enables the
overlay. Group review lists partition unique catalogue image IDs; room/collection
associations select matching physical shapes for badges. A group-level badge can
repeat across physical components and never asserts a camera location. General
references, missing room shapes and missing source images remain reviewable in
the list. Floor totals use `candidate_floor`, exclude irrelevant photos and count
only those without live camera data on any floor; drafts override saved records,
including removal/undo. Object photo links and gallery filters do not affect it.
The **Outside floor counts** scope lists remaining photos whose candidate floor
is absent or not in the current floor catalogue. **Marked irrelevant** lists all
project exclusions, including those with saved cameras. Opening a thumbnail uses
the displayed group's photo queue. Turning off the overlay changes no authored
data; badges cannot intercept plan gestures.

Photo relevance saves independently via `/api/editor/photo-relevance`, with
image-ID validation and expected-revision conflict checks. Only a successful
response updates the UI/counts. Repeated clicks during a request are ignored;
failure retains the previous value and reports the error. Mark relevant reverses
the exclusion without altering source images, cameras or object links. Annotation
export schema 1.8.0 / SQLite schema 4 preserve relevance in exports/backups;
upgrades back up older databases and retain annotation history.

Plan view controls include left/right rotation in 15-degree steps, an exact clockwise angle in degrees and reset to 0 degrees. One shared SVG layer rotates the source image and every overlay, including cameras, object footprints, room labels, coverings, boundaries, handles and orientation markers. Rotation retains the viewed source centre and zoom; Fit encloses the rotated plan and orientation margins. Pan and wheel zoom operate in display coordinates, while placement/drawing/dragging map pointer positions back into the original source frame. W/A/S/D nudges follow screen directions. Object Index navigation centres rotated footprints. The angle persists across floor and reference-view switches in the current page and resets on reload. Rotation changes no authored geometry, camera headings, database revisions or frame hashes. Orientation text describes the plan at 0 degrees. The layout browser suite verifies rotated drawing, saving, dragging, nudging, undo, Object Index focus, fit, pan, pointer-anchored zoom and reset.

An optional floor `editor_image` replaces only the displayed plan background and
its full-size source link. The bitmap must already be registered to the original
trace rectangle. Load it with the same asynchronous floor-switch guard and
visibility gating as other references. Continue using `trace_image`, its hash,
dimensions and transforms for saved coordinates, boundary reviews, coverings and
extraction. Floors without the override retain their trace background. F5 uses
the clockwise-rotated, registered EFTA00025135 scan in this way.

Optional `editor_layers` in current floor configuration supply named alternative
display images registered to the same trace rectangle. The API reads these
without regenerating extracts; this display metadata is excluded from frame
checksums. Show **Plan layer** only on floors with alternatives. The default is
**Current plan** (`editor_image` or trace fallback); remember the choice per floor
within the current page. Switching changes only the bitmap, its source link and
reference note, using the existing asynchronous load guard. It preserves plan
pan/zoom/rotation, room selection, drafts and all saved coordinates. Provide a
**Full drawing** link when the uncropped source is supplied. CELLAR's labelled
alternative has an always-visible approximation notice while selected; its
schematic differences do not authorize retracing or moving authored geometry.

Correction Reviewer/Review note and boundary Reviewer/Evidence reference/Note fields are labelled required and expose the HTML `required` attribute. Before a correction, boundary addition or assignment request, reject trimmed-empty values, mark every missing field with `aria-invalid="true"` and a red border/background, reveal and focus the first missing field, and show an explanatory message. Clear each invalid highlight as its value is completed. Correction save success/failure messages also appear locally beside its save controls. Optional room assignments and unrelated annotation notes remain optional. Server validation remains authoritative.

The **Object on this plan** dropdown lists objects on the current floor alphabetically by their current names, ignoring case and sorting numbers naturally. Renaming an object updates the order and keeps it selected.

Clicking an existing object's shape or using the object picker selects it while retaining the current reference view. When Object Index opens, highlight and scroll to the selected object if it belongs in the table. When the table is open, follow selection immediately. Clear the search only when it hides a row for the selected object. Retain sorting and drafts. The photo-view button opens the editor, and drawing a new object opens its controls. Table selection persists through rerenders and view switches.

- Above 900 px, the plan occupies the left pane and reference views share the right pane. Both fit the available viewport height; the gallery and overflow controls scroll internally. Smaller windows stack the panes without horizontal overflow.
- A persistent switch chooses Photo and annotations, Thumbnails, Object Index or Remaining photos, in that order. Exactly one reference view is displayed. Selecting a thumbnail automatically opens the large photo; selecting an object on the plan retains the current view, while drawing an object opens its annotation controls.
- **R** and **Shift+R** activate the next and previous reference-view buttons, wrapping at either end. Both shortcuts appear in the keyboard help and follow the workspace, typing, modal and active-gesture guards.
- Within the main photo viewport, an unmodified vertical mouse wheel adjusts the Photo zoom slider by one step per event. Wheel up increases zoom and wheel down decreases it, within the slider limits. The viewport keeps the same image point under the cursor as far as the scroll bounds allow.
- Switching views preserves the selected photo/object, unsaved drafts, drawing mode, photo queue, photo zoom/pan, gallery scroll and plan viewBox. It does not save, discard or recreate annotations. Close explicitly clears the active selection and returns to thumbnails.
- Room names, authored boundary controls, floor coverings, optional extracts/collection details and reference links sit below the plan. Routine guidance lives in a collapsed disclosure. Save status, errors, conflicts and loading failures remain available.
- Save, save-and-next, undo, remove and save-all keep their existing behavior and order below photo navigation. Save-all displays the pending count. Existing storage contracts, source files and geometry are unaffected.
- The selected photo fills the available editor height above the controls. When there is room, the object name and duplicate action share the photo navigation row, footprint controls share the save row, and the object ID sits beside the supporting-photo controls. Controls wrap as the pane narrows. Object notes start at about 63 px high beside the reference preview.

Object Index lists live plan objects from every floor, independent of plan visibility, room, floor and photo-collection filters. The table excludes the shapes controlled by **Arch objects** (walls, polygon walls, doors, windows and open-space markers). Local drafts override saved records by stable annotation ID, including when a draft changes an object's shape type. Deleted or undone objects are excluded, and duplicate names remain separate. The default order is object name ascending, with natural numeric and case-insensitive text comparison. Floor, Object Name, Room It Is In and Object Notes headings are keyboard-accessible buttons that toggle ascending/descending sort and expose `aria-sort`. Floors sort from cellar upwards. Object Notes displays the object's current notes verbatim, including unsaved edits, with preserved line breaks and word wrapping. Long unbroken text wraps within the cell, and missing notes display blank. Go to is an action column. Search matches names, floors, room descriptions and notes without case sensitivity. Sort/search choices and index scroll survive view switches. Empty results have an explicit message.

Room descriptions derive from the arithmetic centre of the object's footprint points in physical-space Polygon/MultiPolygon geometry, excluding holes and including polygon edges. Show the logical room ID (physical-space ID when unassigned) and effective authored room name. If more than one space contains the centre, list distinct room descriptions. Unmapped centres and stale image frames have explicit unresolved descriptions. These estimates do not alter annotation or room data.

Go to switches floors if necessary, selects the first containing physical space and opens Photo and annotations with the object selected. It shows the first linked photo present in the catalogue or clears the photo selection if no linked photo is available. Current-frame footprints are centred with context padding; stale footprints are not used to zoom or infer a room. Existing drafts remain in memory. No save or storage migration occurs.

The editor also shows a permanent, copyable `Object_####` ID and one reference-image preview beside Object notes. Object Index adds Object ID as a searchable/sortable column and a reference thumbnail; clicking the thumbnail opens the original image in a modal. The ID sequence, migration, object-scoped clipboard handling, normal annotation-save behavior and image backup/export are defined in [the object-reference contract](object-references.md). Opening the upgraded server performs the documented storage migration; switching reference views still does not save or migrate data.

Immediately after the Object ID field, an accessible **Open linked photo** image button loads the selected object's first `photo_ids` entry present in the photo catalogue, sharing the lookup used by Object Index. Use current draft links. Switch to the photo pane while retaining furnishing selection, unsaved edits, the current floor/space and plan viewBox. Disable the button without a selected object or available photograph. Clicking this button does not save annotations.

Object Index also has a searchable/sortable **EFTA** column derived from each object's current `photo_ids`, including unsaved edits. Extract each linked EFTA document number, remove the `EFTA` prefix, leading zeros and image suffix, deduplicate documents and list them in numeric order separated by semicolons. For example, `EFTA00000014-000` displays as `14`. Missing/non-EFTA links contribute no number; show a dash when none remain. Search accepts shortened numbers and original photo IDs. Formatting never modifies stored links.

The object editor accepts an optional **Auction Ref**, stored as `data.auction_ref` on furnishing records. It is single-line text of up to 100 characters, such as `#millea-select-1340`. Saving trims surrounding whitespace and omits the property when blank. Object Index shows the current draft or saved value in a searchable, sortable **Auction Ref** column. Existing records without the property display a blank cell. Furnishing outlines and selection handles turn green when the object has both a reference image and an auction reference. Rectangular and polygonal footprints also get translucent green shading. The existing object save, undo, history and JSON export flows carry this field.

Plan objects in the furnishings layer without a reference thumbnail (`data.reference_image_id`) have orange outlines, selection handles and translucent orange shading. The editor uses the current draft, so attaching, removing or undoing a reference image updates the plan immediately. Linked photographs are tracked separately. Walls, doors, windows and open-space markers continue to use their own plan styling.

Validation: `node tests\review-layout-browser.cjs` checks viewport containment at 1540 × 1150, 1216 × 944 and 1024 × 768, internal gallery scrolling, view/state preservation, empty results, accessible icons and compact-screen overflow. It also checks index search/sorting, duplicate names, cross-floor navigation, linked/unlinked photos, draft retention, permanent IDs, clipboard image import, upload/replacement/removal/undo, fixed previews, thumbnails/enlargement, backup export and restart. `node --test tests\object-index.test.cjs` covers saved/draft merging, deletion, geometric room lookup, natural sorting, EFTA formatting/search/sort and navigation. Existing annotation and floor-covering browser suites cover authoring and persistence.


Subcellar uses a separate cropped M-101 native pixel frame. Its M-100 piping
comparison changes only the background, preserving camera/object coordinates,
boundaries and trace hashes. `building_orientation_status: "unresolved"` in the
floor configuration can suppress compass/street labels when orientation is not
known. Subcellar now uses `building_orientation_status: "landmark_aligned"` and
`display_rotation_clockwise_deg: 90`, based only on F1 ground-floor landmarks.
The shared display transform preserves the native frame and all saved geometry;
rotation input/reset are relative to the aligned default. Compass/cardinal and
East 71st Street labels use the aligned rectangle. Other floors retain their
current orientation convention. See the [display-orientation decision](../decisions/0028-floor-display-orientation.md).
Its first owner-drawn region is `SUBCELLAR-ADDED-01`. Existing Subcellar collections and
service-stair links retain their IDs; the catalogue contains no duplicate
unplanned Subcellar level. See [source details](../room-subcellar-report.md).
