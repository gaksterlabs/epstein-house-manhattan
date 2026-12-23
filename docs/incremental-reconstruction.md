# Incremental architectural reconstruction

**Fifth floor pilot · Stage 5 approved. Stage 6 awaits visual review.**

[Decision 0059](decisions/0059-incremental-calibration.md) ·
[Calibration inputs](../house-plan/_reconstruction/floor5-calibration.json) ·
[Local viewer](../.asset-work/floor5-calibration/index.html) ·
[Existing furnished study](floor5-reconstruction.md)

## Review the pilot

Save drafts in Room Evidence Review. Double-click
[`3d-models\inspect-floor5.cmd`](../3d-models/inspect-floor5.cmd), or follow
the [build and test instructions](../README.md#fifth-floor-calibration-and-wall-inspection).
The viewer runs offline in Chrome or Edge. Rebuild after a save. The editor
link assumes a running local server on port 8765. No server is needed for inspection.

1. Start in **Top**. The street is at the bottom. Click a teal authored wall
   or a blue A-106 wall, or choose **Review findings**. Red marks identify the
   observed discrepancy.
   **Deselect and fit view** returns to the full plan. Use **Solo** on either
   interior layer and **Iso** to inspect the connected solids. Restore the layers,
   then hide both interior layers for Stage 2. Vary **Wall opacity** to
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

## Stage 3 interior wall review

[Builder](../tools/interior_geometry.py) · [Drawing checks](../house-plan/_reconstruction/floor5-interior-checks.json)
· [Decision 0061](decisions/0061-interior-wall-union.md)

The pilot capture has 22 active wall rectangles. All 22 contributed to 16
connected solids with a combined footprint of 4.951 m². None crossed or
met the exterior. No invalid or duplicate wall footprints were found.
The saved footprints determine thickness, length and direction after the
A-106 transformation. The walls use the same +19.8882 m structural base
and provisional +22.9898 m top as Stage 2. No new voids have been cut.
Existing spaces between traces remain empty, including possible doorways.

### Findings in this capture

Numbers refer to the suffix of each saved Wall label. The viewer shows
the stable IDs. Gaps are closest distances up to the 50 mm review threshold.
Overlap figures are areas recorded before ordinary overlaps were removed
from the findings list. Check the source before editing. Some junctions
may be intentional and small differences may reflect tracing precision.

| Wall pair | Gap (mm) | Wall pair | Overlap (mm²) |
| --- | ---: | --- | ---: |
| 14 / 22 | 28.9 | 17 / 18 | 6682.95 |
| 04 / 05 | 28.6 | 19 / 17 | 1605.97 |
| 15 / 16 | 11.7 | 06 / 07 | 787.57 |
| 11 / 13 | 4.0 | 12 / 13 | 413.50 |
| 09 / 10 | 3.7 | 08 / 09 | 0.29 |

**Authored coverage before supplementation.** The frontmost authored wall
starts at approximately Y 12.89 m, over 10 m behind the main front line.
Of 15 manually sampled A-106 runs, 13 have lengths farther than 0.200 m
from every valid authored wall footprint. The main areas were:

- The S-21 / S-23 and S-23 / S-16 dividers at the rear.
- Three sides of the central radiating figure, the service stair return and
  both sampled sides of the lift.
- The mechanical room side, S-06 bedroom divider and bathroom side, and
  two sides of the S-08 closet.

### A-106 supplements

The owner authorized filling the missing interior runs using A-106. The
[88 source polygons](../house-plan/_reconstruction/floor5-interior-a106.json)
record wall faces in original sheet pixels. They cover the rear room
dividers, central enclosure, stair and lift returns, front room partitions
and bathroom walls. The drawing layer uses the provisional Stage 3 wall
height. It includes uncut wall runs and retains the gaps shown between runs.

Rendered footprints are clipped to the exterior's inner boundary and
trimmed where they overlap valid authored walls. The saved 22 objects,
their source polygons and their evidence associations remain authoritative.
The model uses teal for authored walls and blue for drawing-derived walls.
Click either type to inspect its source. The drawing layer has stable
A-106 IDs, separate opacity, and a solo control.

The combined walls reach all 15 spot checks within 0.200 m. This measures
coverage of sampled runs. Review exact wall faces before Stage 4. I moved
the former S-06 divider check from a dimension line to the west wall.
The selectable uncertainty markers identify the marked masonry removal,
lift threshold, central figure, obscured joinery and effects of wall
build-up at exterior junctions. The five gaps describe the authored layer
before supplementation. The five ordinary overlaps are joined automatically.
Their footprints and IDs are retained for editing and inspection. Nearby
faces that do not overlap can still leave a gap or step. No door or window
voids were cut during Stage 3.

Inspect the [combined plan](../.asset-work/floor5-calibration/interior-top.png),
[drawing layer alone](../.asset-work/floor5-calibration/interior-a106-only.png)
and [drawing provenance](../.asset-work/floor5-calibration/interior-a106-source.png).

## Stage 4 opening review

The capture has 34 saved marks. The builder cut 16 windows and one door.
It classified 14 door marks as existing plan gaps and held three marks for
review. Each entry exposes the saved ID and linked evidence, if available.
The [opening bindings](../house-plan/_reconstruction/floor5-openings.json)
record the sheet jamb picks and host IDs separately from saved annotations.

| Marks | Result |
| --- | --- |
| Windows 01–06 | Six rear exterior openings |
| Windows 07–11 and 15–16 | Seven central enclosure openings |
| Windows 12–14 | Three front projection openings with provisional heights at the mansard level |
| Door 11 | Mechanical access corridor wall cut at the corrected 0.888 m A-106 span. The saved mark measures 0.760 m. |
| Doors 01–02, 04–10, 12–13 and 15–17 | Existing plan gaps. Verify jambs and overhead wall treatment. Doors 06 and 07 mark one double doorway. |
| Doors 03 and 14, Window 17 | Lift vestibule span, kitchen passage and central court return. Host or jambs remain uncertain. |

All cuts are provisional. Jamb picks use the calibrated A-106 drawing and
are checked against the saved marks. The window defaults are a 0.780 m
sill and a 2.540 m head above finished floor, providing 1.760 m clear height.
The door head is 2.140 m above finish. Its cut starts at the structural slab
top so the model avoids a raised threshold in the unmodelled finish zone.
The config supports per-opening sill and head overrides when evidence is found.
Projected window height and the mansard relationship still need section or
photographic verification.

Choose a mark under **Opening review**. **Inspect wall face** places a close
camera on a modeled void. Change **Wall geometry** to compare at the same
viewpoint. Guide layers can be enabled independently. The geometry builder
uses a shared planar subdivision so heads, sills, jambs and wall faces
have matching triangle edges. It checks connectedness, paired edges,
nondegenerate faces and the expected removed volume. Failed checks leave the
host uncut and place the mark in the review list.

See the [overall model](../.asset-work/floor5-calibration/openings-isometric.png),
[Door 11 cut](../.asset-work/floor5-calibration/opening-door_11-cut.png),
[Door 11 uncut](../.asset-work/floor5-calibration/opening-door_11-uncut.png),
[Window 13 cut](../.asset-work/floor5-calibration/opening-window_13-cut.png)
and [Window 13 uncut](../.asset-work/floor5-calibration/opening-window_13-uncut.png).

## Stage 5 door and window review

The initial Stage 5 pass fitted one hinged door and 16 fixed-glazing placeholders.
Select Door 11 under **Opening review**, choose **Inspect
wall face**, and switch **Door leaf** between **Closed** and **Open**. The
saved mark specifies one leaf, hinge A and Out swing. The A-106 open leaf
supports a 90° review position, which cleared the walls at the sampled positions.
It uses a 35 mm leaf,
45 mm jamb faces, a 90 mm frame depth and 10 mm undercut above finish.
Visual review identified that the original 0.611 m cut omitted the hinge
end of the doorway. The open leaf and swing arc locate the corrected jambs
at sheet X 1461 and 1522 px. The resulting 0.888 m void takes a provisional
outer frame about 0.884 m wide and 2.138 m high.

Window placeholders use 55 mm frame faces, 85 mm depth and an 8 mm pane,
centred within the usable reveal. They show a fixed pane. Sash subdivision,
opening type, hardware, finish and trim profiles await better evidence.
Frame and pane dimensions are modelling defaults in the
[fitting configuration](../house-plan/_reconstruction/floor5-fittings.json).
Per-object overrides are keyed by the saved mark ID. Stage 4 jambs,
provisional sill and head levels and host IDs continue to define the voids.

The owner review in `5thfloor.jpg` supplied closed spans and open leaf positions.
The model now has 15 doors and 16 windows. Door 02 is a double door. Door 06 and
Door 07 describe one double doorway, which the viewer lists under Door 06.
Door 03 and Door 14 are open passages. Window 17 and the six drawing findings
remain open for review. The provisional head height for reviewed doors is
2.14 m. Door 05 has a roughly 20 mm inset at each jamb from the marked span
to clear the modeled wall ends. The saved editor marks retain their IDs and
original geometry.

At Door 15 the blue drawing-derived anteroom return had been traced over
the open leaf. The correction removes that drawing-derived run and follows
the owner's marked jambs and Out swing. The 90° open pose clears the
sampled walls. Local wall trims use the approved comparison wall as the
uncut baseline. Heights and trim details remain approximate.

The `5thfloor-bathroom.jpg` inset supplied 16 additions to the S-13 bathroom,
dressing area, closet and anteroom. Its green boxes are registered to A-106
and stored as individual wall footprints. The solids join at overlapping
edges. The red boxes remove the toilet partition and clear the shower span
while retaining a short latch-side return. Window 15's host includes the new
anteroom return where it overlaps the original opening.

Door 18 comes from the inset. Its west hinge opens toward the toilet along
the bathroom lining. Find both poses under **Opening review**. The span is
about 0.94 m and uses the provisional 2.14 m head height.

Inspect [Door 11 closed](../.asset-work/floor5-calibration/stage5-door-closed.png),
[Door 11 open](../.asset-work/floor5-calibration/stage5-door-open.png),
[Door 11 jamb overlay](../.asset-work/floor5-calibration/stage5-door-jamb-overlay.png),
[Window 13](../.asset-work/floor5-calibration/stage5-window.png) and the
[overview](../.asset-work/floor5-calibration/stage5-overview.png).

### Rear wall and chimney inset

`5thfloor-topv2.jpg` supplies 28 wall additions and two chimney outlines for
the rear rooms, service stair and central enclosure. The S-16 west chimney
has two flues. The S-21 east chimney has one. The flues pass through the
fifth-floor chimney masonry. Their continuation between floors remains
unverified. Select either chimney in the source object list to inspect its
outline and flue count.

The rear pier footprints stop at the modeled window jambs. Window 08 keeps
its span and passes through the newly joined lining and bathroom wall.

## Stage 6 circulation and penetration review

The owner approved the Stage 5 model after the bathroom, rear wall and
chimney corrections. The Stage 6 viewer records plan samples and comparisons
against that approved model. Choose a feature under **Circulation and slab
review**. Green outlines show the fitted opening or drawing sample. Red marks
any remaining wall overlap. **Show comparison outlines** adds the saved traces,
adjacent-floor traces and existing stair estimate where available. In Iso,
the penetration guides extend to the bottom of the provisional slab.

| Feature | Finding |
| --- | --- |
| Service stair opening | The A-106 sample overlapped 0.319 m² of wall footprint. The fitted 4.045 m² opening follows the chamfer and lining, with no wall overlap. |
| Service landing | The west-side approach covers 1.675 m² and clears the approved wall footprint. Retain this area at floor level. The earlier estimate puts most of its landing outside this sample. |
| Lift shaft | The A-106 sample overlapped 0.174 m² of wall footprint. The fitted 6.121 m² opening meets both side walls and leaves the sill supported. |
| Lift threshold | The vestibule return now ends at the drawn jamb and clears the 1.166 m span. Its midpoint is 2.346 m from Door 03, the already-approved open vestibule passage. |
| Master Bath Court | A-106 names the central figure the Master Bath Court roof. Its section and any slab opening beneath it remain unresolved. |
| Chimneys | The F5 slab covers the two west flues and the single east flue. The approved apertures are in the chimney masonry. The route through adjacent levels remains unverified. |

The F4 and F6 service trace centres sit 0.323 m and 0.404 m from the saved F5
centre in the shared grid. The saved lift outlines coincide there because
they reuse an outline. These are comparisons of registered traces. They do
not establish alignment between independently surveyed shafts. The sections
give rises of 3.848 m from F4 to F5 and 3.508 m from F5 to F6. The existing
24- and 22-riser hypotheses yield about 160 and 159 mm per riser respectively.
Flight section, landing height and actual headroom still need supporting evidence.

The default slab shows the stair and shaft openings through its full provisional
thickness. Use **Slab geometry** to compare with the original Stage 1 rectangle.
The original A-106 samples remain visible with **Show comparison outlines**.
The court roof and the flues have no slab cuts in this pass. Source references
and native sheet samples are in [the circulation inputs](../house-plan/_reconstruction/floor5-circulation.json).
See the [service stair overlay](../.asset-work/floor5-calibration/stage6-service-compare.png),
[lift shaft](../.asset-work/floor5-calibration/stage6-lift-shaft.png) and
[lift threshold](../.asset-work/floor5-calibration/stage6-lift-threshold.png).

### Saved wall junction corrections

The owner authorized closing the five reported authored gaps. Extend the
joining edge of Wall 14 to Wall 22, Wall 13 to Wall 11, Wall 05 to Wall 04,
Wall 15 to Wall 16, and Wall 10 to Wall 09. Each extension keeps the
original wall thickness and direction and adds about half a native pixel of
overlap. Room Evidence Review holds the new revisions and the original
footprints in its history. The design uncertainties remain in the review list.

### Resolve visual findings

1. For a door or window, choose the mark under **Opening review**. Use **Top**
   with the opening guide enabled to check both jambs against A-106. Trace an
   open leaf back to its hinge and follow the swing arc to the opposite jamb.
   Use **Inspect wall face** for a height and fit check.
2. Send the label or saved ID with a marked screenshot. Point out the jamb
   endpoints, the intended host wall or the sheet detail that supports the
   correction. Drawing interpretation issues go into the opening bindings.
   Door and window components are rebuilt from the resulting void.
3. If the authored mark or wall itself should move, save that correction in
   Room Evidence Review and rebuild. For a wall junction, use **Review findings**
   to locate it and note which wall faces should meet. Record unresolved
   features with their IDs until the evidence supports a change.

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
- [x] 2c. Owner approved Stage 2. Support below projections remains unresolved.
- [x] 3a. Generate authored interior walls and test provenance, junctions,
  angled polygons, gaps, duplicates, invalid outlines and closed meshes.
- [x] 3b. Inspect [overlay](../.asset-work/floor5-calibration/interior-top.png),
  [isometric](../.asset-work/floor5-calibration/interior-isometric.png),
  [isolated walls](../.asset-work/floor5-calibration/interior-only.png),
  [gap](../.asset-work/floor5-calibration/interior-gap.png) and
  [coverage](../.asset-work/floor5-calibration/interior-coverage.png).
- [x] 3c. Supplement missing runs from A-106 and verify both provenance layers.
- [x] 3d. Owner approved the combined interior model and requested Stage 4.
- [x] 4a. Bind supported openings to explicit hosts. Record gaps, uncertain
  marks and provisional dimensions.
- [x] 4b. Compare cut and uncut geometry and validate penetration, heads,
  sills, closed surfaces and the preservation of the Stage 3 baseline.
- [x] 4c. Owner approved Stage 4 and left Door 03, Door 14 and Window 17 unresolved.
- [x] 5a. Fit simple frames, hinged leaves and fixed glazing within approved voids.
- [x] 5b. Verify adjustable dimensions, single and double leaf handing,
  open/closed previews, visibility and preservation of approved openings.
- [x] 5c. Owner approved the fittings, wall and chimney corrections and requested Stage 6.
- [x] 6a. Compare stair, landing, shaft, lift threshold and penetration evidence with the approved model.
- [x] 6b. Fit the stair and shaft openings around the wall faces and correct the lift threshold.
- [ ] 6c. Owner to review the coordinated geometry before Stage 7.
- [ ] 7. Add supported ceilings, variable heights, roof features and details.
- [ ] 8. Keep materials, coverings and texture transforms keyed independently.
- [ ] 9. Validate dimensioned object placeholders, bounds and GLB/glTF replacements.
- [ ] 10. Compare saved camera views to photographs with adjustable pose,
  field of view, side-by-side and overlay views. Preserve calibration by ID.

As solids arrive, add independent layers, boundary and normal diagnostics,
coplanar face checks, selectable warnings and evidence-linked inspection.
Multi-floor presentation, cutaways, walkthrough, export and VR remain future work.
