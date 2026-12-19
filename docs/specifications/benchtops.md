# Benchtop annotations and reconstruction

Version 1.0.0.

Press **K** or choose **Draw benchtop** and drag opposite corners of a worktop.
The shortcut also works with the top toolbars hidden. An existing rectangular
footprint can be converted using **Footprint type → Benchtop**. Conversion
retains geometry, identity and evidence. The plan shows a benchtop symbol below
its furnishing and sink symbols so those objects remain individually selectable.
Draw separate runs for L-shaped counters.

**Upper cupboards** enables overhead cabinetry on a benchtop. **On benchtop**
marks a separate typed or generic furnishing rectangle or polygon as an object
supported by the worktop.
Both options use undo, revision history and ordinary annotation saving. Save
the objects and rebuild the 3D previews to see the result. Annotation export
schema 1.9.0 adds the benchtop type and optional boolean fields for both
options. SQLite schema 4 and previous snapshots remain readable. Restart a
running review server after updating its code.

## Preview geometry

On metric floors the builder uses the saved footprint for a 0.92 m-high
worktop with a 4 cm slab, lower cabinets and a recessed plinth. Optional upper
cupboards sit 1.45 m above the floor, centred over the long axis with up to
36 cm of depth and a top at 2.20 m or the local preview wall height. These are
display estimates. Plan-only floors show selectable footprints.

A sink becomes a recessed basin when its whole footprint fits inside one
benchtop with a small margin. Its opening passes through the slab and into the
cabinet below. The sink remains a selectable annotation. Overlapping or
ambiguous sinks are flagged in the reconstruction warnings. Rectangles and
polygons marked **On benchtop** need the same fit and appear as 18 cm-high
volumes at worktop level. Unmarked furnishing footprints keep their ordinary
placement. Notes and names are available for evidence and display.

Room studies pick up benchtops inside their captured room boundary and include
contained sinks and marked objects. The floor and building previews resolve
containment across the full registered floor. Existing snapshot selections,
photo links and object IDs remain available for inspection.
