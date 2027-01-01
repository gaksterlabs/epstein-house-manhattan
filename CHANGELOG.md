# Changelog

All notable changes are recorded here using Keep a Changelog conventions. This project follows Semantic Versioning 2.0.0; the supplied viewer was unversioned before this update.

## [Unreleased]

## [2.21.0] - 2027-01-01

### Added

- Add a walkable 3D model of the 2019 Cellar, built from
  `house-plan/_reconstruction/cellar-2019-layout.json` by
  `tools/build_cellar_2019_model.py`. It has an orbit view, a walk mode and
  WebXR for Quest Browser. `3d-models/preview-cellar-2019-vr.cmd` builds it and
  serves it to the headset.
- Add `tools/repin_floor_frame.py`. It re-pins a floor's saved annotations after
  its base plan is redrawn in the same pixel frame, backs up the database first
  and updates the building study checksum.
- Add photograph measurements of the Cellar kitchen (about 23.5 ft by 22.7 ft)
  and the staff corridor, with overlays and a kitchen schematic, in
  `docs/cellar-kitchen-dimensions.md` and `docs/cellar-corridor-structure.md`.
- Add `docs/neighborhood/` with a list of the neighbouring houses, a Visio
  drawing and the 1981 Upper East Side Historic District Designation Report.
- Add the Visio camera location drawing `docs/building-details/Epstein-Camera-Locations.vsdx`.
  Visio files under `docs/` are stored with Git LFS.
- Add the NYC Department of City Planning 2014 3-D Building Model extract for
  the house, with its block and an offline viewer, in
  `3d-models/reviews/nyc_3dmodel_mn08/`. Its README records the source,
  checksums, roof heights and limits.
- Add ADR 0071. The inspection report's 120 ft height is the top of the rear
  bulkheads, which reach 120.7 to 120.9 ft in the NYC model. The main roof is
  110.0 ft. The model keeps the drawing schedule, and a gap of about 4.7 ft at
  the main roof is still open.

### Changed

- The 2019 layout is now the Cellar plan in every view. The evidence review uses
  its 22 rooms and the new base plan
  `house-plan/_base-floorplans/cellar_2019_editor_base.png`, in the same
  1,600 × 2,800 frame. **Plan layer** adds the kitchen fit-out with measured
  sizes. The building study takes the Cellar rooms, doors, openings and rough
  kitchen fit-out from the layout, at true scale under Floor 1. The house plan
  viewer shows the 2019 layout for the Cellar.
- Update the Cellar kitchen, corridor, vestibule doors, corridor doors and
  corridor artworks in the layout from photograph measurements.
- Show the Floor 6 red-wall guides as a display-only **Plan layer** overlay.
- Moved the evidence list and vehicle-parking research PDFs to `docs/__unsorted/` and the NYC ACRIS reference to `docs/building-details/`.

### Removed

- Retire the 1988-based Cellar room boundaries and corrections. They are kept in
  the `_superseded` folders under `house-plan/_room-boundaries/` and
  `house-plan/_room-corrections/`. The 114 objects placed on the 1988 sheet were
  deleted as revisions that can be restored; the 14 cameras and 3 markups stay.
- Removed two duplicate rear satellite images from `docs/__unsorted-new/`. The copies under `docs/images-of-building/` are the ones referenced by the reconstruction.

## [2.20.0] - 2026-12-30

### Added

- Add a **Floor numbers** toggle to the 3D building view. Each level gets a large
  number built as solid 3D lettering, standing in front of the floor's left end.
  It follows the floor when **Separate floors** is on. Use it to label
  screenshots. The Subcellar, Cellar and Roof show their names in smaller
  capitals.

### Changed

- Re-base every level onto the straightened v2 floor plans (1,600 × 2,800 px,
  24 px per ft). The FBI-marked plan is the master for saved positions. Other
  plans are display-only overlays in the **Plan layer** menu, and the ruler
  button (**Show measurement guides**) draws the footprint guide. Saved annotations,
  their revisions, room outlines, floor coverings and reconstruction inputs
  moved automatically through a measured per-floor warp that keeps straight
  edges straight and flush. See `docs/v2-floorplan-rebase.md`.
- Keep the camera, street and trees in place when using **Cutaway** or
  **Separate floors** in Outside view. **Surroundings** can be enabled in
  any 3D view, including individual floors and views with the facade hidden.

### Fixed

- Close the floor holes between rooms on the red-wall levels in the building
  preview and VR walk-through. These floors are now one solid slab, open only
  at stair, lift, shaft and open-to-below voids. The spiral stair well on
  Floor 2 is now floor. See decision 0068.
- Close the four thin gaps at the corners of the Floor 2 mezzanine, beside
  the grand stair well. Also close 2.5 m² of holes between Cellar rooms and
  8.0 m² between Floor 7 regions. The building build now checks every level
  and fails if a floor has a hole that no void explains, or a void strip
  narrower than 0.3 m. See decision 0069.
- Remove 31 open-space objects on Floors 1–6 that only marked gaps between
  walls. The red wall markup now supplies those gaps. Each removal is a saved
  revision that can be restored.
- Keep the plan layer checkboxes on one line on wide screens, so the plan
  keeps its full height. The boundary opacity slider now sits beside
  **Boundaries**, with a **Boundary opacity** tooltip.
- Make HTTPS URLs in the evidence editor's Object Index notes clickable.
- Use the corrected A-106 walls, openings and slab in the furnished Floor 5
  overview and building walkthrough. Fit the estimated service flights and
  retain the reviewed landing and lift shaft opening.
- Fit the fifth-floor stair and lift shaft slab openings to the wall faces
  and clear the lift threshold to its A-106 jamb.
- Apply the fifth-floor bathroom inset to the A-106 wall geometry, open both
  marked partitions, and add the west-hinged S-13 shower door.
- Apply the owner's fifth-floor door markup, including two double doors,
  two open passages, and removal of the false anteroom return at Door 15.
- Treat overlapping authored interior walls as joined geometry in the
  reconstruction. Show merged pairs separately from review findings.
- Widen the fifth-floor Door 11 opening to the A-106 hinge line identified
  during visual review and refit its frame and leaf.

### Added

- Add room labels for plans outside the FBI set. Floor 7 rooms use the floor
  number and a letter, from **F7-7A** to **F7-7H**, so they never match an
  FBI room letter. Assign them in **Room assignment** in the boundary editor.
- Show each room's saved name in the **Room assignment** list, such as
  **F7-7A · Storage**.
- Add a furnished Floor 7 overview page with its own **Floor 7** button and
  room pages for 7A, 7B and 7C. The building view uses the same Floor 7 rooms
  and red walls. See decision 0070.
- Read Floor 7 windows and louvres from the red wall plan. The light court and
  terrace front are 1.05 m parapets, and the greenhouse gap is an open passage.
  Red wall specs accept `passage_zones_px` for areas with no doors.
- Group Floor 7 into Storage (F7-7A) and two Mechanical Equipment rooms
  (F7-7B, F7-7C), and name the corridor, terrace, elevator bulkhead and
  copper roof.
- Add the Floor 7 red wall plan as a **red wall** layer in the editor, and
  extract its walls to `house-plan/_reconstruction/floor7-redwalls.json`.
- Add a 50 ft × 92 ft 2 in floor plan alignment guide with imperial and
  metric rulers, a layered Photoshop template, a transparent PNG, a Visio
  SVG and a printable A4 PDF.
- Add straightened base floor plans for every floor, aligned to the
  footprint guide at 24 px per foot on a 1,600 × 2,800 canvas. Each plan
  variant is exported with and without measurement guides. The zipped
  master PSD holds all floors and variants. The Evidence Editor does not
  use these plans yet.
