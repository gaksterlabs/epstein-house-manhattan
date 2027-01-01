# Cellar kitchen (JJ) dimensions

Measured 2026-12-31 from the July 2019 photographs only. Result: the kitchen is
about 23.5 ft east-west by 22.7 ft north-south, wall to wall.

This is an estimate from photographs. It is not a survey. The Cellar blueprints
and `house-plan/_reconstruction/cellar-2019-layout.json` were not used, because
the Cellar drawings are known to be incorrect for this room. On 2026-12-31 the
layout file was updated to this result: the kitchen is now x 23 to 47.2 ft,
replacing the earlier 29.9 ft by 25.5 ft polygon.

![Approximate plan of the Cellar kitchen](cellar-kitchen-schematic.svg)

North is up. The numbers on the plan match the item table below.

## Sources

- 30 photographs, FBI room JJ: EFTA00000385-391, EFTA00000705-711,
  EFTA00001246-1258, EFTA00001462-1463.
- An appliance-match sheet supplied by the owner of this project
  (`Attempt-to-match-Applicances.png`). The models on it are close matches, not
  confirmed models.
- Working copies are outside this repository at
  `C:\ai\projects_home\CELLAR\JJ`.

## Method

1. The black-and-white floor tiles are the ruler. A tile grid (homography) was
   fitted to 26 photographs. The fit error was less than 1.2 px in each
   photograph.
2. Floor contact points of walls, cabinets and appliances were mapped to tile
   coordinates.
3. Spans were taken from the photograph nearest to each item, then chained.
4. The tile size was calibrated against the appliances.

The measurement scripts were temporary and are not in this repository.

## Tile size

The tiles are 9 in squares, not 12 in.

| Reference | Assumed size (in) | Measured (tiles) | Tile size (in) |
| --- | --- | --- | --- |
| American Range, width | 47.9 | 4.9 | 9.8 |
| Garland char-broiler, width | 34 | 3.6 | 9.4 |
| Domestic dishwasher, width | 24 | 2.2 to 2.6 | 9.2 to 10.9 |
| Traulsen 1-section, width | 29.9 | 3.41 | 8.8 |
| Traulsen 2-section, width | 58 | 6.64 | 8.7 |
| Jackson dishwasher, width | 25.25 | 3.0 | 8.4 |
| Corridor door head, height | 86 | 10.4 | 8.3 |

A 12 in tile makes the range 59 in wide and the door head 10.4 ft high. Both are
not possible. The scale carries about 7% uncertainty.

## Accuracy

- Scale: about 7%.
- Positions near the benches: about 1 tile (9 in).
- Positions at the south-east (fridges, shaft block, scullery): about 2 tiles.
- Three photographs give 21 to 24 tiles for the west bench run. The plan uses 21.

## Room

| Span | Tiles | Size |
| --- | --- | --- |
| East-west, wall to wall | 31 | 23.5 ft |
| North-south, north wall to TV wall | 30 | 22.7 ft |
| Clear floor, bench front to bench front | 24 by 27.5 | 18 ft by 20.5 ft |
| Ceiling height | n/a | about 8 ft |
| Dumbwaiter shaft block | 5 by 9 | 3.9 ft by 7 ft |
| Scullery alcove floor width | 4.7 | 3.5 ft |
| Pantry opening | 4.2 | 38 in |
| TV wall, pantry opening to corridor recess | 4.7 | 42 in |

## Layout

- **West wall:** one stainless bench run. The staff-suite door is in the west
  wall, immediately south of the bench.
- **North wall:** base cabinets, the range, the char-broiler, base cabinets.
  One hood covers the range and the char-broiler.
- **East wall:** a short base cabinet, the two Traulsen units, a tall cabinet,
  then the scullery alcove.
- **South-east:** the dumbwaiter shaft block. The dumbwaiter door faces west.
  Two white fridges stand against the north face of the block and face north.
- **South:** the pantry opening is immediately west of the shaft block. The TV
  wall is west of the opening. The corridor door is in a recess at the
  south-west corner, about 2.5 tiles south of the TV wall.

## Items

Sizes are in inches. "Measured" means from the tile grid at 9 in for each tile.

