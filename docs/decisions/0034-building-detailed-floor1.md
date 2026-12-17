# 0034: Reuse detailed floor 1 studies in the building preview

Accepted 2026-12-14.

The building preview generated a coarse F1 shell independently of the nine room
studies. Furnishings, fitted interiors and the reconstructed grand stair were
therefore absent even though the combined floor preview already assembled them.

Expose a write-free floor assembly and call it from the building builder. Capture
its room/shared inputs alongside the building inputs using one read-only SQLite
transaction. Building snapshots/scene data advance additively to 1.2.0; older
1.0.0/1.1.0 inputs retain their previous structural behavior. Room configs remain
1.0.0 and building configuration remains 1.1.0. No authored evidence is migrated.

Share the existing room geometry renderer between standalone and building pages,
including furnishings, fixtures, stairs and hall context. Convert horizontal feet
to metres once and remove the legacy viewer offsets. Use the detailed F1 walls
instead of adding them over the coarse shell. Use Room D's explicit upper void
for the F2 slab/selection surfaces, preserving other voids. The gallery belongs to
the F1 assembly in exploded views and aligns with F2 when stacked.

Objects start visible for detailed building inputs. Hiding them leaves stairs,
doors and fitted wall panels visible. Other levels retain their structural shell
and footprint markers. Release review directories remain immutable.

This introduces shared rendering code and stronger F1 input requirements into
new building captures. Replay retains existing pinned-reference validation and
room warnings. Geometry tests cover metric alignment, source preservation, upper
voids and frozen replay; browser tests cover furnishings, stairs, visibility,
cutaway and standalone rendering after the extraction.