- Paint **71st Street** on the road surface in the building preview.
- Download an offline **Auction catalog** from Object Index with saved objects
  that have an Auction Ref, sorted by floor, room and auction reference. HTTPS
  URLs in the catalog are clickable.
- Add a Floor 6 interior wall review with six saved walls and 22 A-107 wall
  runs around the court, stair, service corridor and lift.
- Add an A-107 alignment review for the sixth-floor service stair, lift, front
  terrace and light court, with coordinated Floor 5 outlines and plan offsets.
- Add a fifth-floor alignment review for the service stair, landing, lift
  shaft, threshold, court roof and chimney flues against the approved slab.
- Model the rear fifth-floor wall additions and both chimneys from the corrected
  inset, with two flue openings on the west side and one on the east side.
- Fit simplified frames, hinged door leaves and fixed glazing to the
  approved fifth-floor openings. Add independent fitting layers and a door
  open/closed preview using the saved annotation's handing.
- Add Stage 4 door and window voids with A-106 jamb and host references,
  provisional vertical dimensions, unresolved-mark review, and a cut/uncut
  comparison in the fifth-floor viewer.
- Supplement the fifth-floor Stage 3 interior with A-106 wall footprints.
  Inspect drawing-derived and authored walls as independently selectable layers.
- Build Stage 3 interior solids from saved wall footprints in A-106 coordinates.
  Inspect individual objects, overlaps, possible gaps and untraced drawing runs
  without changing saved research or cutting openings.
- Add a [Windows source editing guide](docs/editing-source.md) with preview
  build commands, a keyboard shortcut example and steps for testing edits.
- Add Stage 2 uncut exterior walls from the A-106 plan with independently
  adjustable opacity, source inspection, wireframe and elevation views.
- Add a read-only [fifth-floor calibration and slab viewer](docs/incremental-reconstruction.md)
  with the original A-106 sheet, saved trace layers, reversible metric adapters,
  measurement and inspection tools. Stage 1 uses A-106 dimensions and A-203
  slab elevation for one neutral rectangular solid with adjustable opacity,
  wireframe, source inspection and corner comparisons.
- Classify rectangular plan objects with 14 new **Footprint type** options,
  including Mirror and separate single-seat and multi-seat chairs. Reclassifying a
  footprint preserves its geometry, object ID and linked evidence. The type
  is saved in annotation exports and carried into reconstruction snapshots.

- Cycle through the four reference views with **R** and **Shift+R**. Both
  shortcuts appear in the keyboard help.

- Cycle through editor floors with **Page Up** and **Page Down**, wrapping
  between the roof and subcellar.

- Record an optional **Auction Ref** on each plan object, such as
  `#millea-select-1340`. Edit it in **Photo and annotations** and find it in the
  searchable, sortable **Auction Ref** column in **Object Index**. Furnishing
  footprints with a reference image and an auction reference are green.

- Convert a plan polygon into a wall while preserving its vertices, object ID
  and evidence. Polygon walls use the existing wall controls and keep their
  traced outline in rebuilt 3D previews.

- Zoom the selected photo in or out around the cursor by scrolling over it in
  the evidence editor.

- Flag 3D issues in the local building preview with a pin, a note, optional
  reference photos and a saved viewpoint. Filter issues by floor and jump back
  to the recorded Walk or 3D study view. SQLite review backups include the
  reports and photos.

- Add a **Walk** mode to the building reconstruction: an eye-level camera
  (1.65 m) that walls, stair rails and ledges stop. Cut door openings are open,
  and the walker climbs the grand, spiral and service stairs. W/S or Up/Down
  walk, A/D sidestep, Left/Right or drag look, Shift runs, Page Up/Page Down
  change level, a double-click on a floor moves there and Esc leaves. The walk
  joins the floors and shows full walls, then restores the study view. Furniture
  and door leaves do not block. Doorways through thick walls get display-only
  floor patches; `scene.json` and snapshots are unchanged. Rebuild the preview.

- Add a minimap to **Walk**: the source plan of the level underfoot, with a
  marker at the walker and an approximate view cone. It shows during a walk
  only and stays in **Canvas only**.

- Add the service entrance to the Cellar: the street door west of the main
  door, the sunken areaway with its railings, the platform and the blue stair
  down to the Cellar floor. Add the east street door as a door only. Both are
  real openings in the street front. See decision 0053.

- Add a **Heights** switch to the building reconstruction. It shows each level
  against the sidewalk, in metres and as a drawing elevation, with the storey
  heights between floors.

- Add a **Benchtop** drawing tool (**K**) and footprint conversion. Room and
  building previews show base cabinets, optional upper cupboards, recessed
  sinks and objects marked **On benchtop**.

- Add `start-review-and-preview.cmd` to serve the room evidence review and 3D
  building preview together on Windows. The launcher builds a missing preview.

- Add arrow-key movement to the building, floor and room 3D previews. Up and
  Down go forward and back, Left and Right go sideways, and Shift goes faster.
  The orbit point moves with the camera. In the floor and room previews the keys
  work while the pointer is over the 3D view.

- Add the entry hall steps to Floor 1: a sunken street landing, eight limestone
  steps, lining walls and bronze handrails, from Despont sections EFTA00258228,
  A-206 and A-291. The street doors now stand on the landing, 1.32 m below the
  floor. Plan extent follows the saved stair marker. See decision 0050.

- Add the bronze figure on a rope to Room D, with its lace dress, veil and
  twisted rope. It shows in the Room D, Floor 1 and building previews. Size is
  from the auction listing; position and height are photo-led estimates. See
  decision 0049.

- Add a **Street** view to the building reconstruction. It shows the joined
  exterior from eye level on the far side of the roadway, facing the street
  front. See decision 0048.

- Add the Master Bath Court roof to the building reconstruction, the Floor 3
  overview and the Room T preview: a coved roof with an oval glazed lantern and
  a faceted conical cap above Room T. It shows when **Cutaway** is off, and it
  is selectable. Sizes come from the
  Despont section (EFTA00523828), elevations A-292 and the Floor 4 and Floor 5
  plans, in `court_roofs` of `house-plan/_reconstruction/building.json`. The
  2019 photographs do not show the ceiling, so the roof is an estimate. See
  decision 0047.

- Show floor coverings in the room, floor and building 3D previews with correct
  perspective. Each floor-covering snip in use now maps to a plan-view material:
  a seamless tile with a real size, with colours from the snip and a procedural
  pattern (parquet, boards, checker tile, trellis, damask, tartan and others).
  `tools/floor_materials.py` renders 46 materials from
  `house-plan/_floor-coverings/floor-materials.json`. Roof regions keep their
  aerial snips and the Study rug keeps its snip. Scene data, snapshots, the
  editor and saved assignments are unchanged. Materials are approximate.

- Add lift shafts to the building reconstruction as translucent tubes, one
  segment per level, with an **Elevator** switch. The passenger shaft continues
  below F1 as an estimate.

- Add a checkbox for each level in **Explore the house**. It shows or hides the
  level in the whole-building view. The address keeps the hidden levels.

- Add **Outside view** and **Surroundings** to the building reconstruction:
  opaque ground, sidewalks, the roadway, street trees and ghost massing of the
  adjoining buildings. Exterior parts now carry limestone, brick, slate and
  paving textures from `house-plan/_reconstruction/exterior-materials.json`.
  Street layout, neighbour sizes and material sizes are illustrative.

- Add a reconstructed 2019 Cellar plan as the plan layer **2019 layout
  (reconstructed)** in the room evidence review. The marked Cellar sheet is the
  1988 Building Department drawing of the house before the 1989-91 renovation,
  and the photographs do not match it. The new plan comes from all Cellar
  photographs, Despont sections A-209 and A-209a, corridor elevations A-299c and
  the metric Floor 1 plan. It is not a survey; uncertain rooms are tinted and
  dashed. See `docs/cellar-layout-review.md`. Saved Cellar annotations and the
  Cellar coordinate frame are unchanged.

