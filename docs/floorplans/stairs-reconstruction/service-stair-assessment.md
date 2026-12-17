# Service stairs: photo sequence and height assessment

Reviewed 2026-12-16, before implementation. This is a feasibility assessment,
not a measured stair reconstruction. The owner subsequently authorized the
[estimated mixed-flight study](service-stair-build.md); the observations below
record the basis for that interpretation.

The owner's [photo-assignment sheet](service-stairs_image-assignment-refs.png)
is useful evidence for the order of wall landmarks. Its repeated four-flight
switchbacks should not yet become identical geometry throughout the building.
Four flights have plausible vertical separation on the tall Ground–F4 storeys,
but create serious head-clearance conflicts on shorter storeys **if they repeat
over the same two plan runs**. Four flights around four different sides of a
well would need a different plan test; the clearance calculation below does not
rule out that arrangement.

## Sources reviewed

- All 84 images in `house-plan/Service Stairs`, reviewed as contact sheets,
  with enlarged checks of 095, 342 and 552 for tread/turn geometry.
- All 84 files in `house-plan/servtmp` match files in the main folder by SHA256.
  The direction folders reorganize the same photographs and do not add 84
  independent observations.
- The pasted attachment and the saved assignment sheet have identical RGB pixels
  at 2606 × 6898, despite different file hashes.
- The [drawing elevation schedule](../../../house-plan/_room-evidence/level-elevations.json),
  [current building configuration](../../../house-plan/_reconstruction/building.json),
  `tools/reconstruct_building.py`, and the generated building scene.
- A-108 [seventh-floor plan](../../../house-plan/_blueprints/EFTA00258226.png)
  and A-109 [roof plan](../../../house-plan/_blueprints/EFTA00258227.png), for
  upper-level context rather than a measured service-stair section.

## What the photographs support

Ground–F2 has a strong sequence: Ground plaque/extinguishers (091/700), the
colour picture (094/699), bars picture (096/698), street scene with side frames
(098/697), and the F2 plaque beside the larger picture (101/667). These support
three distinct intermediate wall stations and make four flights a credible
working hypothesis. Their exact landing heights and turn geometry are unmeasured.

F2–F3 similarly has the sailboat picture (154/666), paired frames (155/665),
single monochrome frame (156/664), then the F3 plaque (157/158) and nearby
warrior figure (159/161). This is stronger evidence for a sequence than a count
of image files. Ascending and descending views of the same picture are one
station, not two landings.

Above F3, the repeated blank walls and circular lights are weaker identifiers.
F4, F5 and F6 plaques/extinguishers locate floor arrivals, but a blank wall alone
cannot establish which intermediate landing it is. The missing-photo boxes in
the owner's sheet remain hypotheses. In particular, 342 and 552 show compatible
ascending/descending views of a turning area; they do not independently prove
two different intermediate levels between F5 and F6.

Photographs 280, 342, 377, 552, 594 and 631 show treads continuing into turns.
A model needs to distinguish turning/winder steps from flat landings. The
generic straight-flight schematic omits this detail. These views do not by
themselves calibrate turn angles, total risers or stair width.

## Height test

Rises below are differences between scheduled finished floors, rebased in the
building to Ground = 0. They are not clear ceiling heights or surveyed as-built
stair measurements.

For four equal flights switching back over two repeated plan runs, a flight
overlies the same-direction flight two flights below. Their vertical separation
is `storey rise / 2`. Subtracting an **illustrative 0.18 m vertical stair
construction allowance** gives the screening clearance below. This allowance
borrows the preview's slab thickness; actual stair/soffit thickness is unknown.
Unequal flights cannot improve every overlapping pair beyond the same average.

| Connection | Floor rise (m) | Four-flight overlap clearance (m) | Assessment of literal repeated switchbacks |
| --- | ---: | ---: | --- |
| Subcellar–Cellar | 3.029 | 1.334 | Sheet depicts two flights here; retain that candidate for testing. |
| Cellar–Ground | 3.820 | 1.730 | Four repeated flights create poor head clearance; test two with turning steps. |
| Ground–F2 | 5.172 | 2.406 | Four flights plausible vertically; landmark sequence also supports this candidate. |
| F2–F3 | 5.794 | 2.717 | Four flights plausible vertically; landmark sequence also supports this candidate. |
| F3–F4 | 5.175 | 2.408 | Four flights plausible vertically; blank-wall sequence less certain. |
| F4–F5 | 3.848 | 1.744 | Four repeated flights create poor head clearance; test fewer flights. |
| F5–F6 | 3.508 | 1.574 | Strong conflict with four repeated flights; test two with turning steps. |

These are conditional geometric checks, not regulatory compliance findings or
verified minimum headroom along a walking line. Actual checks must include every
tread, turn, landing, beam, slab edge and the transitions between storeys. A
two-flight layout removes this particular half-storey overlap but may require
more horizontal run. It is a candidate, not a confirmed solution.

## Fit against the dashed 3D guide

The F1 saved service region has an axis-aligned bounding box about **2.145 ×
2.203 m** in the current approximate building registration. F2–F4 boxes range
from about 2.40–2.42 m across and 2.39–2.55 m along the other axis. F5 is about
2.87 × 2.79 m; F6 about 2.17 × 2.73 m. These are mapped evidence-region bounds,
not surveyed clear internal dimensions. The F6 centre is about 0.70 m from the
F1 centre, so current independent floor fits do not establish one aligned shaft.

`stair_core_scale = 0.68` makes a generic inner opening, leaving a peripheral
ring. At F1 that is roughly a 1.46 × 1.50 m opening and only 0.34–0.35 m of
peripheral material on each side of the bounding box. That ring was never a
designed walking landing. The dashed line identifies the service core's general
position; it does not verify flight width, floor access, headroom or a continuous
walkable route.

A literal flat-landing switchback is also difficult in that small box. For
example, two 0.80 m end landings plus six 0.25 m straight goings require 3.10 m
along the flight. Those dimensions are illustrative, not measurements from the
photos. The observed turning steps matter to the fit; simply inserting the
schematic's rectangular flights into the existing inner opening is unjustified.

## Upper termination

The model's F6–F7 rise is **3.731 m**, followed by **3.337 m** from F7 to the
schedule's Roof datum. The assignment sheet has no separate F7 label. Its
four flights between F6 and Roof could cover more than one drawing level, but
that correspondence is unverified.

The photographed `ROOF LEVEL` plaque (378) and metal door/red pipe (379) establish
the top access landmark. They do not establish its elevation. A-109 distinguishes
lower roof terraces from the service-stair bulkhead cap; the schedule's Roof
datum must not automatically become the door threshold. Resolve the access
surface and relationship to A-108 before cutting the currently capped bulkhead.

## Reconstruction recommendation

Keep the owner's wall-landmark order as the photo sequence. Test four flights
on Ground–F2, F2–F3 and F3–F4; test two flights with turning steps on the shorter
lower/upper connections. Also compare a route around distinct sides of a well
if plan/photo orientation supports it. Neither option is adopted geometry yet.

Fit one continuous envelope against the source plans, resolve floor access and
turns, then choose riser counts from the exact rises and visible tread evidence.
Cut slabs and ceilings to the flight route while retaining real landing areas.
Confirm the roof-door landing independently. Saved room polygons, native source
coordinates, photo assignments and existing 3D geometry are unchanged by this
assessment.

Verification: all folder-copy hashes and sheet pixel identity checked; all nine
adjacent schedule rises calculated and compared with current scene elevations;
core dimensions checked against the generated scene and generator settings.
No runtime behaviour changed; no application tests were required for this note.
