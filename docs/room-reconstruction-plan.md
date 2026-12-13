# Room A reconstruction and first floor door pass

Date: 2026-12-02. Status: snapshot, alignment and local reconstruction preview implemented; owner visual review is next. See the [pilot report](room-reconstruction-pilot.md) for build instructions, results and unresolved interpretation questions.

Turn the Room A annotations into an inspectable 3D trial before requesting another exhaustive room review. The owner can continue an optional door pass across the first floor using the existing editor. That pass and the reconstruction trial can progress independently.

Success means the saved work produces a recognisable Room A, useful photographic viewpoints and demonstrable openings, with a short list of specific questions left for the owner. Completion of every photograph, movable object or first-floor door is unnecessary for this trial.

## Starting position

For the next building-wide structural pass, apply the owner's
[2026-12-12 stair clarification](stairs-reconstruction/README.md): grand, spiral
and service stairs are three continuous systems across their connected levels.
Their source-folder separation is organisational. Include their slab/ceiling
openings in the structural preview, even while detailed stair modelling remains
outside the original Room A pilot below.

The project is version 2.6.0 with unreleased editor improvements. Annotation exports use schema 1.3.0; SQLite remains the authoritative annotation store. On 2026-12-02 the saved data contains 52 active cameras, all associated with photographs in the A folder, and 52 active plan objects across the first floor, including 16 doors. These counts will change as curation continues.

Room A has saved placements for 52 of its 56 associated photographs. An initial spatial check places the centroids of 41 active objects inside the existing A outline; 32 have photograph links. This is a selection aid, not an authored room assignment. Include relevant boundary objects and photographs taken from outside A through an explicit selection of stable IDs.

The saved plan records describe positions and footprints in native trace pixels. The first-floor metric transform is estimated. Object heights, door heights, window sill heights, camera height/pitch and lens calibration are not supplied by these records. The existing 3D viewer contains broad wall meshes and allows movement through partitions; it does not consume annotation exports.

The [architectural dimension findings](vertical-dimensions.md), recorded after the initial trial, now supply source floor elevations and some local ceiling levels. Adopt them through an explicit vertical-adapter update after reconciling datums and room mappings. This work can proceed independently of the owner's continuing door pass.

## Owner door pass

Continue around the first-floor plan in a convenient order, covering the remaining labelled areas and shared corridors when enjoyable. There is no requirement to finish this pass before reconstruction starts.

1. Place one marker for each physical opening, including shared doorways only once. Retain existing markers and their IDs; move or resize them when correcting an opening.
2. Set the approximate span and orientation. Choose single or paired leaves, hinge and swing when the reference makes these clear. If uncertain, leave confidence as possible and add a brief note about the uncertainty; the tool's default symbol is not evidence of a verified swing.
3. Link one useful photograph when readily available. A short note such as "plan only; swing unclear" is sufficient when working from the drawing. Precise camera placement and multiple supporting photographs are optional.
4. Save as usual. Keep descriptive names when helpful, or retain the unique automatic names. Use the existing backup controls at a convenient stopping point.

Prioritise room entrances, connections to corridors, internal bathroom/closet doors and exterior doors. Additional walls, furniture and camera placements are optional. A door marker can remain useful while its corresponding 3D wall is unresolved. No new spreadsheet or naming system is needed.

## Reconstruction milestones

### 1 Capture a reproducible Room A input

Create a local snapshot through the existing consistent export/backup mechanisms. Record its hash, annotation IDs and revisions, trace/photo hashes, transform configuration and selected A object IDs in a build manifest. Keep snapshots and generated previews under ignored local working storage; keep reusable configuration and code in version control. Never copy the live SQLite file as a backup while it may be changing.

Read active records and retain their original types, confidence, notes and evidence links. Use all associated A photographs without excluding cameras outside its polygon. Select objects explicitly after reviewing spatial candidates and boundary cases. A later build can deliberately capture a newer snapshot; owner saves continue independently and remain authoritative.

**Deliverable:** a repeatable local input manifest and validation report. A rebuild from the same snapshot selects the same records, and no annotation revision or source asset changes.

### 2 Prove plan and model alignment

Build a small read-only adapter from annotation pixels through the existing floor/building transforms into the viewer's feet and Y-up coordinates. Reuse the current Python geometry dependencies and embedded Three.js assets. Avoid a new application framework or database migration.

Show selected footprints and camera origins/headings over a top view of the existing first-floor model. Check the entrance to A, internal partition junctions and the street-side window against the trace and sample photographs. Account explicitly for the existing viewer's root offset and legacy first-floor elevation. A clockwise plan heading must remain correctly oriented after the image Y-axis and viewer Z-axis conversions.

**Deliverable:** a diagnostic alignment preview with source/model overlays. Unit conversions, axis direction and reference landmarks agree; unexplained discrepancies are listed before solid geometry is built. Numerical tolerance tests verify the adapter, not architectural survey accuracy.

### 3 Build the Room A structure and openings

