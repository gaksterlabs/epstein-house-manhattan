# 0053 Service entrance, Cellar registration and Heights

Accepted 2026-12-18. Extends decisions 0040, 0046 and 0050.

## What is between the street and the Cellar

Nothing. The Cellar is a half-sunk basement. Its floor is 2.30 m below the
sidewalk (EL -7 ft 6 3/8 in) and its ceiling is about 0.3 m above it (A-209a:
EL 0 ft 11 5/8 in). The Ground Floor is 1.52 m above the sidewalk. The
Subcellar floor is 5.32 m below the sidewalk and is fully underground.

## Service entrance

Evidence:

- 1988 Building Department basement plan (the saved Cellar sheet): door 14,
  "iron glass door and frame", in the street wall; "rubber treads, risers and
  platform" in a 4 ft passage along the street wall; a closet west of the
  platform.
- A-209a section 1 (EFTA00258235): Service Entry 0-24, a stair that goes up to
  the west to a platform about 1 ft 8 in below Grade, with the door there.
- A-206 (EFTA00258231): the door below Powder Room 1-20, head below the Ground
  Floor.
- EFTA00001312, 1311, 1284 and 431: blue stair with grey treads, door at the top
  on the street side.
- 2010 facade inspection, south elevation: a door below each side window. The
  west one goes below Grade.
- Street photographs, 2022: about three steps down between two railings.

Model: `street_doors` in `house-plan/_reconstruction/building.json`. The
platform is 0.5 m below the sidewalk. Ten risers go down to the Cellar floor
and three steps go up to the sidewalk; both counts are estimates. Positions
come from the 1988 sheet through the Cellar registration.

## East street door

The 1988 sheet draws opening 15 in the street wall, east of the main door, in
front of the Servants' Sitting Room. It draws a dashed rectangle inside and no
stair. The Despont sections A-206 and A-209a do not draw this door; they put
Telephone and Security Equipment Room 0-07 behind this wall. A-289 draws a
fixed panel below the Security Room window above it. The 2019 photographs of
that room show electrical and fire-alarm panels and no street door. The 2010
elevation and the street photographs show the door at the sidewalk, with a
louvre at the bottom, two round vents beside it, and its head above the Ground
Floor level.

What is behind the door is not confirmed. The door head is above the Ground
Floor, so the space behind it is not a Ground Floor room. A recess or a shaft
that serves the equipment room is probable. The model has the door only.

## Cellar registration

The Cellar study used one scale for both axes. The saved 1988 sheet is about 8%
shorter north-south than east-west, so the Cellar was 25.2 m deep against
27.3 m for Floor 1. The north-south scale now fits two points: the
service-stair centroid and the street inner wall (y = 2400 px on the sheet,
the outer side of the 4 ft stair passage). Checks that were not fitted: the
rear inner wall, 0.03 m; the Elevator on the sheet against the F1 service
lift, 0.18 m. The earlier check compared that Elevator with the passenger
elevator and reported 7.9 m.

The 2019 layout plan (`docs/cellar-layout-review.md`) places the street wall at
y = 2300 px, the inner side of that passage. That plan is not changed here.

The Subcellar registration is unchanged. Its plan reaches about 1.7 m in front
of the street wall. M-100 puts the Con Edison steam service and the steam meter
in that part, which agrees with a vault under the sidewalk. This is not
confirmed by a photograph.

## Heights

A switch in the building preview. It draws a pole beside the street front with
each level's height above the sidewalk, its drawing elevation, and the storey
heights. The values are the drawing schedule; the switch adds no new data.
