# Room reconstruction input and preview contract

Version 1.3.0. Initially implemented 2026-12-02 for the Room A local trial.

The Floor 6 builder captures Rooms HH and II with shared corridor and terrace
fittings as kind `floor6-room-studies`, schema 1.0.0. II keeps three source
components. The shared floor assembler adds the exterior terrace and preserves
the light-court opening. The terrace glazing is an optional treatment of the
saved door markers. See the [Floor 6 guide](../floor6-reconstruction.md).

The Floor 5 builder captures Rooms AA–GG and shared fittings as kind
`floor5-room-studies`, schema 1.0.0. FF preserves all three source components
and includes the adjoining authored bathroom. DD also includes an authored
bathroom outline. The optional `reviewed_geometry` capture supplies the
corrected A-106 shell to the furnished overview and building walkthrough. The
overview retains the saved furnishing footprints and camera poses. See the
[Floor 5 guide](../floor5-reconstruction.md).

Optional `fitted_units` are preview estimates with explicit footprints and
vertical placement inside the room. They carry original photographs as
evidence and have no saved annotation revision. Room CC uses this field for
its fitted kitchen cabinets.

The Floor 4 builder captures Rooms W–Z and their shared fittings as
kind `floor4-room-studies`, schema 1.0.0. X and Z each retain two separate
source components. The overview uses the building preview's slab cuts and
labels the four logical room groups. See the
[Floor 4 guide](../floor4-reconstruction.md).

The Floor 2 builder captures six room studies J–O and their shared fittings as
kind `floor2-room-studies`, schema 1.0.0. It uses the current Floor 2 plan
frame and a preview-only elevation adapter based on the drawing schedule.
Supported room thresholds replace the structural walls near each room. The
overview reuses the Room D upper opening and preserves stair and lift cavities.
See the [Floor 2 guide](../floor2-reconstruction.md) and
[decision 0041](../decisions/0041-floor2-room-studies.md).

Floor 3 extension (2026-12-15): `tools/reconstruct_floor3.py` captures master
snapshot kind `floor3-room-studies`, version 1.0.0, with seven room studies and
shared fittings from one read-only annotation/history transaction. It reuses the
floor assembly with explicit floor identity, template room, navigation and notes.
The same write-free assembly supplies the building preview. See the
[Floor 3 guide](../floor3-reconstruction.md) and
[decision 0035](../decisions/0035-floor3-room-studies.md).

Room config schema 1.0.0 gains additive optional fields: `elevation_reference`
names a schedule path and level ID, deriving a frozen display-only floor offset
from the schedule's common ground datum. Its exact source bytes are hashed.
Native-frame validation and physical-space loading use the unchanged editor
floor; its adapter is never saved. `alignment_space_ids` selects the corresponding
labelled physical components for comparison with the complete matching legacy
set, excluding ancillary additions. `space_surface_colors` supplies estimated
surface colours for selected physical spaces; these are not floor-covering
assignments. `plan_only_object_ids` explicitly retains selected records without
solid display roles or missing-role warnings. Passage bindings can also use
`opening_clearance_hosts` for reviewed return corners at the passage's height.
Existing snapshots/configs without these fields retain their previous behavior.

Floor 1 extension (2026-12-14): optional `space_ids` captures current physical
boundaries/corrections; `boundary_extensions_px` adds explicitly interpreted,
connected shell areas without changing the source outline. Multipart geometry
and holes remain separate. `opening_clearance_hosts` names additional existing
return hosts to cut at that opening's height range; it never enables an implicit
cut in unrelated hosts. Display roles may name `footprint_cutouts` using other
selected IDs for fitted basins/appliances. `presentation` enables the optional
schematic furnishing module and estimated material palette. `floor_navigation`
adds local preview links. All are additive within the existing room input/config
schema 1.0.0; older snapshots keep their existing behavior.