- Add an approximate Subcellar mechanical layer: ducts from drawing M-101,
  piping from M-100, and plant. The building reconstruction shows it on the
  Subcellar level with a **Mechanical** toggle, and `tools/subcellar_mechanical.py`
  builds a standalone viewer with the source drawings underfoot. Plan positions
  are hand-traced and all heights are assumed. Colours, plant heights and the
  overhead pump headers follow the Subcellar photographs, which are linked as
  evidence.

- Link the room evidence review and the building reconstruction in both
  directions. Each link opens the other view at the current floor. The review
  server now serves the built 3D previews from `.asset-work`.

- Add independent collapse toggles for the top toolbars (**U**) and the bottom
  panel (**L**) of the room evidence review, to give the plan canvas more room.
  The buttons sit on the canvas and the choice is remembered in the browser.

- Add the furnished Floor 6 overview and individual HH and II views with
  mechanical equipment, sitting-room and kitchenette fittings, and a planted
  terrace. The building preview uses the same layout with the connected service
  stairs and open light court.

- Add the furnished Floor 5 overview and individual Rooms AA–GG, including
  the two bedrooms, kitchen, office, storage rooms and mechanical equipment.
  The building preview uses the same layout with the connected service stairs.

- Add the furnished Floor 4 preview and individual Rooms W–Z, with gym
  equipment, guest-room and bathroom fittings, photographs, and plan alignment.
  The building preview uses the same rooms with the connected stair studies.

### Changed

- Sort the **Object on this plan** dropdown alphabetically as object names change.

- Sort the **Footprint type** dropdown alphabetically by its visible labels.

- Show saved names in the **Room / space** dropdown, with IDs for unnamed spaces
  and to distinguish duplicate labels. Saving a name updates the dropdown immediately.

- Show orange outlines and translucent orange shading on plan furnishings and
  fixture symbols without a reference thumbnail.

- Triple the width and height of reference thumbnails in the **Object Index** table.

- Exclude walls, doors, windows and open-space markers from the **Object Index** table.

- **Go to** in Object Index now opens **Photo and annotations** for the selected object.
- Give the right-panel photo more space by grouping navigation, object and
  save controls into compact rows, removing help text and halving the height
  of Object notes. Paste reference images through the preview or keyboard
  field and remove them with the trash icon.

- Correct the Cellar registration in the building reconstruction. The saved
  1988 sheet is not isotropic, so the Cellar was about 2.5 m short front to
  back. It now spans the Floor 1 depth. The Elevator on that sheet is the
  service lift, not a conflict with the passenger elevator. Saved Cellar
  regions and annotations are unchanged.

- Open Cellar review on the reconstructed 2019 plan with 21 editable
  room and circulation boundaries. The historic plan retains its own
  boundaries and floor-covering assignments.

- Put the street 1.524 m below the Floor 1 finish in the building
  reconstruction, as the drawings do (sidewalk EL 0 ft 0 in, Ground Floor EL
  5 ft 0 in). **Street level**, **Surroundings**, the **Street** view, the street
  front base and the street door follow it. The street was just beneath the
  Floor 1 slab before.

- **Exterior facade**, **Cutaway** and **Separate floors** no longer reset the
  building view. When floors separate or join, the camera moves with the storey
  it is looking at. The entry hall's modelled floor insets give way to the
  hall's floor material.

- Trace the north facade, rooftop bulkheads and recessed east court from the
  2010 Cycle 7 inspection. Add irregular rear openings on F1–F7, basement vents
  and doors, the exterior stair and a ridged skylight. Keep the existing drawing
  elevations and link the inspection report in the viewer.

### Removed

- Remove `house.zip`, `working.zip`, the transfer bundle and `stat.txt` from the
  repository root. Every file in both archives exists as an identical loose
  file. The archives remain in Git history and Git LFS. See the
  [working-source notes](docs/working-plan-sources.md).

### Fixed

- Restore the [published EFTA contact sheet](docs/efta-contact-sheet.pdf)
  at its original path so the README and catalogue links work again.

- Restore Floor 5's original trace so authored boundaries load and room
  extraction works again. Use the supplied revised drawing as the registered
  background for the editor and 3D plan views at a new URL so browsers load
  the revision.

- Prevent accidental text highlighting while interacting with the room-review floor plan.

- Clear the Floor 1 Walk routes from the kitchen into Room F and from the main
  corridor to the service stairs. [Decision 0056](docs/decisions/0056-floor1-walk-passages.md)

- Open both ends of the Floor 2 grand-stair gallery for Walk, remove the solid
  wall along its railing, and drop three duplicate stair footprints from 3D.
  [Decision 0055](docs/decisions/0055-grand-stair-gallery-passages.md)

- Paste the clipboard image into the selected object's reference when clicking
  the empty preview or **Paste**. Keyboard paste and upload are also available.
- Keep toolbar shortcuts active when **U** hides the top toolbars.

- Paint the building preview after the canvas is sized so it appears even when
  the browser delays animation frames.

- Resolve five doors that the Floor 3 and Floor 4 studies left as unresolved
  markers. Doors 18 and 19 in Room U and Doors 07, 10 and 23 in Room Z fill
  their openings wall to wall, so each now has an explicit door-frame
  partition on its saved line. Frame thickness and end trims are estimates.

- Keep **Separate floors** and **Cutaway** available with **Exterior facade**.
  Split the shell at floor slab boundaries, move its sections with their floors,
  and clip them at the cutaway height. Retain the visible interiors, object/camera
  controls and individual-floor facade sections without changing saved geometry.

- Turn the service stair reconstruction 180 degrees to face the saved service
  corridors, matching floor 6 plan EFTA00025136 and photo EFTA00000345. Rotate
  flights, landings, railings, access gaps and slab cuts together; bridge short
  corridor registration gaps with clear door-height openings. The adjacent F6
  shed roof is a flat exterior reference surface rather than an inferred room.
  Saved editor layouts, elevations and flight counts are preserved.

- Restore the joined whole-building view when Separate floors and Cutaway are
  both off. Estimated upper wall bands close the gaps to the next floor slab
  while preserving drawing elevations, openings, stairs and individual room heights.
- Correct Room D's grand-stair ascent to start on the left when facing the
  fireplace, matching EFTA00000055. Reverse the flight/landing sequence and move
  the floor 2 guard opening to the corrected arrival in all current previews.

### Added

- Build an offline Floor 2 overview and six furnished room previews for J–O.
  Add the same detailed layout to the current building preview, with source
  photographs, saved camera estimates, plan alignment and frozen replay inputs.

- Optional **Exterior facade** switch in the whole-building 3D study, with a
  photo-led limestone street front, arched openings, balconies, mansard dormers,
  rooftop terrace, skylight and simplified rear facade. Includes the four supplied
  reference links and explicit rear/roof uncertainty. Supports floor separation,
  cutaway and individual floors, preserving saved geometry and frozen reviews.

- Record the user's local EFTA 1 PDF archive at `L:\EFTA-1-RELEASE`, its
  supplied folder inventory and unverified completeness, with a pointer for
  future project sessions.

- Estimated service stairs in current building and focused previews: four
  flights on Ground–F4 and two on shorter connections from Subcellar to a
  provisional F7 arrival, with turning steps, flat landings, grey carpet,
  balusters, wood rails and fitted slab openings. Includes a CMD launcher,
  amber saved-region outlines, per-level fit/clearance reports, frozen replay
  and geometry/browser checks. Roof-door elevation remains unresolved; source
  annotations and the higher roof cap are preserved. Reorganized source PDFs
  retain checksum-checked historical snapshot lookup.

