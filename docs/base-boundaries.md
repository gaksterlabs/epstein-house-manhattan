# Base boundaries and room assignments

Open the registered floor in room review and expand **Base boundaries and room assignments**, below the plan. Restart an older review server and refresh the page to load these controls. Save any existing camera/object work before restarting.

Reviewer, evidence reference and boundary/assignment note are labelled **required**. Saving with any missing or whitespace-only value highlights all missing fields in red, focuses the first and stops the request. The red highlight clears as each value is completed. Geometry corrections have their own required Reviewer and Review note fields under **Room extracts and collection details → Review or correct a physical space**; correction save errors also appear beside those save controls.

## Identify an existing unlabelled space

1. Click its blue outline, or choose its physical ID in **Room / space**.
2. Choose **Room assignment**, for example **F3-U**.
3. Enter **Reviewer**, **Evidence reference** and a note describing the identification.
4. Click **Save room assignment**. The selected floor regenerates automatically.

The existing ID, such as `F3-UNLABELLED-010`, stays fixed. Its source label remains unlabelled in provenance, while its logical group becomes `F3-U`. U's combined mask and photograph gallery include that component. Group-level photographs remain group-level evidence; this does not identify a photograph's camera location.

Choose **Unassigned / no room group** and save another decision to undo a grouping. To restore an original labelled grouping, select that original designation again. Previous decisions remain in authored history.

### Rooms on plans outside the FBI set

The FBI plans label rooms with letters only (A to Z, then AA, BB and so on). Floor 7 came later from the DoJ files and has no room letters. Its rooms use the floor number and a letter: **F7-7A**, **F7-7B** and so on. The digit shows that the room is not part of the FBI set, and the label can never match an FBI letter.

The floor's record in `house-plan/_spatial-reference/floors.json` lists the labels it offers under `added_room_labels`. Floor 7 offers 7A to 7H. Add more to that list if needed. Each label is a digit and then a letter. Extract the floor again, and restart the review server, before the new labels appear and save.

## Draw a missed area

1. Click **New boundary**.
2. Click its polygon corners on the current reference plan, in perimeter order. Wheel zoom remains available. Click **Finish boundary** or press Enter after at least three corners. Backspace removes the latest corner while drawing; Escape or **Cancel boundary** discards only this unsaved boundary.
3. Choose its room assignment, or leave it unassigned. Enter reviewer, evidence and a note.
4. Click **Save new boundary**. It receives a stable ID such as `F3-ADDED-01`, and the selected floor regenerates.

The polygon must be valid, inside the reference image and clear of existing physical areas (intersections above 0.25 square native pixels are rejected). If an existing boundary already includes the area, correct that outline first rather than adding overlapping floor coverage. Use **Review or correct a physical space** for later vertex/GeoJSON editing of a saved addition. That workflow also retains earlier corrections.

New boundaries and assignments require separate saves from camera/object annotations. An unfinished boundary stays as an in-memory draft when switching floors or reloading boundaries; the browser warns before leaving the page. Save it before refreshing or closing the browser. **Reload boundaries** refreshes the saved revision after another session has edited it; it retains an unsaved boundary draft.

## Reshape an existing boundary

Select a physical space, then expand **Room extracts and collection details →
Review or correct a physical space** and enable **Show draggable vertices**.
Ctrl+click (Cmd+click on Mac) within eight screen pixels of a segment on the
selected outline to insert a vertex on that line. Drag its new handle to adjust
the shape. Existing handles retain their drag behavior; clicking one does not
insert a duplicate. Holes, disconnected components and the closing segment are
editable in the same way, including in a zoomed or rotated plan view.

The outline, handles and GeoJSON update immediately. Enter **Reviewer** and
**Review note**, choose the review status and click **Save authored correction**.
Use **Regenerate selected floor** to refresh extracts and logical group unions.
Insertion is an unsaved correction until you save it; switching the selected
space or refreshing discards it, as with other vertex edits. Drawing tools retain
their own gestures while active; switch to Pan before editing a room boundary.

## F3 alternate plan

`house-plan/_Other-floorplans/EFTA00257881.pdf`, PDF page 5, is the third-floor A-104 plan stamped **EFTA00257885**. It contains additional handwritten U designations. Use this as the evidence reference for reviewed assignments and missing outlines. Its orientation and scale differ from the current base image: draw on the existing reference image to retain all current coordinates. No boundaries or U assignments have been inferred automatically.

## Preservation and storage

- Original SVGs, source-image pixels, stable bindings and photograph files stay unchanged.
- `house-plan/_room-boundaries/{floor}.json` stores additions, room assignments, evidence, reviewer, notes, revision and earlier decisions. Writes replace this file atomically; competing/stale revisions are rejected before saving.
- `house-plan/_room-corrections/{floor}.json` continues to hold geometry corrections and review history, including corrections to new spaces. Adding a boundary or assigning a room does not invalidate existing correction checksums.
- Camera/object annotations and revision history stay in SQLite. Physical-space references retain their IDs. New spaces are accepted by the same camera-space and floor-covering validators.
- Existing covering samples, assignments and authored flooring areas stay attached to their original space IDs. Regrouping alone preserves their appearance. Correcting a boundary can change the room's clipping mask and room-relative covering rendering; inspect that room's covering after a geometry edit. No material or annotation is automatically moved to a newly drawn space.
- Generated floor extracts and group unions are rebuilt from these inputs. If generation fails after saving, the authored decision is already retained; use **Regenerate selected floor** to retry. Other floors' extracts are retained.
- Authored boundary JSON files are included by publication staging, along with the tools and usage documentation. They are separate from the camera/object JSON export. Back up the project inputs, floor-covering directory and SQLite database together; the existing **Create database backup** control snapshots the database.

Source checksums still detect a changed base plan or coordinate frame. A newer evidence plan is a reference for an authored decision, not a replacement coordinate system.
