# Visual camera and furnishing editor

The room review page now supports owner estimates directly on a reference plan. Annotation/export schema **1.1.0** uses a local SQLite database through the existing Python server. This supplements the unreleased shared-space catalogue without changing original room IDs, source boundaries or photographs. Existing camera and furnishing records retain their data and revisions; the SQLite table schema remains version 1.

## Start

Use the existing room environment and extracted catalogue:

```cmd
.venv\Scripts\python tools\rooms.py review --port 8766
```

Stop an older review process on that port before starting the updated server, or choose another unused port. Open its printed loopback URL. Python already supplies SQLite; no PostgreSQL service or additional package is required. If reference extracts are absent, run `tools\rooms.py extract --all` first as described in [room extraction](room-extraction.md).

## Photograph curation

1. Select a room or photo collection, then click a photograph or its **Place camera** button in the gallery. The enlarged original appears beside the floor context. Its initial zoom fits the whole image; use the photo zoom control or **Open original** for detail.
2. Click **Place camera** above the plan, then click where you believe the photographer stood. Any plan location is allowed, independently of the selected room outline. The cone has no fill.
3. Click toward a landmark to aim, or focus the plan and rotate with the keyboard. The marker's origin can be dragged. The cone's opening and display length are independently adjustable; opening is explicitly an illustrative field-of-view estimate.
4. Click **Save annotation**, or **Save & next photo** to continue through the gallery queue captured when you selected the photo. Changing the plan or room keeps that queue; selecting a new photo from a different gallery starts its queue. **Next photo / skip** changes selection while retaining any unsaved draft. Saved placements are marked in the gallery.

The selected photo remains open when you change the reference level. Use this for photographs taken from a corridor, another room or an inter-floor vantage point. Changing the plan does not move an existing marker; **Place camera** explicitly places/replaces it on that plan. **View placement level** returns to the saved/draft level. A photo can be linked in the URL with `?floor=floor1&photo=EFTA00000014-000`.

The optional **Camera space** field is a manual identification. Its default remains unresolved even when the point overlaps a room polygon. Source folder, camera-containing space and visible rooms are distinct. A point does not assign a metric camera height or solve photographic focal length/perspective. Reference levels without plans, such as Subcellar and Roof, remain unplaced.

| Plan control | Action |
|---|---|
| Left / right arrow | Rotate the active camera or furnishing by 5° |
| Shift + left / right | Rotate by 1° |
| W / A / S / D | Nudge by 2 native pixels |
| Shift + W / A / S / D | Nudge by 10 native pixels |
| Enter | Finish a polygon; otherwise save the active annotation, advancing to the next photo for cameras |
| Escape | Cancel the current drawing/gesture |
| Undo edit | Restore an unsaved edit; saved history is separate |
| Pan / select room | Temporarily pass clicks through annotations to the existing plan controls |

Keyboard shortcuts operate only while the plan has focus. They do not intercept typing in names or notes. **Other cameras** shows additional saved/draft markers on the current plan; **Objects** toggles furnishing footprints. Existing objects and camera origins can be selected directly. The original zoom, pan, boundary selection and physical-space correction controls remain available; close the annotation editor to return to room details.

## Furnishings

Use **Draw rectangle** and drag opposite corners, or **Draw polygon** and click corners followed by **Finish polygon** or Enter. A new object receives a stable internal ID and a suggested `Sofa_01`-style display name. Rename it, for example to `Table_01`, and save. Names must be distinct on a floor, ignoring case.

Click an object or select it from **Object on this plan**. Drag its body to move it, use arrow keys to rotate, and drag corner handles to resize. Rectangle resizing preserves its right angles even after rotation; polygon vertices move independently. A footprint can cross existing room outlines. It never edits source room geometry or establishes a walkable surface.

When a photograph is selected during drawing, it becomes supporting evidence for the object. **Link selected photo** and **Unlink selected photo** adjust that set; save the object to commit the links. Object identity persists across renaming and movement. These footprints represent a working layout. Record alternative arrangements/time interpretations in notes instead of assuming furnishings stayed in the same location across every photograph.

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

Default save file:

```text
house-plan/_review-data/annotations.sqlite3
```

This is project data, separate from browser storage and `_room-extracts`. **Saved** indicates a committed server response. Unsaved edits stay in memory and are marked; closing the editor or switching photographs keeps their drafts during the session. Leaving/reloading the page with drafts requests the browser's normal confirmation. Save edits before closing the browser. A failed request leaves the draft available to retry.

