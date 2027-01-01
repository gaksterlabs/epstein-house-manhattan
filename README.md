# 9 East 71st Street model viewer

Version **2.19.0** includes ready-to-open 3D reviews of all ten building levels,
the furnished first floor and Rooms A–I, with the grand staircase, source-plan
comparisons, reports and frozen replay inputs. It also preserves the latest saved
editor work, room data, floor coverings and research sources. The independently
packaged auction image CLI and EFTA CLI remain at **0.2.0**. The checkout can
reconstruct **1,501 source PDFs and 1,505 PNGs**. Plans and references live under
`house-plan/`; viewers and model exports live under `3d-models/`. Models use
geometric materials without photograph textures.

The large furniture-discovery EFTA batch ZIP, working plan scans, staircase PSDs and latest review snapshot use Git LFS. Install Git LFS and run `git lfs install` before cloning, or `git lfs pull` in an existing checkout to retrieve them. See the [working-source notes](docs/working-plan-sources.md) for the removed `house.zip` and `working.zip` archives and the incomplete cellar copy. The individually tracked Visio, room-by-room documents, schematics and research files are also preserved. The [2.19.0 review snapshot](house-plan/_review-snapshots/README.md) includes saved cameras, objects, plan annotations, reference images, relevance flags and complete revision history; restore it into a new checkout before continuing annotation work. Floor-covering assignments and original samples are tracked directly under `house-plan/_floor-coverings/`.

The large PDFs in `docs/research/millea-bros-catalogs/` also use Git LFS. Staircase PSDs now live in
`docs/stairs-reconstruction/spiral-staircase/` and retain their Git LFS storage.

To align floor plans, open the [layered Photoshop guide](docs/floorplans/_MASTER/footprint-guide/9E71-footprint.psd)
or place the [transparent PNG](docs/floorplans/_MASTER/footprint-guide/9E71-footprint.png)
at 100% on the [1,600 × 2,800 master](docs/floorplans/_MASTER/MASTER-FLOORPLANS.psd).
The 50 ft × 92 ft 2 in outline starts at the street on the bottom left, at
24 px per foot. Preserve each floor's setbacks. The PSD includes a hidden
grid and separate fifth-floor reference lines from A-106.
Use the [Visio SVG](docs/floorplans/_MASTER/footprint-guide/9E71-footprint.svg)
at A4 size with a 1:120 drawing scale, or print the
[A4 PDF](docs/floorplans/_MASTER/footprint-guide/9E71-footprint-A4.pdf)
at actual size. The 20 ft bar should measure 50.8 mm on paper.

**Editing the code?** The [Windows source editing guide](docs/editing-source.md)
shows which files to change, when to reload or rebuild, and how to add and
test a keyboard shortcut without touching saved annotations.

## Included 3D reviews

Open [the 3D review catalog](3d-models/reviews/index.html) in Chrome or Edge.
The released HTML reviews require no Python build or server. Source-plan views
use tracked project images; original photo links use the installed reference
collection. Run `git lfs pull` for the compressed replay inputs and archived
editor state. See [release bundle, replay and verification](docs/3d-review-release.md).

## Fifth-floor calibration and wall inspection

Double-click [`3d-models\inspect-floor5.cmd`](3d-models/inspect-floor5.cmd)
to rebuild and open the [local inspection view](.asset-work/floor5-calibration/index.html)
in a WebGL-capable browser. Save Room Evidence Review edits first. This
read-only pilot opens with door and window placeholders in the approved voids.
Use **Circulation and slab review** to inspect the A-106 stair, landing,
lift and flue outlines against the slab and walls. Enable **Show comparison
outlines** to see the registered traces and earlier stair estimate.

Select a saved mark under **Opening review**, then choose **Inspect wall face**
for a close-up. Door 11 has a **Door leaf** open/closed control. Toggle
**Door models** and **Window models** to see the empty voids. Switch **Wall
geometry** between **Cut walls** and **Uncut walls** to compare the underlying
walls from the same viewpoint. Choose **Review findings** to locate an interior wall gap
or uncertain feature. Overlapping authored walls are joined in 3D. Use
**Solo**, **Iso** and **Wireframe** on either
interior layer. Hide both interior layers for Stage 2, all walls for Stage 1
and every solid layer for Stage 0.
The [exterior samples](house-plan/_reconstruction/floor5-exterior.json) are
in original sheet pixels. The previous grid remains available
for comparison. The furnished studies and research data stay in place.

Use the existing room environment and saved annotation database. The local
page image `house-plan\_blueprints\EFTA00258225.png` must match the blueprint
inventory. The registered editor background and trace must match the
[pilot configuration](house-plan/_reconstruction/floor5-calibration.json).
See the [implementation checklist, dimensions and assumptions](docs/incremental-reconstruction.md).
Run from the project root in CMD.

```cmd
uv pip install --python .venv\Scripts\python.exe -r requirements-rooms.txt
.venv\Scripts\python.exe tools\inspect_calibration.py
.venv\Scripts\python.exe -m unittest discover -s tests -p "test_plan_*.py"
```

The optional visual test uses installed Google Chrome and saves screenshots
alongside the generated HTML and `calibration.json`.

```cmd
uv pip install --python .venv\Scripts\python.exe playwright==1.56.0
.venv\Scripts\python.exe tests\calibration_browser.py
```

## Rebuild the current 3D studies

For the **service stairs**, double-click `3d-models\preview-service-stairs.cmd`,
or rebuild with `.venv\Scripts\python tools\reconstruct_building.py` and open
`.asset-work\service-stair-reconstruction\index.html`. The focused review shows
four flights on tall storeys and two on shorter ones, turning steps, landings,
rails and route-shaped slab openings. Amber source outlines expose estimated
plan-fit differences. The upper F7 arrival is provisional; roof-door height is
unresolved. See [geometry, evidence, replay and tests](docs/floorplans/stairs-reconstruction/service-stair-build.md).

For the **bedroom spiral stairs, floors 2–4**, double-click
`3d-models\preview-spiral-stairs.cmd`, or rebuild with
`.venv\Scripts\python tools\reconstruct_building.py` and open
`.asset-work\spiral-stair-reconstruction\index.html`. The focused review starts
stacked and is also linked from the building preview. It includes the raised F2
base, three access steps, four winding flights, intermediate landings and an open
octagonal well. Your lettered Spiral regions remain photo-mapping areas without
radial 3D walls. Drawing levels/counts constrain the geometry; plan fit, landing
poses and finishes are estimates. See [evidence and checks](docs/stairs-reconstruction/bedroom-spiral.md).

The shared **3D previews** navigation links the building and generated floor
overviews. From a room or floor, **Building reconstruction** opens that floor in
the building. The building's **Open Floor … preview** link returns to its floor
overview. The selected building floor survives refresh. Rebuild the working
previews and refresh an open page to load navigation changes.

For **Floor 2 rooms J–O**, double-click `3d-models\preview-floor2.cmd`, or run
`.venv\Scripts\python tools\reconstruct_floor2.py`. Open the
[furnished Floor 2 overview](.asset-work/floor2-reconstruction/index.html) in
Chrome or Edge. It links to six room views with saved fixtures and furnishings,
original photographs, camera estimates and a plan-alignment overlay. The current
building build uses the same furnished layout and shows the connecting stairs.
See [Floor 2 evidence, replay and checks](docs/floor2-reconstruction.md).

For **Floor 3 rooms P–V**, double-click `3d-models\preview-floor3.cmd`, or run
`.venv\Scripts\python tools\reconstruct_floor3.py`. Open
`.asset-work\floor3-reconstruction\index.html` in Chrome or Edge. The overview
links to seven room studies with 76 schematic furnishings/fixtures, 36 saved
physical spaces and 198 photo references. The exercise/wet suite, dressing rooms
and furnished blue-and-white rooms use saved footprints and photo-guided display
roles. R/T remain sparse where photos show building work. Four doors still need
wall interpretation. See [Floor 3 evidence, replay and checks](docs/floor3-reconstruction.md).

