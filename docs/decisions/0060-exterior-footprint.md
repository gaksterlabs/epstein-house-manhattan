# 0060  One uncut exterior footprint

Status implemented for Stage 2, awaiting visual review.

The pilot uses the owner's approved slab and A-106 frame. No saved F5 wall
object defines the exterior. Store the new sheet observations separately
from annotation records. Preserve the source page, sample pixels, floor,
parent slab ID and a stable exterior ID. The observed outline is a modelling
interpretation. Reconcile any future authored exterior traces before rebuilding
that interpretation.

Generate a single polygon with an interior ring. Triangulate the caps with
constrained Delaunay triangulation and connect matching edges with outward
faces. This keeps the inside clear and eliminates internal faces at corners.
The renderer consumes the indexed mesh. The current builder supports
orthogonal main runs and front returns. A different outline needs its own
checked source geometry.

The slab and exterior remain independent. An overhang stays visible until
evidence establishes support. Future openings require individual host spans
and source associations. The present uncut mesh remains a comparison layer.
