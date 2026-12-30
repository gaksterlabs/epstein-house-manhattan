# 0069  Check every floor for unintended openings

- Date: 2026-12-30
- Status: Accepted; opt-in with `min_slab_opening_m` in `house-plan/_reconstruction/building.json`
- Extends: decision 0068

## Context

After decision 0068, the Floor 2 mezzanine still showed four thin gaps at its
corners. The grand-stair opening is the Room D outline less the Floor 2
landing. The two shapes are drawn separately. The outline runs 0.12–0.14 m
past the landing at the north, south and east ends. The gallery passages cut
that strip into four pieces, about 0.9 m × 0.14 m each. Decision 0068 keeps
every marked void open, so it kept these strips open too.

A scan of all levels also found holes between room outlines on the Cellar
(6 holes) and Floor 7 (8 holes). Decision 0068 fills only levels with red
walls, so it did not reach them.

A floor must have no openings except stairs, lifts, shafts and marked
open-to-below areas.

## Decision

`min_slab_opening_m` (0.3 m) turns on three things:

1. The grand-stair opening drops every part narrower than 0.3 m. Those strips
   become floor.
2. Levels without red walls and without a fitted slab also get their
   enclosed holes filled. Their outer gaps are not bridged, because no walls
   bound their outer edge.
3. Every level is checked. An unintended opening is either of these:
   - A hole that the slab encloses and no void, stair, wall base or space
     classified `open_to_below`, `elevator_shaft` or `exterior` explains.
   - A part of a void narrower than 0.3 m that no wall covers.

   Each one adds a warning to its level and to the `floor_gaps` count. The
   build still writes the preview, then exits with status 1 and lists them.

Snapshots without this setting replay unchanged.

## Consequences

Floor 2 gains 1.2 m² of slab, the Cellar 2.5 m² and Floor 7 8.0 m². Every
level now passes the check. A new gap fails the build, so it shows at build
time, not in the walk-through.

The check covers holes inside the slab outline. A notch cut into the outer
edge of a slab is not checked.
