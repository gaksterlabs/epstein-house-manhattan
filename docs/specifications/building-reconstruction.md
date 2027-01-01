# Building structural study

Version 1.10.0. This is a local preview alongside the
[Room A study](room-reconstruction.md), using the
[three-system stair interpretation](../stairs-reconstruction/README.md).

Explicit [Closet fixtures](closets.md) generate hollow shells on metric floors,
with candidate door associations, retained panels/lintels and illustrative open
leaves. Their estimated height differs from building walls. Plan-only levels
retain the footprint without inventing metric dimensions.

## Build and inspect

Install the existing `requirements-rooms.txt` environment. From the project root:

```cmd
.venv\Scripts\python tools\reconstruct_building.py
```

Open `.asset-work\building-reconstruction\index.html` in Chrome or Edge, or
double-click `3d-models\preview-current.cmd` to rebuild and open it. No server or
network connection is required. Save editor drafts first to include them.

The shared **3D previews** bar links available sibling floor overviews and the
building. Room/floor links to the building retain their floor through
`#floor=floor1` through `#floor=floor6`. Building floor selection updates this hash;
refresh and hash navigation restore it, with invalid/unknown values falling back
to the whole building. **Open Floor … preview** links to the selected floor's
generated overview, including when inspecting a room from the whole-building
view. Floors without a generated overview have no such link. Exported release
navigation uses that release's exact catalogue and cannot link to newer working
previews. Existing published HTML is unchanged.

The initial view separates ten levels vertically, from Subcellar through Roof.
Select any level to inspect it individually. Disable **Separate floors** to use
the schedule's physical elevations. **Cutaway** exposes interiors; disable it to inspect doorway
lintels and window sills. With both controls off, estimated upper wall bands
join the room shells to the next slab underside, closing the former gaps above
the estimated clear heights. Drawing elevations and original room/opening/stair
geometry are retained. Bands continue walls that reach a room's clear height;
low built-in panels and parapets are excluded, and existing taller walls are
not duplicated. The bands are hidden in separated, cutaway, individual-floor
and focused spiral-stair views. The optional scene field `stacked_wall_infill`
stores these display bands; older scenes without it remain readable.
Full-wall mode also retains each wall's own top height, including the spiral
enclosure extensions. **Source plan** compares saved boundaries and markers
against the registered editor image. Select a room, use the room list, or select
an object/opening to see its source details and linked original photographs.
On F1, **Objects** shows the fitted interiors and schematic furnishings from
Rooms A–I and the shared-space study, with their existing estimated heights.
On F3, the seven P–V studies supply schematic room fittings and furnishings.
It starts enabled on detailed builds. Other levels retain footprint markers.
**Cameras** shows
saved plan locations, not calibrated three-dimensional viewpoints.

**Street level** optionally shows a broad, neutral translucent plane in the
whole-building 3D view, off by default. It stays at the recorded sidewalk
elevation when floors separate. Without a recorded elevation, it sits 0.02 m
below F1's slab underside.
Its rectangle extends beyond the F1 bounds by at least 8 m on each side. Opacity
is 28%, with depth writing disabled so basement geometry remains visible through
it. The plane is an illustrative datum, not a surveyed street height or outline.
It does not affect room picking or camera framing. Individual floors and source
plans hide it while retaining the checkbox choice; focused stair studies and
older scenes without metric F1 omit the control.

## View, lifts, level switches and outside view

**Exterior facade**, **Cutaway** and **Separate floors** preserve the camera
position and orbit target. Floor separation spreads levels up and down from
the F1 datum. **Perspective**, **Top** and a floor selection refit the view.

**Elevator** shows lift regions as translucent tubes, one segment per level:
blue for the passenger elevator, amber for the service lift. Envelopes follow
the saved plan regions. Below F1 the passenger shaft continues the F1 region as
an estimate. The F1 car is schematic.

Each level in **Explore the house** has a checkbox. It shows or hides that
level in the whole-building view and keeps the camera. The level button still
shows that level alone.