- Service-stair feasibility assessment comparing the owner's photo sequence,
  all 84 source images, drawing floor rises and the current dashed 3D core.
  Records conditional head-clearance conflicts for four repeated flights on
  shorter storeys, turning-step evidence, provisional plan fit and unresolved
  roof-door elevation; existing stair geometry and authored data are preserved.

- Optional **Street level** toggle in the whole-building reconstruction, showing
  a broad translucent reference plane beneath F1 in stacked and separated views.
- Drawing-led bedroom spiral staircase across F2–F4 in the current building
  preview, with a focused stacked review and CMD launcher. Lettered Spiral
  photo-mapping regions no longer produce radial room walls. Includes the raised
  F2 base and three access steps, four winding flights, intermediate landings,
  open central well, slab cuts and schematic wood treads/handrails. Marked
  drawing levels and riser counts are retained; XY fit and fine details remain
  estimates. Saved editor regions and photo assignments are preserved.
- Shared preview navigation between the building and available floor overviews,
  with current-page highlighting and floor-specific building links. Building
  selection survives refresh and links back to the corresponding floor preview.
- Detailed Floor 3 room studies P–V and a combined furnished overview, with
  36 saved physical spaces, 76 schematic fixtures/furnishings, 198 photo
  references, evidence selection, estimated viewpoints and frozen replay.
  Current building previews reuse this assembly. Explicit room selections,
  opening bindings, local doorway reveals and drawing-schedule elevation preserve
  editor data; four unresolved doors and the saved V naming conflict remain
  visible. R/T retain their photographed work-in-progress condition. Added a CMD
  launcher, source-staging support, documentation and geometry/browser checks.
- Reuse the nine detailed floor 1 room studies in the building preview, including
  fitted interiors, furnishings, open door leaves and the grand staircase/gallery.
  The floor 2 slab follows Room D's stair opening. One frozen annotation capture
  supports replay; older structural-only snapshots remain supported. Objects are
  visible initially in detailed builds and can be hidden independently of stairs.

## [2.19.0] - 2026-12-14

### Fixed

- Include Open Space markers in Arch objects visibility instead of Plan objects.
- Restore the previous F1 editor background and registration after the alternate
  EFTA00304514 scan did not align satisfactorily. Saved annotations, boundaries,
  coverings and coordinates are preserved.
- Orient both Subcellar plan layers 90 degrees clockwise against the F1
  service-stair/elevator core and restore compass/cardinal and East 71st Street
  markers. Rotation/reset, drawing and preview plan views retain the existing
  native pixels, frame hashes and saved coordinates. Cellar/B1 is not used as
  the reference or changed.
- Building-preview exports accept an empty reference level using finite image
  bounds without inventing a room or floor surface.
- Correct vertical-dimension documentation and evidence paths to the current
  `house-plan/_blueprints/` directory, with direct Bates-page image links.

### Added

- Ready-to-open versioned 3D review bundle with the whole building, furnished
  first floor and Rooms A–I, linked from `3d-models/reviews/index.html`. Includes
  scene data, validation reports, file checksums and compressed frozen replay
  inputs. Original photographs use the existing installed reference collection.
- Consistent 2.19.0 saved-editor SQLite and portable JSON snapshots, including
  full history and original reference-image bytes, stored with Git LFS.
- Ten-level whole-building structural preview, including Subcellar, Cellar, F7
  and Roof with explicit provisional registrations and the complete elevation
  schedule. Adds a schematic Subcellar shell, extended service-stair guides,
  stepped roof surfaces and an open-to-below roof area. Native editor frames
  and saved annotations are preserved; Cellar's conflicting elevator position
  is visible in the viewer and replayable build report.
- Furnished floor 1 previews for C/E/F/G/H/I, with source-bound WC/kitchen
  partitions, doorway reveals, window bays, fitted-counter cutouts and explicit
  return-wall clearance. Add a combined nine-room overview with all 19 saved
  spaces, shared bathroom/storage/entry fittings, room navigation, labels and
  retained grand stairs. One read-only annotation snapshot rebuilds/replays all
  studies; includes a Windows launcher, photo references and geometry/browser
  coverage. Room I's corrected outline retains its legacy discrepancy warning.
- Room D entry-hall preview with three connected grand-stair flights to floor 2,
  turning landings, a clear stair opening, gallery, wood treads, scroll railings
  and schematic hall furnishings. Includes 59 photo references, source-checked
  replay, a Windows launcher, inspection views, gallery visibility and geometry/
  browser checks; drawing-supported rise and estimated stair details are labelled.
- Preserve the master floorplan PSD, floorplan contact sheets and Millea Bros
  auction catalogs, using Git LFS for the master PSD and large catalog PDFs.
  Retain renamed floorplan PDFs and staircase PSDs at their current paths.
- Room B's local 3D review from saved annotations: curved perimeter, two doors,
  window, explicit entrance passage, schematic furnishings and 39 saved camera
  estimates. Includes a Windows rebuild/open launcher, room-specific labels,
  replayable read-only snapshots and curved-wall/passage regression coverage.
- Dedicated Closet / built-in cupboard drawing and rectangle conversion, retaining
  object IDs, footprint geometry, photos, notes, reference images and history.
  Typed closets generate hollow shells and candidate door openings with open
  leaves in the building preview; ambiguous associations remain flagged.
  Annotation exports advance to 1.8.0 without a database-layout migration.
- Refresh Room A's selected closet records and door bindings from the owner's
  replacements. The dedicated study supports multiple selected typed closets
  and clears overlapping panel corners within each closet's bound door opening.
- Complete owner-supplied Subcellar-to-Top-Chimney elevation schedule from
  EFTA00258225.pdf, preserving original measurements, exact metric conversions
  and ground-relative offsets in a documented JSON evidence record, with per-level
  stamped page references, PDF page positions and linked blueprint images.
- Collapse or restore the entire Room Evidence Review reference panel with an
  edge chevron or **P**, giving the desktop plan the full workspace width.
  Remember the choice per browser while retaining reference selection and drafts.
- Separate editable Subcellar level from the native EFTA01223698 M-101 plan,
  with an approximately aligned EFTA01223697 M-100 piping layer, reproducible
  source/frame records and first-region support. Existing photos, stair links
  and all other floor frames are retained. Scale, elevation and metric building
  alignment remain unresolved.
- Estate Manual PDF pages 18-19 evidence for B2/second basement/mechanical,
  B1/first basement, floors 1-6 and Zone 7/Roof, with the separate F7 drawing
  relationship recorded as unresolved rather than merging saved levels.
- Global wall fill/outline colour and opacity controls in Room Evidence Review's
  Plan object settings, remembered per browser and shared across floors/previews.
- Alt+physical-Numpad direction alignment for cameras, architectural objects,
  furnishings, fixtures and research graphics, with screen directions retained
  when the plan is rotated, Num Lock support and the existing undo/save workflow.
- Independent Arch objects (walls, doors, windows, open-space markers) and Plan objects visibility.
- Walls, doors and windows lock immediately after placement and on existing
  records: hold Ctrl throughout a drag to move or resize; ordinary drags pan.
  Furniture remains freely movable; explicit keyboard/numeric edits still work.
- **F** toggles canvas-only fullscreen in the building structural preview,
  hiding all panels/navigation/overlays while preserving the camera view. **F**
  again or **Escape** restores the interface; a toolbar button exposes the action.
- Next-stage 3D plan separating the owner's door/passage, targeted wall and window
  review from modelling work on wall associations, heights, stairs and furnishings.
