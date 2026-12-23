# 0061  Interior walls from saved footprints

Status implemented for Stage 3, awaiting visual approval.

Active wall and wall_polygon objects take priority. Project each saved
vertex into metres using the approved drawing frame. Validate before
building and flag unusable footprints. Preserve original records,
including IDs and photo references. Keep sheet spot checks separate.

Union the valid footprints before extrusion so adjoining walls have no
duplicate internal faces. Extrude each connected component with the Stage 2
mesh builder. Retain every contributing ID and use its transformed outline
for picking and highlighting. Components can change when the source changes.
Their array indices must never become permanent wall identifiers.

Allow overlapping authored wall segments at joints. The viewer reports
merged pairs as information and lists near misses, duplicates and invalid
footprints as findings. A joined solid follows the outer boundary of the
overlap. Offset faces can still show a step. Retain every saved footprint
and leave positive gaps open. Openings and host assignment use their own
approved bindings.

The owner authorized supplementing the authored walls from A-106 within
Stage 3. Store the supplementary outlines in original sheet pixels, tied
to the registered raster hash. Union the drawing outlines, trim to the
approved exterior's inner boundary and subtract authored footprints before
extrusion. Assign stable sheet IDs, retain source polygons, and provide
separate visibility, opacity, picking and inspection. The sheet audit
compares the combined footprints while source-gap diagnostics continue
to describe the authored objects. Neither set of results changes saved data.

An A-106 run can carry interior rings in `holes_sheet_px`. Use those rings
to model the reviewed chimney flues through the fifth-floor masonry. Keep
the chimney outline and flues together for selection and inspection. The
reconstruction has separate slab geometry and no cross-floor flue alignment.
