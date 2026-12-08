# Fourth-floor extraction report

Date: 2026-12-01. Status: approved by the owner for release **2.4.0**. Review of extraction quality does not verify uncertain architectural interpretations.

## Sources and stable identities

The immutable paired inputs are `house-plan/_base-floorplans/floor4_plan.svg` and `floor4_trace_check.jpg`, citing **EFTA00000775 / A-105**. The SVG viewBox is 1860 × 2398; the JPEG is 1344 × 2400 native pixels. Twelve physical outlines form four logical groups **W, X, Y, Z** plus six unlabelled spaces. X and Z each have two separate components. Their project suffixes `-01/02` are internal physical IDs, not new EFTA designations.

W is partly obscured by marker in the source and is the SVG author's reading. Preserve W with that uncertainty. Z-01's “Meditation room” is an uncertain transcription, not a confirmed function. Legacy notes mention three Z marks and an inner black-boxed room within Z-02; the SVG spaces layer supplies one outline for that component, so no extra subdivision is invented.

The unlabelled outlines include a stair hall, back stair, elevator, stair and two undescribed regions. The stair hall contains the SVG's **OPEN TO BELOW** ellipse (`cx=521, cy=1248.4, rx=96, ry=66`). Its complete source outline remains an extraction region with unknown floor coverage. The ellipse annotation is preserved in the source, metadata warning and context; it is not subtracted as a verified void or treated as a solid slab. Stair outlines do not establish landings or elevations.

## Editor background replacement (2026-12-09)

The editor displays the native 1900 x 1425 image from
`docs/_other-floorplans/F4--EFTA00025134.pdf`, rotated 90 degrees clockwise and
registered to the original 1344 x 2400 trace rectangle with one bicubic
projective resampling. Architectural landmarks initialize the fit; local-contrast
refinement excludes strongly colored trace pixels. Full-plan and detail overlays
were checked across the rear/front rooms, stair hall, octagonal stair and lift.
Local scan distortion remains, so this display fit is provisional.

The original trace bytes, SVG, transforms, correction basis, room geometry and
saved annotation coordinates remain unchanged. This replacement does not resolve
the existing W/X-02 overlap or uncertain room interpretations. Provenance and
the replayable matrix are in
`house-plan/_spatial-reference/floor4-editor-reference.json`; rebuild with
`.venv\Scripts\python tools\prepare_floor4_reference.py`. This follows
[decision 0019](decisions/0019-editor-background-coordinate-frame.md).

Verification: all 38 room pipeline tests and the Chromium review layout/editor
suite passed. F4 checks cover the current-config API path without regeneration,
full-size PNG link, unchanged canvas/frame hash, floor switching and a saved
object reloaded from disposable annotation storage. The browser screenshot with
boundaries and that overlay was inspected; the original trace hash, floor-scoped
basis and authored spatial/boundary/correction/covering files were preserved.

## Independent registration

`floor4-registration.json` records source hashes, authored line windows, twelve controls spanning X-01, the stair-hall outline and Y, and nine held-out checks spanning W, X-02, both Z components and unlabelled outlines. The fit aligns existing colored trace edges; it does not independently locate architectural boundaries.

```text
source_x = 1.1993233875374447 * svg_x - 185.72704906095294
source_y = 1.1997197631856604 * svg_y - 309.93418249374895
```

Control RMS is **0.2000 px**; held-out RMS is **0.6153 px**, maximum **0.9716 px at Z-02**. W's authored measurement windows exclude broad original blue-marker pixels that also pass the cyan threshold. Initial wider windows mixed the marker with the straight overlay; the recorded windows and counts expose the measurement choice. Line-center uncertainty is approximately one pixel, and architectural hand-tracing errors remain larger. No earlier floor's raster transform was copied. Original pixels and orientation are unchanged.

## Source overlap and review

The original W/X-02 boundaries intersect near their sloping shared corner: **177.77785 SVG units²**, approximately **255.7960 native pixels²**. The binding file pins that exact source intersection and records its unresolved rationale. Both masks retain their original geometry. Pipeline 1.2.0 reports this as an `unresolved_source_overlaps`; an unobserved or changed intersection remains a validation error, including a changed shape with the same area. See [decision 0006](decisions/0006-source-overlap-observations.md). This observation does not resolve the architectural boundary or constitute owner confirmation.

Each labelled SVG component is reconciled separately to the legacy estimated XY frame within 0.02 ft, including distinct X/Z matches. The approximately **two-foot front setback** remains an inference in the SVG/legacy model, not a measured inter-floor relationship. Metric XY adapts that existing frame; floor elevation, ceilings and verified dimensions remain null. The unregistered original photograph produces no aligned original-plan PNG.

## Assets and photographs

There are **16 extraction entities**: four logical groups and twelve physical spaces. Each has native trace crop, binary mask, original-command boundary SVG, context crop and metadata. Logical/physical contact sheets, full validation overlay, exact recomposition and reports are generated under `house-plan/_room-extracts/floor4/`.

Existing owner-organized W–Z references and the exact filename **EFTA00001114-000-W-to-X.png** are reused. Its W/X associations and corridor/inter-room classifications are imported from existing organization and filename evidence. They do not establish camera room, viewing direction, visible-space identities, sign evidence or physical-component assignments. These remain unresolved. No bulk photographic analysis was performed, and no original image was modified.

## Validation and owner review

Review X/Z component separation and combined masks; W's uncertain label; Z-01 handwriting and Z-02 internal marks; all six unlabelled outlines; the open-to-below annotation; and the inferred setback. Inspect boundary-crossing architecture in the context crops and unregistered original.

The preservation baseline records hashes and modification times for **381 existing output files** across floors 1–3, three correction files, fourteen original SVG/JPEG inputs and photograph overrides. All remain unchanged after floor-4 processing; the aggregate catalogue retains all four floors.

Verification completed: **68 Python tests**, **12 Node index/walkthrough tests** and the Chromium review smoke passed. Tests cover three-floor review preservation, repeated groups, filename association scope, unresolved camera/visible-space assignments, pinned source overlaps, equal-area changed intersections, invalid pins, native mask/recomposition behavior and gated later floors. Browser checks cover all four processed floors, matching source images, editable components, void warnings, W-to-X evidence, deep links, rapid switching and compact layout.

Actual validation checked **88 entities across four floors with zero errors**. The W/X-02 source conflict remains an explicit warning; it has not been resolved or corrected. Repeated `extract --room F4-Z` reported **zero changed entity files** and preserved all **87 floor-4 output files**. The physical contact sheet and browser preview were visually inspected. The approved floor-3 release 2.3.0 was committed as `b1f9ef5c045213e2ef570bc4633a3574bc435d54` and verified on `origin/main` before starting this continuation.

Open `http://127.0.0.1:8765/?floor=floor4` after starting `.venv\Scripts\python tools\rooms.py review --port 8765`. Floor 5, floor 6 and cellar remain disabled pending independent registration. The owner approved updating, committing and pushing floor 4 as release 2.4.0 before commencing floor 5. Architectural uncertainties and the W/X-02 source conflict remain unresolved.
