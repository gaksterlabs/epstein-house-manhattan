# 0057 Polygon wall annotations

Status accepted.

Allow a traced polygon to define an irregular wall. Store it as
`shape_type: "wall_polygon"` using the existing plan-object record and native
trace coordinates. The `wall` type continues to represent rectangles, with
perpendicular-corner validation and constrained resizing. Polygon walls
use polygon validation and independent vertex handles.

Convert in place through the existing draft and revision workflow. Keep the
object ID, vertices, name and linked evidence. Conversion clears the
furnishing-specific benchtop placement flag. Use the same style, visibility,
stacking and pointer lock as rectangular walls.

The annotation export schema advances to 1.10.0. The SQLite layout stays
the same. Rebuilt metric studies extrude the authored footprint at the study's
estimated wall height. Room studies select nearby polygon walls during capture
so the combined floor retains them where detailed room shells replace inferred
structure. An irregular footprint supplies no straight axis for projecting a
door or window span.
