# 0071  Explain the 120 ft height with the NYC 2014 3-D model

- Date: 2026-12-30
- Status: Accepted
- Extends: decision 0040 (north facade and roof from the Cycle 7 inspection)

## Context

The 2010 Cycle 7 inspection (EFTA01084314, page 4) gives a building height of
120 ft. The drawing schedule in
[level-elevations.json](../../house-plan/_room-evidence/level-elevations.json)
puts the roof at EL 105 ft 3⅜ in and the chimney at EL 108 ft, above sidewalk
EL 0. Decision 0040 kept the schedule because the report doesn't say what its
120 ft measures.

The NYC Department of City Planning 3-D Building Model is made from a 2014
aerial survey. The project extract of the house is in
[3d-models/reviews/nyc_3dmodel_mn08](../../3d-models/reviews/nyc_3dmodel_mn08/README.md).
Its heights, from the extract's lowest point, are:

- Main roof: 110.0 ft.
- Rear bulkhead block, the full width and 8.05 m deep: 120.7 ft.
- Highest bulkhead, east of the rear block: 120.9 ft.

## Decision

1. The report's 120 ft is the top of the rear bulkheads above grade. It is not
   the main roof. The report and the drawing schedule measure different parts.
2. The model keeps the drawing schedule for floor and roof elevations.
3. The NYC model is evidence for roof heights relative to each other. Its
   absolute heights and footprint are not used as measured geometry.

## Consequences

- The rear bulkheads stand about 10.7 ft above the main roof in the NYC model.
  The facade build's "Rear roof extension (approximate)" can use this
  difference in a later pass.
- An open gap of about 4.7 ft remains. The NYC main roof is 110.0 ft, and the
  schedule roof is 105.3 ft. The second front step in the NYC model is
  98.0 ft. If that step is the F7 terrace, it is close to the schedule's F7
  floor at 94.3 ft plus the same offset (99.0 ft). A similar offset at two
  levels would suggest a datum difference, not a parapet. Both points are
  unverified.
- The absolute elevations in the source `NYC_3DModel_MN08.3dm` can settle the
  datum. That file is not stored in the project.
