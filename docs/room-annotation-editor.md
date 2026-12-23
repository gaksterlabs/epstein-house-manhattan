# Visual camera and furnishing editor

**Arch objects** controls visibility of walls, doors, windows and open spaces.
**Plan objects** controls furniture rectangles/polygons and toilet/sink/bidet/stair
symbols. Each layer can be shown independently; selecting or drawing an object
reveals only its own layer. The **O** shortcut toggles Plan objects.

Open **Plan object settings** (gear at the plan's top right) for wall fill and outline
colours and overall opacity (0–100%). Changes apply immediately to all walls and
drawing previews on every floor and persist in this browser. Reset restores grey
fill/outline and 40% opacity. These viewing preferences create no annotation
drafts or database revisions; labels and selected handles stay readable.

Walls, doors and windows are locked immediately after their initial drawing,
including unsaved placements and existing records. Click to select; drag without
Ctrl to pan. Hold **Ctrl throughout the drag** to move a body or resize a handle.
Releasing Ctrl cancels the drag. Furniture/fixtures stay freely movable.
The lock protects pointer gestures; arrow rotation, W/A/S/D nudges, alignment,
numeric opening widths and other explicit editor controls remain available.

Focus the plan and use **Alt+Numpad 7/8/9** for **NW/N/NE**, **4/6** for **W/E**,
or **1/2/3** for **SW/S/SE**. Directions follow the screen, including a rotated
view, rather than the true-north compass. Cameras aim toward the direction;
wall spans and door/window A→B spans follow it; furniture/fixtures point their
local top toward it (polygon top is perpendicular to its first edge). Research
arrows/lines follow their start→end direction; other research graphics orient
their local top, retaining callout target anchors and their separate lock/history.
The action preserves position, size, IDs and evidence, creating an undoable draft
to save normally. Num Lock may be on or off. Top-row numbers keep their toolbar
shortcuts, and Numpad 5 has no alignment action. Text fields, active drawings,
drags, hidden/stale selections and save operations do not accept alignment.

Open a photo and expand **Reassign room** to move its reference to another room.
The picker starts on its assigned floor and includes saved room names.
**Reassign room** (save/link icon) saves immediately; **Reassign & next** advances
through the current photo queue. Change **Floor** for another level, or use
**Undo room reassignment** to restore the previous assignment. Camera/object
drafts and original images are preserved. See the [reassignment workflow](room-extraction.md#reassigning-a-photograph-to-another-room-or-floor)
for persistence, conflict recovery and exported artifacts.

The room review page supports owner estimates directly on a reference plan. Annotation/export schema **1.11.0** uses a local SQLite database through the existing Python server. This supplements the shared-space catalogue without changing original room IDs, source boundaries or photographs. SQLite schema 5 adds 3D building issues alongside the plan annotation tools. Automatic upgrades back up schema-1 through schema-4 databases and preserve existing annotation/history rows and revision numbers. Polygon walls and typed furnishings use the existing SQLite layout.

Use the **Annotations** toolbar for arrows, multiline text, callouts, lines,
rectangles and ellipses. Select enables body, endpoint, resize and rotation
handles; double-click text/callouts to edit. Properties include styling, optional
research notes and multiple EFTA references. The Annotations display flag and
Lock annotations operate independently. Save annotation or Save all annotations
persists graphics through the same revision/backup system. See the
[independent annotation contract](specifications/plan-markups.md) for controls
and current-floor undo/redo behaviour.

Enable **Remaining photos** above the plan or click the count beside **Fit plan**
to see room highlights/count badges and a review list grouped by room or photo
collection. Each photo appears once in the list; a room badge repeats across its
physical components. Counts describe photo associations, not camera locations.
General/unmapped floor references appear in the list even without a badge.
**Outside floor counts · remaining** covers shared stairs, connections and other
photos without one known floor; **Marked irrelevant · all floors** provides a
recovery list. Gallery filters do not affect these lists. Opening a thumbnail
starts a photo queue for the current review group.

**Mark irrelevant** saves immediately and excludes the photo from remaining
counts without changing its source image, camera or object links. **Mark relevant**
reverses the exclusion; a photo with an existing camera stays positioned. Flags
survive restart and travel in JSON exports and database backups. Failed or
conflicting saves retain the previous relevance and show an error. Counts use
live camera drafts on any floor, including placement, removal and undo; object
photo links alone do not position a camera.

Each saved plan object has a permanent **Object ID** such as `Object_0042`, with a **Copy ID** button above its notes. Existing objects receive IDs when the upgraded server starts; new drawings receive one on their first successful save. Renaming, deletion or history restoration retains the same ID; deleted numbers are never recycled and duplicates receive a new number. Use the public ID for documentation and search/sort it in Object Index. Internal `OBJ-…` keys remain intact for existing reconstruction/configuration links.

Click the **Open linked photo** image button immediately after **Object ID** to load the selected object's first available supporting photograph in the photo pane. It uses the same linked-photo selection as Object Index's Open/Go to action. The object stays selected, its unsaved notes remain intact and the plan stays in place. The button is disabled when no linked photograph is available; unsaved link changes are included.

To attach a screenshot, copy it, select the object, and click the empty reference preview. Confirm the browser's clipboard prompt if it appears. To add or replace the image with the keyboard, focus the paste field or **Object notes** and press **Ctrl+V** (**Cmd+V** on Mac). Text pastes normally in Object notes. The clipboard accepts still PNG, JPEG and WebP images up to 16 MiB. The trash icon clears the reference and Undo restores the previous draft. Click **Save annotation** or **Save all annotations** to keep the change. Click a populated preview or its Object Index thumbnail for the larger view. Floor-covering paste requires focus on the plan or its covering controls.

Save existing drafts, restart the review server and refresh the page after upgrading. SQLite backups contain original/thumbnail images, the ID registry and all annotation history. JSON exports embed current and historical reference originals with their hashes. See [the identity/image contract](specifications/object-references.md) for migration and storage details.

## Start

**ROOF** is a separate selectable plan from EFTA00258227, cropped and rotated
clockwise with no predefined regions. Run `.venv\Scripts\python tools\rooms.py
extract --floor roof` to refresh the catalogue, refresh the editor and select
ROOF (or open `?floor=roof`). Use **Base boundaries and room assignments** to draw
regions; saving regenerates their extracts for selection and naming. Its
independent 1340 x 2260 pixel frame has no verified metric scale, elevation or
building registration. Existing Roof collections and stair links retain their
identifiers. See the [reference and rebuild details](room-roof-report.md).

**Subcellar (SUBCELLAR)** is a separate editable level with the M-101 mechanical
plan from EFTA01223698 and an approximately aligned M-100 piping comparison from
EFTA01223697. Its native 1490 x 810 saved frame is displayed 90 degrees clockwise,
with East 71st Street at the bottom, using the service-stair/elevator core on
**F1 (ground floor)** as the orientation reference. Cardinal/compass and street
markers are shown. Metric scale, alignment and elevation remain unresolved.
Existing photos and Cellar service-stair links are retained. Draw regions using
**Base boundaries and room assignments**; no rooms are predefined. Run
`.venv\Scripts\python tools\rooms.py extract --floor subcellar`, then open
[the Subcellar review](http://127.0.0.1:8765/?floor=subcellar&collection=SUBCELLAR-REFERENCES).
See [source, rebuild and test details](room-subcellar-report.md) and the
[Estate Manual floor terminology](estate-manual-levels.md), which supports
B2/Subcellar and B1/Cellar while identifying Zone 7 as Roof.

**Seventh floor (F7)** is available as a new reference with no predefined regions.
Run `.venv\Scripts\python tools\rooms.py extract --floor floor7` once to refresh
the floor catalogue, then refresh the page and select F7 (or open `?floor=floor7`).
Under **Base boundaries and room assignments**, draw a physical region, save it
with the required reviewer/evidence/notes, and regenerate to select and name it.
The cropped EFTA00258226 image defines an independent 860 x 1260 pixel frame.
It has no verified metric scale, elevation or inter-floor registration. See the
[reference and rebuild details](room-floor7-report.md).

F1 uses the restored A-102 plan from
`docs/_other-floorplans/F1--EFTA00171107-652.pdf`, with its previous registration
in the existing 1344 x 2400 trace frame. The alternate EFTA00304514 background
was withdrawn because it did not align satisfactorily. Saved coordinates,
boundaries and coverings are preserved. Refresh the review page to load the
restored image. Rebuild with
`.venv\Scripts\python tools\prepare_floor1_reference.py` after installing
`requirements-contact-sheet.txt`. Source/frame hashes and
the replayable matrix are in
`house-plan/_spatial-reference/floor1-editor-reference.json`.

CELLAR uses the native EFTA00025137 PDF image as a registered editor background in the existing 1400 x 2450 trace frame. Rotation matches the existing display; building orientation, scale and elevation remain unresolved. Saved coordinates, boundaries, coverings and frame hashes are unchanged; local scan distortion remains and registration is provisional. Save drafts, restart the review server and refresh to load it. Rebuild from the local `docs/_other-floorplans/Cellar--EFTA00025137.pdf` with `.venv\Scripts\python tools\prepare_cellar_reference.py` after installing `requirements-contact-sheet.txt`. Source/frame hashes and the replayable homography are in `house-plan/_spatial-reference/cellar-editor-reference.json`.

F4 uses the native EFTA00025134 PDF image, rotated 90 degrees clockwise and
registered into the unchanged 1344 x 2400 trace frame. The full-size source link
opens the registered PNG; saved coordinates, boundaries, coverings and frame
hashes remain unchanged. Local scan distortion remains and the fit is provisional.
Source/frame hashes and the replayable matrix are in
`house-plan/_spatial-reference/floor4-editor-reference.json`. Rebuild from the local
`docs/_other-floorplans/F4--EFTA00025134.pdf` with
`.venv\Scripts\python tools\prepare_floor4_reference.py`. Save drafts, restart
the review server and refresh to load the replacement.

F3 uses the native EFTA00025132 PDF image, rotated 90 degrees clockwise and
registered into the unchanged 1344 x 2400 trace frame. Its full-size source link
opens the registered PNG; saved coordinates, boundaries, coverings and frame
hashes remain unchanged. The fit is provisional and retains local scan distortion.
Source/frame hashes and the replayable matrix are in
`house-plan/_spatial-reference/floor3-editor-reference.json`. Rebuild from the local
`docs/_other-floorplans/F3--EFTA00025132.pdf` with
`.venv\Scripts\python tools\prepare_floor3_reference.py`. Save drafts, restart
the review server and refresh to load the replacement.

F6 uses the native EFTA00025136 PDF image, rotated 90 degrees clockwise and
registered into its existing 1344 x 2400 trace frame. The full-size source link
opens the registered PNG. Saved objects, cameras, boundaries, coverings and frame
hashes remain unchanged. The fit is provisional and preserves existing source
distortions; it does not establish surveyed geometry. Source/frame hashes and the
replayable matrix are in `house-plan/_spatial-reference/floor6-editor-reference.json`.
Rebuild from the local PDF with `.venv\Scripts\python tools\prepare_floor6_reference.py`.
Save drafts, restart the review server and refresh to load the replacement.

F2 uses the native EFTA00025133 PDF image, rotated 90 degrees clockwise and
registered into the unchanged 1344 x 2400 trace frame. Its full-size source link
opens the registered PNG. Registration remains provisional; saved overlays and
frame hashes are unchanged. See `floor2-editor-reference.json` under
`house-plan/_spatial-reference/` and rebuild with
`.venv\Scripts\python tools\prepare_floor2_reference.py` from the local PDF.
Save drafts, restart the review server and refresh to load the replacement.

F5 uses the supplied revised drawing registered to the 1344 × 2400 plan frame.
The full-size source link opens `floor5_editor_base_v2.png`. Extraction and validation
use the original `floor5_trace_check.jpg`, which defines the frame for saved
objects, cameras, boundaries and floor coverings. Rebuild the display layer
from the included `floor5_editor_source.jpg` with
`.venv\Scripts\python tools\prepare_floor5_reference.py`, then refresh the page.

To add a missed physical area or assign an unlabelled component to U or another room group, use **Base boundaries and room assignments** below the plan. See [base-boundary authoring and preservation](base-boundaries.md). These operations retain existing space IDs and annotation coordinates.

Use the existing room environment and extracted catalogue:

```cmd
.venv\Scripts\python tools\rooms.py review --port 8766
```

Stop an older review process on that port before starting the updated server, or choose another unused port. Open its printed loopback URL. Python already supplies SQLite; no PostgreSQL service or additional package is required. If reference extracts are absent, run `tools\rooms.py extract --all` first as described in [room extraction](room-extraction.md).

## Closets / built-in cupboards

Use **Draw closet** and drag opposite corners of its complete rectangular outer
footprint. Keep its doors as separate door markers across the closed opening
positions on its perimeter, with the appropriate hinges, swing and leaves.
Link photos showing inside; notes can describe shelves and uncertainty without
needing special classification wording.

To convert an existing furnishing rectangle, select it, open **Photo and
annotations** if needed, and choose **Footprint
type → Closet / built-in cupboard**, then save. Name, identity, geometry and all
evidence remain attached. You can undo the draft, convert back or restore saved
history. Closets use **Plan objects** visibility and the normal unlocked
rectangle move/resize/rotate controls. Polygon/wall/door objects do not expose
this conversion control.

Save current drafts, restart the review server and refresh the page after
upgrading. Rebuild the building preview to render typed closets as hollow shells
with candidate door cuts and illustrative open leaves. Shell height/panels and
door pose remain estimates; ambiguous door associations need review. See the
[closet contract](specifications/closets.md) for scope and checks.

## Photograph curation

Immediately left of **Fit plan**, **N photos without camera position** counts unique photos assigned to the selected floor by the catalogue's `candidate_floor` field. It covers the whole floor, including photos outside the selected room or gallery filter. A camera position on any floor counts as placed. Unsaved placements and undo update the count immediately, as do saving, removal and history restore. Save drafts before refreshing the page.

Use **Photo and annotations**, **Thumbnails**, **Object Index** and **Remaining photos** at the top of the right pane to switch views. Clicking a thumbnail opens the editor. Selecting an existing plan object or using the object picker retains the current view. **Go to** in Object Index jumps to the object on the plan and opens **Photo and annotations**. Object Index highlights and scrolls to the selected object when opened, or immediately if already visible. Switching via the view buttons retains selection, photo zoom/pan, gallery scroll, drawing mode, queue and unsaved drafts. The plan stays in place. **Close editor** (×) clears the active selection and returns to thumbnails. View switching replaces the former Collapse/Expand action and does not save edits.

**Room Labels**, beside the display flags, overlays large white letters with black outlines inside each identified physical room area. Repeated/disconnected components each receive a label; owner room assignments are used, including newly identified U areas. Unassigned spaces stay unlabelled. The toggle is independent of boundary visibility/opacity and remembers its setting in this browser. Letters scale with the plan, fit smaller rooms, and leave plan selection and annotation gestures available.

For plans using the shared building orientation convention, the **Floor context** reminder places **East 71st Street at the bottom at 0° view rotation**. Subcellar uses a 90-degree clockwise display orientation established from F1 service-stair/elevator landmarks; its compass/cardinal and street labels follow that aligned view. Its native coordinate frame stays unchanged. An orientation layer around the base image shows rear/top NE 030°, right SE 120°, front/bottom SW 210°, left NW 300° and a north arrow pointing 30° left of plan-up. Directions and approximate bearings come from `house-plan/_spatial-reference/building.json`. The layer follows plan zoom/pan, and **Fit plan** includes its labels. It leaves the source image and all annotation coordinates unchanged and does not intercept clicks. Floors with unresolved building registration retain their source-alignment notice; these labels express the shared building orientation convention rather than verified registration.

Use the plan **Rotate left/right** buttons for 15° steps, or enter an exact clockwise angle in **Rotation**, to align the plan with the direction you are looking in a photograph. **Reset plan rotation** returns to 0°. The floorplan, objects, cameras, boundaries, coverings and orientation labels rotate together. **Fit plan** fits the rotated view; drawing, dragging and W/A/S/D nudges work in that view. Saved positions and camera headings stay in the original source frame. The angle stays when switching floors or reference views and resets when you reload the page.

The header keeps floor, room and photo collection selection together. Routine catalogue status is hidden after loading; errors and operational feedback remain visible. Above the plan, compact icon buttons provide fit/zoom and drawing tools. Action buttons throughout the workspace have hover labels and accessible names; save-and-next combines a disk and arrow, and save-all shows a pending-count badge. **Viewing aid**, visibility and opacity remain above the canvas. Room naming, base boundaries and coverings are below the plan. **Room extracts and collection details** exposes geometry correction, provenance and collection context; **Help and reference notes** holds routine guidance. Controls wrap on smaller screens.

Above 900 px viewport width, both panes fill the available window height without page scrolling. The gallery scrolls independently, and the photo uses the height left by its controls. Opening notes/history borrows photo space; additional controls can scroll within their pane. The full image fits at 100% with its aspect ratio preserved; larger zoom levels scroll inside the photo area. Smaller screens use stacked panels and a photo area sized to the window. See the [interface contract](specifications/room-review-interface.md).

1. Select a room or photo collection, then click a photograph or its **Place camera** button in the gallery. The enlarged original appears beside the floor context. Its initial zoom fits the whole image. Point at a detail and scroll up or down without modifier keys to zoom around it. You can also use the **Photo zoom** slider or choose **Open original**.
2. Click **Place camera** above the plan, then click where you believe the photographer stood. Any plan location is allowed, independently of the selected room outline. The cone has no fill.
3. Click toward a landmark to aim, or focus the plan and rotate with the keyboard. The marker's origin can be dragged. The cone's opening and display length are independently adjustable; opening is explicitly an illustrative field-of-view estimate.
4. Click **Save annotation**, or **Save & next photo** to continue through the gallery queue captured when you selected the photo. Changing the plan or room keeps that queue; selecting a new photo from a different gallery starts its queue. **Previous photo** and **Next photo / skip**, beside **Open original**, move through that same queue while retaining unsaved drafts without saving them. Previous is disabled at the first photo; Next is disabled at the last. Saved placements are marked in the gallery.

The selected photo remains open when you change the reference level. Use this for photographs taken from a corridor, another room or an inter-floor vantage point. Changing the plan does not move an existing marker; **Place camera** explicitly places/replaces it on that plan. **View placement level** returns to the saved/draft level. A photo can be linked in the URL with `?floor=floor1&photo=EFTA00000014-000`.

The photo queue count sits beside the photo navigation buttons. **Save annotation**, **Save & next photo**, **Undo edit**, **Remove saved annotation** and **Save all annotations** are directly below that row, above the camera/object fields, in that order. Both rows wrap on smaller screens; save controls also remain available when drawing without a selected photo.

The optional **Camera space** field is a manual identification. Its default remains unresolved even when the point overlaps a room polygon. Source folder, camera-containing space and visible rooms are distinct. A point does not assign a metric camera height or solve photographic focal length/perspective. Subcellar and Roof cameras can use their independent plan frames; camera height and inter-floor placement remain unresolved.

| Plan control | Action |
|---|---|
| Left / right arrow | Rotate the active camera or furnishing by 5° |
| Shift + left / right | Camera: narrow/widen the view cone by 5° (15°–150°); plan objects: rotate by 1° |
| Shift + up / down | Camera: lengthen/shorten the display cone by 20 native pixels (20–1,000 px) |
| W / A / S / D | Nudge by 2 native pixels |
| Shift + W / A / S / D | Nudge by 10 native pixels |
| Enter | Finish a polygon; otherwise save the active annotation, advancing to the next photo for cameras |
| Escape | Cancel the current drawing/gesture |
| Delete | Remove the selected saved annotation on the displayed floor; recover it through saved history |
| Undo edit | Restore an unsaved edit; saved history is separate |
| Pan / select room | Temporarily pass clicks through annotations to the existing plan controls |

Movement, rotation, Enter, Escape and Delete use plan focus. Toolbar shortcuts also work from buttons in the floor-context or reference panes, or from the page background. They do not intercept typing in names/notes, selectors, sliders or other input fields. **Other cameras** shows additional saved/draft markers on the current plan; **Plan objects** toggles object annotations. Existing objects and camera origins can be selected directly. Expand **Room extracts and collection details** below the plan for physical-space corrections.

Hover over a toolbar button to see its key, or press **?** / click the **Keyboard shortcuts** toolbar button for the reference. Shortcuts stay active while **U** hides the top toolbars. Escape closes the reference, which blocks toolbar actions while open. Disabled buttons stay disabled when their shortcut is pressed. Holding a tool shortcut does not repeatedly activate it, and pressing the active polygon tool's key again retains its unfinished corners. Toolbar shortcuts pause during pointer gestures.

| Toolbar key | Action |
|---|---|
| C / G | Place camera / aim camera |
| 1 / 2 / 3 | Door / window / wall |
| 4 / 5 / 6 / 7 | Toilet / sink / bidet / stairs |
| 8 / 9 | Rectangle / polygon |
| 0 | Open-space rectangle |
| V | Pan / select room |
| F | Fit the plan |
| + or = / − | Zoom in / out |
| B / H / O | Toggle boundaries / other cameras / plan objects |
| T | Toggle floor coverings |
| R | Cycle forward through Photo and annotations, Thumbnails, Object Index and Remaining photos |
| Shift+R | Cycle backward through the reference views |
| Page Up / Page Down | Switch to the floor above / below, wrapping between the roof and subcellar |
| [ / ] | Previous / next photo without saving drafts |
| Ctrl+S | Save the active annotation |
| Ctrl+Shift+S | Save all outstanding annotation drafts |
| Ctrl+Enter | Save and next photo |
| Ctrl+Z | Undo an unsaved annotation edit |
| Ctrl+D | Duplicate the selected plan object |
| ? | Open shortcut reference |

Cmd substitutes for Ctrl on macOS. Ordinary browser/system modifier combinations are not treated as annotation movement. Shift+W/A/S/D retains its larger nudge, and plan objects retain Shift+left/right fine rotation. For placed cameras, Shift+left/right adjusts cone width instead of fine rotation, while Shift+up/down adjusts display length. These camera changes use the slider limits, update the cone and controls together, and support undo and saving. They require plan focus and pause during pointer gestures; typing fields retain normal keyboard behavior. Save-and-next requires a placed camera; fixture/object saves use Ctrl+S.

**Delete** uses the same recoverable removal as **Remove saved annotation** for cameras and all plan objects, including walls, bathroom fixtures and stairs. It leaves unsaved objects alone and is inactive while drawing, dragging, panning or viewing a different floor from the selected annotation. Holding Delete or using it with modifier keys does not trigger removal.

## Furnishings

The independent [Floor Coverings layer](floor-coverings.md) accepts pasted/uploaded/dropped samples for existing physical rooms. Its tiled SVG images render below all annotation objects and handles and do not receive pointer events. Layer visibility and opacity leave object editing available. Floor-covering assets/configuration save separately from this editor's SQLite annotations; see the linked guide for source provenance, room controls, storage and sharing.

Use **Draw rectangle** and drag opposite corners, or **Draw polygon** and click corners followed by **Finish polygon** or Enter. A new object receives a stable internal ID and a suggested `Sofa_01`-style display name. After placing a rectangle, **Object name** receives keyboard focus with the full suggested name selected, so you can start typing its replacement immediately. Rename it, for example to `Table_01`, and save. Names must be distinct on a floor, ignoring case.

Use **Draw benchtop** (**K**) for a kitchen worktop or bathroom vanity. Drag
opposite corners, or select an existing furnishing rectangle and choose
**Footprint type → Benchtop**. Mark **Upper cupboards** if present. A **Sink**
drawn inside the benchtop gets a recessed basin. Use **On benchtop** on a
typed or generic furnishing rectangle or polygon that fits entirely on the
worktop. Save the annotations and rebuild the preview. See
[Benchtop reconstruction](specifications/benchtops.md).

Click an object or select it from **Object on this plan**. Drag its body to move it, use arrow keys to rotate, and drag corner handles to resize. Rectangle resizing preserves its right angles even after rotation; polygon vertices move independently. A footprint can cross existing room outlines. It never edits source room geometry or establishes a walkable surface.

Furnishings and fixture symbols with no reference thumbnail have an orange outline and translucent orange shading. Adding or removing the thumbnail updates the colour as you edit.

Use the dedicated **Object notes** field for observations about the selected furnishing, wall, opening or fixture. The **Object name** field identifies the selected object. Click **Save annotation** or **Save all annotations** to commit them. Each object's notes are independent of the displayed photograph and other objects; no selected or linked photograph is required. Switching selections retains unsaved drafts. Undo, saved history, backups and JSON export include object notes. When a photo/camera is selected instead, its separate **Photo notes** field appears under **Photo notes and confidence**. Existing saved notes appear in the appropriate field without a data migration.

Enter an optional **Auction Ref** below **Object notes**, for example `#millea-select-1340`. Use **Save annotation** or **Save all annotations** to keep it. To remove a reference, clear the field and save. **Object Index** shows the current value in a searchable, sortable **Auction Ref** column. The [Millea Bros catalog notes](furniture/millea-bros-catalogs/README.md) list the lot ranges and reference formats for the SELECT and Estate series.

Click **Duplicate object**, beside Object name, or press **Ctrl+D** (Cmd+D on macOS) with the plan focused. This works for saved objects and unsaved drafts: rectangles, polygons, walls, open spaces, doors, windows and all fixture/stair symbols. The copy preserves size, rotation, type, door settings, photo links, confidence, notes and annotator. It gets a new internal ID and an available numbered name based on the original name (for example, `Desk_01` → `Desk_02`), and is offset 20 plan pixels right and down. The copy becomes selected with plan focus, ready to move or duplicate again. Save it separately, or use **Undo edit** to discard the new copy before further edits. The original stays unchanged. Duplication is unavailable for cameras, removed objects, other floors, stale reference images, unfinished drawings and while saving; typing fields retain their normal shortcuts.

When a photograph is selected during drawing, it becomes supporting evidence for the object. **Link selected photo** and **Unlink selected photo** adjust that set; save the object to commit the links. Object identity persists across renaming and movement. These footprints represent a working layout. Record alternative arrangements/time interpretations in notes instead of assuming furnishings stayed in the same location across every photograph.

### Furnishing footprint types

Draw a rectangle or select an existing rectangular furnishing. In **Photo and
annotations**, choose a **Footprint type** from the alphabetical dropdown, then
select **Save annotation**.
The type is stored separately from the name and appears when you hover over the
footprint. Reclassification retains the footprint, ID, name and evidence and
uses the usual undo and revision history. Generic and typed furnishing
rectangles can carry **On benchtop**.

| Footprint type | Saved `shape_type` |
| --- | --- |
| Bed | `bed` |
| Cabinet | `cabinet` |
| Chair-Couch (two or more seats) | `chair_couch` |
| Chair-Single | `chair_single` |
| Curtain | `curtain` |
| Fireplace | `fireplace` |
| Lamp | `lamp` |
| Mirror | `mirror` |
| Picture/Painting | `picture_painting` |
| Sculpture | `sculpture` |
| Shower/Bath | `shower_bath` |
| Side-table | `side_table` |
| Table | `table` |
| Telephone | `telephone` |

The new types use the existing four-corner rectangle controls and appear on the
**Plan objects** layer. Reconstruction retains the classification in scene
metadata and uses the room study's display configuration for 3D geometry.

## Toilet, sink, bidet and stairs symbols

Each has a dedicated toolbar icon with a hover label: **Draw toilet**, **Draw sink**, **Draw bidet** and **Draw stairs**. Choose the tool and drag opposite footprint corners. A matching symbol appears during the drag. The editor shows the classification separately from names such as `Toilet_01`, `Sink_01`, `Bidet_01` and `Stairs_01`.

| Tool | Plan symbol |
|---|---|
| Toilet | Rectangular cistern and an elongated bowl/seat |
| Sink | Rounded rectangular basin, tap and drain |
| Bidet | Rounded bowl, tap and drain, without a toilet cistern |
| Stairs | Rectangular flight with illustrative treads and an arrow pointing up the flight |

Drag the symbol body to move it. With the plan focused, left/right arrows rotate it (Shift for fine rotation), and W/A/S/D nudges it. Corner handles resize the whole symbol while retaining right angles after rotation. The symbol scales with its footprint; no separate image or SVG file needs to be managed. **Plan objects** toggles these symbols with the other objects.

Photo links, notes/confidence, save, undo, Delete and saved-history restoration use the existing controls. The same classification and geometry appear after a server restart and in JSON exports. Save existing edits and restart an older review server before refreshing to use these new types; the running Python process must load the updated validator.

Stair treads are illustrative, and rotating the symbol sets its indicated ascending direction. It does not record measured tread/riser counts, elevations or a connection to another floor. Fixture shapes represent estimated footprints, without supplying plumbing, heights or 3D meshes. See [decision 0011](decisions/0011-plan-fixture-symbols.md).

## Open spaces and passages

Choose **Draw open space** (the dashed rectangle with passage arrows), or press **0** with plan focus. Drag opposite corners over a passage, opening or clear area that looks solid on the source plan. The marker has a pale white fill and dashed teal outline, with a suggested name such as `OpenSpace_01`. The fill softens the underlying plan so the passage reads as open; its dashed border identifies an authored annotation. Walls render underneath it, while door/window symbols and furnishings stay above it.

After placement, **Object name** receives focus with the suggested name selected. Type a replacement, then save. The selected photograph is linked automatically; use the existing photo-link controls to add or remove supporting evidence. Move, rotate, resize and duplicate it as for a furnishing rectangle. Corner resizing preserves right angles after rotation. Save, undo, recoverable deletion and history use the same controls as other objects.

The distinct `open_space` object type, introduced in annotation/export schema 1.4.0, has four ordered rectangle vertices and remains supported by schema 1.5.0. Existing saved objects retain their internal keys and revision history. Reconstruction accepts 1.3.0/1.4.0/1.5.0 snapshots; open-space markers remain plan evidence rather than solid furnishings or automatic 3D wall cuts. See [decision 0013](decisions/0013-open-space-annotations.md).

## Walls

Choose **Draw wall rectangle** (the brick-wall icon), then drag opposite corners of the internal wall footprint. The new annotation is classified as **Wall**, named `Wall_01`, `Wall_02`, etc., and drawn with a dark grey outline and translucent medium grey fill. The editor shows its type separately from its editable name.

Wall segments may overlap at a joint. The fifth-floor reconstruction joins
their shared area into one solid while each segment keeps its own saved
footprint. Leave a small overlap when drawing a continuous joint. A gap
between footprints stays visible in the model.

For an irregular wall, draw a polygon (**9**, click corners, then **Enter**) or select an existing furnishing polygon. Click **Convert to wall** in the object controls and save the annotation. Conversion preserves the ordered vertices, name, ID, notes and linked evidence. A furnishing's **On benchtop** flag is cleared during conversion. **Undo edit** restores the previous draft, and **Convert to furnishing polygon** changes the classification back.

Hold **Ctrl** while dragging either wall type to move it or adjust a vertex. Wall rectangles keep their right angles. Wall polygon vertices move independently. Use left/right arrows to rotate with the plan focused. Both wall types follow **Arch objects**, use the same wall appearance settings and render beneath doors and windows.

Wall footprints are estimates in native plan pixels. Rebuilt 3D previews use the polygon's outline at the study's estimated wall height. Trace gaps explicitly when the polygon wall needs an opening. See the [polygon wall decision](decisions/0057-polygon-wall-annotations.md).

## Doors and windows

**Place window:** drag from one end of its span to the other. The marker is a simple blue double line with end ticks, automatically named `Window_01`, etc. Drag its body to move it. Its two A/B endpoint handles resize the span along its current axis, with the opposite end fixed. Use the rotation buttons or the existing left/right keyboard controls to rotate it.

**Place door:** drag along the closed opening from A to B. A dashed, unfilled opening/leaf/quarter-circle symbol appears, automatically named `Door_01`, etc. The selected symbol shows A and B endpoint labels. It supports:

- **Resize:** drag either jamb handle, or enter **Opening width (pixels)**. The arc follows the width automatically. Handle resizing fixes the other jamb and preserves the opening angle; numeric width changes are centred on the midpoint.
- **Rotate:** use **Rotate −5° / +5°**, or focus the plan and use left/right arrows (Shift = 1°). The whole opening, leaf and arc rotate together.
- **Flip In / Out:** mirror the arc/leaf across the opening line. In means the plan-left side of directed A→B; Out means the opposite side. These are drawing conventions, not automatically identified room interiors.
- **Flip Left / Right:** choose hinge A or hinge B for a single-leaf door, without moving the opening.
- **Double door:** select two equal leaves, as in the supplied paired-door example. Each arc has half the total opening width and a hinge at its outer jamb. Left/right is disabled for this symmetric pair; In/Out still flips both leaves.

Doors and windows use **Save annotation**, confidence/notes, supporting-photo links, undo and saved history exactly like other plan objects. Select them on the plan or in **Object on this plan**. **Plan objects** toggles their visibility along with furniture. Resizing, flipping and rotation are drafts until saved. Saving/reloading or restoring history retains width, orientation, hinge side, swing side and leaf count.

These are native-pixel location markers. The printed feet/inches in the supplied example are not used as scale, and no wall cut-out, opening height or 3D navigation geometry is inferred.

## Persistence, history and backups

**Save all annotations** is available immediately after **Remove saved annotation** in the editor and beside the unsaved-draft count above the plan. Either button saves outstanding camera and object drafts across photos, rooms and reference floors, including drafts kept after closing the editor. Both buttons show the same pending count and are disabled while another save is running or no edits remain. Use a button when the browser intercepts **Ctrl+Shift+S** (Cmd+Shift+S on macOS); the shortcut still runs the same action where supported. Finish or cancel an unfinished drawing first.

Each draft retains its existing revision/conflict check. A failed draft is listed by name and floor, remains unsaved, and does not stop independent saves. Correct its issue and retry; for conflicts, select that annotation and use **Reload saved annotations** before saving again. A batch captures the pending values when started: later edits and newly created annotations remain drafts for another save. It preserves the current photograph/object selection. The completion message distinguishes committed annotations from remaining unsaved drafts and reports backup/export warnings separately.

Default save file:

```text
house-plan/_review-data/annotations.sqlite3
```

This is project data, separate from browser storage and `_room-extracts`. **Saved** indicates a committed server response. Unsaved edits stay in memory and are marked; closing the editor or switching photographs keeps their drafts during the session. Leaving/reloading the page with drafts requests the browser's normal confirmation. Save edits before closing the browser. A failed request leaves the draft available to retry.

Each record uses an expected revision. If another tab changes it, the server rejects an outdated save. **Reload saved annotations** refreshes the saved revision while retaining a differing draft; inspect the differences before saving again. **Load history** lists saved revisions in AEST. **Restore selected revision** appends a revision. **Remove saved annotation** is recoverable through history; it does not remove the source photograph or room.

Successful changes refresh `latest-export.json` with complete history. The first successful write each Brisbane day creates a verified `backups/daily-...-AEST-....sqlite3` snapshot. **Project annotation storage and backups** offers a manual database backup and a portable **Download annotations and history (JSON)** snapshot. Incorporate these files in your normal project backups. Historical frames/checksums remain intact when restored; stale-reference warnings require inspection and re-placement/redrawing rather than automatic coordinate rebasing.

The live `_review-data` directory, exports and backups are ignored by Git and excluded from source publication. If a snapshot is to be versioned/shared, review it and save it separately. The server tracks the SQLite schema using `user_version`, backs up earlier versions before upgrading, and refuses unknown versions or an unrelated existing database. Default journaling is retained, connections close after each operation, and backups use SQLite's live backup API. The `object_ids` registry retains numbers for deleted objects. `object_reference_images` stores immutable original bytes and thumbnails so a database backup restores the complete reference history. Use the SQLite backup to preserve 3D issues and their photos. The plan annotation JSON retains its existing schema.

For a different local database file:

```cmd
.venv\Scripts\python tools\rooms.py review --port 8766 --annotations-db C:\local-data\9E71-annotations.sqlite3
```

Backups and automatic JSON exports are created alongside that file. Keep the live database on a local filesystem; remote clients should communicate with an application server rather than opening a shared SQLite file.

## Data contract and future reconstruction

The snapshot has `schema_version`, `database`, `cameras`, `furnishings` and, for exports, `history`. Every record contains `kind`, `annotation_id`, `revision`, `deleted`, `updated_at` and `data`.

- Camera data: `image_id`, source photo checksum, reference `frame`, `x_px`, `y_px`, `heading_deg`, estimated `fov_deg`, visual `cone_length_px`, nullable `camera_space_id`, confidence, notes and annotator.
- Plan-object data in the legacy `furnishings` array includes a stable `feature_id`, label, `shape_type`, ordered `points_px`, supporting `photo_ids` and their checksums, reference `frame`, confidence, notes and annotator. Footprints retain unclosed boundary vertices. Schema 1.11.0 adds the [rectangular furnishing types](#furnishing-footprint-types). The `wall` type has four perpendicular corners. Schema 1.10.0 adds `wall_polygon`, which uses the same 3–200 vertex validation as a furnishing polygon. Door and window spans have exactly two ordered endpoints. Doors also have `hinge_side`, `swing_side` and `door_leaves`. Fixture and stair symbol paths are derived from their saved rectangles.
- Frame: reference floor key/ID, trace path/SHA256/dimensions, `native_trace_pixels` coordinate convention and heading clockwise from plan top. X increases right; Y increases down. Finite coordinates may extend outside the crop for exterior estimates. They are not metres or building Z.

Existing evidence JSON is not silently overwritten by this editor. Exports provide an explicit input for later camera calibration, surface/texture work and 3D/VR reconstruction. See [decision 0008](decisions/0008-sqlite-review-annotations.md) and the [door/window extension](decisions/0009-door-window-annotations.md).

## Tests

```cmd
.venv\Scripts\python -m unittest discover -s tests -p "test_*.py"
node tests\rooms-browser-smoke.cjs
node tests\review-annotations-browser.cjs
node tests\review-annotations-browser.cjs --furnishing-types-only
node --test tests\save-all-annotations.test.cjs
node --test tests\duplicate-object.test.cjs
node --test tests\walkthrough.test.cjs tests\index.test.cjs
```

The annotation browser test uses a temporary database, exercises native pointer/keyboard input, and restarts the server to verify durability. It never saves synthetic markers or furnishings into the owner's live project database.

Verification on 2026-12-01 passed **91 Python tests**, **12 Node index/walkthrough tests**, the seven-floor/shared-collection Chromium smoke test and the annotation-editor Chromium workflow. The latter covers placement outside a source room, native keyboard/focus behavior, outline cones, cross-level placement, furnishing rotation/resizing, polygons and photo links, save-and-next, undo/history, failed/conflicting requests, backups/export, server restart and compact layout. Door/window checks additionally cover native drag placement, constrained endpoint resizing, numeric width changes with matching arc radii, keyboard/button rotation, independent hinge/swing flips, paired leaves, saved history and persistence across restart. Existing camera/footprint payloads and revisions remain unchanged when openings are saved. All **608 baseline source/spatial/correction and rendered-image files** retained their checksums. Tests use disposable databases and clean up their isolated browser profiles; the full Python suite also passed with project-local temporary storage.

Release 2.7.0 checks on 2026-12-02 passed 116 Python tests, 21 Node tests and the annotation, seven-floor/shared-space and Room A reconstruction Chromium workflows. Save-all coverage includes hidden/cross-floor drafts, partial failure and keyboard retry, persistence after server restart, edits made during requests and new drafts created during a batch. Tests use isolated databases and never save synthetic annotations into the owner's live database.
