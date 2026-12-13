# 0026: Building structure from current saved plan evidence

- Date: 2026-12-12
- Status: Implemented as a local structural study
- Extends: 0012, 0013

## Context

The owner requested a visible building update while continuing annotation work.
Current boundaries, doors, walls and passages are substantially richer than the
legacy viewer. Three stair systems must remain continuous across floors, with
openings through slabs. The service-stair schematic's flight counts are guesses
from photographs, not measured geometry.

## Decision

Create a separate reproducible structural preview using the existing Python
geometry readers and embedded Three.js/OrbitControls. Read the annotation store
in one read-only transaction. Read effective spaces through `rooms.load_spaces`
so authored additions, assignments and validated corrections are included without
regenerating room extracts. Pin inputs and revisions in a hash-named snapshot.
Reject changed JSON/trace inputs during capture and stale annotation frames.

Generate F1-F6 in their existing estimated XY transforms, with the drawing-derived
candidate floor elevations rebased to the main first-floor finish. This is an
explicit preview hypothesis, not a new active adapter. Cellar, F7 and Roof remain
native-pixel plan views; no unsupported building position or scale is invented.

Boundary edges suggest estimated wall runs. Authored wall rectangles replace
nearby inferred geometry. Unlike the reviewed Room A host configuration, this
building-wide pass proposes door/window cuts from compatible wall directions
and distances. All such associations remain candidates, with source host IDs
in the report. No supporting wall means an unresolved marker. A cut subtracts
from the complete generated wall union at its sill/head levels, avoiding a
duplicate wall behind it. Open-space polygons clear wall volume at full preview
height and never create floor voids.

Configured stair cores reserve estimated openings while retaining peripheral
landing coverage. Elevator shafts and explicit open-to-below regions receive
separate void treatment. Room display surfaces are clipped to the same slab, so
they cannot cover the holes. Coloured guides show system continuity; flight
counts, landing geometry and circulation remain unresolved. No flights are
derived from the owner's guessed schematic repetition.

Keep original viewer/GLB/DAE files intact during evaluation. Add a rebuild/open
launcher in `3d-models`. Generated photographic references and snapshots stay
under ignored `.asset-work/`, as in the Room A study.

## Consequences

The owner can inspect changes now and rebuild after further saves. The preview
supports exploded/stacked building views, individual floors, cutaway/full walls,
source plans, room/object selection, linked photographs and saved camera markers.
General objects remain footprints because their mounting roles and heights have
not been interpreted. This phase supplies no photo calibration, wall textures,
measured stair flights, constrained walkthrough or replacement GLB/DAE exports.

Geometry tests cover rotated cuts, lintels/sills, unsupported spans, passage vs
floor-void semantics, stair landing retention and stale frames. Browser checks
exercise WebGL, orbit, floor visibility, photo loading, source plans and compact
layout. Existing Room A and legacy viewer checks remain applicable.
