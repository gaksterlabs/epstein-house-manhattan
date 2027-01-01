# Cellar layout review

Reviewed 2026-12-18. Result: the Cellar plan in the evidence app does **not** show
the layout in the July 2019 photographs. Cellar review opens on **2019 layout
(reconstructed)** with 21 selectable, editable boundaries and the six
existing photo groups JJ–OO. **FBI-marked historic plan** loads the earlier
boundaries and their saved floor coverings.

This is a reconstruction from photographs and partial drawings. It is not a
survey. Expect position errors of 2 to 3 ft.

**2027-01-01: the 2019 layout is now the Cellar plan everywhere.** The owner
checked the Cellar model in VR.

- **Evidence review:** the base plan is
  `house-plan/_base-floorplans/cellar_2019_editor_base.png`, in the same
  1600 x 2800 frame. It shows walls, doors, stairs and lifts only. The rooms are
  the 22 layout rooms (IDs `CELLAR-2019-…`).
- **Placed objects:** the 114 objects placed on the 1988 sheet (walls, doors,
  benchtops, sinks and others) were deleted, as revisions that can be restored.
  The database was backed up first, to
  `house-plan/_review-data/backups/manual-20270101-101414-776782-AEST-a5cbff.sqlite3`.
  The 14 cameras and 3 markups were kept at the same pixel positions, on the new
  base. Check them against the 2019 rooms.
- **Earlier room edits:** the 1988-based boundaries and corrections are in the
  `_superseded` folders under `house-plan/_room-boundaries/` and
  `house-plan/_room-corrections/`. The 11 floor coverings saved on the old rooms
  are kept in `floor-coverings.json` but no longer apply.
- **Building model:** the Cellar is placed at true scale. Its rear wall is on the
  Floor 1 rear wall, and its street wall falls on the Floor 1 street wall. The
  layout doors and openings become wall openings. The service-stair room is 0.11 m
  from the Floor 1 stair anchor. The street door, landing and 9-riser stair use
  the layout positions.
- **Service-stair access:** the stair model puts the Cellar landing on its north
  side. An estimated passage joins it west to the pantry passage. In 2019 the
  stair was reached from the south landing.

## Why the photographs do not match the current plan

The FBI-marked sheet (EFTA00001491, EFTA00000771, EFTA00025137, EFTA00257881)
carries the title block **"Building Dept. Drawings / Basement Floor Plan /
December 17, 1988"** (the last digit is hard to read). It is the original Building Department drawing, re-issued
on a Despont title sheet as the existing condition before the 1989-91
renovation. Its lettering and room names (Servants' Dining Room, Trunk Room,
Receiving and Shipping Room) are from the original house.

No Despont Cellar floor plan is among the drawings in this project. The Despont
plans held here start at Floor 1. The FBI team marked the old sheet, probably
because it was the only basement plan they had, and wrote beside room KK
"3 separate rooms".

The renovation kept the shell, the service stair and the service lift. It
replaced most partitions. The proof is in three released Despont drawings:

| Drawing | Bates | Shows |
| --- | --- | --- |
| A-209, sections, Cellar and Subcellar (18 Dec 1989) | EFTA00258234 | North-south section through rooms 0-08, 0-06, 0-03, 0-04, 0-22 and 0-21; east-west section through Laundry 0-20 and Catering Kitchen 0-21 |
| A-209a, transverse sections (18 Dec 1989) | EFTA00258235 | Rooms 0-07, 0-08, 0-24, 0-09 at the street end; rooms 0-12, 0-14, 0-02, 0-04, 0-05 at mid-length |
| A-299c, interior elevations, Cellar (3 Jun 1991) | EFTA00258307 | Door positions on all four walls of Service Corridor 0-02 |

The 2019 photographs agree with that renovated layout, not with the 1988 sheet.

## What the photographs confirm

| FBI code | 2019 room | 1989 room | Main evidence |
| --- | --- | --- | --- |
| Hallway | One straight service corridor, about 5 ft wide, kitchen to street end | 0-02 | EFTA00000408, 746, 747, 1244, 1245 |
| JJ | Catering kitchen, plus the pantry passage south of it | 0-21, 0-22 | EFTA00000387, 391, 709, 1258, 1463 |
| KK | Staff suite west of the kitchen: north room with window and rear exit door, lobby, kitchenette, bedroom, bathroom, closets | 0-20 (laundry in 1989) | EFTA00000393-407, 1260-1271 |
| LL | Staff lockers, storage room, shower and WC | 0-12, 0-14 | EFTA00000411-420, 1273-1279 |
| MM | Laundry, with two closets and a supply closet | not a laundry in 1989 | EFTA00000423-430, 1285-1292 |
| Emergency exit | Service entrance with a blue stair up to the street | 0-24 | EFTA00000431, 1284, 1311, 1312 |
| NN | Comms tech room: workshop part and a long panel room | 0-08, 0-07 | EFTA00000434-437, 740-743, 1295-1299 |
| OO | Cisco room (sign on the door) | 0-06 | EFTA00000438-441, 1306 |