- Building structural preview from current saved boundaries, corrections,
  walls, doors, windows and open-space markers, with exploded floors, cutaway,
  linked photo evidence, source plans, read-only snapshots/replay, a Windows
  rebuild/open launcher and geometry/browser verification. The release includes
  all ten levels through the provisional registrations described above.
- Stair reconstruction reference guide preserving the owner's three continuous
  stair systems, spiral/service photo-assignment sheets and the requirement for
  slab/ceiling openings in the next building model.
- Blueprint source review and checksum inventory covering all five local PDFs
  and their 95 Bates-named page images, with references for future 3D work.
- Ctrl+click (Cmd+click on Mac) a selected room boundary to insert a draggable
  vertex while **Show draggable vertices** is enabled. Points snap onto the
  clicked segment, including holes and disconnected parts, at any plan zoom or
  rotation. Save through the existing authored-correction workflow.

## [2.18.0] - 2026-12-12

### Fixed

- Include authored corrections on every floor in clean-checkout staging, and let
  browser checks accept the current authored room and photo counts and account
  for scrollbar space at high photo zoom.

### Changed

- Replace F1's editor background with the native image extracted from the
  supplied EFTA00171107 652 PDF, rotated and provisionally registered to the
  unchanged trace frame. Saved room, object, camera and covering coordinates
  remain intact; include source provenance and a reproducible rebuild.

### Added

- Consistent 2.18.0 saved-review database and portable JSON snapshots, including
  813 cameras, 1,117 object records (1,081 current), three plan annotations,
  2,480 revisions, 49 photo relevance records and 203 original reference images.
  Verified database integrity; snapshot files use Git LFS and include checksums
  and restore instructions. Browser drafts are outside the saved-state snapshot.
- Preserve the latest authored room boundaries, corrections, names, photograph
  associations and floor-covering samples, plus staircase PSDs, cellar references,
  furniture/security research and the working plan scans. Large working images,
  their complete archive and staircase PSDs use Git LFS. The incomplete cellar
  archive is retained with a source note pointing to the complete working archive.
- Offline HTML summary catalog export from the Object Index, with saved objects
  sorted numerically by permanent Object ID, embedded reference image viewing copies
  and linked photographs, saved cameras, plan annotations, floor coverings,
  room names, boundaries, corrections, photo associations and revision history.
  Missing images are reported in the catalog; browser drafts are excluded.
- Selectable labelled Cellar reference drawing, approximately registered to the
  existing plan, with the complete supplied source, registration/rebuild record
  and an explicit schematic-alignment notice. Layer switching preserves saved
  coordinates, drafts and the current view.
- Adjustable photo thumbnail size (100–600 px) in the room-review editor's
  Thumbnails and Remaining photos views, with live grid reflow, proportional
  image previews and a shared size preference remembered in the browser.

## [2.17.0] - 2026-12-11

### Fixed

- Include annotation and photo-reassignment modules in the clean-checkout
  staging allowlist. Browser layout checks account for annotation controls and
  retain current authored F7/ROOF regions instead of assuming those floors are empty.

### Changed

- Use a crosshair as the default cursor over the floorplan in the room-review editor.
- Associate EFTA00001359 and EFTA00001360 with F4 / Room Y using tentative
  owner-supplied photo overrides, preserving original sources and clearing their
  imported F5 general-photo membership. Document the reassignment workflow.

### Added

- Preserve the latest owner-authored CELLAR/F5/F6/F7/ROOF boundaries, room
  corrections and names, floor-covering assignments and samples, stair drawing
  sources and additional furniture research references.
- Independent, floor-scoped research annotations: arrows, multiline text,
  callouts, lines, rectangles and ellipses above all plan layers, with endpoint,
  move, resize and rotation controls, styling, notes and EFTA references.
  Includes separate visibility/locking, duplication, deletion, undo/redo and
  existing Save all, revision, export and backup integration. Existing annotation
  databases are backed up before an additive upgrade; research data is preserved.
- Reassign EFTA photographs from the selected-photo editor, with the current
  floor selected by default, saved room names, cross-floor destinations,
  Reassign & next, persistent Undo and revision conflict recovery. Galleries
  and remaining-photo counts update immediately; original images, camera
  placements, sign evidence and object links are preserved.
- Independently packaged auction image CLI 0.2.0 with Invaluable/LiveAuctioneers
  gallery adapters, original-image validation, resumable manifests and CSV reports,
  optional browser rendering, and a guide for authoring additional site adapters.
  Pages, images and portable metadata share readable lot folders; offline migration
  preserves the original flat layout in a backup directory.
- Remaining photos overlay highlights associated rooms with live counts and a
  complete review list, including general/unmapped references and a separate
  list for shared or unlocated photos outside floor totals. Mark irrelevant
  excludes a photo from remaining counts immediately after saving; exclusions
  persist in the annotation database/export/backup and can be restored without
  changing source images, camera placements or object links.
- Reviewable CSV transcription of 232 photo entries across seven FBI photographic
  logs, retaining source rows, photo ranges, redactions and handwriting notes.

## [2.16.0] - 2026-12-09

### Fixed

- EFTA output publication briefly retries Windows file-sharing locks, and locked
  PNG staging cleanup preserves the underlying error and retained-file path.
- EFTA image-preview progress uses an ASCII spinner compatible with Windows
  cp1252 terminals.

### Added

- Selectable ROOF level from EFTA00258227: cropped native plan rotated clockwise
  into a new 1340 x 2260 pixel frame, starting without regions for owner drawing.
  Existing Roof photo collections and stair links retain their identifiers;
  metric scale, elevation and building registration remain unresolved.
- Selectable Seventh floor (F7) from EFTA00258226: native plan cropped to remove
  sheet furniture and rotated clockwise into a new 860 x 1260 pixel frame.
  Starts with no regions, ready for owner-drawn boundaries in the editor;
  metric scale, elevation and building registration remain unresolved.
- EFTA image extraction displays each committed PNG through optional `mcat` in
  interactive shells, with preview controls and nonfatal viewer fallback.
- Optional `efta process --extract-images` exports all validated pages as
  EFTA-named PNGs beside their source PDFs, retaining visible text/redactions,
  preview-first behavior, collision checks and the usual rename/split work.
- Combined `efta process` command automatically splits multi-page PDFs or renames
  single-page PDFs in one preview-first run, retaining validation, collision
  checks and rename undo.
- Preserve new furniture/art research sources and reproducible wall-picture rectification studies, including their originals and labelled approximation provenance. Move furniture-image ZIPs into their own research folder while retaining Git LFS for the large EFTA batch.
- Independently packaged EFTA CLI 0.1.0 under `cli/efta/`: preview-first single-page filename correction preserving descriptive text, all-or-nothing multi-page splitting from canonical page stamps, Rich progress/results, persistent CSV/JSONL reports and checksum-checked rename undo. Discrepancies and destination conflicts leave affected sources unchanged; original multi-page PDFs are preserved.
- Main plan editor view rotation: left/right 15-degree buttons, an exact clockwise angle and reset rotate the floorplan, objects, cameras, boundaries, coverings and orientation labels together. Fit, pan, zoom, drawing, dragging, keyboard nudges and Object Index navigation respect the rotated view while saved source coordinates remain unchanged.
- Preserve seven owner-supplied, floor-labelled PDF references from EFTA00257881.

### Changed

- Independently versioned EFTA CLI advances to 0.2.0 for combined PDF processing,
  optional page-image exports and terminal previews.