Generate a separate local reconstruction preview using the existing viewer components. Start with A's seven saved internal wall annotations and the relevant existing perimeter/context geometry. Identify overlapping legacy walls so the preview replaces the affected geometry rather than drawing duplicate solid partitions.

Associate each selected door/window with a particular wall segment using geometric candidates and an explicit, reproducible binding. Ambiguous, overlapping or unsupported candidates remain visible as unresolved markers. Do not choose a wall solely because it is nearest. Store any reviewed binding in reconstruction configuration without rewriting the annotation payload.

Generate wall sections around supported openings, including lintels and window sill sections. Keep explicit display assumptions for wall/door height, window sill/head height and any missing thickness in reconstruction configuration, with estimated status. Check them against the existing storey model; source them from evidence when available. Display a door leaf in a documented illustrative pose; hinge/swing settings do not establish its photographed open angle. Changes to generated geometry must not alter source room polygons.

**Deliverable:** an orbitable Room A shell with visible, correctly aligned openings and a report of assumptions and unresolved wall associations. No claimed opening remains blocked by a duplicate wall mesh.

### 4 Add representative objects and photograph navigation

Add simple representations of the desk, monitor assembly, closet, major shelving and bathroom fixtures. Use generic geometry with explicit height assumptions. Wall-mounted and ceiling-mounted items need explicit placement roles; their plan rectangles must not automatically become floor-standing boxes. Keep small movable items optional and retain the ability to inspect their original annotations.

Make a camera marker or photograph selection open the original photograph beside the 3D scene and move to its estimated XY location and heading. Show the saved confidence. Camera height and pitch use documented preview defaults; the saved cone angle is an illustrative view estimate, not a calibrated lens. Show a warning for viewpoints inside generated solids or outside supported floor surfaces, and offer photo-only inspection instead of silently moving the saved camera.

**Deliverable:** a recognisable Room A with selectable reference views and object-to-photo links. The monitor/desk area, closet and bathroom can be compared with their source photographs without claiming pixel-perfect matching or photographic textures.

### 5 Validate usefulness and choose the next increment

Review the preview against representative existing photographs of the main room, closet, bathroom and rear storage area. Ask the owner only about concrete discrepancies that materially affect the reconstruction. Reuse existing annotations and record software-derived candidates separately for review.

For the trial, retain the existing permissive walkthrough behavior and label it clearly. Visual door cut-outs do not establish physically constrained circulation. Wall collision and doorway-aware navigation are a later increment that must use the same generated wall/opening geometry; they must not treat every added floor-wide door marker as a verified route.

**Deliverable:** comparison images, a concise unresolved-questions list and a pilot report recording which annotation types were consumed, which required extra interpretation and which added little value. Record engineering effort during implementation; saved annotation timestamps cannot establish the owner's hours spent curating.

Extend to Room B or the wider first floor only after the Room A preview demonstrates useful reuse. Choose the next room for its ability to test a different layout and reuse the method. Future rooms start with structure, permanent fixtures, major furnishings and a few informative photographs; add detail when it resolves an identified question.

## Implementation and verification

The implementation adds `tools/reconstruct_room.py`, `tools/reconstruction-preview.html`, `tools/reconstruction-preview.js` and `house-plan/_reconstruction/room-a.json`. The [reconstruction specification](specifications/room-reconstruction.md) defines the snapshot/adapter contract. The [architecture decision](decisions/0012-room-a-reconstruction-pilot.md) records the separation of annotations and generated reconstruction.

Tests must cover:

- Schema/type validation, deleted records, stale source hashes, missing images and explicit object selection, including cameras outside A.
- Pixel/metre/foot conversion, image/viewer axis conventions, camera heading and root/elevation offsets.
- Supported single/paired and rotated door openings, window sill/lintel sections, ambiguous wall bindings and overlapping legacy walls. Use synthetic geometry with independently known expected results.
- Preservation of source assets and live annotation records; rebuilding an older snapshot must neither overwrite nor hide newer saves.
- Browser rendering, photo selection, estimated viewpoint warnings and existing offline viewer/editor behavior. Use disposable annotation databases in tests.

Run the relevant Python tests, existing Node index/walkthrough tests and affected Chromium smoke workflows. Keep the portable existing viewer and GLB/DAE exports working while the local trial is evaluated. Review source staging rules before adding a new local preview route or build artifact.

Update README, changelog, coordinate documentation where behavior changes, and the pilot report alongside implementation. The local trial is included in release 2.7.0; further integration into the main viewer can follow as a compatible minor release. Pushing or publishing still requires the owner's approval.

## Completion criteria

The phase is complete when a reproducible Room A preview consumes the saved annotations, passes alignment and opening tests, shows representative furnishings and photo viewpoints, and produces a short evidence-based recommendation for extending the method. The first-floor door pass may still be in progress. Full photographic calibration, realistic textures, detailed prop modelling, stair reconstruction and building-wide alignment are later work.