**Outside view** starts with joined floors, full walls, the exterior and
surroundings. Use **Cutaway** and **Separate floors** in that view to expose the
interior while the street and camera stay in place. Press **Outside view** again
to restore the earlier settings. **Surroundings** adds opaque ground, sidewalks,
the roadway, trees and ghost massing of the adjoining buildings in any 3D view,
independently of the facade and floor layout. It retains its setting when
switching to the source plan. The **71st Street** marking sits flush with the
asphalt near the house. Exterior parts carry textures from
`house-plan/_reconstruction/exterior-materials.json`. Floors carry the
plan-view materials described in [Floor covering references](../floor-coverings.md#3d-previews).
Street layout, trees, neighbour sizes and material sizes are illustrative. See
decisions [0045](../decisions/0045-plan-view-floor-materials.md) and
[0046](../decisions/0046-building-outside-view-and-level-controls.md).

**Street** applies the same outside settings and puts the camera at eye level,
1.65 m above the sidewalk, on the far side of the roadway. It faces the centre
of the street front with a 64 degree field of view. Drag to orbit as usual.
**Perspective**, **Top** and **Outside view** return to the 42 degree study
camera; **Outside view** also restores the earlier settings. The button is
absent without an exterior. See decision
[0048](../decisions/0048-street-view.md).

The arrow keys move the view over the ground plane: Up and Down go forward and
back along the horizontal view direction, Left and Right go sideways. The orbit
point moves with the camera, so the height, heading and zoom stay the same. In
**Top**, Up goes toward the top of the screen. Speed rises with the distance to
the orbit point, between 1.5 and 12 m/s; Shift triples it. The keys do nothing
in **Source plan** or while a text field or list has focus. A view that was
moved with the keys is kept on layout changes, like a dragged view. In the
floor and room previews the keys work while the pointer is over the 3D view or
the canvas has focus, so that the page still scrolls elsewhere.
`createKeyTravel` in `tools/reconstruction-geometry.js` serves all previews.

## Walk-through

**Walk** puts the camera at eye height, 1.65 m above the floor, with a 68 degree
field of view. It joins the floors and shows full-height walls; **Separate
floors** and **Cutaway** are locked until the walk ends. The walk starts on the
selected level, or on Floor 1 at the head of the entry steps. A selected room
or object sets the start point. The camera faces the longest clear run.

| Input | Action |
| --- | --- |
| W / S or Up / Down | Walk forward / back at 1.4 m/s |
| A / D | Sidestep |
| Left / Right, or drag | Turn; drag also looks up and down |
| Shift | Run at 3.6 m/s |
| Page Up / Page Down | Go to the level above / below |
| Double-click a floor | Stand at that point, where no wall hides it; outside a walk, start one there |
| Esc, or **Walk** again | Leave and restore the study view |

A level button, **Perspective**, **Top**, **Street**, **Outside view** and
**Source plan** also end the walk.

A minimap shows during a walk only, at the lower right of the view. It shows
the source plan of the level underfoot, turned as in **Source plan**, with a
marker at the walker and a view cone. The cone shows the heading and the
horizontal field of view to 4.5 m; walls do not clip it. The plan changes with
the level. The viewer fits the metre-to-pixel transform from the saved
outlines, which the scene holds in both frames. **Canvas only** keeps the
minimap.

The body is a circle of 0.22 m radius in plan. These stop it:

- Wall faces, joined wall bands and closet sides whose height band meets the
  body between 0.32 m and 1.7 m above the feet. A wall below step height or a
  lintel above the head does not block. Door cuts are therefore open and window
  sills are closed.
- Stair rails of the grand, spiral and service stairs.
- A rise of more than 0.32 m, or a drop of more than 0.6 m. Slab openings,
  lift shafts and the open stairwell are ledges.
- Less than 1.75 m of headroom under a stair or landing.

The floor height comes from a ray cast down onto the slabs, room surfaces,
stair treads and landings, entry steps and street-door steps. The walker
therefore climbs the modelled stairs, and the caption names the level and room.
The sidewalks and roadway count as ground while **Surroundings** shows.

Furniture, fixtures, door leaves, lift tubes and the exterior facade do not
block. A door that the model could not cut through its wall stays closed. Some
cut doors open onto a second wall layer of the next room; those stay closed
too, as they appear.

Saved room outlines stop at the wall faces, so the slab has a gap in each
doorway through a thick wall. `door_thresholds` adds floor patches there, within
0.6 m of a door or 0.3 m of an open-space marker, never over a void. The patches
are display data, like the floor coverings: `scene.json`, its checksum and the
snapshot are unchanged. Focused stair previews have neither patches nor **Walk**.

`tools/building-walk.js` holds the collision (`createWalkCollision`, no
rendering) and the controller (`createWalkMode`).
Check the collision with `node --test tests\building-walk.test.cjs`. After a
rebuild, `node tests\building-walk-browser.cjs` walks the built preview in
headless Chrome or Edge: wall containment on nine levels, door openings, all
three stair systems, the stairwell ledge, level keys, double-click, the minimap
and the restored study view.

## Exterior facade

**Exterior facade** is off by default and overlays an independent envelope on
the retained interior assembly. **Separate floors** moves each shell section by
exactly the same offset as its floor. **Cutaway** clips facade masonry, glazing,
roof surfaces and seams at 1.1 m above each displayed floor, exposing the interiors.
The shell is sliced at slab undersides. The inspection roof assembly travels
with Roof and the full exterior view hides the overlapping structural roof
overlay. Cutaway keeps the structural roof available. Clipped exterior surfaces
are open sections.
Names, Objects, Cameras and service outlines remain available. No control choices
are changed by toggling the facade. Individual above-ground floors show their own
section, rebased with the interior. The inspection facade also shows the rear
elevation on Cellar and Subcellar.
Source plans hide the shell while retaining the checkbox choice. Perspective/Top
fit both the visible floor geometry and the displayed facade sections.

Configuration schema **1.4.0** adds optional `exterior_facade` (input schema 1.0.0).
Exterior scene schema **1.1.0** adds `floor_parts` to the original unsplit `parts`;
floor-keyed pieces retain global geometry coordinates and acquire display offsets
only in the viewer. Each section has its own world-space cutaway clipping plane.
Building snapshots/scenes **1.6.0** freeze that configuration and the four supplied
image checksums. Older configurations/snapshots remain supported and do not gain
a shell automatically. Focused stair views omit the control. Source files and
assumptions appear in the build report; photo links resolve locally in the viewer.
The existing release reviews are unchanged.

The shell uses F1–F6 registered bounds and the current floor schedule, with the
street at minimum building Y. It does not use the infographic's headline dimensions
to rescale the model. Its three-bay front, arched ground openings, balcony rails,
window surrounds, slate mansard and dormers follow the supplied front photographs.
The setback sixth-floor face has four openings as drawn on page 27 of the
[Cycle 7 inspection report](../__unsorted-new/EFTA01084314.pdf). On page 28,
the rear elevation gives the opening sizes and positions as proportions of each
storey. Drawing left maps to building east. Basement openings and the exterior
stair use the same elevation, with estimated depth and returns. Page 26 locates
the roof bulkheads, court and skylight. The roof trace uses the registered wall
width, rear wall and front setback line for alignment. Roof pitches, bulkhead
cap heights and the court depth are approximate. The drawing elevation schedule
governs the model. The report's 120 ft summary height is the top of the rear
bulkheads, as the NYC 2014 3-D Building Model shows
([ADR 0071](../decisions/0071-nyc-3d-model-roof-heights.md)).
Exterior cuts belong to the shell and are independent of authored room openings.
Snapshots predating the inspection opt-in retain their original photographic
mass and opening pattern.

Check geometry with:

```cmd
.venv\Scripts\python -m unittest discover -s tests -p test_building_facade.py
.venv\Scripts\python -m unittest discover -s tests -p test_building_reconstruction.py
node tests\building-reconstruction-browser.cjs
```

The browser check covers rendering, bounds/framing, independent control choices,
matching floor/facade offsets, world-space clipping planes, individual-floor and
source-plan transitions, reference links and source-geometry fidelity.
Front/rear screenshots are written under `.asset-work/browser-previews/`.

## Detailed floor 1

The building builder calls the same assembly as `reconstruct_floor1.py`; no room
HTML/scene exports need to exist first. The nine dedicated room shells replace
the coarse F1 shell, retaining detailed partitions, opening reveals, window bays,
built-in panels, door leaves, fitted-counter cutouts and floor colours. Shared
corridors and service spaces retain their saved boundaries. The shared browser
renderer supplies the same schematic furnishings, grand-stair treads, landings,
rails and hall context as the room/floor previews. **Cutaway** clips walls and
door leaves; **Objects** hides furniture independently of the stairs.

Room geometry uses building XY feet. It is converted once to building metres,
with the legacy viewer's vertical origin and root offset removed. F1 sits at the
building schedule datum. The F2 slab and room-selection surfaces use Room D's
upper opening instead of the generic scaled grand-stair core; other shaft/stair
holes remain. The gallery travels with the F1 study in exploded/individual views,
and reaches the F2 elevation when stacked. Its dimensions and rails remain the
existing room-study estimates. Service flights remain unresolved.

The F1 warnings retain Room I's legacy-boundary discrepancy. Other levels except F3 keep
their existing structural generation and provisional registrations. Published
versioned reviews remain frozen; rebuild the working preview to see this change.

## Detailed floor 3

The building builder calls `reconstruct_floor3.py`'s assembly from the same
annotation transaction as F1 and the structural levels. Seven room shells replace
the coarse F3 geometry, including explicit selected permanent fixtures, major
furniture, opening bindings and schematic surface colours. It preserves the
elevator/stair voids and uses the existing 10.96645 m schedule elevation. No
stair flights are inferred by the room assembly itself; the building attaches the
drawing-led bedroom stair afterward. Clear heights, mounts and materials remain
estimates; four doors remain unresolved and P/Q retain legacy-boundary warnings.
See the [Floor 3 evidence and replay report](../floor3-reconstruction.md).

Floor 2 uses the six room studies and shared fittings from `reconstruct_floor2.py`.
The furnished assembly preserves the lift shaft and stair cavities. The
connected grand, bedroom spiral and service stair geometry follows the building's
existing stair studies. See the [Floor 2 evidence and replay report](../floor2-reconstruction.md).

## Master Bath Court roof

Optional `court_roofs` in `house-plan/_reconstruction/building.json` places a
drawing-led roof over a saved region. The one entry covers the Master Bathroom
Court (`F3-UNLABELLED-004`): a coved roof with hips, an oval glazed lantern and
a faceted conical cap. The footprint is the bounds of the saved region. Heights
are metres above the floor finish.

| Value | Size | Source |
| --- | --- | --- |
| Springing | 4.85 m | Despont section, EFTA00523828, 1/4 in = 1 ft |
| Crown and lantern curb | 6.30 m | Same section |
| Lantern head | 7.62 m | Same section |
| Eaves and apex | 7.74 m and 8.82 m | Same section |
| Lantern, plan | 2.94 m by 2.06 m | Fourth-floor plan, oval marked Open to Below |
| Cap, plan | 4.02 m by 3.17 m | Fifth-floor plan, Master Bath Court roof |

Elevations A-292 (EFTA00258301, revised April 1991) show the same form. The
section scale is checked against its 11 ft 6 in dimension. The 2019 photographs
show a scaffold deck below the ceiling, so the roof is not confirmed as built
or as surviving. All sizes, the post count and the colours are approximate.

The viewer draws the roof on Floor 3 when **Cutaway** is off. A wall band joins
the estimated room wall height to the springing when the floor stands alone or
floors are separated. The roof stands at the foot of the light court, below the
roof skylight, so hide Floors 5 to Roof to see it from above. The Floor 4 slab
rim crosses the lower part of the shell; the saved Floor 4 region is unchanged.
The roof is selectable and lists its sources. Focused stair views omit it.
Snapshots without `court_roofs` build as before.

The Floor 3 overview and the Room T preview draw the same roof when their
**Cutaway** is off. `reconstruct_floor3.py` copies the entry into the frozen
configuration of the room that holds the region, and the room snapshot keeps
the region outline. One builder, `createCourtRoof` in
`tools/reconstruction-geometry.js`, serves all three previews.

## Entry steps, street level and hung sculpture

Optional `entry_stairs` in `house-plan/_reconstruction/building.json` sinks an
entry landing below its floor. Each entry names the hall region, the saved
stair marker and the street doors. The Floor 1 assembly derives the rest: the
steps descend along the axis that separates the marker from the doors, and the
landing runs from the marker to the hall end at the doors. The assembly cuts
the landing and steps out of the floor, lowers the street doors and any object
on the landing, and records `entry_stairs` in the Floor 1 scene. The building
caps Cellar walls beneath the landing so that they stay below it. The viewer
draws the landing, steps, lining walls, handrails and a mat. Saved regions,
markers and openings are unchanged.

Optional `street_elevation_m` is the sidewalk level relative to the F1 finish:
-1.524 m, because the drawings put the sidewalk at EL 0 ft 0 in and the Ground
Floor at EL 5 ft 0 in. With it, **Street level**, **Surroundings** and the
**Street** view use that level, the street front and party walls reach down to
it, the base course is a ring at the sidewalk, and the street door stands on
the entry landing. Without it, the street stays just beneath the F1 slab and
the facade is as before. The rear elevation is unchanged.

Optional `hanging_sculptures` in a room configuration places a hung figure:
plan point in native pixels, feet height, figure height, ceiling height, rope
tail, facing and colours. `createHangingSculpture` in
`tools/reconstruction-geometry.js` builds the bronze body from simple solids,
then the dress, veil and a three-strand rope. The building puts it with the
objects, so the **Objects** switch hides it. The Floor 1 overview carries the
features of all its rooms. See decisions
[0049](../decisions/0049-hanging-sculpture.md) and
[0050](../decisions/0050-entry-steps-and-street-level.md).

## Street doors, Cellar registration and Heights

Optional `street_doors` in `house-plan/_reconstruction/building.json` places
doors in the base of the street front. Each entry gives the door span in native
pixels of its level's plan, the sill depth below the sidewalk and the door
height. An entry can add an inside stair (platform and flight rectangles, riser
count) and an outside areaway (depth, riser count). The builder places them
through the level's registration, so they need `street_elevation_m`. The facade
cuts a void for each door. The viewer draws the leaf, the stair, the areaway
steps and railings, and a notch in the sidewalk.

| Door | Model | Basis |
| --- | --- | --- |
| Service entrance, west | Sill 0.5 m below the sidewalk; ten risers down to the Cellar floor; three steps outside | 1988 basement plan, A-209a, A-206, EFTA00001312 |
| East street door | Door at the sidewalk; nothing behind it | 1988 basement plan, 2010 facade elevation, street photographs |

The Cellar registration is not isotropic. The saved 1988 sheet is about 8%
shorter north-south than east-west. The north-south scale now places the
service-stair centroid on F1 and the street inner wall of the sheet (y = 2400
px) on the F1 street inner wall. Two checks are independent: the rear inner
wall is 0.03 m off, and the Elevator on the 1988 sheet lies 0.18 m from the F1
service lift. That Elevator was compared with the passenger elevator before,
which gave a false 7.9 m conflict. The Cellar and Subcellar floor levels are
the drawing levels, as before: 2.30 m and 5.32 m below the sidewalk. The
Subcellar plan reaches under the sidewalk; M-100 puts the Con Edison steam
service and meter there. Its registration is unchanged.

**Heights** shows a pole beside the street front with a mark for each level:
its height above the sidewalk in metres and as a drawing elevation, and the
storey height between floors. It also marks the sidewalk and the entry landing.
The labels keep a fixed screen size. Heights apply to the joined building, so
the switch joins the floors; separated floors and single-floor views hide it.
See decision [0053](../decisions/0053-service-entrance-cellar-registration-heights.md).

## Bedroom spiral stair

Current configuration schema 1.2.0 adds the optional `spiral_reconstruction`
interpretation. The lettered Spiral regions are retained for inspection/photo
mapping, with no inferred radial room walls. One octagonal enclosure has a clear
central well, a raised F2 base with three access steps, four winding flights,
two intermediate landings and floor landings. F3/F4 slab openings clear the
whole route while retaining their arrival sectors. Floors and selection surfaces
share these cuts. Explicit authored wall records remain intact.

The two rises use A-216/A-217's marked elevations and counts: 16+13 winding
risers from the raised F2 base, then 13+15 from F3 to F4. Exact landing levels
take priority over the drawings' rounded per-riser notes. Common XY fit, angular
spacing, access poses and materials remain estimated. No photo references are
required to build this interpretation. See [evidence and limits](../stairs-reconstruction/bedroom-spiral.md).

The generator also writes `.asset-work/spiral-stair-reconstruction/index.html`,
a focused review linked from the building, starting with stacked levels.
Flights belong to their lower floor and remain visible with Objects disabled.
Full-height enclosure walls span each rise; Cutaway exposes the stairs.
Schema 1.4.0 snapshots/scenes freeze this configuration and hash the ten supplied
PDFs. Earlier schemas and configurations without the opt-in retain their prior
core geometry. Editor geometry, photos and active adapters remain unchanged.

Press **F** or select **Canvas only · F** to hide the header, both side panels,
toolbar, footer, caption and legend, leaving only the rendered canvas. It also
requests browser fullscreen when supported. Press **F** again or **Escape** to
restore the interface. Orbit/pan/zoom and the current camera position/target are
preserved as the canvas resizes. If fullscreen is unavailable, the canvas still
fills the browser viewport. The shortcut ignores typing/select controls, held
key repeats and Ctrl/Alt/Meta combinations, and is available only in 3D mode.

An empty reference level uses its image rectangle for finite view bounds, while
retaining empty room, floor and wall geometry. It must export without NaN values.
Independent source-plan views apply the floor's configured display rotation to
the image and all overlays together, keeping native source coordinates intact.
Subcellar uses 90 degrees clockwise against F1 service-stair/elevator landmarks.

Subcellar, Cellar, F7 and Roof now use provisional study-only metric registrations.
Each retains its native **Source plan** and supports **3D study**. A visible level
note and `report.json` retain the registration limitations and landmark errors.
General floor heights, wall thickness, cut heights and
stair-core assumptions are explicit in
[`building.json`](../../house-plan/_reconstruction/building.json). Their source
annotations and active floor transforms are never rewritten.

## Added-level registration and roof interpretation

The registration fields were introduced in configuration schema 1.1.0 and remain
in the current 1.2.0 configuration. `level_studies` contains explicit
source-pixel-to-building matrices, pinned trace hashes, methods, independent
landmark checks, study-only region settings and optional preview traces.
Registration refuses a changed source frame. It does not migrate editor data.

| Level | Metric basis | Remaining limitation |
| --- | --- | --- |
| Subcellar | Owner-confirmed clockwise orientation; approximate stair/elevator separation against F1 sets isotropic scale | About 0.61 m independent elevator discrepancy; mechanical equipment is not interpreted as architecture |
| Cellar | Printed 15 ft 4 in dining-room width; saved service-stair centroid anchors translation | About 7.91 m independent elevator discrepancy; no continuous elevator is asserted |
| F7 | Estimated common 50 ft building width; saved service-stair centroid anchors translation | About 0.34 m elevator discrepancy; historical layouts and side-wall readings remain approximate |
| Roof | A-109 printed 50 ft width; service bulkhead anchors translation | About 0.64 m elevator-bulkhead discrepancy; pitch, detailed framing and access remain unresolved |

These are approximate fits, not independent surveying accuracy estimates. The
Cellar fit intentionally leaves the conflicting elevator in its source location
rather than distorting the plan to force agreement. Source labels and editor
classifications remain unchanged; settings here apply only to the study.

Subcellar has three `STUDY-` regions: an approximate M-101 envelope, service
core and elevator core. Dashed source-plan outlines distinguish these preview
traces from saved editor rooms. They do not add room IDs, photo assignments or
database records to the editor. More detailed partitions and equipment remain
future interpretation work.

F7 exterior/terrace regions do not generate full-height partitions. Roof
regions use separate slab surfaces: Roof 1 at source EL 97 ft 10 1/4 in, Roof 2
at EL 104 ft 2 3/8 in, service/elevator bulkhead caps at EL 105 ft 0 1/2 in,
and the Roof 8 strip at EL 97 ft 7 3/4 in. These are visual A-109 slab-label
readings, kept separately from the owner-supplied floor schedule. Roof 3 retains
the schedule datum as an explicit estimate; the unmeasured cornice/slate areas
are flat estimates. **Roof 5 is open to below**: neither its slab nor its
selection surface may fill that opening. Approximate parapet runs have their
own low heights; region boundaries do not automatically become roof walls.
Roof bulkheads cap their cores and never acquire automatic access holes.

## Snapshot and output contract

The optional `service_reconstruction` in configuration schema 1.3.0 adds an
estimated common service enclosure, winding/straight treads, end landings and
rails after detailed floor embedding. Ground–F4 connections have four flights;
shorter connections have two, ending provisionally at F7. Service slab cuts
follow the complete route while retaining the floor landing. Saved regions
remain evidence; amber source outlines and `service_stair_review` report plan
overshoot, removed preview wall area and sampled stair/slab clearance. Snapshot
and scene schema 1.5.0 freeze this interpretation and source-photo checksums;
earlier inputs retain their service guides. Roof-door height is unresolved and
the higher roof cap is retained. See the [service study](../floorplans/stairs-reconstruction/service-stair-build.md).

Current service configuration sets optional `rotation_deg` to 180, orienting
the access landing toward the saved service corridor on EFTA00025136. Older
snapshots default to 0. One pose applies to flights, rails, enclosures and floor
cuts. Explicit `access_space_ids` allow short level connectors and door-height
cuts, with gap lengths in the fit report; `roof_reference_spaces` marks the F6
shed roof as an exterior reference surface without changing saved classifications.

The consistent SQLite read freezes active/deleted camera and object rows with
stable IDs and revisions. Effective physical-space polygons are captured from
the original SVG plus current authored boundaries/corrections; stale bases fail.
Relevant JSON, SVG and trace checksums are checked before/after capture. Source
images and SQLite annotations are read only.

Schema 1.1.0 snapshots also freeze the complete elevation schedule and study
registrations/traces. Schema 1.0.0 snapshots/configurations remain supported and
retain their earlier plan-only levels. Replays use the captured configuration,
not newer registration settings. Scene schema 1.1.0 adds registration reports,
local surface elevations, optional stepped slabs and vertical view bounds.

Schema 1.2.0 snapshots additionally freeze the nine room-study inputs, shared-space
input and F1 assembly settings. All levels and room studies use one SQLite read
transaction. Room configurations and shared references are checksum-checked during
capture. Replays rebuild from these captured inputs, without reading live saved
annotations. Existing room-source validation still requires the pinned reference
files. Building scene schema 1.2.0 includes the assembled F1 detail and report;
ordinary building geometry remains in metres, while the nested `detail` retains
explicit `_ft` fields for the shared renderer. Older snapshots without this input
retain their structural-only F1. Build reports include room warnings, opening
bindings, source checksums and shared renderer provenance.

Schema 1.3.0 snapshots additionally require `floor3_study`, sharing the frozen
annotation payload with F1 and all levels. Scene schema 1.3.0 embeds both detailed
assemblies. Older 1.0.0–1.2.0 inputs remain supported and do not require Floor 3
room configs. New captures require their selected source assets and explicit
display-elevation schedule. Standalone room/floor exports are not prerequisites.

Schema 1.7.0 adds `floor2_study` to the existing shared annotation snapshot
and embeds the six detailed Floor 2 rooms in the scene. Replays of earlier
building snapshots retain their original Floor 2 structural study.

Schema 1.8.0 adds `floor4_study` to the shared annotation snapshot. The Floor 4
assembly uses the current building slab cuts and preserves the spiral and
service stair studies. Replays of 1.7.0 snapshots use their captured Floor 4
structural study. See the [Floor 4 guide](../floor4-reconstruction.md).

Schema 1.9.0 adds `floor5_study` to the shared annotation snapshot. New captures
include its reviewed A-106 walls, openings, fittings and fitted stair and lift
slab openings. Walk uses the reviewed wall and floor polygons for collisions
and support. The central court remains a plan reference with unknown surface
coverage. Earlier snapshots replay their captured Floor 5 geometry.
See the [Floor 5 guide](../floor5-reconstruction.md).

Schema 1.10.0 adds `floor6_study` to the shared annotation snapshot. The
assembly preserves the light court, lift shaft, service-stair opening and flat
shed-roof reference. An exterior parapet and four estimated terrace thresholds
are pinned to the Floor 6 snapshot. Earlier snapshots retain their captured
Floor 6 structural study. See the [Floor 6 guide](../floor6-reconstruction.md).

Output contains `index.html`, `scene.json`, `report.json`, `README.md` and
`snapshots/<SHA256>.json`. The hash covers canonical snapshot bytes. `scene.json`
is deterministic for the same snapshot and builder. `report.json` records source
and builder hashes, per-floor counts and every proposed/unresolved opening.
Reports store project-relative paths; the HTML resolves originals relative to its
output directory. Keep it with the checkout; it is not a portable photo bundle.

Replay an earlier frozen input independently of newer saves:

```cmd
.venv\Scripts\python tools\reconstruct_building.py --snapshot ".asset-work\building-reconstruction\snapshots\<SHA256>.json" --output .asset-work\building-replay
```

Outputs must remain under a subdirectory of `.asset-work`. Replay reuses captured
polygons, configuration, transforms and revisions. Referenced image files remain
external; later source-image changes can affect photo/plan appearance even when
the frozen geometric scene is identical. No preview calls the editor write API.

## Geometry and limits

Coordinates on all ten configured levels are building XY metres. Three.js uses `(X, elevation, -Y)`;
candidate drawing elevations use main ground-floor finish as zero. Exploded
separation is visual only. Wall height defaults to 3 m throughout; floor spacing
does not imply a uniform or measured room ceiling height.

Boundary outlines produce provisional partitions. Nearby authored walls replace
overlapping inferred material. A door/window must find a wall direction within
18 degrees and the configured distance/thickness tolerance. This proposes a
candidate, not a reviewed host binding. The full wall union is cut over the
opening's vertical interval; window sills and lintels remain. Unresolved spans
are orange markers. Open-space rectangles remove only walls, at full display
height. Their annotations never become slab holes automatically.

Stair openings use 68% scaled inner cores of explicitly configured stair regions,
clipped to those regions, retaining peripheral landing rings. These are visible
review candidates, not measured shaft dimensions or guaranteed headroom.
Configured open-to-below regions and elevator shafts use separate void rules.
Slab and coloured room surfaces share the same voids. Older snapshots retain
service continuity guides. The optional service interpretation replaces that
core with an estimated route and floor landing after detailed floor assembly;
its owner-authorized flight counts are not measurements inferred from photo count.

## Verify

The ten-level extension adds geometry regressions for preview-only transforms,
unchanged source pixels, stale registration rejection, conflicting landmarks,
schematic shell provenance, stepped roof/open-to-below semantics, signed datum
rebasing and legacy snapshot support. The Chromium workflow covers all ten
3D groups, real stacked elevations, exploded mode, visible alignment notes,
stepped roof surfaces and all four added source-plan views. Replay and preserved
authored/legacy asset checks are part of the implementation verification.

The 2026-12-14 build contains 170 display areas, including three schematic
Subcellar traces, 221 opening markers and 11 estimated stair cavities. There
are 29 unresolved wall associations; these remain visible review candidates.
Validation passed 23 building-geometry tests, 29 related reconstruction tests
and 12 legacy viewer/index tests, plus the ten-level Chromium workflow. Frozen
snapshot replay produced identical scene bytes; an older six-floor snapshot
still built with its four plan-only levels. All 23 checked authored/active-frame
and original viewer/model files retained their starting checksums. These are
snapshot counts, not targets for later saves.

The historical first six-floor build contained 129 physical areas on F1-F6, including 44 owner
additions, and 104 authored wall records. Of 180 opening/passage markers, 135
remove generated wall material, 14 already lie clear of it, and 31 lack a
compatible wall association. All three stair systems are represented, with nine
estimated slab cavities. These are snapshot counts, not targets for later saves.

Initial validation passed ten building-geometry tests, 24 Room A geometry/input
tests, 12 legacy index/walkthrough tests and the new Chromium workflow. Frozen
snapshot replay produced identical scene bytes. The original viewer, GLB and DAE
retained their Git HEAD checksums. The structural study is ready for visual
review; stair-core sizes, inferred partitions and unresolved markers need that
review before promotion to the portable model.

```cmd
.venv\Scripts\python -m unittest discover -s tests -p test_building_reconstruction.py
.venv\Scripts\python -m unittest discover -s tests -p test_reconstruction.py
node tests\building-reconstruction-browser.cjs
node --test tests\walkthrough.test.cjs tests\index.test.cjs
```

The browser workflow opens a disposable copy of the generated study, saves local
screenshots under `.asset-work/browser-previews/building-*.png`, and never opens
the writable review server. It cleans its isolated page/profile directories.

See [decision 0026](../decisions/0026-building-structural-preview.md) for the
separation of evidence, candidate geometry and the existing portable model.