| No. | Item | Size (in) | Basis |
| --- | --- | --- | --- |
| 1 | Base cabinet with hand sink and microwave | 42 long | Measured |
| 2 | Under-counter stainless unit, probably an ice maker | 15 wide | Measured. Identity not verified |
| 3 | Jackson door-type dishwasher | 25 to 27 wide | Measured. The 32 in width on the match sheet is too wide |
| 4 | Base cabinet, 2 doors | 31 long | Measured |
| 5 | Domestic dishwasher | 24 wide | Measured 20 to 23 |
| 6 | Sink cabinets, two wall taps | 52 long | Measured |
| 7 | North base cabinets, west | 68 long | Measured |
| 8 | American Range, 6 burners and griddle | 48 by 30.5 | Measured 44 wide |
| 9 | Garland char-broiler | 34 by 38 | Measured 32 to 34 wide. The 17 in width on the match sheet is a half module |
| 10 | North base cabinets, east, with corner | 63 long | Measured |
| 11 | East base cabinet, 2 doors | 26 long | Measured |
| 12 | Traulsen 2-door | 58 to 60 wide, 35 deep | Measured. Wider than the 52 1/8 in model on the match sheet |
| 13 | Traulsen 1-section, half doors | 30 to 31 wide | Measured. Agrees with 29 7/8 in |
| 14 | Tall pantry cabinet, 2 doors | 49 long | Measured. South end partly hidden |
| 15 | Scullery bench with double sink | 42 plus return | Measured |
| 16 | Two white top-freezer fridges, loose | about 30 and 28 wide | Estimate. Position good to 2 tiles |
| 17 | Dumbwaiter door | 34 to 36 wide | Estimate |

## Benchtop and cupboard doors

- **West benchtop:** stainless steel, about 16 ft long and 30 to 32 in deep.
- **North and north-east benchtops:** stainless steel, about 25 in deep. The
  range stands about 5 in in front of the cabinets. The char-broiler stands
  about 13 in in front.
- **Scullery and pantry benchtops:** white, not stainless steel.
- **Bench height:** 34 to 36 in. The stainless splashback is about 24 in high.
- **Base doors:** 14 to 15 in wide and about 24 in high, below a 6 in drawer.
  The door height is an estimate from the bench height.
- **Wall cupboard doors:** about 14 in wide and about 30 in high.
- **Main hood:** about 9 ft by 4 ft. A smaller hood is above the Jackson
  dishwasher.

## Fit in the building

The kitchen fits the north-east corner of the Cellar. Its west wall is on the
corridor west wall line, at about x = 23 ft inside the walls. Its east wall is
the building east wall. A full width of 24.2 ft needs a 9.25 in tile, which is
inside the calibration range.

- The dumbwaiter shaft is below the saved Floor 1 dumbwaiter annotation.
- The service lift is a separate shaft. Its door (round window, floor plate
  "C") is in the east wall of the pantry passage (EFTA00000386, EFTA00000710).
- The corridor is 4.8 ft wide (6.4 tiles), measured from EFTA00000705.

[cellar-kitchen-overlay-24ppf.png](cellar-kitchen-overlay-24ppf.png) is a
transparent overlay of this fit. It is 1200 by 2213 px at 24 px per foot. Its
frame is the full 50 ft by 92.2 ft exterior, with the rear at the top. A wall
thickness of 1.4 ft is assumed. Place it at 100% scale with its top-left corner
on the exterior rear-left corner.

## In the layout, the Evidence review and 3D

On 2027-01-01 the items above went into
`house-plan/_reconstruction/cellar-2019-layout.json` as fixtures `K-01` to
`K-17`, with corner benches, the scullery bench, two hoods and two loose
tables. Each has `kitchen_no`, `size_in`, `height_ft` and, for hoods and the
dumbwaiter door, `bottom_ft`. They replace the two rough counters `RANGE` and
`SINK-COUNTER`.

- Plan position: the tile grid at 9.25 in per tile, so that the 31.4-tile
  width fills the 24.2 ft kitchen. Items on the north, west and east runs are
  measured from the north wall. The fridges, the scullery benches and the
  dumbwaiter door are measured from the shaft block. The unresolved 1 ft of
  the north-south span shows as a gap south of item 14 and of item 1.
- Heights of the Jackson dishwasher, the tall cabinet, the hoods, the
  dumbwaiter door and the tables are assumed.
- The Evidence review Cellar has the layer "2019 layout with kitchen fit-out
  (sizes)" (`house-plan/_base-floorplans/cellar_2019_kitchen.png`). It is the
  base plan with the numbered items and their sizes, in the same frame.
- The building model (`tools/reconstruct_building.py`) and the Cellar-only
  model (`tools/build_cellar_2019_model.py`) draw the items as rough boxes.
  The building model gives them the object type `kitchen_fixture`; the
  Objects switch hides them.
- If you place your own objects on these items, remove the layout items to
  stop double drawing in 3D.

## Not resolved

- The east wall line behind the Traulsen units. The units look recessed.
- The south end of the scullery alcove and the east part of the shaft block.
- The corridor door position. It is good to about 1.5 ft.
- The fridge position. Two photographs disagree by about 3 tiles.
- The pantry passage size. One photograph gives about 5.5 tiles of clear floor
  width.