Each record uses an expected revision. If another tab changes it, the server rejects an outdated save. **Reload saved annotations** refreshes the saved revision while retaining a differing draft; inspect the differences before saving again. **Load history** lists saved revisions in AEST. **Restore selected revision** appends a revision. **Remove saved annotation** is recoverable through history; it does not remove the source photograph or room.

Successful changes refresh `latest-export.json` with complete history. The first successful write each Brisbane day creates a verified `backups/daily-...-AEST-....sqlite3` snapshot. **Project annotation storage and backups** offers a manual database backup and a portable **Download annotations and history (JSON)** snapshot. Incorporate these files in your normal project backups. Historical frames/checksums remain intact when restored; stale-reference warnings require inspection and re-placement/redrawing rather than automatic coordinate rebasing.

The live `_review-data` directory, exports and backups are ignored by Git and excluded from source publication. If a snapshot is to be versioned/shared, review it and save it separately. Database schema version 1 is tracked using SQLite `user_version`; the server refuses unknown versions or an unrelated existing database. Default journaling is retained, connections close after each operation, and backups use SQLite's live backup API.

For a different local database file:

```cmd
.venv\Scripts\python tools\rooms.py review --port 8766 --annotations-db C:\local-data\9E71-annotations.sqlite3
```

Backups and automatic JSON exports are created alongside that file. Keep the live database on a local filesystem; remote clients should communicate with an application server rather than opening a shared SQLite file.

## Data contract and future reconstruction

The snapshot has `schema_version`, `database`, `cameras`, `furnishings` and, for exports, `history`. Every record contains `kind`, `annotation_id`, `revision`, `deleted`, `updated_at` and `data`.

- Camera data: `image_id`, source photo checksum, reference `frame`, `x_px`, `y_px`, `heading_deg`, estimated `fov_deg`, visual `cone_length_px`, nullable `camera_space_id`, confidence, notes and annotator.
- Plan-object data in the legacy `furnishings` array: stable `feature_id`, label, `shape_type`, ordered `points_px`, supporting `photo_ids` and their checksums, reference `frame`, confidence, notes and annotator. Rectangle/polygon footprints retain unclosed boundary vertices. Door/window spans instead have exactly two ordered endpoints; doors add `hinge_side`, `swing_side` and `door_leaves`. Consumers must branch on `shape_type` when reading schema 1.1.0.
- Frame: reference floor key/ID, trace path/SHA256/dimensions, `native_trace_pixels` coordinate convention and heading clockwise from plan top. X increases right; Y increases down. Finite coordinates may extend outside the crop for exterior estimates. They are not metres or building Z.

Existing evidence JSON is not silently overwritten by this editor. Exports provide an explicit input for later camera calibration, surface/texture work and 3D/VR reconstruction. See [decision 0008](decisions/0008-sqlite-review-annotations.md) and the [door/window extension](decisions/0009-door-window-annotations.md).

## Tests

```cmd
.venv\Scripts\python -m unittest discover -s tests -p "test_*.py"
node tests\rooms-browser-smoke.cjs
node tests\review-annotations-browser.cjs
node --test tests\walkthrough.test.cjs tests\index.test.cjs
```

The annotation browser test uses a temporary database, exercises native pointer/keyboard input, and restarts the server to verify durability. It never saves synthetic markers or furnishings into the owner's live project database.

Verification on 2026-12-01 passed **91 Python tests**, **12 Node index/walkthrough tests**, the seven-floor/shared-collection Chromium smoke test and the annotation-editor Chromium workflow. The latter covers placement outside a source room, native keyboard/focus behavior, outline cones, cross-level placement, furnishing rotation/resizing, polygons and photo links, save-and-next, undo/history, failed/conflicting requests, backups/export, server restart and compact layout. Door/window checks additionally cover native drag placement, constrained endpoint resizing, numeric width changes with matching arc radii, keyboard/button rotation, independent hinge/swing flips, paired leaves, saved history and persistence across restart. Existing camera/footprint payloads and revisions remain unchanged when openings are saved. All **608 baseline source/spatial/correction and rendered-image files** retained their checksums. Tests use disposable databases and clean up their isolated browser profiles; the full Python suite also passed with project-local temporary storage.