For **Floor 4 rooms W–Z**, double-click `3d-models\preview-floor4.cmd`, or run
`.venv\Scripts\python tools\reconstruct_floor4.py`. The
[furnished Floor 4 overview](.asset-work/floor4-reconstruction/index.html)
links to four room views with guest bedrooms, baths, gym equipment, saved camera
estimates and plan alignment. The current building preview also includes this
layout and the connected stairs. See the [Floor 4 build and evidence guide](docs/floor4-reconstruction.md).

For **Floor 5 rooms AA–GG**, double-click `3d-models\preview-floor5.cmd`, or run
`.venv\Scripts\python tools\reconstruct_floor5.py`. Open the
[furnished Floor 5 overview](.asset-work/floor5-reconstruction/index.html) for
the corrected A-106 walls, openings and slab with saved furnishings. It links
to seven room studies with photographs and plan alignment. The building
walkthrough uses the same corrected shell and shows the connected estimated
service stairs. See the [Floor 5 build and evidence guide](docs/floor5-reconstruction.md).

For **Floor 6 rooms HH and II**, double-click `3d-models\preview-floor6.cmd`,
or run `.venv\Scripts\python tools\reconstruct_floor6.py`. The
[furnished Floor 6 overview](.asset-work/floor6-reconstruction/index.html)
includes the mechanical room, sitting room, washroom, kitchenette and outdoor
terrace. The building preview includes the same layout and connected service
stairs. See the [Floor 6 build and evidence guide](docs/floor6-reconstruction.md).

For **Floor 7 rooms 7A to 7C**, double-click `3d-models\preview-floor7.cmd`,
or run `.venv\Scripts\python tools\reconstruct_floor7.py`. The
[Floor 7 overview](.asset-work/floor7-reconstruction/index.html) shows the
storage room, two mechanical rooms, corridor, roof terrace and light court.
Floor 7 comes from the DoJ release, not the FBI set. See the
[Floor 7 build guide](docs/floor7-reconstruction.md).

The [Floor 6 alignment review](.asset-work/floor6-alignment/index.html) compares
the stair, lift, terrace and court with Floor 5. Rebuild it with
`.venv\Scripts\python tools\inspect_floor6.py`.

For **all floor 1 rooms**, double-click `3d-models\preview-floor1.cmd`, or run
`.venv\Scripts\python tools\reconstruct_floor1.py`. Open
`.asset-work\floor1-reconstruction\index.html` in Chrome or Edge. The furnished
overview links to all nine room previews; C/E/F/G/H/I now have photo-guided
powder-room, dining, kitchen, pantry and coat-room fittings. Current saved
corridors, vestibules and service spaces are included. The elevator shaft and
Room D's grand-stair opening remain clear. Heights and detailed fittings are
estimates; Room I retains its corrected outline and a legacy-alignment warning.
See [floor 1 build, evidence, replay and test instructions](docs/floor1-reconstruction.md).

For the **Room D entry hall and grand staircase**, double-click
`3d-models\preview-room-d.cmd`, or open the built
`.asset-work\room-d-reconstruction\index.html` in Chrome or Edge. Three connected
wooden flights and turning landings reach the floor 2 gallery beside an open
stairwell. Facing the fireplace, the stairs start on the left, as in EFTA00000055.
Inspect **At the stairs**, **From floor 2**, or hide **Floor 2 landing**
to see the hall below. Includes 59 photo references. The 5.17 m candidate rise is
drawing-supported; tread counts, rail details and dimensions remain estimates.
See [Room D evidence, build and test instructions](docs/room-d-reconstruction.md).

For the dedicated **Room B 3D review**, double-click
`3d-models\preview-room-b.cmd`, or open the built
`.asset-work\room-b-reconstruction\index.html` in Chrome or Edge. It uses saved
plan annotations and camera positions, with 38 selected objects, 39 reference
views and four supported openings. No further photograph analysis is required
to rebuild. See [Room B build and test instructions](docs/room-b-reconstruction.md).

Double-click `3d-models\preview-current.cmd`, or run
`.venv\Scripts\python tools\reconstruct_building.py` and open
`.asset-work\building-reconstruction\index.html` in Chrome or Edge. Install the
existing room environment from `requirements-rooms.txt` first. Save editor drafts
before rebuilding. The study reads current boundaries/corrections and saved
annotations without modifying them, and requires no server or network.

Floor 1 now uses the same nine detailed room studies as the furnished floor
overview, including fitted interiors, furniture and Room D's grand stairs and
gallery. **Objects** starts enabled; turn it off to hide furnishings while keeping
the architecture and stairs. Rebuild with the command above and refresh the page
to see the changes. Published versioned reviews preserve their release contents.

Floor 3 also reuses its seven detailed room studies in the current building
preview. Its drawing-schedule elevation is 10.96645 m above F1 main finish;
clear heights, materials and furniture profiles remain estimates. The saved V
name is retained even though its evidence shows a bed. Editor annotations and
active spatial adapters are preserved.

