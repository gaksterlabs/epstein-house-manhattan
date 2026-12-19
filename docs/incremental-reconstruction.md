# Incremental architectural reconstruction

**Fifth floor pilot · Stage 1 approved. Stage 2 awaits visual review.**

[Decision 0059](decisions/0059-incremental-calibration.md) ·
[Calibration inputs](../house-plan/_reconstruction/floor5-calibration.json) ·
[Local viewer](../.asset-work/floor5-calibration/index.html) ·
[Existing furnished study](floor5-reconstruction.md)

## Review the pilot

Save drafts in Room Evidence Review. Double-click
[`3d-models\inspect-floor5.cmd`](../3d-models/inspect-floor5.cmd), or follow
the [build and test instructions](../README.md#fifth-floor-calibration-and-exterior-inspection).
The viewer runs offline in Chrome or Edge. Rebuild after a save. The editor
link assumes a running local server on port 8765. No server is needed for inspection.

1. Start in **Top**. The street is at the bottom. Vary **Wall opacity** to
   compare the front returns and side wall faces with A-106. Click a wall
   to inspect the source samples. Use **Exterior walls → Solo**, **Iso**,
   **Wireframe** and the elevations. Restore the layers with **Solo**.
   Turn off **Exterior walls** for Stage 1. Vary the floor slab opacity
   and inspect the four corners from the right panel. Click the slab to see
   its ID, elevation, bounds and volume. Use **Floor slab → Solo**, **Iso**
   and **Solid** at 100% opacity, then **Wireframe** to check the edges.
   Restore the layers with **Solo**. For Stage 0 checks, hide the slab and
   enable **2D geometry**. Check DD on the upper left,
   BB on the upper right, three projections along the street and the stair
   to the right of the central figure. Switch among clean A-106, the registered
   editor background and the marked trace without moving the camera.
2. Use **Solo** twice to isolate and restore a layer. Toggle **2D geometry**
   and vary the opacities. Blue outlines are regions, orange outlines are saved
   walls, and pink marks are doors, windows and open spaces. None is a solid.
   Click a line or choose a source ID to see vertices, dimensions and linked evidence.
3. Drag to pan and scroll to zoom. **Measure** takes two points on the active
   horizontal plane. Esc clears it. Click a distance in the table to see its endpoints.
   Compare **Shared grid** with **A-106**. Check the front and rear ends
   separately. A dimension line can extend outside the cropped trace.
4. Expand **Inspect held-out checks**. Compare the blue trace point with
   the orange sheet point. Turn on the grid and axes. **Iso** enables orbit
   with right drag for pan. Switch projections to compare foreshortening.
   **Top** restores orthographic alignment. Elevations show the slab edge-on.
   Turn on axes and use **Fit** to compare ground and F5.
   **Reset** restores the top camera.

## Investigation and evidence

- [F5 SVG](../house-plan/_base-floorplans/floor5_plan.svg) and its bindings
  define 14 original regions. The current [boundary additions](../house-plan/_room-boundaries/floor5.json)
  and [corrections](../house-plan/_room-corrections/floor5.json) yield 20 regions,
  six with correction records. The review reads these directly, avoiding stale extracts.
  The marked photograph [EFTA00000776](../house-plan/5th/EFTA00000776-000.png)
  has perspective distortion. Its native pixels have no direct metric registration.
- The Stage 0 capture found 222 active plan objects in the editor's
  `furnishing` records, including 22 rectangular walls, 17 doors, 17 windows,
  24 open spaces and 142 other footprints. The schema also supports polygon
  walls. Doors and windows are endpoint pairs. Door hinge, swing and leaf data
  remain in the editor. Furniture and fixtures use typed or generic footprint
  vertices. The 165 camera records store positions, headings clockwise from
  trace top and image IDs. Counts can change after saves.
- [Room studies](../tools/reconstruct_room.py) build perimeter hosts and use
  estimated heights. The [building study](../tools/reconstruct_building.py)
  can buffer room edges, union them with authored walls, project openings to
  candidate hosts and close narrow floor gaps. The detailed study also uses
  plan-only exceptions and individual passage adjustments. These operations
  mix evidence and inference and can lose source identity at intersections.
  Existing previews include a feet-based viewer adapter and room offsets.
  The inspection path bypasses these steps.
- There is no complete authored exterior footprint, surveyed wall classification,
  or universal wall-to-opening relationship in these records. A region may be
  an investigation area or a void. Preserve the ID model. Resolve missing
  associations explicitly before using them. The radiating figure remains
  unresolved. Defer the mansard, dormers and stair or skylight interpretation.

## Stage 0 calibration record

**Drawing evidence.** Reviewed the clean [A-106 sheet](../house-plan/_blueprints/EFTA00258225.png),
the [marked copy](../house-plan/_blueprints/EFTA00258224.png) and the
[section schedule](vertical-dimensions.md). Measurements describe the
drawings. The photographed condition has no verified as-built survey here.
The section pair EFTA00258228 and EFTA00258229 gives ground at 60 in and
F5 at 847 in. The inspection plane is at **+19.9898 m** from ground finish.
A 4 in finish-to-slab-top difference does not establish slab thickness.
The editor's unresolved elevation stays unchanged.

**Estimated registration.** Native 1344 × 2400 trace pixels increase right
and down. SVG registration uses 12 controls with 0.6084 px RMS on 13 checks.
The [editor background](../house-plan/_spatial-reference/floor5-editor-reference.json)
already incorporates its projective correction. Applying it again would shift
the linework. Editor display rotation is a view preference.

For A-106 the saved control pairs map trace pixels to the original 2999 × 2092
sheet pixels. An approximate corner fit and the editor image seeded a local
contrast search on the marked trace. We matched 77 px square patches on a
95 px grid using normalized correlation. We kept the strongest match per
190 × 285 px bin above 0.55. Bins where `(column + 2 × row) mod 3 = 0`
were excluded from the final fit. The 25 control pairs give 2.59 px RMS.
The 14 held-out pairs give **3.10 px RMS, 7.23 px maximum** in trace space.
They share the initial search procedure. They test registration, not survey
accuracy. Confidence decreases outside the sampled area.

**Building coordinates.** The shared adapter composes `floor_to_building`
after `source_to_floor`. Its origin is the left property line at the street
building line and main ground finish. +X points across, +Y towards the rear
and +Z up. Rear bearing is approximately 030°. The F5 centre scale is
12.6997 and 12.7017 mm/px with zero rotation. The browser maps
`(X,Y,Z)` to `(X,Z,−Y)`. Screen picks intersect the same plane and use
the inverse registration. The original SVG grid maps (215,2178.4) to (0,0).

**Provisional comparison.** The sheet adapter maps the four outer dimension
intersections to a drawing rectangle, tentatively identifying the front end
with the building line. It composes that fit with the trace-to-sheet mapping.
This preserves original vertices and exposes distortion in the existing grid.
The local scale varies with position. At centre it is 12.6265 and 11.8024 mm/px,
with +0.147° rotation and up to 0.805° sampled skew across the trace.
The first two distances set the sheet scale. They cannot validate it independently.

| Span | Initial m | SVG grid m | A-106 reading | Print m | Sheet marks via shared grid m | Sheet marks via sheet fit m |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| Width | 15.240 | 15.240 | 50 ft | 15.240 | 15.408 | 15.240 |
| Overall depth | 28.194 | 28.194 | 92 ft 2 in | 28.0924 | 30.082 | 28.092 |
| F5 chain | 26.365 | 26.3652 | 42 ft 3 in + 38 ft 11 in | 24.7396 | 26.484 | 24.742 |
| Front offset | 1.829 | 1.8288 | 7 ft 2 in | 2.1844 | 2.367 | 2.189 |
| Rear offset | — | — | 3 ft 10 in | 1.1684 | 1.231 | 1.161 |

The SVG used a 92 ft 6 in building below and an inferred 6 ft front setback.
Its grid and the drawing marks have different endpoints. The owner selected
the A-106 printed dimensions. Keep the original grid for comparison only.
No dimensions were forced onto saved objects.

## Stage 1 slab record

The [geometry builder](../tools/slab_geometry.py) emits a single indexed
solid in metres. The configuration assigns the permanent ID `F5-SLAB-001`
to the interpreted main rectangle. Its source is the printed A-106 chain
and the [A-203 section record](../house-plan/_room-evidence/vertical-dimensions.json).
No authored room polygon or trace was repurposed as a slab boundary.

| Check | Stage 1 result |
| --- | --- |
| Width × depth | 15.2400 × 24.7396 m |
| Building coordinates | X 0 to 15.2400 m, Y 2.1844 to 26.9240 m |
| Overall chain | 2.1844 m front + 24.7396 m main + 1.1684 m rear = 28.0924 m |
| Structural top | (843 − 60) in × 0.0254 = +19.8882 m |
| Finish above structural top | 0.1016 m, left unmodelled |
| Underside | +19.5882 m using the configurable provisional 0.300 m thickness |
| Area and volume | 377.031504 m² and 113.1094512 m³ |
| Topology | 8 vertices, 12 physical edges, 12 outward triangles, closed |

The principal front wall line runs behind the three projecting bays.
The end piers project past it too. The model omits these projections, the
strips with roof drains, all penetrations and any local recesses. The
extent of the actual structural slab under them is unverified. A-106 is a
plan, so the rectangle is an interpretation for review. The front origin
remains the front end of its overall chain. Inter-storey alignment still
needs independent checks. The unused ceiling and wall defaults remain
in the pilot configuration.

**Registration check.** The printed dimensions set the slab size. At the
chosen main lines, planar differences between generated corners and selected
sheet marks are 9.1 mm front left, 4.8 mm front right, 10.1 mm rear right
and 21.7 mm rear left. These values include scan and pixel selection error.
They do not establish construction accuracy. The mesh keeps its printed size.

In the drawing frame the inspection plane is the structural top. The browser
draws the paper first with depth writes disabled, then the neutral slab.
The 2D guides and ruler use the same plane. The comparison grid uses the
finished floor and suppresses the slab to avoid presenting an alternative
solid. The existing editor and its correction frame remain unchanged.

## Stage 2 exterior record

[Sheet samples](../house-plan/_reconstruction/floor5-exterior.json) ·
[Geometry builder](../tools/exterior_geometry.py) ·
[Decision 0060](decisions/0060-exterior-footprint.md)

The 22 saved F5 wall objects are interior traces. The continuous uncut
envelope `F5-EXTERIOR-001` uses the approved A-106 rectangle for the main
outside faces. The wall footprint follows both end returns and the three
front projections. The builder maps samples through the approved sheet
adapter and squares each projection to the front. It keeps the different
return widths. The temporary wall across each future window follows the
return tips and uses the main front thickness. No voids have been cut.

| Main run | Estimated thickness from hatch | Basis |
| --- | ---: | --- |
| Front | 0.190 m | 13 sheet pixels |
| Rear | 0.305 m | 21 sheet pixels |
| Left | 0.289 m | 20 sheet pixels |
| Right | 0.303 m | 21 sheet pixels |

These are sampled estimates, rounded to millimetres for reproducibility.
The generic 0.450 m fallback is unused. Vertical faces extend from the
structural slab top at +19.8882 m to a provisional +22.9898 m, using
the configured 3.000 m clear height above finish. No ceiling was built.
The footprint measures 23.257 m². One closed shell has 72 vertices and
144 triangles. Tests check winding, volume, paired edges and cap coverage.

**Review issues.** The projecting fronts extend about 0.82 m past the
approved slab edge. The end returns also extend past it. Support below these
features is unresolved. The slab remains unchanged. The vertical projection
faces are provisional simplified geometry. Mansard slopes, detailed dormers,
local pilasters, recesses and changes in wall height remain deferred.
The comparison grid suppresses both solids. No interior partitions, doors,
windows or openings have been generated.

## Persistent implementation checklist

For every stage, propose the approach, implement only the approved scope,
run tests, inspect screenshots, compare dimensions to source evidence, log
discrepancies and obtain visual approval before the next stage. Fix errors
at their source. Keep new model choices separate from saved evidence.

- [x] 0a. Inspect F5 and shared dependencies, check source frames and record assumptions.
- [x] 0b. Implement reversible adapters, registration checks, layer controls,
  source inspection, projections, navigation and metric measurement.
- [x] 0c. Test against saved coordinates and inspect [top](../.asset-work/floor5-calibration/top.png),
  [sheet](../.asset-work/floor5-calibration/sheet.png), [depth](../.asset-work/floor5-calibration/depth.png),
  [check](../.asset-work/floor5-calibration/check.png) and [isometric](../.asset-work/floor5-calibration/isometric.png)
  captures. Screenshots are local test outputs.
- [x] 0d. Owner chose A-106 dimensions and authorized Stage 1.
- [x] 1a. Generate the main rectangular slab and validate the chain, section
  datum, mesh, material, source ID and regenerated output.
- [x] 1b. Inspect [top](../.asset-work/floor5-calibration/slab-top.png),
  [isometric](../.asset-work/floor5-calibration/slab-isometric.png),
  [wireframe](../.asset-work/floor5-calibration/slab-wire.png),
  [front](../.asset-work/floor5-calibration/slab-front.png) and
  [rear corner](../.asset-work/floor5-calibration/slab-corner.png) views.
- [x] 1c. Owner approved Stage 1 and requested A-106 for exterior walls.
- [x] 2a. Generate the continuous uncut exterior and check geometry and dimensions.
- [x] 2b. Inspect [top](../.asset-work/floor5-calibration/exterior-top.png),
  [isolated walls](../.asset-work/floor5-calibration/exterior-isometric.png),
  [overlay](../.asset-work/floor5-calibration/exterior-slab.png),
  [wireframe](../.asset-work/floor5-calibration/exterior-wire.png) and
  [front](../.asset-work/floor5-calibration/exterior-front.png).
- [ ] 2c. Owner to review thickness, projection outlines and support discrepancy.
  **Stop here before interior walls.**
- [ ] 3. Authored interior walls. Test angled and irregular junctions, gaps,
  zero length, invalid and self-intersecting footprints. No openings yet.
- [ ] 4. Bind voids to explicit hosts. Compare cut and uncut walls, test full
  penetration, heads and sills, and flag unhosted marks and floating fragments.
- [ ] 5. Add simple frames, leaves, double doors, swings, glass and opening states.
- [ ] 6. Validate stair, landing, shaft, lift door and penetration alignment.
- [ ] 7. Add supported ceilings, variable heights, roof features and details.
- [ ] 8. Keep materials, coverings and texture transforms keyed independently.
- [ ] 9. Validate dimensioned object placeholders, bounds and GLB/glTF replacements.
- [ ] 10. Compare saved camera views to photographs with adjustable pose,
  field of view, side-by-side and overlay views. Preserve calibration by ID.

As solids arrive, add independent layers, boundary and normal diagnostics,
coplanar face checks, selectable warnings and evidence-linked inspection.
Multi-floor presentation, cutaways, walkthrough, export and VR remain future work.
