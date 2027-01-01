# Cellar corridor structure (photo measurement)

This note gives the plan of the Cellar staff corridor, from the kitchen door to
the exit door at the south end. It uses the floor tiles in the photographs as a
ruler. It does not use the Cellar drawings, which are known to be wrong. The
method and tile calibration are the same as in
[cellar-kitchen-dimensions.md](cellar-kitchen-dimensions.md).

The results are applied to `house-plan/_reconstruction/cellar-2019-layout.json`
(2026-12-31). The two places where the layout differs from this note are listed
under [Applied to the layout](#applied-to-the-layout).

## Sources

| Photograph | View |
| --- | --- |
| EFTA00000705, EFTA00001246 | From the corridor, north into the kitchen |
| EFTA00000408, EFTA00000409, EFTA00000410 | From near the stair-passage door, south |
| EFTA00001245 | From the vestibule, north to the kitchen door |
| EFTA00001243 | From the elevator vestibule, west through the double doors to door LL |
| EFTA00000411 | Door LL open, into the lockers |
| EFTA00001244, EFTA00000421, EFTA00000422 | South end, toward the exit door |
| EFTA00000431, EFTA00001284 | The exit door, closed and open |
| EFTA00001311 | The trash room behind the exit door |
| EFTA00000384 | Through the cream door and the stair-passage door |
| EFTA00000430 | From the laundry, toward the corridor |
| EFTA00001312 | Blue stair up to the street, from its foot |

## Method

- Each photograph has a fitted floor-tile grid (homography).
- A wall feature is read where its vertical edge meets the wall base line.
- The photographs are chained by features that two of them show:
  - The kitchen door and the south end of the white textured panel (1245).
  - The north jamb of the vestibule alcove (1245 and 410).
  - The double doors and door LL (1243, one near-field view).
  - The north end of the robe photograph (1243 and 1244).
  - The south end of the robe photograph (1244 and 421).
- Positions use the near half of each photograph where possible.
- EFTA00000408 is used only for order and widths. Its near and far fields
  disagree by about 4 tiles.
- Distance *s* is in 9 in tiles south of the kitchen door line (layout
  y = 26.2 ft). A 9.25 in tile, as in the kitchen fit, adds 3%.

## Results

The corridor is straight. It is 5.0 to 5.1 ft wide (6.4 to 7.0 tiles in six
photographs). It runs 53.6 ft from the kitchen door to the exit door.

Layout frame: y in feet inside the walls, from the rear wall. Chart frame: y in
feet from the street face, as on the overlaid 1988 sheet.

| Feature | Wall | s (tiles) | From kitchen door (ft) | Layout y (ft) | Chart y (ft) |
| --- | --- | --- | --- | --- | --- |
| Kitchen door | North end | 0 | 0 | 26.2 | 64.6 |
| Cream door, to the staff rooms | West | 12.6 to 16.8 | 9.4 to 12.6 | 35.7 to 38.8 | 55.1 to 52.0 |
| Stair-passage door | East | 12.6 to 16.8 | 9.4 to 12.6 | 35.7 to 38.8 | 55.1 to 52.0 |
| Painting of blue doors | West | 16.7 to 28.2 | 12.5 to 21.1 | 38.7 to 47.4 | 52.1 to 43.4 |
| White textured panel | East | 16.8 to 32.9 | 12.6 to 24.7 | 38.8 to 50.9 | 52.0 to 39.9 |
| Sepia painting (bird cages, chair) | West | 28.2 to 37.4 | 21.1 to 28.0 | 47.4 to 54.3 | 43.4 to 36.5 |
| Vestibule alcove | East | 36.0 to 44.4 | 27.0 to 33.3 | 53.2 to 59.5 | 37.6 to 31.3 |
| Door LL, lockers (frame) | West | 38.8 to 42.8 | 29.1 to 32.1 | 55.3 to 58.3 | 35.5 to 32.5 |
| Photograph, figure in white robe | West | 46.4 to 59.9 | 34.8 to 44.9 | 61.0 to 71.1 | 29.8 to 19.7 |
| Framed embroidered panel | East | 49.9 to 63.1 | 37.4 to 47.3 | 63.6 to 73.5 | 27.2 to 17.3 |
| Laundry door (jambs) | West | 62.3 to 67.0 | 46.7 to 50.2 | 72.9 to 76.5 | 17.9 to 14.3 |
| Exit door, round window | South end | 71.5 | 53.6 | 79.8 | 11.0 |

### Details

- **Cream door and stair-passage door.** The two doors face each other. The
  stair-passage door is hinged on its south jamb and stands a little open into
  the corridor (1245). Its free edge is 0.9 tile out from the wall.
- **Vestibule alcove.** The east wall steps back about 2.4 ft (3.2 tiles). A
  pair of grey doors closes the alcove at x ≈ 31.3 ft. The hinges are 7.85
  tiles apart, so the opening is about 5.9 ft (1243). The doors open into the
  vestibule.
- **Door LL** is directly opposite the vestibule doors. Its centre is within
  half a tile of theirs. The frame is 4 ft wide with steel guards (1243).
- **Laundry door.** The west wall has a recessed opening between the robe
  photograph and the end wall. Its south jamb has a steel guard (421, 1244).
  The laundry photograph (430) looks out through this door to the boxes at the
  corridor end.
- **Exit door.** The grey door with a round window is in the south end wall.
  Its west frame is about 0.6 ft in from the west wall (421). Its east frame
  is behind boxes in every view. It opens into the trash room (1311).
- **Black panel with white streaks.** It is on the east wall between the
  kitchen door and the stair-passage door (705). Its ends are not measured.
- **Embroidered panel.** The south end is measured (421). The north end is from
  a distant view (410).

## Applied to the layout

The layout now uses these results, with two changes:

- **Stair-passage door and cream door: y 37.9 to 40.9.** The photographs give
  35.7 to 38.8 (±1.5 ft). The door must open into the stair passage, which the
  pantry passage (to y 37) limits. If the photograph value is right, the pantry
  passage is about 2 ft shorter than drawn.
- **Painting of blue doors and white textured panel** start at y 40.9, at the
  moved doors, not at y 38.8.

Other changes in the layout:

- The corridor is x 23.8 to 28.8 and y 26.2 to 79.8. It includes the alcove.
- The elevator vestibule starts at the alcove doors (x 31.3, y 53.2). Rooms
  0-04 and 0-05 now end at y 52.4.
- Door LL, the laundry door (D-MM), the exit door and the wall artworks use the
  table values.
- The locker passage partition moved north to line up with door LL.

## Service entrance stair

Added on 2027-01-01 from EFTA00001311 and EFTA00001312. It agrees with the
street-door stair in the 1988 plan: door, landing, then a flight down to the
east along the front wall.

- **Trash room:** x 23.8 to 28.7, behind the exit door. The back wall is 8.6 ft
  south of the door (y 88.9, front wall at 89.4).
- **Opening to the stair:** in the trash room west wall, y 85.4 to 88.9
  (3.5 ft), next to the front wall. A stainless corner guard marks its north
  side in both photographs.
- **Stair:** 9 risers, rising west. Foot at x 21.1, 2.7 ft west of the corner.
  About 3.4 ft wide. The layout uses x 14.4 to 21.1, with 10 in treads and
  7.5 in risers assumed (landing about 5.6 ft above the Cellar floor).
- **Landing and street door:** landing x 10.4 to 14.4 (length assumed). The
  door is on the south side at the west end, about x 10.6 to 13.4 (±2 ft).
- The space north of the passage (x 10.4 to 23.8, y 80.8 to 85.4) is not
  assigned to a room.

## Comparison with other sources

- **Earlier layout.** The corridor ran from y 25.5 to 80. The width of 5 ft
  agrees.
- **Elevator vestibule.** The earlier layout had y 55.4 to 64.7. The
  photographs put the double doors at y 53.4 to 59.3.
- **Residents' lift.** The owner's marking for this lift is at layout y 55.8 to
  61.8. The vestibule doors face it across the vestibule.
- **Laundry entry.** The earlier layout note put the entry at the north-east
  corner of the laundry. The photographs put it near the south end.

## Accuracy

- Along the corridor: ±1.5 ft at the north end. The error grows to about
  ±2.5 ft at the south end, because each link adds error.
- Across the corridor: ±0.3 ft.
- Scale: ±3% (9.0 or 9.25 in tiles). At the exit door this is ±1.6 ft.
- Painting ends are read where the frame meets the wall line. A frame that
  stands off the wall shifts the reading by less than a tile.

## Overlay

[cellar-corridor-overlay-24ppf.png](cellar-corridor-overlay-24ppf.png) shows
the photograph values, not the two layout changes. It uses the same frame as
the kitchen overlay: 1200 by 2213 px at 24 px per foot. Place it at 100% scale
with its top-left corner on the exterior rear-left corner. Walls are green,
doors are orange and the artworks are grey bars.

## Not resolved

- The north jambs of the cream door and the stair-passage door.
- The width of the exit door.
- The tread depth, riser height and landing length of the street stair.
- Where the cream door leads. The view through it (384) shows a passage of
  about 7.5 ft and a further door. The camera side is not certain.
- The ceiling bulkhead near the vestibule alcove (1243). Its line is not
  measured.
- The strip x 15.7 to 22.2, y 0 to 15 between the staff north room and the
  kitchen. It is not assigned to a room.
- The strip x 28.8 to 31.3, y 59.5 to 64.7 south of the alcove. It is not
  assigned to a room.
