# Coordinate conventions (schema 1.0.0)

Source authority follows [the versioned framework and addenda](../../docs/specifications/README.md). All source files are immutable inputs. The current SVG is the authority for identifiers and traced geometry, not proof of a complete survey. Raster trace-check images retain photographic architectural details and handwriting; poor resolution does not establish feature absence.

## Frames and transforms

The local Room A reconstruction trial consumes these adapters without changing them. Its [coordinate and snapshot contract](../../docs/specifications/room-reconstruction.md#coordinate-adapter) specifies metre-to-foot conversion, viewer root/elevation offsets, transformed camera headings and the distinction between adapter consistency and survey accuracy.

| Frame | Origin, axes and units | Transform storage |
| --- | --- | --- |
| Source image | Native top-left, X right, Y down, pixels | Every record preserves original dimensions |
| SVG viewBox | Existing SVG coordinates, including nested element transforms | `svg_to_source` per floor |
| Room crop | Bounding-box top-left, same axes, native pixels | `crop_to_source` and inverse |
| Context crop | Context bounding-box top-left, same axes | Separate context offset and margin |
| Floor-local | X SE/across, Y NE/rear; metres when calibrated | `source_to_floor`, nullable |
| Building-local | Right-handed XYZ, Z up; metres | Floor-local XY via `floor_to_building`; Z via floor elevation |
| Legacy model | Existing traced feet; front-left origin | Metres = feet × 0.3048; Z = (legacy Z − 9.5) × 0.3048 |
| Existing viewer | Three.js Y up, `(legacy X, legacy Z, −legacy Y)` | Adapter only; existing viewer/mesh is unchanged |

An affine `[a,b,c,d,e,f]` means `x' = a*x+c*y+e`, `y' = b*x+d*y+f`, or row-major homogeneous matrix `[[a,c,e],[b,d,f],[0,0,1]]`. `compose(A,B)` applies B then A. Crop bounds are `[left,top,right,bottom]`, with right/bottom exclusive for image crops. Rasterization uses Pillow binary polygon scan conversion; curve masks are adaptively approximated within 0.2 target pixels, while unchanged SVG commands survive in the isolated boundary SVG. Mask edges are quantized to native pixels; recomposition tests check raster placement, not architectural truth.

For the first-floor pilot, `SVG→source = [1.2,0,0,1.2,-186,-310.08]`. The existing feet grid maps to source as `x=72+24*x_ft`, `y=2304−24*y_ft`. Source→floor-local is `[0.0127,0,0,-0.0127,-0.9144,29.2608]`. This is an **estimated** registration to the trace-check image, supported by visible traced edges to approximately one pixel. That approximate alignment error is not a fitted RMS residual. The configuration records the inferred anchors and method. Original architectural photograph registration is unresolved.

The origin reuses the legacy front building line / left property-line intersection. The provisional vertical zero is first-floor **main** finished floor, not the lowered entrance. No verified as-built vertical survey is available. [Drawing-based floor and local ceiling elevations](../../docs/vertical-dimensions.md) are now recorded in [vertical-dimensions.json](../_room-evidence/vertical-dimensions.json); their sidewalk datum and room mappings must be reconciled before adoption. Active elevations below retain their existing estimated/unresolved status. Unregistered floors retain independent null image/metric transforms; identical scan dimensions never imply registration. Cellar SVG and legacy basement model cite different sources and are not automatically reconciled.

Floor 2 now has its own independently fitted axis-aligned SVG→trace registration in `floor2-registration.json`: `[1.199204814164443,0,0,1.2001315826557826,-185.82045467476314,-310.8840421031987]`. Control RMS is 0.3695 px; withheld checks have RMS 0.4254 px and maximum error 0.8074 px. These measure agreement with existing colored trace edges, not architectural survey accuracy. Source→floor-local composes the inverse of this fit with the existing estimated SVG/feet-grid metric adapter. Floor-local→building XY remains identity in that existing frame. Floor 2's Z elevation stays null; floor 3 is covered by the independent registration below.

The floor-3 registration is independent: `[1.2004407211689503,0,0,1.2001103465669525,-186.56008281089828,-310.19226735549887]`. Its twelve controls and six held-out checks have RMS 0.4477 px and 1.0560 px respectively, with a maximum check residual of 1.7231 px at U. Both P/R components remain separate geometries under their logical designations. Metric XY again adapts the existing estimated grid, while floor-3 Z remains unresolved. Floor 4 is independently registered below. Floor 5 is independently registered below. Floor 6 and cellar are independently image-registered below; cellar metric/building alignment stays null.

The floor-4 registration is `[1.1993233875374447,0,0,1.1997197631856604,-185.72704906095294,-309.93418249374895]`. Twelve controls give RMS 0.2000 px; nine held-out checks give RMS 0.6153 px and maximum 0.9716 px. X/Z retain both components. The legacy approximately two-foot front setback remains inferred; the estimated XY adapter does not verify inter-floor alignment. Floor-4 elevation stays null, and the stair-hall extraction region is not evidence of solid floor coverage around its OPEN TO BELOW annotation.

The floor-5 registration is `[1.2000272022890484,0,0,1.1998371830226324,-185.97680329690286,-310.0968540427334]`. Twelve controls give RMS 0.2271 px; thirteen held-out checks give RMS 0.6084 px and maximum 1.0474 px at AA’s rear notch. FF retains all three components. Estimated XY adapts the existing frame while the six-foot mansard setback remains inferred, Z remains null, and the circular stair/skylight figure has unknown floor/void coverage.

The floor-6 image registration is `[1.1995236595391874,0,0,1.2000755054411625,-185.8564950480311,-310.13871508000193]`. Twelve controls give RMS 0.3174 px; eleven held-out checks give RMS 0.6271 px and maximum 1.2163 px. II retains three components; light court is open to below and terrace is exterior. The five-foot setback remains inferred and Z is null.

The cellar uses its own 1400×2450 native trace and `[1.3605159212780666,0,0,1.3597389622990157,-263.1210582899039,-416.2798952777505]`. Twelve controls give RMS 0.5919 px; thirteen checks give RMS 0.7559 px and maximum 1.0298 px. Slanted source edges are retained. The SVG/legacy source-reference mismatch (EFTA00001491 versus EFTA00000771) is unresolved. Source-to-floor, floor-to-building, Z, source orientation/building bearings, dimensions and ceilings remain null. Pipeline 1.2.1 makes unresolved alignment explicit in metadata, review legends and contact sheets; native-image review remains available without metric calibration.

Pipeline 1.1 introduced canonical **floor-scoped-v2** review bases. Only that floor's frame, source files/bindings and building frame contribute; changing another floor's registration or operational enablement does not stale its reviews. Legacy whole-floors-file bases require explicit audited migration, retaining reviewer, status, geometry and history. See [migration instructions](../../docs/room-extraction.md#correction-basis-migration).

Pipeline 1.2 additionally supports pinned, unresolved source-overlap observations. Floor 4 retains the existing W/X-02 intersection without clipping either boundary; only that exact source intersection is a warning, while new or changed overlaps remain errors. See [decision 0006](../../docs/decisions/0006-source-overlap-observations.md).

## Orientation and camera bearings

`building.json` holds rear true bearing (initially approximate 030°). Add 90°, 180° and 270° for right/SE, bottom/SW street frontage and left/NW. No true-north georeferencing or latitude/longitude origin is claimed. With a building vector `(dx,dy)`, geographic bearing is `(rear_bearing + degrees(atan2(dx,dy))) mod 360`. Building camera yaw is clockwise from +Y/rear; its true bearing is derived using the same offset. Camera pitch and roll remain separate.

A wall's location relative to its room is separate from its surface normal. Inward and outward normals point in opposite directions. Wall true bearing, wall tangent, camera viewing bearing and geographic location must never share a field. Use opaque stable sequence IDs such as `F1-F-01-WALL-001`, `F1-F-01-SURFACE-001` and `F1-F-01-FEATURE-001`; bearing refinements do not rename them. Curves may store native commands, angular ranges or parametric descriptions instead of artificial straight wall IDs. No wall/feature catalogue has been invented for this pilot.

## Logical rooms and physical components

`F1-F` is the logical designation from SVG text F. `F1-F-01` is an internal physical-space ID. Repeated SVG letters form one group with multiple components. Exact duplicate styling polygons are deduplicated. Unlabelled geometry retains IDs such as `F1-UNLABELLED-001` with `source_label=null`. Stable bindings pin SVG checksum, source ordinal, label and geometry checksum. Changed sources require explicit binding review, rather than silent renumbering. A closed boundary is not automatically occupied floor area; unreviewed space classification stays unknown.

Corrections store trace-check pixel geometry. Features store floor-local geometry independently of boundaries. Incoming scans use explicit scan-pixel→floor-local affine or homography matrices; original pixels, control points, residual errors and review status are preserved. Nonuniform distortion can be represented as a future reviewed warp; a global fit is not labelled a nonuniform correction.
