# Floor covering references

Floor coverings are approximate visual landmarks derived from source imagery. They help match photographs to rooms; they do not establish verified architectural materials, measurements or photographic calibration. The feature uses the existing room review server and dependencies, with no build step or additional installation.

## Assign a sample

Start the updated server (stop any older review process first):

```cmd
.venv\Scripts\python tools\rooms.py review
```

Open the printed loopback URL. If the room catalogue has not been generated, follow the extraction instructions in the [README](../README.md#room-extraction-and-review).

If the page reports a server/page version mismatch, stop every older review server on that port before restarting. The review server reserves its port exclusively, so another instance now fails to start rather than sharing requests with an older process. Editor HTML and scripts are served without browser caching.

1. Select a floor and room in **Room / space**, or use **Pan / select room** (V) and click its boundary.
2. Capture a representative flooring section from an original EFTA photograph with Windows Snipping Tool (**Win+Shift+S**).
3. Focus the plan and press **Ctrl+V**. A new covering stretches the image across that physical space and saves automatically. Choose **Image fit → Tile** for a repeating sample.

Expand **Floor covering** below the plan for a sample preview, **Upload image…**, replacement, removal, or the **Physical space** selector. Drop an image on the plan or the marked drop area. Still PNG, JPEG and WebP images up to 16 MiB are supported. Text fields retain normal paste behavior; unfinished drawing/dragging gestures do not receive an image assignment. Clipboard image paste uses the browser's normal paste event, without a separate clipboard permission request.

A logical room with one physical component targets that component automatically. For groups with several components, choose the individual physical space; no new boundaries are inferred. **Project texture** reuses an already imported image, including on another floor. Image import captures the selected room before reading/uploading, so switching rooms during an import does not redirect it.

## Rooms with different flooring sections

Keep the whole-room covering as the base, then add a rectangular **flooring area** for a tiled toilet/bathroom section or another material:

1. Select the parent physical room, expand **Floor covering**, and click **Draw flooring area**.
2. Drag opposite corners on the plan. The new area is selected and saved even before it has an image.
3. Paste a flooring snip with Ctrl+V, upload/drop an image, or choose **Project texture**. These actions and the texture/provenance controls now apply to the selected area.
4. Name it (for example **Toilet tiles**). Use **Edit flooring areas** to select an area on the plan, drag its body to move it, or drag a corner handle to resize it. X, Y, width and height can also be entered in native plan pixels.
5. Press **Escape** or toggle **Edit flooring areas** off to return to normal plan interaction. Choose **Whole room covering** in **Covering target** to edit the base image again.

While area editing is active and the plan has focus, arrow keys move the selected area by 2 native pixels (Shift: 10); Delete removes the selected area. Escape cancels a current drag before leaving area editing. Annotation save/duplicate/undo shortcuts pause during area editing; flooring changes save automatically. Selecting an annotation tool exits area editing. Hiding Floor Coverings exits area editing too.

An area's texture is clipped to the intersection of its rectangle and the parent's unchanged geometry, including holes. It appears above the base room covering and below existing object/camera/label overlays. A rectangle may extend beyond the room; only its part inside the room is textured. Newer areas appear above older overlapping areas. Corner outlines are editing aids and disappear outside area-edit mode.

**Remove image** clears only the selected area's image so another can be assigned. **Delete flooring area** removes its rectangle/assignment; the base covering, other areas, original images and room definitions remain intact. Each area keeps independent scale, texture rotation, opacity, offsets and source provenance. Rectangles stay aligned with the plan axes; texture rotation adjusts the flooring direction.

## Appearance and visibility

**Floor Coverings** in the layer controls toggles all samples independently of boundaries, plan objects and cameras. **T** toggles it from the review workspace, following the existing shortcut focus/gesture rules. Under **Floor covering**, **Layer opacity** adjusts the whole layer from 0% to 100%. Visibility and global opacity are remembered in this browser; the room assignments remain intact when the layer is hidden.

Each assigned room has:

| Control | Meaning |
| --- | --- |
| Image fit | Stretch (default for new coverings) fits one image to the room's bounding rectangle or the selected area's rectangle, changing proportions as needed; Tile repeats the sample |
| Tile scale | Original image size multiplied by 0.02–20 in native plan pixels; lower values repeat more often |
| Rotation | −360° to 360°, clockwise in the plan's image coordinate system |
| Room opacity | 0%–100%, multiplied by layer opacity |
| X / Y offset | Pattern translation in native plan pixels, X right and Y down |
| Reset rendering | Stretch mode, scale 1, rotation/offsets 0, room opacity 100%; keeps the image and provenance |
| Replace image… | Assigns another original image, retaining the room's rendering settings and provenance for review |
| Remove image | Clears the room assignment, retaining original assets for reuse |

Tile mode uses SVG patterns in floor-plan coordinates. Stretch uses one image across the full bounds of all room components, or the selected area's own rectangle, clipped to the original room path including holes. Areas are additionally clipped to their rectangle. Tile scale is disabled in Stretch and restored when you switch back to Tile. Rotation turns the stretched image around its centre; X/Y offsets move it within the fixed clipping boundary. Rotation/offsets can leave parts of the room uncovered. At zero rotation/offsets the image fills its bounds without repeating, independently of its original aspect ratio.

Zoom and pan do not change placement in either mode. Samples sit above the blueprint and below all room boundaries, object rectangles, annotations, labels and editing handles. They receive no mouse events.

Changes appear immediately. Saves run after a short pause; **Saved** means the server committed the JSON file. **Save / retry** retries a failed draft. Drafts survive room/floor selection changes, and closing the page warns while work remains unsaved. A conflict retains the draft and reports the other tab's update. **Reload room** deliberately discards only the selected room's unsaved covering draft and loads its saved assignment. Use one review server for a checkout; browser tabs share its serialized writes and revision checks.

## 3D previews

The room, floor and building 3D previews show each covering as a plan-view
material, so the 3D camera gives the perspective. A snip itself is a
perspective photograph and would look wrong on a 3D floor.

Each snip in use maps to a material in
`house-plan/_floor-coverings/floor-materials.json`. A material is a seamless
tile with a real size in metres. Its colours come from the snip. Its pattern is
a procedural approximation: parquet panels, boards, checker tile, trellis and
damask carpets, and others. A room shows the material of the snip assigned to it
here in the editor. Flooring areas lie above the room covering, in the editor's
order.

Roof regions and the Study rug show their snip, stretched as in the editor. A
snip with no material entry also shows as the editor draws it.

To change a material, edit its `pattern`, `params` or `size_m`, then render and
rebuild:

```cmd
.venv\Scripts\python tools\floor_materials.py
.venv\Scripts\python tools\reconstruct_floor1.py
.venv\Scripts\python tools\reconstruct_building.py
```

`assets` maps a snip checksum to a material and an optional `rotation_deg`.
`spaces` overrides one room (`floor1/F1-H-01`) or one area (`AREA-…`). Board
materials run along the longer side of the room unless `rotation_deg` is set.
`--sheet path.png` writes a repeat-check sheet. Rebuild each floor preview to
refresh its rooms. The editor and its saved data are unchanged.

Materials are approximate visual references. Tile sizes and laying directions
are typical values, not measurements. See
[decision 0045](decisions/0045-plan-view-floor-materials.md).

## Evidence and portable storage

Optional **Source provenance** fields store EFTA document/image ID, original source filename, notes and identification confidence (**Confirmed**, **Probable**, **Speculative**, default Speculative). Upload/drop filenames prefill the filename when it is empty; a clipboard snip does not infer the source photograph's identity. Review provenance after replacing a sample.

Assignments and the asset registry are authored project data at:

```text
house-plan/_floor-coverings/floor-coverings.json
house-plan/_floor-coverings/images/<sha256>.png|jpg|webp
```

The directory is created on the first import. It is outside generated extracts and the local annotation database. Its files are eligible for Git; share the JSON and referenced original images together. Image filenames are based on SHA-256 of the supplied bytes, so byte-identical imports share an asset. Original supplied bytes and image metadata are preserved; no perspective correction, cropping, recompression or seamless texture generation is applied. The browser/Windows may itself encode clipboard images before supplying them. Removal/replacement retains assets, so it cannot break another room's reference. Unreferenced images can be reviewed manually before deletion.

The [schema](../schemas/floor-coverings.schema.json), version 1.2.0, associates each assignment with stable floor/physical-space IDs, a reusable asset ID, rendering settings, provenance, revision and original trace checksum/dimensions. The optional `settings.image_fit` is `tile` (default when absent) or `stretch`. Its `areas` map adds stable `AREA-` IDs, parent room/floor keys, a name and an independent `rect_px` rectangle. Deletion keeps a revisioned tombstone to reject stale tabs. Schema 1.0.0/1.1.0 files load without rewriting; the next save/import adds the optional areas map and updates the version while preserving other assignments and assets. All stored asset paths are project-relative. The format contains no SVG DOM references or 3D implementation; the 3D materials are in a separate catalogue (see 3D previews). A changed trace checksum hides an old covering rather than silently applying it to a different coordinate frame. Refresh the page and review the saved source frame, then explicitly replace/reuse an image to start a reviewed assignment in the current frame. Existing annotation database schemas and room/blueprint files are unchanged. Projects without covering data load with an empty layer and need no migration command.

The repository's publication staging allowlist includes implementation, tests, schema and documentation, but intentionally does not automatically include newly supplied evidence imagery or assignments. Review those separately before adding them to a shared checkout. Floor-covering JSON and images are not part of the annotation SQLite backup/export; back up the covering directory alongside the project.

## Validation

```cmd
.venv\Scripts\python -m unittest discover -s tests -p "test_floor_coverings.py"
.venv\Scripts\python -m unittest discover -s tests -p "test_floor_materials.py"
node tests\floor-coverings-browser.cjs
node tests\review-annotations-browser.cjs
```

The browser harness uses isolated assets/configuration and a disposable annotation database, including across server restart. It tests native clipboard input, upload/drop/reuse, polygon clipping and holes, repetition, single-image stretching for rooms/areas, fit persistence/reset, zoom/pan, annotation editing, conflicts, failed/in-flight saves and narrow layouts. Its previews are written under `.asset-work/browser-previews/floor-coverings-*.png`. For an isolated manual session, `review --floor-coverings-dir "path\to\test-coverings"` redirects only covering storage; normal sessions use the project directory above.
