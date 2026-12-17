# 0041 Floor 2 room studies and building assembly

Accepted 2026-12-17.

Store the six room studies and shared fittings in one Floor 2 reconstruction
configuration. Room-specific treatments cite stable annotations and use the
existing room renderer and floor assembly. Preserve the saved outline for plan
alignment even where the Library threshold needs a local shell cutout. The
two powder-room compartments use the marked door and architectural plan or
the saved partition stubs. Passage footprints that duplicate marked door spans
remain selectable plan evidence.

Use the second-floor drawing-schedule datum for the room and building previews.
Reuse the Room D study's upper opening and retain the service, spiral and lift
voids. The building remains the view for complete stair flights. Capture the
rooms and the building with a shared read-only annotation transaction.

Floor 2 snapshots use kind `floor2-room-studies`, schema 1.0.0. Building
snapshot and scene schema 1.7.0 add the required `floor2_study` field. Older
building snapshots retain the floor detail originally captured in them.