- CELLAR's editor background uses the native EFTA00025137 PDF image, rotated 90 degrees clockwise to match the existing display and registered to the unchanged 1400 x 2450 trace frame. Saved coordinates, frame hashes, boundaries and floor coverings remain unchanged; the fit is provisional and building orientation remains unresolved.
- F4's editor background uses the native EFTA00025134 PDF image, rotated 90 degrees clockwise and registered to the existing 1344 x 2400 trace frame. Saved object/camera coordinates, frame hashes, boundaries and floor coverings remain unchanged; registration remains provisional.
- F3's editor background uses the native EFTA00025132 PDF image, rotated 90 degrees clockwise and registered to the existing 1344 x 2400 trace frame. Saved object/camera coordinates, frame hashes, boundaries and floor coverings remain unchanged; registration remains provisional.
- F6's editor background uses the native EFTA00025136 PDF image, rotated 90 degrees clockwise and registered to the existing 1344 x 2400 trace frame. Saved object/camera coordinates, frame hashes, boundaries and floor coverings remain unchanged; registration remains provisional.

## [2.15.0] - 2026-12-08

### Added

- Preserve the latest authored F3/F5 boundaries, F5 room correction, room names and floor-covering references, plus furniture research sources and F3 image references.
- File-batching helper `tools/split_files.py` previews or applies resumable directory batches without overwriting files.
- Open linked photo button immediately after the selected object's ID loads its first available supporting photograph in the photo pane, using the same link selection as Object Index. Keeps the object selected, unsaved edits and plan position; disabled when no linked photo is available.
- Object Index EFTA column lists the document numbers of linked photographs without the `EFTA` prefix, leading zeros or image suffix, with search and numeric sorting. Multiple links to the same document display once; unsaved link edits appear immediately.
- Permanent, project-wide `Object_####` identifiers, assigned automatically to existing objects and on a new object's first save. Names can change freely; deletion never recycles an ID, restoration retains it and duplicates receive a new ID. IDs can be copied in the editor and searched/sorted in Object Index.
- One screenshot/reference image per object: paste into its notes/preview area or use Paste/Upload, replace/remove with undo, and save with the object. Fixed previews sit beside Object Notes and clickable thumbnails in Object Index open the original-size image. Original bytes, historical images and IDs are included in database backups and portable JSON exports.

### Changed

- F2's editor background now uses the native EFTA00025133 plan, rotated 90 degrees clockwise and registered to its existing 1344 x 2400 trace frame. Saved annotation coordinates, frame hashes, boundaries and coverings remain intact.
- F5's editor background now uses the clearer EFTA00025135 plan, extracted from the PDF, rotated 90 degrees clockwise and aligned to the existing frame. Saved objects, cameras, boundaries and floor coverings retain their coordinates and reference checksums.
- Clicking an object's shape selects it without switching views. Object Index highlights and scrolls to that selection when opened, or immediately when already visible. A search that hides the selected object is cleared when revealing it; drafts and table sorting are retained.
- Annotation export schema 1.5.0 and SQLite schema 2 add durable identity and image tables. Existing databases receive an automatic pre-upgrade backup; annotation keys, original payload/history rows and revision numbers remain intact during migration. Reconstruction continues to read older databases and snapshots.

### Fixed

- Increase the loopback review server connection queue to accommodate gallery/reload request bursts on Windows; seven-floor reload and deep-link browser checks pass.

- Correction and boundary saves highlight every missing required field in red, focus the first missing value and show an explanatory message before sending a request. Required fields are labelled, whitespace-only entries are rejected, and highlights clear as values are completed. Correction save errors now also appear beside its save controls.
- Reference-image paste uses a real editable field so Firefox Ctrl+V reaches the object. Paste focuses that field without the delayed clipboard-access menu. Object-editor pastes cannot change floor coverings; flooring paste requires focus on the plan or its covering controls.
- Retain the current reference view through all object-selection paths, including the object picker and Object Index Go to action, and plan camera selection. Selecting from the plan or table no longer implicitly switches to photo view; use the photo-view button to open the editor.
- Clear the previous object's revision choices when drawing a new object or requesting history, preventing stale choices from being selected while the new history request is still loading.

## [2.14.0] - 2026-12-07

### Added

- Object Index as the third reference-view button after Thumbnails. Lists objects across all floors, including unsaved edits, with floor, object name, estimated room, word-wrapped Object Notes and Go to action. Click column headings to sort in either direction, or search names, floors, rooms and notes. Go to selects the object's floor/space, opens image mode with an available linked photograph and centres its footprint on the plan; duplicate names remain separate entries.
- Preserve the latest owner-authored room names for the second-floor Lift and Wet Bar, furniture research notes and eight additional furniture-reference PDFs, including the split Alberto Pinto auction catalogue and blue-checkered-chair reference.

## [2.13.0] - 2026-12-06

### Added

- Recorded the owner's release shorthand in `AGENTS.md`: update the changelog, commit the release changes, then push to GitHub.
- Preserve the latest owner-authored room names, additional boundaries and assignments, upper-floor corrections, floor-covering sample and zebra-picture research reference.

### Changed

- Compact room-review workspace based on the supplied mockups: the plan stays on the left, while a persistent photo/grid switch changes the right pane between large-photo annotations and thumbnails. Selecting a thumbnail or plan object opens its editor. Switching views retains selection, drafts, photo queue, image zoom/pan and plan zoom/pan. This replaces the earlier Collapse/Expand control.
- Desktop panes fit the window above 900 px, with thumbnails scrolling independently and additional photo space taken from the available height. Smaller screens retain stacked panels. Room names, base boundaries, coverings and optional room extracts sit below the plan; routine help and reference notes use a collapsed disclosure. Errors and save feedback remain visible.
- Action buttons use accessible line icons with hover labels, including combined save-and-next and save-all icons with pending-count badges. Existing shortcuts and annotation storage formats are retained.

### Fixed

- General browser smoke checks now compare floor selector, overlay and group component counts with the current catalogue, so owner-authored boundary additions do not trigger obsolete fixed-count failures.

## [2.12.0] - 2026-12-06

### Added

- Selected-floor count of photos without a camera position, immediately left of Fit plan. Counts each assigned photo once across the whole floor, independent of room/gallery filters, and follows unsaved camera placement, undo, removal and history restore. Cameras placed on another floor also count as positioned.

## [2.11.0] - 2026-12-06

### Added

- Collapse/Expand toggle for Photograph and object annotations. Collapsing keeps a compact header above a full-width plan while preserving the selected photograph/object, photo zoom, drawing mode and unsaved drafts. Expand restores the editor; Close editor still clears the active selection.

## [2.10.1] - 2026-12-06

### Fixed

- Display saved area names even when the physical space has no room-letter designation. Names appear on their own in unlettered areas and below the letter in designated rooms; Room Labels controls both.

## [2.10.0] - 2026-12-06

### Added

- Application version displayed after “9E71 · Room evidence review” in the top-left header.
- Free-text Room name for room groups and individual physical spaces, saved independently of generated extracts. Names appear in smaller wrapped text below room letters and follow the Room Labels flag. Group names apply to member spaces with optional individual overrides; saves detect conflicting revisions, and drafts survive room/floor switching within the page.

## [2.9.0] - 2026-12-06

### Added

- Optional Room Labels display flag with large white, black-outlined room letters, positioned inside each physical room component. Labels follow authored room assignments, fit smaller areas and multi-letter designations, remain independent of boundaries, and retain the browser's visibility preference.

- Additive base-boundary authoring and room assignments in room review. Draw a missed physical polygon or assign an existing unlabelled component to U or another existing room group while retaining its ID, source label, camera references, coverings and correction history. Separate revision-checked authored files retain evidence and prior decisions; saved changes regenerate the selected floor. Original plans and coordinate frames remain unchanged.

