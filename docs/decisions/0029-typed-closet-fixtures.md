# 0029: Explicit closet footprints with separate door records

Date: 2026-12-13. Status: accepted.

## Context

The Room A study interprets a generic rectangle and saved doors as a hollow
closet using a reviewed room-specific configuration. The building preview cannot
reliably recover that meaning from a generic rectangle or its notes. The owner
has already supplied footprints, doors and photos and requested a dedicated type,
with existing objects converted manually.

## Decision

Add a rectangular `closet` fixture type, a drawing tool and a reversible
rectangle/closet selector. Reuse the annotation store, public IDs, evidence,
drafts, save/history and fixture manipulation. Do not rewrite existing objects,
parse descriptions as classification or introduce a second object registry.

Generate hollow metric shells with documented estimated dimensions and separate
ordinary door records. Propose matching panels geometrically and expose unresolved
ties; retain candidate host IDs in build reports. Keep shells separate from the
building's full-height wall union so fixture height and cutaway work correctly.
Retain the Room A study's reviewed bindings and old snapshot support.

## Consequences

The owner can classify existing rectangles without redrawing or losing evidence.
The type defines hollow construction rather than exact dimensions, shelf layout
or a photo-specific door pose. Rectangle validation is reused; irregular shapes
remain outside this first implementation. Export schema advances additively to
1.8.0 with no SQLite layout migration. A future explicit door-parent binding can
replace geometric candidates where adjacent fixtures require it.