Select **Walk** in the building preview to go through the house at eye height
(1.65 m). Walls, stair rails and ledges stop you; cut door openings and the
modelled stairs are open. Use W/S or Up/Down to walk, A/D to sidestep,
Left/Right or drag to look, Shift to run and Page Up/Page Down to change level.
Double-click a floor to stand there. Esc restores the study view. Furniture and
door leaves do not block. See the
[walk-through rules](docs/specifications/building-reconstruction.md#walk-through).
Rebuild the preview to load it.

For **House VR on Quest 3**, connect the headset by USB and double-click
`3d-models\preview-vr.cmd`. Quest Browser opens the preview; select **Enter VR**
to start on the East 71st Street footpath. Use the left stick to move, the right
stick left or right to turn 30°, the right stick up or down to change floor, and
hold Y to return to the footpath. Add `--wifi` to unplug the cable after the
first connection. See
[House VR setup, controls and checks](docs/house-vr.md).

For **3D issues**, open the building preview from the local review server. In
**Walk** or the 3D study, choose **Issues** → **Flag an issue**, or press **M**
from the canvas. Click the affected surface, describe what should change, and
optionally attach up to three PNG, JPEG or WebP images (16 MiB total). The click
records the viewpoint. Use **Move draft pin** to capture another position and
view before saving. Select a saved issue or click its pin, then choose **Jump to
viewpoint**. A saved Walk view resumes walking if the spot is still clear.
Issues and photos live in the local SQLite review database and its backups.
Rebuild the preview and restart the review server to load the issue tools.
Run `node tests\building-issues-browser.cjs` to exercise the workflow against
a disposable database. See [the storage and viewpoint decision](docs/decisions/0054-building-issue-reports.md).

Inspect **all ten levels, Subcellar through Roof**, together or separately, with exploded floors, cutaway/full walls,
candidate door/window/passage cuts and estimated stair cavities. Select rooms
and object markers for details and original linked photos. Turn off both
**Separate floors** and **Cutaway** to rejoin the building: estimated upper wall
bands reach the next slab at the drawing elevations. These bands are hidden in
separated, cutaway and individual-floor views, retaining the room-study heights.
Enable **Street level** in the whole-building 3D view for a large translucent
reference plane at the drawing's sidewalk elevation, 1.524 m below the F1
finish. It stays at that elevation when floors separate and lets the basement levels remain
visible. The plane is off by default and its extent is illustrative.

**Exterior facade**, **Cutaway** and **Separate floors** keep the current camera position.
Each level in **Explore the house** has a checkbox that shows or hides it in the
whole-building view. **Elevator** shows the lift shafts as translucent tubes.
**Outside view** starts with joined floors, full walls and the textured exterior.
Use **Cutaway** or **Separate floors** there to expose the interior in place.
**Surroundings** shows the street, sidewalks, trees and neighbouring buildings
in any 3D view, including individual floors and views with the facade hidden.
The roadway has a painted **71st Street** marking near the house.
The entrance and street stay aligned as floors separate. Floors show plan-view materials made from the
floor-covering snips; see [Floor covering references](docs/floor-coverings.md#3d-previews).
Street layout, neighbour sizes and material sizes are illustrative.

Enable **Exterior facade** in **Whole building → 3D study** to enclose the house
in a photo-based shell: three-bay limestone front, arched entrance, balconies,
slate mansard and dormers, setback terrace, separate roof bulkheads, east court
and hipped skylight. The rear window groups and basement exterior stair follow
the 2010 facade inspection drawings. The model uses the existing floor elevations
and approximate exterior dimensions. References are linked in the sidebar.
**Separate floors** moves each facade section with its
floor, and **Cutaway** trims the facade to expose the interiors. Individual floors
show their own facade section; source plans temporarily hide it. Interior objects,
names and camera controls remain available. Rebuild
with the command above and refresh the page. Saved room geometry is preserved.

Subcellar, Cellar, F7 and Roof
use explicit provisional registrations in the study. Cellar's historic elevator
has a 7.9 m alignment discrepancy, shown in the viewer and build report. Subcellar
has a schematic mechanical shell and two core traces; your editor rooms remain
untouched. Roof surfaces have stepped heights, capped bulkheads and an open-to-below area.
The original viewer and GLB/DAE exports remain available. Heights, inferred walls
and stair cores are preview estimates; service-stair photo counts do not set
flight geometry. See the [build, replay and test instructions](docs/specifications/building-reconstruction.md).

Press **F** for a canvas-only fullscreen view, hiding all panels, navigation and
overlays. Press **F** again or **Escape** to restore them; the current camera view
is preserved. Rebuild and refresh an already-open preview to load this control.

Verify with `.venv\Scripts\python -m unittest discover -s tests -p test_building_reconstruction.py`
and `node tests\building-reconstruction-browser.cjs` after building the study.

The [next-stage plan](docs/3d-next-stage-plan.md) prioritises a first-floor
door/passage and targeted internal-wall pass, followed by windows. It separates
owner curation from generator fixes, vertical/stair research and later furnishings.

## Editor reference plans

**V2 plans.** Every level now shows the straightened v2 plans from
`house-plan/_base-floorplans-v2/`, in one 1,600 × 2,800 px frame at 24 px per
ft. The FBI-marked plan is the master for saved positions. Choose other plans,
such as demolition or air-conditioning plans, as display-only overlays from the
**Plan layer** menu beside **Viewing aid**. The ruler button next to **Zoom out**
(**Show measurement guides**) draws the footprint guide. Saved
data was moved to the new frame automatically. The per-level notes below
describe the earlier editor backgrounds and their native frame sizes. Their
rebuild scripts and `*-editor-reference.json` records stay as provenance. See
[the v2 re-base notes](docs/v2-floorplan-rebase.md), which also explain how to
add an overlay.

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
See [source, rebuild and test details](docs/room-subcellar-report.md) and the
[Estate Manual floor terminology](docs/estate-manual-levels.md), which supports
B2/Subcellar and B1/Cellar while identifying Zone 7 as Roof.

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

CELLAR also offers **Plan layer → Labelled historic plan (approx.)**, using the
owner-supplied drawing labelled “Basement Floor Plan”. Switch back with **Current
plan**; **Full drawing** opens the complete supplied image. The alternative is
approximately aligned: room proportions, partitions and stairs differ from the
current plan. It is a comparison reference; saved coordinates remain in the
current trace frame. The choice survives floor switches in the current page.
Save drafts, restart the review server and refresh after updating. Rebuild with
`.venv\Scripts\python tools\prepare_cellar_alternative.py`; registration and
provenance are in `house-plan/_spatial-reference/cellar-historic-reference.json`.

F5 in the room-review editor uses `floor5_editor_base_v2.png`, the supplied
revised drawing registered to the existing 1344 × 2400 coordinate frame.
Refresh the page to load the new image URL.
Rebuild from the included `floor5_editor_source.jpg` with
`.venv\Scripts\python tools\prepare_floor5_reference.py` in the room
environment. Source hashes and registration are recorded in
[`floor5-editor-reference.json`](house-plan/_spatial-reference/floor5-editor-reference.json).

F2 uses the clearer EFTA00025133 scan as a registered editor background. The original 1344 x 2400 trace, SVG, transforms and saved annotation frame remain unchanged; alignment is provisional. Save drafts, restart the review server and refresh to load it. To rebuild from the local `house-plan/_Other-floorplans/F2--EFTA00025133.pdf`, install `requirements-contact-sheet.txt` and run `.venv\Scripts\python tools\prepare_floor2_reference.py`. Source/frame hashes and the replayable homography are in `house-plan/_spatial-reference/floor2-editor-reference.json`.

F6 uses the clearer EFTA00025136 scan as a registered editor background. The original 1344 x 2400 trace, SVG, transforms and saved annotation frame remain unchanged; alignment is provisional. Save drafts, restart the review server and refresh to load it. To rebuild from the local `house-plan/_Other-floorplans/F6--EFTA00025136.pdf`, install `requirements-contact-sheet.txt` into the room environment and run `.venv\Scripts\python tools\prepare_floor6_reference.py`. Source/frame hashes and the replayable homography are in `house-plan/_spatial-reference/floor6-editor-reference.json`.

F3 uses the clearer EFTA00025132 scan as a registered editor background. The original 1344 x 2400 trace, SVG, transforms and saved annotation frame remain unchanged; alignment is provisional. Save drafts, restart the review server and refresh to load it. To rebuild from the local `docs/_other-floorplans/F3--EFTA00025132.pdf`, install `requirements-contact-sheet.txt` into the room environment and run `.venv\Scripts\python tools\prepare_floor3_reference.py`. Source/frame hashes and the replayable homography are in `house-plan/_spatial-reference/floor3-editor-reference.json`.

F4 uses the clearer EFTA00025134 scan as a registered editor background. The original 1344 x 2400 trace, SVG, transforms and saved annotation frame remain unchanged; alignment is provisional. Save drafts, restart the review server and refresh to load it. To rebuild from the local `docs/_other-floorplans/F4--EFTA00025134.pdf`, install `requirements-contact-sheet.txt` into the room environment and run `.venv\Scripts\python tools\prepare_floor4_reference.py`. Source/frame hashes and the replayable homography are in `house-plan/_spatial-reference/floor4-editor-reference.json`.

The **Seventh floor (F7)** is a new, independent editor floor from EFTA00258226
(drawing A-108). Its native plan is cropped and rotated 90 degrees clockwise,
with the street/front at the bottom. No regions have been traced. Run
`.venv\Scripts\python tools\rooms.py extract --floor floor7`, refresh the editor
and [select F7](http://127.0.0.1:8765/?floor=floor7). Use **Base boundaries and
room assignments** to draw regions, then name them in the editor. Coordinates
use the new 860 x 1260 pixel frame; scale, building alignment and elevation
remain unresolved. Rebuild the exact image from the supplied local PDF with
`.venv\Scripts\python tools\prepare_floor7_reference.py` after installing
`requirements-contact-sheet.txt`. See the [seventh-floor reference](docs/room-floor7-report.md).

The **ROOF** level is selectable from its own cropped and rotated EFTA00258227
reference, with no predefined regions. Run `.venv\Scripts\python tools\rooms.py
extract --floor roof`, refresh the editor and select **ROOF**, or open
`?floor=roof`. Draw regions using **Base boundaries and room assignments**.
The new 1340 x 2260 pixel frame preserves the existing Roof collection/stair
identifiers; scale, elevation and building alignment remain unresolved. See the
[roof reference](docs/room-roof-report.md). Rebuild from the supplied local PNG
with `.venv\Scripts\python tools\prepare_roof_reference.py`.

## Editor and building links, collapsible panels (unreleased)

The room evidence review header has a **Building reconstruction ↗** link. It
opens the 3D building study at the current floor, served by the review server
at `/.asset-work/building-reconstruction/index.html`. Build the study first
with `.venv\Scripts\python tools\reconstruct_building.py`. The building study
and both stair studies have a **Room evidence review ↗** link that opens the
editor at the selected floor. From a `file://` preview the link uses the default
address `http://127.0.0.1:8765/`; start the review server first. Packaged
releases do not include the editor link.

Two buttons at the top right of the plan canvas collapse the editor panels
independently: **U** hides or shows the top toolbars, **L** hides or shows the
bottom panel. **P** still toggles the reference panel. Keyboard shortcuts for
tools continue to work while the toolbars are hidden. Restart the review server
and refresh the page after updating.

## Plan object controls (unreleased)

For an irregular wall, use **Draw polygon** (**9**), click the corners of its
footprint and press **Enter**. Select **Convert to wall** in the object controls,
then **Save annotation**. You can also convert an existing polygon. Rebuild the
3D preview to see the saved footprint as a wall.

Room Evidence Review now has separate **Arch objects** (walls, doors, windows,
open-space markers) and **Plan objects** (furniture, fixtures, stairs) visibility
checkboxes. Open **Plan object settings** (gear at the plan's top right) to set wall
fill colour, outline colour and opacity; this browser remembers the preference.
Walls, doors and windows lock immediately after drawing, including existing saved
objects: drag them to pan, or hold **Ctrl** throughout a drag to move or resize.
Furniture remains freely movable. Selection, numeric controls and keyboard editing
remain available. Focus the plan and press **Alt+Numpad** to align the selected
object to screen directions: **7/8/9 = NW/N/NE**, **4/6 = W/E**, **1/2/3 = SW/S/SE**.
This follows the keypad even when the plan is rotated and works with Num Lock
on or off; top-row numbers keep their existing tool shortcuts. Undo and save
work as usual. See the [editor guide](docs/room-annotation-editor.md).
Verify with `node --test tests/plan-object-controls.test.cjs` and
`node tests/review-annotations-browser.cjs`.
For focused Open Space visibility coverage, run
`node tests/review-annotations-browser.cjs --open-space-visibility-only`.
For polygon wall conversion and persistence, run
`node tests/review-annotations-browser.cjs --polygon-wall-only`.

## Boundary vertex insertion (unreleased)

With **Show draggable vertices** enabled for a physical space, Ctrl+click
(Cmd+click on Mac) near its outline to add a vertex on that segment, then drag
the new handle to reshape it. This also works on holes and disconnected parts,
including while zoomed or rotated. Enter the reviewer and review note, then
**Save authored correction** and **Regenerate selected floor** to refresh the
extracts. See the [boundary editing guide](docs/base-boundaries.md#reshape-an-existing-boundary).
Verify with `node tests/rooms-browser-smoke.cjs`.

## Review catalog and editor controls (2.18.0)

In **Object Index**, select **Export saved catalog (HTML)** to download a single
offline summary of saved items across all floors. Save drafts first, then open
`9E71-saved-catalog.html` in a browser. Objects are sorted by numeric Object ID;
reference images and linked EFTA photographs are embedded as viewing copies up to 1600 pixels
and can be enlarged. The catalog also includes cameras, annotations, covering
samples, room names, boundaries/corrections, photo associations and revision
history. Missing images are listed as warnings. Large photo collections can
produce large HTML files. See the [catalog contract](docs/specifications/review-catalog.md).

Select **Export Auction catalog** to download `9E71-auction-catalog.html` with
saved objects that have an Auction Ref, sorted by floor, room and auction
reference. The HTML includes linked EFTA document numbers and embedded object
reference images.

Verify with `.venv\Scripts\python -m unittest discover -s tests -p test_review_catalog.py`.

In the room-review editor, use the **Thumbnail size** slider above **Thumbnails**
or **Remaining photos** to switch between a compact grid and large images for
comparing details. Sizes range from 100 to 600 pixels and adapt to the available
pane width. Both views share the setting, which is remembered in this browser.
Refresh the editor after updating to load the control. Verify with
`node tests/review-layout-browser.cjs`.

## Independent floor plan annotations (2.17.0)

Start the existing editor with `.venv\Scripts\python tools\rooms.py review`.
After updating, restart the review server and refresh the page. The **Annotations**
toolbar adds Select, Arrow, Text, Callout, Line, Rectangle and Ellipse. Click to
place text; drag to draw the other types. Use Select to move annotation bodies,
drag arrow/line endpoints, resize boxes or drag their rotation handle. Rotation
is also editable in **Annotation properties**. Callout text moves independently
of its target; dragging its leader moves both together. Double-click text or a
callout to edit multiline text in the properties panel.

Properties include colour, stroke width/pattern, font size/bold, optional text
background/shape fill, opacity, arrowhead, research notes and EFTA references.
The last styles are remembered in this browser. The **Annotations** display flag
and **Lock annotations** are independent viewing/editing controls. Annotations
can cross rooms and extend outside the plan; they never belong to a room.
While Select or a drawing tool is active, underlying plan objects are protected.
Drag blank space to pan; Escape cancels a gesture/tool or deselects. Switch back
to an existing camera, plan-object or Pan tool to resume architectural editing.

Use **Save annotation** or **Save all annotations** (Ctrl/Cmd+S while annotating).
Delete stages a removal; save it to persist. Ctrl/Cmd+Z undoes, Ctrl/Cmd+Shift+Z
or Ctrl/Cmd+Y redoes, Ctrl/Cmd+D duplicates, and arrow keys nudge (Shift: 10 px).
Undo/redo spans annotation edits on the current floor, including saved changes;
it resets on floor change or page reload. Persisted revision history, JSON export
and database backups include all markups. Database version 4/export 1.7.0 adds
markups without changing existing cameras, plan-object IDs or research files;
upgrading version 1–3 databases first creates a complete backup.

Verify with `.venv\Scripts\python -m unittest discover -s tests -p test_review_annotations.py`
and `node tests/plan-markups-browser.cjs`. The browser test uses a disposable
database and covers creation, endpoint editing, save/reload, visibility/locking,
callout independence and preservation of existing data. See the
[annotation contract](docs/specifications/plan-markups.md).

## Auction image downloader

The independently packaged [auction image CLI](cli/auction-images/README.md),
version **0.2.0**, downloads known Invaluable and LiveAuctioneers lot galleries
without AI calls. It preserves source-list notes and original image bytes, records
dimensions/provenance, and resumes verified downloads with a manifest and CSV report.
Each lot has its own folder for its page, images and metadata.
`auction-images organize` migrates older flat downloads offline with an original-layout backup.
Unsupported sites and listing pages are reported for attention. See the
[adapter authoring guide](cli/auction-images/ADAPTERS.md) to add another auction site.

```cmd
uv tool install --editable .\cli\auction-images
auction-images download docs\research\STILL_TO_EXTRACT-3.md --limit 2
auction-images download docs\research\STILL_TO_EXTRACT-3.md
```

The default `auction-downloads/` output stays local and is ignored by Git. Package
installation, optional browser mode, output semantics and test commands are in
the linked guide. This tool does not change the room editor's object records.

## EFTA PDF CLI tools

The independently packaged [EFTA CLI](cli/efta/README.md), version **0.2.0**, reads
lower-right page stamps to correct single-page filenames while preserving your
suffixes, or split multi-page PDFs into canonically named pages. Rich provides
coloured progress/results; uncertain files remain unchanged and are reported.
Splitting validates all pages before publishing a complete output folder and
preserves the source PDF. Commands preview by default:

```cmd
uv tool install --editable .\cli\efta
efta rename "D:\PDFs"
efta split "D:\PDFs"
efta process "D:\PDFs"
efta process "D:\PDFs" --extract-images
```

`process` automatically splits multi-page PDFs and renames single-page PDFs in
one scan. Add `--apply` to perform verified changes, or `--recursive` for subdirectories.
The optional `--extract-images` switch also saves each validated visible page as
an EFTA-named PNG beside its source PDF, including text documents and redactions.
During apply, interactive shells also preview each exported PNG using `mcat`
when available on `PATH`; add `--no-image-preview` to disable this.
Every run saves a CSV report and JSONL journal; `efta undo JOURNAL --apply`
restores checked filename changes. See the package guide for installation without
uv, reports, colour controls, limitations and tests. Future function-specific
packages belong under [`cli/`](cli/README.md), separate from editor scripts.

## Rebuild assets after cloning

Install **Python 3.12**, **Poppler 26.09.0** (`pdfimages` on PATH), and **Chrome or Edge** for DOJ downloads. Python 3.10+ syntax is supported; exact extraction bytes are pinned to the tested Poppler build. On Windows, install Poppler with `winget install --id oschwartz10612.Poppler --exact --version 26.09.0-0 --source winget`, then add its `Library\bin` directory to PATH or pass `--pdfimages "path\to\pdfimages.exe"`.

Create a fresh environment and install the pinned dependencies:

```cmd
uv venv --python 3.12
uv pip install -r requirements-assets.txt
```

Without uv:

```cmd
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-assets.txt
```

Fetch the **full collection** from DOJ:

```cmd
.venv\Scripts\python tools\setup_assets.py --source doj
```

A visible browser opens. Complete DOJ age verification yourself, then press Enter in the terminal. Sessions are temporary. For Edge add `--browser-channel msedge`. Acquisition is throttled to at least two seconds between requests; a fresh full download therefore takes at least 50 minutes, plus transfer and extraction time. Interrupted runs reuse completed verified files. Different existing files are preserved and reported as conflicts.

Alternatively, install from a local PDF archive. This uses the same pins and extracts images from the PDFs; it does not require pre-extracted PNGs. Repeat `--archive` for additional archive roots:

```cmd
.venv\Scripts\python tools\setup_assets.py --source local --archive "path\to\archive" --archive "path\to\other-pdfs"
```

For faster local extraction, add `--concurrency 4`. This prepares at most four documents at once; online request throttling still applies.

Inspect and verify the installation:

```cmd
.venv\Scripts\python tools\setup_assets.py --dry-run
.venv\Scripts\python tools\setup_assets.py --verify
.venv\Scripts\python tools\setup_assets.py --offline
.venv\Scripts\python tools\setup_assets.py --report
```

The default scope is **all 1,501 PDFs**: EFTA00000001–EFTA00001498 and EFTA00257881, EFTA00258225, EFTA00258277. It creates **3,006 distinct asset targets**, including every file in the 1,515-file reference layout. The additional 1,491 source PDFs live in `assets/pdfs/`; the ten PDFs already belonging to reference folders stay there. Browser downloads are cached under `.asset-cache/pdfs/`. All source PDFs, PNGs, caches and environments are ignored by Git.

For the smaller viewer-only installation, add `--scope plans` to setup, verification and inspection commands. It selects the seven floor-plan sheets and their 14 raw/upright PNGs. `--document EFTA00000001` limits any scope to a specific ID (repeatable). `--root` selects an isolated destination; default paths follow the checkout, regardless of the current terminal directory.

The [EFTA catalogue](docs/efta-catalog.md) and [JSON snapshot](assets/efta-catalog.json) preserve your folder placement and exact filenames. The [full manifest](assets/reference-manifest.json) pins every PDF and generated image; [the architectural manifest](assets/manifest.json) preserves the smaller reviewed subset. Fetching local references does not approve them for redistribution. No code/model licence has been selected.

The [published contact sheet](docs/efta-contact-sheet.pdf) contains 172 pages of image thumbnails. It is the historical pre-reorganization snapshot; filenames remain the same, while current paths are in the catalogue. See the [asset pipeline](docs/asset-pipeline.md) for rebuilding it with current paths and details of extraction and provenance.

### Directory migration from 1.x

Version 2.0.0 intentionally changes asset paths: floor/reference directories move under `house-plan`, `_3D-models` becomes `3d-models`, the standalone viewer moves into `3d-models`, and geometry JSON moves into `house-plan`. Update scripts or external links that use those paths. Root `index.html` and `9E71_3d_viewer_offline.html` remain compatibility redirects.

## File index

Open `index.html` as the starting page. Choose a floor, then switch between its SVG plan, trace-check image, upright source image and original PDF. Zoom image previews or use **Open full size** to open the selected file in a new tab. The basement has source images and a PDF, but no extracted SVG or trace-check image; the index shows its source image automatically.

Switch to **3D model & walkthrough** to use the embedded viewer. Switching back to plans preserves the viewer's camera and walkthrough position. Plan selection and 3D floor selection are independent: use the viewer's floor controls inside 3D. Model downloads and the traced geometry JSON are also linked in the sidebar. The standalone viewer includes a **File index** link back to this page.

Keep the project directory layout together; the application index is `house-plan/index.html`. The index works directly from disk without installation or a server. PDF previews depend on the browser's built-in PDF support; **Open full size** is also available.

## Open the viewer

Open `3d-models/9E71_3d_viewer_offline.html` in a desktop browser with WebGL enabled. No installation, build, server or account is required. Geometry, JavaScript and navigation data are embedded in the HTML, so it can be copied and opened on its own. The existing Google Fonts stylesheet is optional; system fonts work offline.

Choose **Walk inside**. The camera starts on the first floor at an eye height of **1.65 metres / approximately 5 ft 5 in**, walking at 4.2 ft/s (1.28 m/s). The camera follows the existing lowered entrance and its steps.

| Control | Action |
| --- | --- |
| ↑ / ↓ or W / S | Walk forward / backward |
| ← / → | Turn left / right |
| A / D | Sidestep left / right |
| Drag the 3D view | Look around, including up / down |
| Page Up / Page Down or R / F | Move up / down one floor |
| Floor selector / floor buttons | Select any of the seven floors |
| Zone selector | Jump inside a letter-coded area on the current floor |
| Click floor map | Relocate to a valid floor area |
| Esc / Exit walk | Restore the previous orbit view |

The indicator displays the search-zone code containing your current position. Repeated letters are preserved: one search zone can include several spaces. **—** means no code was assigned at that position. The minimap shows the current position and direction, with the street at the bottom. The zone selector distinguishes separate polygons that share a code as “area 1”, “area 2”, etc.

## Model limits and configuration

The existing interior partitions have **no door openings**. Walkthrough therefore allows passage through partitions, briefly fading walls while the camera is inside them. This is an exploration aid, not a reconstruction of door locations or realistic routes. Floor outlines and existing shaft/void holes constrain movement with a small body margin. Unmodelled stairs/elevators are traversed using the floor controls; the roof is available in orbit mode only.

Floor changes preserve your plan position when it is safe; otherwise they choose a nearby supported point outside a wall. Walk mode shows the current floor at full wall height without floor spread. Leaving it restores the orbit camera, spread, wall-height settings, and floor visibility. Orbit preset buttons also exit walk mode.

Room boundaries and codes come from `house-plan/9E71_all_floors_geometry.json`; they are not inferred from the nearest label. Untraced spaces remain unlabelled. The source drawings and tracing retain their original accuracy limitations, including the older basement layout and estimated elevations. See the viewer's estimate notes for details. This update does not alter the exported GLB/DAE geometry.

Navigation constants (`EYE_HEIGHT`, `RADIUS`, movement speed) and the walkthrough implementation are embedded in the viewer. After changing traced source polygons, refresh the embedded lookup data with Python 3:

```cmd
python tools\embed_walk_data.py
```

No third-party Python or Node packages are required. The script refreshes navigation boundaries only; it does not regenerate the original model meshes.

## Room extraction and review

Click an existing object's shape on the plan or choose it in the object picker to select it without switching views. When you open **Object Index**, its row is already selected and scrolls into view; if the table is already visible, it follows the selection immediately. A search that hides that object is cleared when revealing its row. Use **Photo and annotations** to open the selected object's editor.

**Permanent Object IDs and reference images (2.15.0):** each saved plan object has a copyable `Object_####` ID, independent of its name. Existing objects receive IDs automatically when the upgraded review server starts. New objects receive an ID on their first successful save. Renaming, deletion and restoration preserve the ID, and duplicates receive their own IDs. Object Index searches and sorts these IDs. Copy a screenshot, select an object, then click its empty reference preview beside **Object notes**. Confirm the browser's clipboard prompt if it appears. You can also focus the paste field or Object notes and use **Ctrl+V** (**Cmd+V** on Mac). Use the trash icon to remove the reference image. Click **Save annotation** or **Save all annotations** to keep the reference change. Click a populated preview or index thumbnail to enlarge it. Floor-covering paste requires focus on the plan or its covering controls. Restart the review server and refresh the page after upgrading. The upgrade creates a database backup before assigning existing IDs, and subsequent backups and JSON exports include saved images. See [the identity/image contract](docs/specifications/object-references.md).

**Open linked photo**, the image button immediately after **Object ID**, loads the selected object's first available supporting photograph using the same photo links as the Object Index Open/Go to action. It keeps the object selected, preserves drafts and plan position, and is disabled when no linked photograph is available.

**Required review fields:** geometry corrections require their own Reviewer and Review note; boundary additions/assignments require Reviewer, Evidence reference and Note. Missing or whitespace-only values turn red when saving, and focus moves to the first missing field before any request is sent. Highlights clear as values are completed. Correction save errors also appear beside its save controls.

**Object Index**, the third reference-view button after **Thumbnails** (table icon), lists objects across all floors with **Floor**, **Object Name**, **Room It Is In**, word-wrapped **Object Notes**, **Object ID**, a reference **Image**, **EFTA** and **Go to**. EFTA lists linked photograph document numbers without the prefix, leading zeros or image suffix (`EFTA00000014-000` displays as `14`); multiple document numbers are separated by semicolons and objects without EFTA links show a dash. Notes retain their line breaks and include unsaved edits. HTTPS links in notes open in a new tab. Click a data-column heading to sort ascending/descending, or search for a name such as `Blue_checkered_chair`, an EFTA number/full ID, a floor, a room or notes. Duplicate names remain separate rows. **Go to** selects the object's floor and mapped space, brings its footprint into view and opens **Photo and annotations** with the object selected and its first available linked photo. The index includes unsaved edits and retains drafts when switching views. Room names are estimated from footprint centres and current mapped boundaries; holes, unmapped locations and changed reference images remain unresolved. This is a viewing aid and does not save room assignments.

The **Object Index** table excludes walls, doors, windows and open-space markers. Use **Arch objects** to show or hide them on the plan.

Areas without a room-letter designation can also have a **Room name**. Select the physical space, enter its name and save; it displays on its own when **Room Labels** is enabled.

The review header shows the application version after **9E71 · Room evidence review**. Select a room group or physical space and enter a free-text **Room name** below the plan, then click the **Save room name** disk icon. Examples include “Master Bedroom” and “Shower”. A group name appears on every member space unless that space has its own name; clearing a space name restores the group name. Names wrap in smaller print below the large letter, fit within the room, and hide together with letters using **Room Labels**. Unsaved names survive room/floor switching within the page; **Reload saved name** discards the selected name draft. Save before refreshing or closing the page. Names save separately in `house-plan/_room-names.json`, survive extract regeneration and reject conflicting saves from another tab. Restart the review server and refresh the page after upgrading. See [the room-name data contract](docs/specifications/room-names.md).

**Floor context** keeps a reminder that **East 71st Street is at the bottom of every floorplan at 0° view rotation**. The displayed base plan includes a north arrow and approximate building bearings: rear/top NE 030°, right SE 120°, front/bottom SW 210° and left NW 300°. Labels pan and zoom with the plan; **Fit plan** includes them. Bearings follow the project orientation settings; source-alignment caveats remain visible where unresolved.

**Floor Coverings** adds visual landmarks to existing rooms: select a room, capture a floor sample with **Win+Shift+S**, focus the plan and paste with **Ctrl+V**. Expand **Floor covering** below the plan for upload/drop, preview/replacement, image reuse, tile scale, rotation, offsets, opacity and optional source provenance. The layer checkbox or **T** toggles coverings independently of annotations. Original images and portable assignments save automatically under `house-plan/_floor-coverings/`; existing source plans and room geometry stay unchanged. Restart the review server to load the feature. See [usage, storage and tests](docs/floor-coverings.md).

**Image fit** now offers **Stretch** (the default for new coverings and Reset rendering) or **Tile**. Stretch fits one image across the selected room's bounding rectangle or flooring area's rectangle, clipping it to the room, including holes. It can change the image's proportions. Each covering saves its own choice; tile scale is retained but inactive in Stretch. Schema 1.2.0 reads existing 1.0.0/1.1.0 files; legacy saved coverings without a fit choice retain tiling. Restart the server and refresh the page after updating.

For a tiled section within a larger room, click **Draw flooring area**, drag a rectangle and paste/upload its sample. **Covering target** switches between the whole room and its named areas. **Edit flooring areas** enables dragging and corner resizing; Escape finishes. Each area keeps its own texture/provenance and is clipped to its unchanged parent room. **Delete flooring area** leaves the base covering intact. Schema 1.1.0 reads existing 1.0.0 covering data without a migration command.

**Save all annotations** immediately after **Remove saved annotation**, or beside the unsaved-draft count, commits pending camera/object edits across photos, rooms and floors. Both buttons show the pending count. **Ctrl+Shift+S** (Cmd+Shift+S on macOS) also triggers it where supported by the browser; failures remain drafts and are listed for correction.

The [Room A reconstruction trial](docs/room-reconstruction-pilot.md) turns saved annotations into a local 3D study with six door openings, a window, major fixtures/furnishings and selectable estimated photograph viewpoints. Run `.venv\Scripts\python tools\reconstruct_room.py`, then open `.asset-work\room-a-reconstruction\index.html`. Its plan-alignment view compares the existing model and saved annotations with the source trace. Builds read a consistent snapshot without writing to the live database, so an optional door pass across the first floor can continue independently. See the [plan](docs/room-reconstruction-plan.md) and [data contract](docs/specifications/room-reconstruction.md) for scope and estimates.

New [architectural floor and ceiling findings](docs/vertical-dimensions.md) record drawing elevations, exact derived storey heights and room-specific ceiling examples from the two additional PDFs. The source readings and checksums are saved separately from active model settings; plan annotation can continue while the vertical datum and room mappings are reconciled.

The [complete elevation schedule](docs/vertical-dimensions.md#complete-owner-supplied-elevation-schedule)
from `EFTA00258225.pdf` covers Subcellar through Top Chimney, with original
feet/inches, exact metre conversions and ground-relative offsets saved in
[`level-elevations.json`](house-plan/_room-evidence/level-elevations.json).
Recorded on 2026-12-13; the ten-level structural preview now consumes the schedule.
The editor adapters and original viewer/GLB/DAE elevations retain their previous settings.

The complete local architectural collection now lives in `house-plan/_blueprints/`:
five PDFs and 95 Bates-named page PNGs. The [blueprint source review](docs/blueprint-source-review.md)
indexes all pages and identifies floor plans, sections, stairs and interior details
for the next 3D phase. The [machine-readable inventory](house-plan/_room-evidence/blueprints-inventory.json)
preserves exact page paths, PDF positions, image dimensions and checksums.

The [visual annotation editor](docs/room-annotation-editor.md) lets you select a photograph, place/aim an outline camera cone anywhere on a registered plan, and draw named rectangle/polygon furnishing footprints with photo links. Saves go to `house-plan/_review-data/annotations.sqlite3` through the existing server, with revisions, conflict checks, JSON export and backups. These estimates stay separate from original room boundaries and photographic calibration. **Save & next photo** supports gradual F1-A/B curation without spreadsheet entry. Save, undo and remove controls sit directly below photo navigation, with the photo count beside the navigation buttons; the rows wrap on smaller screens.

Enable **Remaining photos** above the plan, or click the count beside **Fit plan**,
to highlight associated rooms and open every remaining photo grouped by room or
collection. Badges describe reference associations, not camera positions; the
same count repeats across a room's physical components. General floor photos
and references without mapped shapes remain in the list. **Outside floor counts**
lists remaining photos with no single known floor (including shared stairs and
connections); these do not contribute to the selected floor total. Counts ignore
gallery filters and include unsaved camera placements/removals on any floor.
Object photo links alone do not position a camera.

Use **Mark irrelevant** on a thumbnail or selected photo to exclude it from
remaining counts. It saves immediately, independently of camera/object drafts,
and preserves the source, placements and links. Restore it with **Mark relevant**
in the photo view, gallery, or **Marked irrelevant · all floors** review list.
Exclusions survive reloads and are included in JSON exports and database backups
(annotation schema 1.6.0 / SQLite schema 3, with a backup before upgrading).
Save existing drafts, restart the review server and refresh to load this feature.
Verify with `node --test tests/floor-photo-count.test.cjs`,
`.venv\Scripts\python -m unittest discover -s tests -p test_review_annotations.py`
and `node tests/review-annotations-browser.cjs` (disposable annotation database).

**Base boundaries and room assignments**, above the review plan, lets you draw a missed physical area or assign an existing unlabelled space to a group such as F3-U. Existing IDs, camera/object annotations and covering assignments are retained. Separate authored files record evidence, revisions and previous assignments; saving regenerates the selected floor. See [the workflow and preservation notes](docs/base-boundaries.md).

With a placed camera selected and the plan focused, use **Left/Right** to rotate, **Shift+Up/Down** to lengthen/shorten its display cone, and **Shift+Left/Right** to narrow/widen its view cone. Changes remain drafts until saved.

After drawing a furnishing rectangle, **Object name** is focused with its suggested name selected. Start typing to replace the name, then save as usual.

Select a scene object and use **Object notes** to record observations specifically about it, then click **Save annotation**. The **Object name** field identifies the selected object. Object notes stay separate from photo notes and can be saved without selecting a photograph.

Use **Auction Ref** in **Photo and annotations** to record an optional auction lot reference, such as `#millea-select-1340`. Save it with the object. The **Auction Ref** column in **Object Index** shows both saved references and unsaved edits, and supports search and sorting. See the [Millea Bros catalog notes](docs/furniture/millea-bros-catalogs/README.md).

Select any plan object and click **Duplicate object** or press **Ctrl+D** (Cmd+D on macOS) with the plan focused. The copy keeps its shape, rotation and details, receives a unique name and appears slightly offset, ready to move and save.

**Place door** and **Place window** add resizable opening spans. Doors use dashed swing symbols with automatic arc sizing, rotation, In/Out and single-leaf Left/Right flips, plus an equal double-leaf option. **Draw wall rectangle** adds internal wall annotations with dark grey outlines and translucent medium grey fill. Walls can be moved, resized and rotated, and appear beneath door/window symbols. These share object naming, photo evidence links, SQLite saving and history; annotation exports are schema **1.5.0**, with existing camera/furnishing records preserved.

**Draw open space** (shortcut **0**) marks an open passage or clear area where the source plan appears solid. Drag a rectangle: its pale fill and dashed teal border distinguish it from walls and furnishings. Rename it immediately, link supporting photos, then save. Move, rotate, resize, duplicate and history work as for other objects. Save current edits and restart the review server after upgrading, then refresh the page to enable saving the new type.

Dedicated **Toilet**, **Sink**, **Bidet**, **Stairs** and **Closet** toolbar buttons draw distinct plan symbols. Drag opposite corners to set their footprint, then move, resize or rotate them using the existing controls. Stairs show illustrative treads and an arrow pointing up the flight; the arrow rotates with the symbol. Save current edits and restart the review server after upgrading to enable these new saved annotation types, then refresh the page.

For an existing rectangular closet, select its footprint, choose **Footprint type → Closet / built-in cupboard**, then **Save annotation**. This retains its ID, geometry, name, notes, photos and reference image; Undo/history can reverse the conversion. Keep doors as separate opening markers on the closet perimeter. Rebuild with `.venv\Scripts\python tools\reconstruct_building.py` (or `3d-models\preview-current.cmd`) to see hollow shells and candidate door cuts/open leaves. Heights, panel thickness and door poses are estimates; no extra descriptive text is required to establish the type. The closet type was introduced in annotation export schema **1.8.0**. See the [closet contract and checks](docs/specifications/closets.md).

Press **K** or choose **Draw benchtop** and drag opposite corners of the worktop.
You can also convert an existing rectangle under **Footprint type**. Enable
**Upper cupboards** where present. Draw a **Sink** inside the benchtop for a
recessed basin, or mark a furnishing footprint **On benchtop** to place it on
the worktop. Save and rebuild the 3D preview. Annotation export schema
**1.9.0** adds these options with SQLite schema **4**. See
[benchtop authoring and reconstruction](docs/specifications/benchtops.md).

To classify a furnishing, draw a rectangle or select an existing rectangular
furnishing, then set **Footprint type** in **Photo and annotations** and save.
Use **Chair-Single** for one seat and **Chair-Couch** for two or more. See the
[furnishing type list](docs/room-annotation-editor.md#furnishing-footprint-types).

The compact floor toolbar uses icon buttons with hover labels and an active-tool highlight. **Viewing aid** sits above the plan with the drawing controls, and the floor-context canvas grows with the window height for more annotation space.

Use the plan **Rotate left/right** buttons for 15° steps, or enter an exact clockwise angle in **Rotation**, to align the plan with the direction you are looking in a photograph. **Reset plan rotation** returns to 0°. The floorplan, objects, cameras, boundaries, coverings and orientation labels rotate together. **Fit plan** fits the rotated view; drawing, dragging and W/A/S/D nudges work in that view. Saved positions and camera headings stay in the original source frame. The angle stays when switching floors or reference views and resets when you reload the page.

On desktop, the photograph/annotation panel matches the floor-context panel height, with spare height given to the reference photo. Use the mouse wheel over a detail in the photo to zoom around it. Images retain their aspect ratio and scroll within the photo area when enlarged. Smaller screens keep the stacked layout.

Click the chevron on the floor-context panel's right edge, or press **P**, to hide or restore the entire photograph/annotation panel. Hiding it gives the plan the full workspace width on desktop; the same control hides the stacked panel on smaller screens. Your choice is remembered in this browser. The selected reference, photo zoom and unsaved edits are retained. **P** follows the workspace shortcut rules below and appears in the **?** reference.

Toolbar shortcuts include **C/G** for camera placement/aim, **1–9** for the shape tools in toolbar order, **V** for pan, **F** for fit, **+/−** for zoom, **[ / ]** for previous/next photo, **Ctrl+S** for save, **Ctrl+Enter** for save-and-next and **Ctrl+Z** for undo (Cmd on macOS). Tooltips show each key; the **?** button opens the full reference. They work in the review workspace and stay inactive in text fields, selectors and sliders.

Select a saved annotation on the plan and press **Delete** to remove it. The plan must have keyboard focus; typing in fields remains unaffected. Removed annotations can be restored through saved history.

Use **Previous photo** and **Next photo / skip** beside the enlarged reference to browse the current photo queue. Both preserve unsaved drafts; Previous is disabled at the first photo.

The [shared-space catalogue](docs/room-shared-spaces.md) adds **Photo collection** and **Source folder** controls for general floor references, Outside, Entryway, grand stairs/mezzanine, service stairs and the spiral staircase. It records 27 collections and 11 level-to-level connections, including Subcellar and Roof plan references. Existing physical-space IDs are retained; connection membership does not locate the camera or supply walkable stair geometry. [Review the service stairs](http://127.0.0.1:8765/?floor=floor1&collection=SERVICE-STAIRS) or [spiral staircase](http://127.0.0.1:8765/?floor=floor3&collection=SPIRAL-STAIR) after regeneration/startup below.

The first-floor pilot follows the [room framework and addenda](docs/specifications/README.md). It reuses SVG identifiers and boundaries, preserves the existing photograph organization, and keeps architectural uncertainty explicit. It produces **nine logical groups A–I and fifteen physical spaces**, including six unlabelled spaces. All seven floor catalogues are released, including floors 5-6 and cellar in version 2.5.0. All seven catalogue floors have independent image registration; uncertain metric alignment remains explicit.

```cmd
uv pip install --python .venv\Scripts\python.exe -r requirements-rooms.txt
.venv\Scripts\python tools\rooms.py extract --floor floor1
.venv\Scripts\python tools\rooms.py validate --all
.venv\Scripts\python tools\rooms.py review
```

On Windows, after setup, double-click **start-server.cmd** in the project folder to start the review server. Keep its window open while using the editor; press **Ctrl+C** to stop it. The launcher uses the project's existing Python environment and works from any current directory. Server options can also be passed from a terminal, for example `start-server.cmd --port 8766`.

Double-click **start-review-and-preview.cmd** in the project folder to serve the
evidence review and current 3D building preview together. The launcher reuses an
existing preview or tries to build it if missing. If the build fails, the evidence
review still starts. Keep the console open and press **Ctrl+C** to stop the server.
[Evidence review](http://127.0.0.1:8765/) ·
[3D building preview](http://127.0.0.1:8765/.asset-work/building-reconstruction/index.html)

Open [the local review page](http://127.0.0.1:8765/) after starting the server. Generated references live under `house-plan/_room-extracts/floor1/`: `contact-sheet.png`, `spaces-contact-sheet.png`, `validation-overlay.png`, `reconstruction.png`, room directories and processing reports. Generated outputs are ignored by Git; authored spatial configuration, evidence annotations and corrections are kept separately. No existing source asset is changed.

[Cellar review](http://127.0.0.1:8765/?floor=cellar) uses the 2019 layout
(`house-plan/_reconstruction/cellar-2019-layout.json`) as its rooms and base plan,
`house-plan/_base-floorplans/cellar_2019_editor_base.png`, in the same 1600 x 2800
frame. **Plan layer** offers the kitchen fit-out with measured sizes, the 2019 plan
with fixtures and codes, the superseded 1988 sheet and the labelled historic plan.
The building study takes the Cellar rooms, doors, openings and kitchen fit-out
(rough boxes) from the same layout. The earlier 1988-based boundaries and
corrections are kept in `house-plan/_room-boundaries/_superseded/` and
`house-plan/_room-corrections/_superseded/`. After editing the layout, run
`.venv\Scripts\python tools\prepare_cellar_2019_plan.py` and
`.venv\Scripts\python tools\rooms.py extract --floor cellar`. To redraw the base plan
too, add `--editor-base`, then run
`.venv\Scripts\python tools\repin_floor_frame.py --floor cellar` so that saved objects
follow the new image. The [Cellar layout review](docs/cellar-layout-review.md)
records the evidence and open questions.

See [discovery and revised plan](docs/room-extraction-discovery.md), [coordinate conventions](house-plan/_spatial-reference/coordinate-system.md), and [commands, review and unresolved issues](docs/room-extraction.md). To move an EFTA photo, open its thumbnail, expand **Reassign room**, choose a room on its current floor and click **Reassign room** (save/link icon). Use **Reassign & next** to work through the current queue, change **Floor** for another level, or **Undo room reassignment** to restore its previous assignment. Room names appear alongside IDs. Changes update galleries and remaining-photo counts immediately and persist through restarts and extraction. Restart the review server and refresh to load the new controls. See the [reassignment workflow](docs/room-extraction.md#reassigning-a-photograph-to-another-room-or-floor). The unregistered original photo produces no aligned `_plan.png`; metric scale and room B's curved outline remain estimates. Photo folder placement and room-sign evidence do not establish camera location or viewing direction.

The [additional-floor continuation plan](docs/room-continuation-plan.md) sequences floors 2–6, then cellar, with independent registration, stable components and review checkpoints for each floor.

**Floor 2 (approved for release 2.2.0):** six logical groups J–O and ten physical spaces, including four unlabelled stair/elevator entities. [Open floor 2](http://127.0.0.1:8765/?floor=floor2) after starting the review server. Run `.venv\Scripts\python tools\rooms.py extract --floor floor2` and see the [second-floor report](docs/room-floor2-report.md). Floor 2's elevation remains unresolved. See the [basis-migration instructions](docs/room-extraction.md#correction-basis-migration) before upgrading existing authored reviews.

**Floor 3 (approved for release 2.3.0):** seven logical groups P–V and 25 physical spaces, including two components each for P/R and sixteen unlabelled outlines. [Review floor 3](http://127.0.0.1:8765/?floor=floor3), run `.venv\Scripts\python tools\rooms.py extract --floor floor3`, or read the [third-floor report](docs/room-floor3-report.md). Photograph associations remain at logical-group level.

**Floor 4 (approved for release 2.4.0):** four logical groups W–Z and twelve physical spaces, including two components each for X/Z and six unlabelled outlines. [Review floor 4](http://127.0.0.1:8765/?floor=floor4), run `.venv\Scripts\python tools\rooms.py extract --floor floor4`, or read the [fourth-floor report](docs/room-floor4-report.md). The stair-hall open-to-below annotation, inferred setback, W/X-02 source overlap and uncertain W reading remain explicit review concerns.

**Floor 5 (release 2.5.0):** seven logical groups AA–GG and fourteen physical regions, including three FF components and five unlabelled outlines. [Review floor 5](http://127.0.0.1:8765/?floor=floor5), run `.venv\Scripts\python tools\rooms.py extract --floor floor5`, or read the [fifth-floor report](docs/room-floor5-report.md). The circular stair/skylight figure, handwritten labels and six-foot mansard setback remain uncertain.

**Floor 6 (release 2.5.0):** two logical groups HH/II and nine physical regions, retaining II’s three components, the open-to-below court and exterior terrace. [Review floor 6](http://127.0.0.1:8765/?floor=floor6) or read the [sixth-floor report](docs/room-floor6-report.md).

**Cellar (release 2.5.0):** six logical groups JJ–OO and ten physical regions, with three JJ and two NN components. [Review cellar](http://127.0.0.1:8765/?floor=cellar) or read the [cellar report](docs/room-cellar-report.md). Metric/building alignment remains unresolved; PP photo associations do not create an SVG room.

```cmd
.venv\Scripts\python -m unittest discover -s tests -p "test_room*.py"
.venv\Scripts\python -m unittest discover -s tests -p "test_prepare_floor1_reference.py"
.venv\Scripts\python -m unittest discover -s tests -p "test_prepare_subcellar_reference.py"
node tests\rooms-browser-smoke.cjs
node tests\review-annotations-browser.cjs
node tests\plan-markups-browser.cjs
node tests\review-layout-browser.cjs
node tests\reference-paste-firefox.cjs
node tests\floor-coverings-browser.cjs
.venv\Scripts\python -m unittest discover -s tests -p "test_review_annotations.py"
node --test tests\object-index.test.cjs tests\duplicate-object.test.cjs tests\save-all-annotations.test.cjs
.venv\Scripts\python -m unittest discover -s tests -p "test_floor_coverings.py"
node --test tests\save-all-annotations.test.cjs tests\duplicate-object.test.cjs tests\floor-photo-count.test.cjs
node --test tests\object-index.test.cjs
node --test tests\photo-assignments.test.cjs
```

## Viewer and asset validation

With Node.js 22 or later:

```cmd
node --test tests\walkthrough.test.cjs
node --test tests\index.test.cjs
node tests\browser-smoke.cjs
```

The geometry tests cover embedded-script syntax, source-data fidelity, zone lookup, entrance height, floor-edge/shaft constraints, floor switching and arrival inside every coded polygon. The browser smoke test launches an isolated, hidden Chrome/Edge profile, checks actual WebGL rendering and keyboard events, visits all coded areas, verifies orbit restoration and compact layout, and writes desktop and compact previews to `.asset-work/browser-previews/walkthrough-preview.png` and `.asset-work/browser-previews/walkthrough-mobile-preview.png`. Set `CHROME_PATH` if the browser is installed elsewhere. Its temporary instrumented HTML and browser profile live under the OS temporary directory; the production viewer exposes no testing global.

Architecture rationale: `docs/decisions/0001-offline-walkthrough.md`.

Index tests check every file link and the source-sheet mapping. The browser smoke test also checks index previews, format switching, zoom, embedded PDFs, retained 3D iframe and compact layout. Index screenshots are written to `.asset-work/browser-previews/index-preview.png` and `.asset-work/browser-previews/index-mobile-preview.png`.

Asset tests and clean-checkout staging:

```cmd
.venv\Scripts\python -m pip install -r requirements-contact-sheet.txt
.venv\Scripts\python -m unittest discover -s tests -p "test_*.py"
.venv\Scripts\python tools\stage_checkout.py --stage .asset-work\clean-checkout
```

The Firefox reference-paste check requires an installed Firefox (default `C:\Program Files\Mozilla Firefox\firefox.exe`; override with `FIREFOX_PATH`). It uses an isolated browser profile, annotation database and floor-covering directory, and writes a temporary test image/text to the system clipboard.

Node index tests and browser smoke require at least `--scope plans` assets installed. Python unit tests use synthetic PDFs/images. See [installation evidence](docs/installation-report.md) for the tested scope and remaining live-network limitations.

## Batch a separate file directory

`tools/split_files.py` previews batches of at most 2,000 loose files by default.
Pass an explicit source directory; add `--apply` to move files without renaming
or overwriting them. Rerun with the same batch size to resume. Existing indexes
that use the old paths need updating. For example:

```cmd
.venv\Scripts\python tools\split_files.py "D:\archive\images" --files-per-dir 2000
.venv\Scripts\python tools\split_files.py "D:\archive\images" --files-per-dir 2000 --apply
.venv\Scripts\python -m unittest discover -s tests -p test_split_files.py
```