- Persistent Floor context reminder that East 71st Street is at the bottom of every floorplan, with front/rear labels, all four approximate building bearings and a configurable north arrow around the displayed base image. Fit includes the orientation layer; source images and annotation coordinates remain unchanged.
- Dedicated Save all annotations button immediately after Remove saved annotation in the editor, sharing pending counts, save state and existing bulk-save behavior with the plan toolbar button.
- Windows `start-server.cmd` launcher in the project folder, using the existing Python environment, accepting review-server options and keeping startup errors visible.
- Image fit choice for floor coverings: keep repeating tiles or stretch a single image across a room's bounds or a flooring area's rectangle. Stretch is the default for new coverings and Reset rendering; it respects room boundaries/holes, retains rotation, offsets and opacity, and saves independently per target. Schema 1.2.0 reads 1.0.0/1.1.0 files, retaining tiling for legacy saved coverings without a fit choice.
- Owner research additions: 45 furniture-reference PDFs, 15 furniture-discovery ZIP archives and a batch checksum, three further research PDFs, and research/extraction notes. The large EFTA batch archive uses Git LFS.

### Changed

- Preserve the latest saved floor-covering assignments, flooring areas and 29 additional original image samples under version control.

## [2.8.0] - 2026-12-04

### Added

- Rectangular flooring areas within existing physical rooms, for tiled bathroom/toilet sections and other material changes. Draw/select/name, move, corner-resize or numerically size each area; paste/upload/drop/reuse a separate image with independent texture controls and provenance. Areas clip to their parent room above the base covering and below annotations, with explicit editing mode, keyboard movement/removal and revision-checked persistence. Floor-covering schema 1.1.0 reads 1.0.0 inputs and preserves source geometry, room IDs, base coverings and shared assets.

- Independent Floor Coverings reference layer in room review, with native clipboard paste, upload/drop, previews, replacement/removal and shared texture reuse; repeating SVG fills clipped to existing physical rooms beneath editable annotations; per-room scale/rotation/offset/opacity, reset, global visibility/opacity and T shortcut. Portable schema 1.1.0 stores original deduplicated image assets, stable room/floor associations, source frames and optional EFTA provenance separately from existing annotation data, with atomic autosaves, revision conflicts, retained drafts and restart persistence. Added usage/specification/architecture documentation and isolated Python/Chromium coverage.

- Open-space rectangles for photo-supported passages and clear areas, with pale fill and dashed teal outlines, shortcut 0, immediate naming, rectangle-preserving resize, rotation, duplication, photo links and saved history. Annotation/export schema 1.4.0 adds `open_space` with unchanged SQLite schema 1 and existing records preserved; reconstruction accepts 1.3.0/1.4.0 snapshots and keeps these markers out of solid geometry.
- Duplicate the selected plan object with a button or Ctrl/Cmd+D, retaining geometry, rotation, type, photo links and notes in a separate unsaved copy with a unique name and a small position offset.
- Owner authoring/research additions: Visio floor references and images, room-by-room Word documents, floor schematics, historical photographs/PDFs, the photo-curation workbook and the original `house.zip` archive (Git LFS). Existing filenames and supplied bytes are preserved, including two empty research-PDF placeholders.
- Version-controlled review snapshots containing 155 camera records, 353 object records (including 12 removed objects), and all 616 history revisions, with a consistent SQLite database, readable JSON export and non-overwriting restore instructions. Saved floor-covering assignments, rectangular areas and 20 original image samples are included.

### Changed

- Show a dedicated Object notes field with the selected object's name, separate from Photo notes. Notes save with each object through the existing revision/history, undo and export workflow, including without a selected photo.
- Move annotation save, save-and-next, undo and remove controls directly below photo navigation, and place the photo queue count beside navigation buttons with wrapping on smaller screens.
- With a placed camera selected and the plan focused, Shift+Up/Down lengthens/shortens its display cone by 20 pixels and Shift+Left/Right narrows/widens its view cone by 5°, within the slider limits. Camera Shift+Left/Right replaces fine rotation; plain Left/Right still rotates by 5°, and plan objects retain Shift fine rotation.
- Focus Object name and select the entire suggested name after placing a furnishing rectangle, so typing immediately renames the new object.

### Fixed

- Prevent competing room-review servers from sharing a Windows port and mixing old/new API handlers. Editor HTML/scripts bypass browser caching, and a version mismatch now explains how to restart instead of failing with an undefined floor-covering function.

## [2.7.0] - 2026-12-02

### Added

- Save all outstanding camera/object annotations across photos, rooms and floors, with a pending count, Ctrl/Cmd+Shift+S shortcut, per-draft conflict/failure reporting, retained newer edits and recoverable deletion for drafts undone during an earlier save.
- Versioned floor/ceiling evidence from EFTA00258225 and EFTA00258277, with PDF page and stamped-page references, source checksums, six finished-floor/structural-slab levels, five exact derived storey heights and two room ceiling examples. Recorded the sixth-floor 82 ft 1 1/8 in reading and pending datum/room mapping; active model settings and live annotations remain unchanged.
- Local Room A reconstruction study built from read-only, reproducible annotation snapshots, with trace/model alignment, six door openings, a window, representative fixtures/furnishings, object evidence links and selectable estimated photograph viewpoints. Explicit wall bindings, endpoint trims, vertical display assumptions and placement warnings preserve source annotations while the first-floor door pass continues independently. Added reconstruction specification, pilot report, tests and source-staging entries; generated photographic previews/snapshots remain local.
- Keyboard shortcuts for all plan drawing tools, camera placement/aim, pan/fit/zoom, visibility toggles, photo navigation, save, save-and-next and undo. Tooltips show the keys, and a compact `?` toolbar button opens the shortcut reference. Text fields and selectors retain their normal keyboard behavior.
- Dedicated Toilet, Sink, Bidet and Stairs drawing tools with distinct scalable plan symbols, rectangle-preserving resize, rotation, photo links and saved history. Annotation/export schema 1.3.0 adds the four variants while preserving existing records and SQLite schema 1.
- Previous photo navigation beside Next photo / skip, retaining the current photo queue and unsaved drafts, with the button disabled at the first photo.
- Rectangular Wall annotations with dark grey outlines and translucent medium grey fill, editable position/size/rotation, photo links and saved history. Walls render beneath door/window symbols; annotation/export schema 1.2.0 preserves existing records and SQLite schema 1.
- Delete-key removal of the selected saved plan annotation while the canvas has focus, using recoverable saved history and leaving text editing, unsaved drawings and annotations on other floors unaffected.

### Changed

- Match the desktop photograph/annotation panel to the floor-context panel height and allocate surplus space to the reference photo. Photos keep their aspect ratio, zoom remains contained, and small screens retain the stacked layout.
- Compact the room review header and floor controls, with accessible icon actions, active-tool highlighting and Viewing aid above the plan. The floor-context canvas now grows with the window height to provide more annotation space.

### Fixed

- Ctrl/Alt/Meta combinations no longer nudge or rotate annotations as if their unmodified movement keys had been pressed.

## [2.6.0] - 2026-12-01

### Added

- Window spans and dashed door-opening/swing symbols with endpoint or numeric width adjustment, rotation, independent swing/hinge flips and equal paired leaves. Annotation/export schema 1.1.0 adds these plan-object variants while preserving existing records and SQLite table schema 1.
- Visual photograph curation with an enlarged photo beside the plan, movable outline camera cones, click-to-aim and keyboard rotation/nudging, independent camera levels and optional physical-space identification.
- Editable rectangular/polygonal furnishing footprints with names, rotation, resizing and supporting photograph links, separate from original room boundaries.
- Local SQLite annotation storage with committed-save feedback, revision/conflict checks, recoverable removal and historical restore, automatic JSON snapshots, daily AEST backups, manual backups and portable JSON downloads.
- Pipeline 1.3.0 organizes general floor references, Outside, Entryway, grand stairwell/mezzanine, service stairs and the ornate spiral staircase into 27 owner-associated photo collections while preserving original filenames and folder subgroups.
- Eleven shared-stair connections retain separate up/down folder context, with Subcellar and Roof reference levels and an explicitly unregistered owner annotation for the cellar service stairs.
- Collection browsing, source-folder filtering, existing-space highlights and direct review links, with optional collection/scope metadata compatible with schema 1.0.0.