Fixed points used to connect the rooms:

- The LL door is directly opposite the double doors of the elevator vestibule
  (EFTA00001243).
- From the staff-suite door, the dumbwaiter is straight ahead across the kitchen
  (EFTA00000394). The dumbwaiter faces west.
- The service-lift door (round window, floor plate "C") is in the east wall of
  the pantry passage (EFTA00000385, EFTA00000710).
- The stair-passage door from the service stair looks west across the corridor
  to a cream door in the west wall (EFTA00000384).
- The corridor ends at a grey door with a round window and exit hardware
  (EFTA00000422, EFTA00000431). The service entrance is behind it.

Room names in use come from a staff e-mail of 5 Sep 2017 (EFTA00569711): Service
Entrance, Comms Tech Room, Laundry, Cisco Room, Staff Bathroom, Kitchen.

## How the plan was dimensioned

- Interior size (47.2 ft by 89.4 ft) and the positions of the service stair,
  service lift and passenger elevator come from the metric Floor 1 plan in the
  building study.
- Room sizes along the building come from section A-209. Sizes across the
  building come from A-209a. Section lengths were scaled by 1.059 north-south so
  that the long section spans the Floor 1 depth.
- The checks that agree: the 1989 elevator vestibule lies beside the Floor 1
  passenger elevator; the pantry lies beside the service lift; the corridor doors
  in A-299c line up with the stair passage and the vestibule.
- The plan is mapped into the saved 1400 by 2450 Cellar frame with
  `x_px = 58 + 27.63 * x_ft` and `y_px = 60 + 25.06 * y_ft`. The saved frame is
  not isotropic. The service stair lands on the stair drawn in the saved frame.

## What is not resolved

- The positions of the bedroom, bathroom, hall, closets and electrical
  switchgear room inside the staff suite. They are drawn as one tinted block.
- The room behind the cream door in the west wall of the corridor
  (EFTA00000384).
- The internal walls of LL.
- The extent of the dumbwaiter block south and east of the shaft.
- The pantry passage length. The photographs put the stair-passage door about
  2 ft north of where the layout keeps it.

On 2026-12-31 the kitchen, the corridor, the vestibule doors, the corridor doors
and the corridor artworks in the layout file were updated from photograph
measurements. See [Cellar kitchen (JJ) dimensions](cellar-kitchen-dimensions.md)
and [Cellar corridor structure](cellar-corridor-structure.md).
- Rooms 0-04, 0-05 (wine cellars in 1989) and 0-09 (workshop in 1989) have no
  2019 photograph. One of them can be the "Art Storage Room" in EFTA00569711.
- The wall between the two parts of the Comms tech room.
- The exact doorway recess where the east leg meets the Comms panel room. The
  proposed polygons overlapped by 7.14 sq ft. The corridor now extends to the
  inferred NN doorway at x = 40 ft, and the panel room follows that recess.
- Whether and where to copy historic floor coverings or reposition saved
  walls, doors and fixtures in the 2019 layout.

The 2019 outlines use the proposal's room polygons. The LL and MM interiors
remain whole for boundary review. Their suggested partitions are shown on the
drawing. The southern KK block remains a single approximate region. Rooms
0-04, 0-05 and 0-09 keep their drawing references and have unknown 2019 uses.

## Other findings

- `house-plan/Cellar/PP` and `house-plan/Cellar/Shipping-room` hold Subcellar
  plant-room photographs (FBI "subcellar room PP"), not Cellar photographs. The
  files were not moved.
- The saved Cellar walls, doors and fixtures in the annotation database follow
  the 1988 sheet and still render at their recorded coordinates. Two saved
  toilets and two sinks sit where the 2019 elevator vestibule and elevator
  are. Use the editor's overlay controls to inspect the reconstructed plan.
- The building study compares the old "Elevator" on the 1988 sheet with the
  Floor 1 passenger elevator and reports a conflict. The old "Elevator" is the
  service lift beside the service stair. The passenger elevator is a 1989-91
  addition further south.

## Files

- `house-plan/_reconstruction/cellar-2019-layout.json`: the authored layout in
  feet, with a confidence level and photograph evidence for each room, door and
  fixture. Edit this file to correct the plan.
- `tools/prepare_cellar_2019_plan.py`: draws both images from the layout.
- `house-plan/_base-floorplans/cellar_2019_plan.png`: true-scale sheet with
  legend and scale bar.
- `house-plan/_base-floorplans/cellar_2019_aligned.png`: the plan in the saved
  Cellar frame, used by the evidence app.

Rebuild with `.venv\Scripts\python tools\prepare_cellar_2019_plan.py`.
Regenerate the editable room extracts with
`.venv\Scripts\python tools\rooms.py extract --floor cellar`. Use
`validate --floor cellar --layout reconstructed-2019` to check the 2019
extracts on their own. Subsequent edits on the reconstructed layer are stored
under `cellar-reconstructed-2019.json` in the usual correction and boundary
directories.
