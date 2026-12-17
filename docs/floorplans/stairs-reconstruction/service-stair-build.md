# Service stair reconstruction study

The current building and focused previews implement the owner's 2026-12-16
authorization following the [photo/height assessment](service-stair-assessment.md).
The geometry is a photo-led estimate, not a surveyed staircase.

## Open and rebuild

Double-click `3d-models\preview-service-stairs.cmd`, or use CMD from the root:

```bat
.venv\Scripts\python tools\reconstruct_building.py
start "" ".asset-work\service-stair-reconstruction\index.html"
```

The root README describes installing `requirements-rooms.txt`. The building
generator updates both stair reviews and the current whole-building preview.
Use **Service stairs** in shared navigation to switch to the isolated study.
It starts stacked with Cutaway enabled. Select a floor for a close view; use
**Top**, **Separate floors**, **Cutaway** and **Service source outlines** to
inspect the route and fit. Treads and rails remain visible with Objects off.
Click a stair for its source photo references. **F** hides the interface.

## Adopted hypothesis

| Lower → upper level | Flights | Estimated risers |
| --- | ---: | --- |
| Subcellar → Cellar | 2 | 9 + 9 |
| Cellar → Ground | 2 | 12 + 12 |
| Ground → F2 | 4 | 8 + 8 + 8 + 8 |
| F2 → F3 | 4 | 9 + 9 + 9 + 9 |
| F3 → F4 | 4 | 8 + 8 + 8 + 8 |
| F4 → F5 | 2 | 12 + 12 |
| F5 → F6 | 2 | 11 + 11 |
| F6 → F7 provisional arrival | 2 | 12 + 12 |

Each flight combines square corner winders with a straight run. Flat landings
alternate at the two ends. Four flights make two circuits of the well on tall
storeys; two flights make one circuit on shorter storeys. Exact schedule rises
set uniform riser height within each connection. No riser count is claimed to
have been measured from the photographs.

The common clear envelope is 2.40 × 2.90 m, centred at building XY
(13.73, 17.95 m), with 0.80 m wide flights, a central 0.80 × 1.30 m well and
0.80 m square end landings. The lowermost slab remains underneath the stair;
higher slabs retain the access landing and clear the flight route. Full-height
estimated enclosures have a landing access gap. Carpet, blue-grey metal
balusters, wood handrails, wall thickness and soffits are schematic.

The corrected pose rotates the complete assembly 180 degrees around its common
centre. EFTA00025136 places floor access at the service-corridor end, opposite
the shed roof; photo 345 shows the narrow corridor beside the steps. The floor
landing, doorway gap, first ascent, rails and slab opening share that pose.
Optional short level connectors reconcile the estimated envelope with the
explicitly saved F1/F5/F6 service corridors; their lengths are reported and
existing lintels above door height remain. F6's shed roof is an exterior flat
reference surface with no inferred full-height enclosing room walls. Its actual
pitch and roof surface elevation are still unmeasured.

## Fit and limits

The new envelope extends beyond several saved stair regions. Amber dashed
outlines show those original regions at floor level. The report records the
extra area, original bounds and preview wall area removed to fit the enclosure.
These differences are exposed for review rather than presented as a verified
fit. The source plans, active transforms, saved boundaries, annotations and
photo assignments are unchanged.

Sampled head clearance tests vertical lines from tread walking points against
all service-stair solids and generated slabs, including adjacent storeys. This
does not establish clearance to unknown beams, pipes, fixtures or every point
on a real walking line. Floor access poses, surrounding room conflicts and
actual riser/tread dimensions remain interpretation work.

The initial geometry reports a minimum sampled clearance of about **2.30 m**
on the tall-storey connections. This is a result of this hypothesis and the
generated slab geometry, not a measured clearance in the house.

The top arrival uses F7's drawing elevation, 27.229 m above Ground. Its
association with the photographed `ROOF LEVEL` door remains provisional. The
higher roof/bulkhead cap is retained; no stair or hole into that cap is invented.

## Snapshot, replay and checks

Configuration is `service_reconstruction` in
`house-plan/_reconstruction/building.json` (schema 1.3.0). Snapshot and scene
schema 1.5.0 freeze it with the captured editor input and source hashes. Earlier
snapshots without the option retain generic service guides. Historical PDF
keys resolve to the owner's reorganized `docs/floorplans/efta-pdf` directory
while keeping checksum validation.

```bat
.venv\Scripts\python -m unittest discover -s tests -p test_service_stairs.py
.venv\Scripts\python -m unittest discover -s tests -p test_building_reconstruction.py
.venv\Scripts\python -m unittest discover -s tests -p test_spiral_stairs.py
node tests\service-stair-browser.cjs
node tests\building-reconstruction-browser.cjs
node tests\spiral-stair-browser.cjs
```

`report.json` in each generated review contains `service_stair_review`, source
checksums and the frozen snapshot path. Replay with
`tools\reconstruct_building.py --snapshot <snapshot.json> --output .asset-work\service-replay`.
Generated HTML, scenes and test screenshots stay under `.asset-work`.