`tools/reconstruct_floor1.py` has a separate master snapshot kind
`floor1-room-studies`, version 1.0.0. It stores one read-only annotation/history
transaction plus nine frozen room inputs, shared-fitting inputs and current
physical-space geometry. The combined scene replaces structural geometry within
dedicated rooms, retains the shared shell and elevator shaft and keeps Room D's
stair/hall bounds local. Master replay uses this floor command; per-room replay
continues to use the room command. See the [floor 1 guide](../floor1-reconstruction.md)
and [decision 0031](../decisions/0031-floor1-room-studies.md).

Room D extension (2026-12-14): optional `staircase` binds three explicit flight
axes/widths/counts to selected stair IDs, joins two turning landings at matching
heights, validates the floor 2 arrival and rejects upper slabs crossing the route.
The generated scene adds closed step wedges, nosings, platforms, guard paths,
an explicit upper landing and its complementary opening. Source footprints and
active adapters remain unchanged. `additional_photo_ids` adds unplaced reference
photos to the gallery; `reference_files` pins additional drawing/elevation assets
in snapshot checksums. `initial_photo_id` selects the initial evidence view.
These are additive options within the existing 1.0.0 input/config bundle; old
snapshots do not gain stair geometry or new references. The report also pins the
optional stair module. See [Room D](../room-d-reconstruction.md) and
[decision 0030](../decisions/0030-room-d-grand-stair.md).

Room B extension (2026-12-13): `house-plan/_reconstruction/room-b.json` uses the
same snapshot contract. Optional `title` supplies room-specific interface labels;
otherwise the title follows `room_id`. An opening binding may name an explicit
list of curved-wall hosts. It retains the saved span, checks sampled offset and
a maximum 30-degree direction difference against every selected host, and cuts
all selected hosts together. Optional `passage_bindings` maps selected rectangular
`open_space` IDs to explicit host lists: only these records cut their saved
footprint from those hosts below the estimated door head. Missing or displaced
passage hosts fail validation. Open-space records without a binding still never
generate a solid or implicit cut. All original marker coordinates remain intact.
See the [Room B study](../room-b-reconstruction.md) for scope and build commands.

## Sources and storage

`tools/reconstruct_room.py` reads the owner annotation database using SQLite `mode=ro`, `query_only=ON` and a single read transaction. It reads records and their revision history without instantiating the writable editor store, creating a database, saving annotations or triggering backups. SQLite database schemas 1/2 and annotation export schemas 1.3.0/1.4.0/1.5.0 are supported; unknown versions fail explicitly. Schema 1.5.0 adds permanent public object IDs and optional reference images; authored reconstruction selections continue to use the unchanged internal annotation keys. Schema 1.4.0 adds rectangular `open_space` passage/clear-area annotations. Without an explicit passage binding, these remain selectable plan evidence and never generate solid objects or implicit wall cuts, even if a solid display role is configured for their ID.

The reconstruction input bundle uses schema 1.0.0. It contains the annotation snapshot, explicit reconstruction configuration, selected photo catalogue entries, associated room photo IDs, room geometry, floor/building adapters, legacy level geometry and source checksums. Deleted records remain in the snapshot but are excluded from reconstruction. Object IDs come from the authored selection; photo association selects cameras independently of whether their positions lie inside A. Cameras placed on a different reference level are reported rather than interpreted using the first-floor adapter.

`house-plan/_reconstruction/room-a.json` stores schema 1.0.0 reconstruction selection, wall sources, opening bindings, optional endpoint trims, object placement roles, display dimensions and adapter check landmarks. These are reconstruction interpretations, separate from owner annotation payloads. The initial 41 selected IDs include A's internal structure, openings and objects; new first-floor door records are not automatically pulled into this room selection.

Local outputs live below `.asset-work/`: `index.html`, `scene.json`, `report.json`, build notes and `snapshots/<SHA256>.json`. The snapshot filename hash covers the exact canonical JSON bytes, including the final newline. Replaying a snapshot reuses its embedded configuration and adapters. Trace, SVG and available photograph hashes must still match; missing photographs produce availability warnings, while mismatched bytes fail. A stale room extraction also fails. The original viewer hash pins the embedded rendering libraries. Replaying a snapshot does not read newer database records.

