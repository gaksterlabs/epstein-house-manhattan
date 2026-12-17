# Subcellar editor reference

The Subcellar is a separate editable level (`subcellar`, `SUBCELLAR`). Its
existing photo collection and Cellar service-stair identifiers are retained.
The supplied drawings are mechanical references, rather than a complete
architectural room survey. Drawing notes are evidence, not implementation
instructions. No room boundaries, room codes or camera positions are inferred.

The main reference is **SUBCELLAR PLAN**, drawing **M-101**, dated January 24,
1990, from page 1 of `docs/_other-floorplans/EFTA01223698.pdf`. Its native
1908 x 1282 raster is cropped to `[150, 300, 1640, 1110]`, producing a new
**1490 x 810** annotation frame. The crop removes the title block, elevation and
excess margins while retaining the footprint, stair enclosure and nearby notes.
There is no rotation, mirroring, resampling or upscaling of the main reference.
The saved landscape source frame is retained. The editor displays both plan
layers **90 degrees clockwise**, placing the service stairs rearward of the
elevator on building-right, matching **F1 / the ground-floor plan**. East 71st
Street is at the bottom and the compass/cardinal markers use the project's
shared approximate bearings. The Cellar/B1 plan is uncertain and is explicitly
not used as the orientation reference or modified by this correction.

This is a display transform: no source pixels, saved positions, frame dimensions
or hashes change. Rotation controls show an extra viewing angle relative to this
aligned default; Reset returns to the aligned view. Drawing, nudging and floor
switching preserve source coordinates. The independent building-preview plan
view uses the same base display orientation. Landmark evidence and the affine
pixel-to-display mapping are in `subcellar-orientation.json`; no metric fit is
asserted.

**Plan layer → Piping plan M-100 (approx.)** displays the companion
**SUBCELLAR PIPING PLAN**, drawing **M-100**, also dated January 24, 1990, from
`docs/_other-floorplans/EFTA01223697.pdf`. Eight architectural corners/columns
initialize a projective fit into the main frame, with one bicubic resampling of
the native 1908 x 1280 scan. The mechanical overlays differ; contrast refinement
is deliberately omitted. Full-plan blended inspection checks the footprint,
stairs, internal columns and outer corners. Small scan offsets remain. **Full
drawing** opens the complete redacted native M-100 image. Layer switching changes
only the display: saved coordinates and frame hashes always use M-101.

The [Estate Manual level evidence](estate-manual-levels.md) supports a B2 / second
basement / mechanical-room correspondence, and B1 / first basement for Cellar.
That operational terminology does not establish the plans' scale, date-specific
layout, floor elevation, metric inter-floor alignment or stair geometry.
Those properties remain unresolved. Orientation instead follows the F1 landmark
comparison described above. No metric or 3D geometry is introduced.

## Use and rebuild

```cmd
.venv\Scripts\python tools\rooms.py extract --floor subcellar
.venv\Scripts\python tools\rooms.py review --port 8765
```

Open `http://127.0.0.1:8765/?floor=subcellar&collection=SUBCELLAR-REFERENCES`.
Choose Subcellar from **Floor**; use **Photo collection** for its existing photos
or service-stair link. Draw physical regions with **Base boundaries and room
assignments**; the first region receives `SUBCELLAR-ADDED-01`. Rooms start empty.
Objects and cameras can be saved in the new frame before rooms are defined.
Save existing drafts before restarting a live server, then refresh the page.

After installing the normal room environment and `requirements-contact-sheet.txt`:

```cmd
.venv\Scripts\python tools\prepare_subcellar_reference.py
.venv\Scripts\python -m unittest discover -s tests -p "test_prepare_subcellar_reference.py"
.venv\Scripts\python -m unittest discover -s tests -p "test_room*.py"
node tests\review-layout-browser.cjs
```

Source hashes, exact crop/pixel mapping, output checksums and the replayable
comparison homography are versioned in `subcellar-editor-reference.json` and
`subcellar-piping-reference.json` under `house-plan/_spatial-reference/`.
The rebuild verifies both PDFs and all outputs before writing, and refuses to
overwrite a changed annotation frame. Preserve the main PNG bytes once editing
begins. Original PDFs remain unchanged and local; checkout inputs include the
PNG/SVG references, bindings and provenance. Generated room indexes stay ignored.

## Mechanical layer (approximate)

`house-plan/_reconstruction/subcellar-mechanical.json` holds hand-traced duct runs
(M-101), pipe runs (M-100) and plant in native drawing pixels. The building
preview places them with the provisional Subcellar study transform, so they move
with any later registration change. Every height is an assumption; the drawings
give no elevations. `photo_ids` link items to `house-plan/Subcellar` photographs.
Thirteen photographs in that folder (EFTA00001333 to EFTA00001345) show a finished
office, a closet and a server rack, and are not linked to any plant.

```cmd
.venv\Scripts\python tools\reconstruct_building.py
python tools\subcellar_mechanical.py
```

The second command builds the standalone `subcellar-mechanical/index.html` and
needs PyMuPDF and Pillow for the drawing underlays.