### Fixed

- Unlabelled-space galleries distinguish specifically mapped space/system/connection references from general floor context instead of displaying every room photograph on that floor as a fallback.

## [2.5.0] - 2026-12-01

### Added

- Fifth-floor review catalogue for AA–GG and fourteen physical regions, preserving all three FF components, five unlabelled outlines, BB identification-sign evidence, independent registration and unresolved stair/skylight and mansard interpretations.
- Sixth-floor HH/II catalogue with nine physical regions, all three II components and separate open-to-below court, exterior terrace, stairs and elevator.
- Cellar catalogue for JJ–OO and ten physical regions, independent native-image registration, preserved PP associations and explicitly unresolved source-reference, metric and vertical alignment.
- Reproducible checkout support and Python/browser regression coverage for all seven independently image-registered floor catalogues.

### Fixed

- Clicking a blue plan region now selects its physical space in the dropdown and refreshes its preview/gallery; pan gestures and vertex editing retain their separate behavior. Regions also support keyboard selection and show a pointer cursor.
- Pipeline 1.2.1 leaves orientation/bearing metadata null and labels review/contact-sheet alignment unresolved when a source has no building transform.

## [2.4.0] - 2026-12-01

### Added

- Independently registered fourth-floor review catalogue for W–Z and twelve physical spaces, retaining separate X/Z components, six unlabelled outlines, open-to-below uncertainty, inferred setback and existing W-to-X photographic filename evidence.
- Pipeline 1.2.0 distinguishes explicitly pinned, unresolved SVG overlap observations from newly introduced intersections without altering source boundaries.

## [2.3.0] - 2026-12-01

### Added

- Third-floor reference extraction for seven SVG groups P–V and 25 physical spaces, retaining both P/R components and sixteen unlabelled outlines with an independent registration and six held-out alignment checks.
- Explicit logical-group photograph scope in metadata and the review gallery; physical-component and camera assignments remain unresolved.

## [2.2.0] - 2026-12-01

### Added

- Second-floor extraction for SVG groups J–O and ten physical spaces, including four unlabelled circulation/elevator entities, with independently fitted registration and held-out alignment checks.
- Floor-specific review/regeneration and direct review links, preservation of all processed-floor reports, and explicit audited migration to floor-scoped correction checksums.

### Fixed

- Registering another floor no longer invalidates unchanged first-floor reviews or replaces its processing report in the catalogue.
- Preserve unresolved floor elevations and the SVG's uncertain O designation in second-floor metadata and review warnings.
- Load the SVG processing stack when geometry work is requested, keeping it out of read-only review-server startup.
- Keep plan images and boundary overlays synchronized while switching floors, including rapid selections and slow source-image loads.

## [2.1.0] - 2026-11-30

### Added

- First-floor room extraction pilot: native-resolution masks, transparent trace crops, boundary SVGs, context images, logical groups and physical components, including unlabelled spaces.
- Versioned spatial adapters, source bindings, evidence schemas, persistent correction inputs, reproducible contact sheets, validation overlays and exact raster recomposition checks.
- Local review page with polygon editing, source provenance, uncertainty warnings and galleries imported from existing owner-organized photographs, including owner-reported identification-sign evidence.
- Floor-by-floor continuation plan with independent registration, repeated-label and void checks, and review checkpoints.
- Independent architectural annotation data and non-destructive annotated-scan ingestion with affine/projective control-point registration and residual errors. Remaining floors are inventoried and gated pending pilot review.

### Changed

- Explicitly ignore resumable EFTA PDF download checkpoints alongside all downloaded PDFs and extracted PNGs, including custom download directories.

### Fixed

- Avoid repeated missing-directory probes while importing photo associations in a plans-only checkout; absent photos remain explicitly reported.

## [2.0.0] - 2026-11-30

### Added

- Full acquisition specification for 1,501 source PDFs and 1,505 PNGs, including exact descriptive filenames, checksums and existing rotations.
- Explicit `--scope plans` subset, repeatable local archives, full-collection regression tests and a maintainer manifest builder.
- Folder-by-folder EFTA catalogue and JSON snapshot, now covering all reference files and acquisition targets.
- Rebuildable PDF contact sheets with exact filename labels, folder bookmarks, linked index and explicit missing-image handling.
- Published 172-page PDF contact sheet covering all 1,505 images, with documentation and clean-checkout staging support.

### Changed

- **Breaking:** reference/floor directories and geometry JSON now live under `house-plan`; viewer and model exports live under `3d-models`. Root HTML entry points redirect to the new locations. External asset paths must be updated.
- Setup, dry-run, report, offline and verification default to the full collection, with 3,006 asset targets. Source PDFs not already in reference folders are retained in `assets/pdfs`.
- Reference photograph extraction explicitly decodes embedded images to lossless PNG, preserving the existing naming convention and bytes.
- Documentation, file links, acquisition targets, staging and tests follow the reorganized layout. uv caches are ignored.

### Fixed

- Browser shutdown transport errors no longer obscure cancellation or the original acquisition error.

See `docs/installation-report.md` for fresh-environment installation, real DOJ acquisition, full local reconstruction and test results.

## [1.3.0] - 2026-11-29

### Added

- Pinned provenance manifest for seven reviewed architectural floor-plan documents and 31 retained original/authoring artefacts.
- Recursive local archive/cache providers and a visible Playwright DOJ provider with manual age verification, conservative throttling, retries, PDF/checksum validation and range checkpoints.
- Deterministic Poppler extraction, lossless rotation, non-overwriting atomic installation, offline/verify/dry-run/report commands, structured event logs and isolated tests.
- Storage audit, reproducibility report, publication allowlist/staging command, rights review checklist and architecture decision.
- Git attributes preserve exact file bytes across checkouts so retained asset checksums remain valid on Windows.

### Fixed

- File-index, test and geometry-refresh paths now follow the actual floor, model and root geometry directories.
- Browser smoke previews go into ignored staging rather than overwriting existing documentation images.

Existing source photographs, PDFs, authored geometry, modelling files and traces are preserved. No textured mesh exporter was present to regenerate; the unreviewed reference corpus remains local.

## [1.2.0] - 2026-11-28

### Added

- Local `index.html` with floor-by-floor SVG, trace-check, source image and PDF previews, image zoom and direct file links.
- A 3D viewer tab that preserves its camera and walkthrough state when switching to floor plans.
- Download links for GLB/DAE models, geometry data and a return link in the standalone viewer.
- File-link/source-mapping tests and browser coverage for index navigation and compact layout.

## [1.1.0] - 2026-11-28

### Added

- Human-height first-person walkthrough with arrow keys, optional WASD movement, drag-to-look and walking over the existing entrance surfaces.
- Page Up/Page Down and R/F floor switching, direct floor selection and safe arrival positions across seven levels.
- A persistent current search-zone letter indicator using the traced room polygons, including unlabelled and repeated-code areas.
- Clickable floor map showing position and heading, and a zone jump selector.
- Navigation boundary checks for floor edges and shaft openings, with partition fading to allow exploration of the existing doorless model.
- Geometry regression tests, a real Chrome/WebGL smoke test, source-data embedding utility, user instructions and an architecture decision record.

### Changed

- Walkthrough temporarily uses full-height walls, a single unspread floor, a wider camera field of view and a close near plane; exit restores the original orbit presentation.

The existing exported model files and original source plans are unchanged.
