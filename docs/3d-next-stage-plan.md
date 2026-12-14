# Next 3D stage: connected architectural shell

Planning note, 2026-12-13. Based on the first building structural preview and the
owner's questions about doors, internal walls, object scale and windows. The
owner can continue tagging while modelling progresses from frozen snapshots.

## Target

Produce a coherent architectural shell: room connections, internal partitions,
doors, windows, room-specific vertical proportions and three continuous stair
systems. Demonstrate it on F1, then repeat the method on F2-F6. As of 2026-12-14,
Subcellar, Cellar, F7 and Roof join the structural study through explicit
provisional registrations. Cellar's conflicting elevator position, detailed
Subcellar partitions and roof slopes/access still need reconciliation; see
[the ten-level contract](specifications/building-reconstruction.md).

Do not require all furniture, photographs or floors to be completely tagged
before the next useful build. Use a rebuild/review cycle after each floor pass.

## Owner's next annotation effort

1. **Door and passage completeness on F1.** Follow a route from the entrance
   through corridors and into each enclosed room, closet, bathroom and stair
   entrance. An area can be reached through another room; it need not have its
   own corridor door. Record each physical opening once. Set jamb-to-jamb span
   and orientation first; leaf/swing details can remain uncertain. Use
   `open_space` for a doorless passage. Note unclear or plan-only interpretations
   and link one useful photograph when available. Do not invent an opening merely
   to make every catalogue region independently accessible.
2. **Targeted internal-wall corrections on the same floor.** Prioritise missing
   partitions inside large room outlines and incorrect runs that change the
   arrangement of bathrooms, closets, corridors or connected rooms. Place a
   door/window on its supporting wall's centre line. A full straight wall-run
   rectangle with a separate opening marker is useful to the cutter. Retain
   accurate existing wall stubs; do not redraw every visible plan edge. Boundaries
   that divide annotation areas do not necessarily establish physical partitions.
3. **Window completeness.** Mark identifiable windows and their clear spans,
   including those known from plans without an interior photograph. Prioritise
   the current floor's exterior openings and courtyard-facing windows. Record
   uncertainty rather than guessing sill/head heights or interpreting a niche
   as a window. Missing window heights can be researched separately.
4. **Rebuild and review before repeating on another floor.** Check whether
   connections and partitions read correctly in 3D and list concrete material
   discrepancies. Object IDs and one source photograph are useful references;
   no new spreadsheet or exhaustive naming pass is needed.

Furniture proportions are a later priority. Correct a clearly oversized bed,
desk, cabinet or permanent fixture if it affects the layout, but defer detailed
resizing of chairs, loose objects and wall-mounted decorations. Generic objects
currently render as footprints; improved XY size alone does not provide their
height, mounting role or detailed mesh.

## Modelling work for the agent

- Distinguish source annotation errors from generator limitations. The initial
  report has 31 unresolved markers: ten doors and 21 windows. These are wall
  association failures, not a list of confirmed tagging mistakes. In particular,
  the Room A closet doors have reviewed supporting geometry in the dedicated
  pilot that the building generator does not yet reproduce.
- Reuse the Room A host/fixture interpretations where applicable and improve
  boundary-versus-wall handling. Do not require the owner to distort accurate
  evidence to satisfy a geometric matching tolerance.
- Develop a connectivity review identifying candidate missing entrances,
  unsupported existing openings and inferred partitions that obstruct routes.
  A graph of room connections is distinct from collision-safe navigation.
- Map blueprint sections/interior elevations to project rooms and replace the
  uniform 3 m display wall height with supported local heights. Keep finished
  floor spacing, clear ceiling height, door height and sill/head levels separate.
- Resolve stair void extents, flights and intermediate landings from the
  drawings and photographic evidence. Service-stair schematic flight counts
  remain guesses from photo counts and wall features. Preserve the distinction
  between a slab void, a landing and an `open_space` wall passage.
- Align the independent levels and subsequently add interpreted permanent
  fixtures, major furniture and existing floor-covering references. Detailed
  furnishings/textures and constrained walkthrough follow the architectural pass.

## First-floor review checkpoint

The room/closet/bathroom connections agree with the sources; known doors have
clear supporting geometry; internal partitions reflect actual walls; identifiable
windows are represented; stair openings preserve supported landings. Remaining
uncertainties are explicitly listed. The next model should make the owner's
remaining questions smaller and more concrete rather than require a new complete
annotation pass.

See the [building study contract](specifications/building-reconstruction.md),
[blueprint source review](blueprint-source-review.md),
[annotation guide](room-annotation-editor.md) and
[stair interpretation](stairs-reconstruction/README.md).