The build report pins the snapshot, generated scene, builder/template/client sources, selected IDs/revisions and checked source files. Generated snapshots, photograph references and previews remain local and outside publication staging. Reusable code, tests, authored configuration and documentation are explicitly listed in source staging.

## Coordinate adapter

The adapter composes `source_to_floor` and `floor_to_building`, retaining the existing affine convention. Building XY metres become legacy plan feet by division by 0.3048. Viewer-local coordinates are `(X_ft, legacy_first_floor_z_ft + (floor_elevation_m + display_height_m)/0.3048, -Y_ft)`. The existing viewer root offset is `(-25, 0, 46)` feet. Both local and world camera positions are reported.

A camera heading is clockwise from image top. Transform the image-space direction `(sin(heading), -cos(heading))` through the same adapter before converting to the viewer's X/Z plane. The saved illustrative cone angle is horizontal; the client converts it to a vertical perspective field of view using the viewport aspect ratio. Camera height and pitch are explicit display assumptions.

First-floor landmark checks and the Hausdorff distance between adapted A geometry and the frozen legacy room polygon check adapter consistency. They do not establish independent survey accuracy. Unknown metric/vertical transforms are rejected, and failed landmark checks stop a build. The trial retains the estimated status of the existing first-floor registration.

The separate [vertical dimension evidence](../vertical-dimensions.md) records newly reviewed drawing elevations and local ceiling levels. It is not a runtime adapter or an instruction to replace Room A's display heights. Adoption requires explicit datum/room mapping and a versioned spatial change that preserves saved annotations and earlier snapshots.

## Structure and objects

Perimeter hosts follow the existing A outline using an estimated thickness. The selected internal wall annotations form four explicit runs; multi-stub runs bridge door gaps as reconstruction estimates. The current authored wall runs are axis aligned. A rotated or substantially displaced source run requires a revised binding and fails rather than being silently squared off. The generic opening cutter also supports rotated spans and hosts.

Each opening binds to an explicit host. Projection is accepted only within the configured distance and angular tolerances. Hostless or incompatible openings remain unresolved markers. The original marker endpoints remain intact in the snapshot and plan alignment view. Explicit endpoint trims affect generated geometry only; the initial window trim is 0.12 m at A and 0.23 m at B to clear adjacent walls.

Construct wall layers at each sill/head/door/host height and subtract the bound opening from its host before unioning the wall solids. Test resulting spans for obstruction by other hosts. This preserves window sills and lintels and avoids adding uncut legacy walls behind new openings. The local trial renders newly generated A hosts; legacy wall geometry is comparison data in the plan view.

Doors retain hinge, swing and leaf count and use a documented illustrative pose in overview. Photo viewpoints hide these unverified leaf poses to avoid occluding comparisons. Closet geometry is an open shell with its separately bound doors. Other objects have explicit floor/wall/ceiling placement roles and estimated vertical dimensions. Simple fixture and furnishing geometry conveys arrangement without establishing exact object shape. Optional small details remain available as source footprints.

## Read only preview behavior

The generated HTML embeds the existing Three.js and OrbitControls distributions plus the frozen scene. It loads original photographs and the trace through relative local file links; it requires no server or new framework. Keep the checkout and output directory together. It is not a portable single-file photographic package.

The preview supports orbit/top/cutaway views, a trace/model/annotation comparison, optional camera markers, object evidence links, photo browsing and estimated photograph viewpoints. Camera estimates are flagged when outside supported floor space or intersecting generated walls/estimated solid objects. Flagged or unplaced photos remain viewable without moving the saved camera. The client never writes back to the review API or database and provides no constrained circulation or photographic calibration.

See the [implementation plan](../room-reconstruction-plan.md), [pilot report](../room-reconstruction-pilot.md) and [architecture decision](../decisions/0012-room-a-reconstruction-pilot.md).
