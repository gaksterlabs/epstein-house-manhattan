# 0068  Build red-wall floors as one solid slab

- Date: 2026-12-30
- Status: Accepted; opt-in with `solid_floor_gap_m` in `house-plan/_reconstruction/building.json`
- Extends: decisions 0013 and 0036

## Context

The building slab was the union of the saved room outlines. Room outlines stop
at wall faces. Walls built along those outlines used to hide the strips between
rooms. The red wall markup replaced those walls and does not follow the
outlines. So the VR walk-through showed holes to the floor below under
passages, beside walls and between rooms. On Floor 2 the holes covered
10.4 m². Only 4 of the 14 holes touched an open-space object.

## Decision

On each level with red walls and no fitted slab, fill the slab inside the
walls. Fill every area that the slab, walls and voids fully enclose. Also fill
every gap narrower than twice `solid_floor_gap_m` (0.8 m, so gaps under
1.6 m). Openings come only from marked voids. These are stair and lift
voids, and spaces classified `open_to_below`, `elevator_shaft` or `exterior`.
An untraced area inside the walls becomes floor. A court must be marked to
stay open.

The spiral stair starts on Floor 2. With `closed_base_well`, the Floor 2
floor under its well is solid.

Floor 5 and the roof keep their fitted slabs. Levels without red walls keep
the previous slab. Snapshots without these settings replay unchanged.

## Consequences

Floors 1–4 and 6 gain 16–28 m² of slab each. The remaining holes are stair,
lift and entry-pit voids. Open-space objects still do not cut the floor.

On 2026-12-30, 31 passage-only open spaces on Floors 1–6 were soft-deleted
through the review store. No build configuration, tool or test referenced
them. Their revisions keep them restorable. A manual backup precedes the
change: `house-plan/_review-data/backups/manual-20261230-113902-883264-AEST-22ddc2.sqlite3`.

The proposal to make `open_space` mean only a floor opening is not done
here. About 50 open spaces on Floors 1–6 stay, because build configurations
reference them. Examples are the Floor 2 gallery passages to Room D, Floor 5
passage reaches and Floor 4–6 fitting markers. Floor 3 Urn_01 and Urn_02 are
saved as open spaces and also stay.
