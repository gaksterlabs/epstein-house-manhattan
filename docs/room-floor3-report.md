# Third-floor extraction report

Date: 2026-12-01. Status: approved by the owner for release **2.3.0**. Extraction approval does not promote uncertain architectural interpretations to verified geometry.

## Source catalogue

The unchanged paired inputs are `house-plan/_base-floorplans/floor3_plan.svg` and `floor3_trace_check.jpg`. The SVG cites EFTA00000774 / sheet A-104; its viewBox is 1860 × 2398, and the trace-check JPEG is 1344 × 2400. Explicit SVG labels give **P, Q, R, S, T, U, V**.

There are **25 physical outlines**: P and R each occur twice, the other five designations once, and sixteen outlines have no alphabetical label. The logical groups remain `F3-P` and `F3-R`; internal components are `F3-P-01/02` and `F3-R-01/02`. These suffixes are project identifiers, not original EFTA signs. Disconnected areas stay disconnected; no connecting floor area is invented.

Three unlabelled outlines have explicit SVG descriptions: back stair, elevator and stair. The other thirteen remain unknown spatial classifications, without invented functions or assumptions about occupied floor coverage. The legacy JSON associates a carpet note with the central outline, whereas the SVG also mentions carpet annotations in front rooms. Both source observations are retained for interpretation; no surface appearance or texture is assigned from this ambiguity.

## Editor background replacement (2026-12-08)

The editor displays the native EFTA00025132 scan from the local
`docs/_other-floorplans/F3--EFTA00025132.pdf`, rotated 90 degrees clockwise and
registered to the existing 1344 x 2400 trace rectangle. The original SVG, trace,
extraction registration and authored data remain unchanged. The display fit is
provisional because local scan distortions remain. Its source/frame hashes,
landmark initialization and reviewed output-to-input homography are recorded in
`house-plan/_spatial-reference/floor3-editor-reference.json`; replay with
`.venv\Scripts\python tools\prepare_floor3_reference.py`. This follows
[decision 0019](decisions/0019-editor-background-coordinate-frame.md).

## Independent registration

`house-plan/_spatial-reference/floor3-registration.json` records source hashes, authored line-measurement windows, twelve controls from Q/T/V corners and six held-out checks covering both P/R components, U and the central outline. Cyan-overlay measurements align the existing hand trace; they do not independently locate architectural boundaries.

The positive axis-aligned fit is:

```text
source_x = 1.2004407211689503 * svg_x - 186.56008281089828
source_y = 1.2001103465669525 * svg_y - 310.19226735549887
```

Control RMS residual is **0.4477 px**; held-out RMS is **1.0560 px**, maximum **1.7231 px at U**. P-01's check is **1.4423 px**. Review those corners specifically. The approximately one-pixel line-center uncertainty and larger source hand-tracing errors remain. The preceding floors' raster transforms were not copied. Native images retain their pixels and orientation.

Labelled SVG components are matched separately to the existing legacy geometry's estimated XY frame, including distinct matches for repeated labels. The SVG-to-feet adapter is reconciled to within 0.02 ft before applying the existing metric convention; this is consistency with the old trace, not a verified metric survey. Floor elevation, ceiling heights and verified dimensions remain null. The original architectural photograph has no established homography to this raster frame, so no aligned original-plan PNG is emitted.

## Assets and photographic evidence

The floor generates **32 extraction entities** (seven logical groups plus 25 physical spaces), each with trace PNG, binary mask, boundary SVG, context crop and metadata. Logical and physical contact sheets, a full-floor validation overlay, transparent recomposition and processing/index reports are under `house-plan/_room-extracts/floor3/`.

Owner-organized P–V photograph folders and the reported R identification-sign image **EFTA00000179-000** are reused. Sign evidence names logical group R; it does not select R-01 or R-02, place the camera or establish visible-space boundaries. Metadata and gallery text explicitly identify logical-group association scope and leave physical-component assignment unresolved. No photographic content is classified automatically.

## Review and preservation

Review both P and R components and their combined masks, all sixteen unlabelled outlines, U/P-01 alignment residuals, unregistered originals and uncertain floor/void coverage. Architectural details crossing boundaries remain available in context crops. Source conflicts and absent evidence do not justify inventing geometry, fixtures, room functions or texture appearance.

Before processing, checksums and modification times were recorded for all **214 existing floor-1/floor-2 output files**, both authored correction files, source pairs and photograph overrides. Floor-3 processing must preserve those files and retain all three processed floors in the aggregate catalogue. Floors 4–6 and cellar remain disabled pending their own registration and review.

Verification completed: **66 Python tests** passed, including three-floor preservation, disconnected logical groups, mask gaps and unassigned physical photo scope. The **12 Node index/walkthrough tests** and real Chromium review smoke passed. The latter checks F1/F2/F3 image/overlay correspondence, repeated P/R groups, editable physical components, R's owner-reported sign reference, direct links, rapid floor switching, gated floors and compact layout.

Actual validation checked **72 entities across three floors with zero errors**. All 214 prior output files, prior correction files, original SVG/JPEG source pairs and photograph overrides were preserved. Repeat `extract --room F3-R` reported **zero changed entity files**. The inspected contact sheet and overlay retain the original orientation and visibly separate P/R components; first/second-floor references remain intact. The local review entry is `http://127.0.0.1:8765/?floor=floor3`. The owner approved updating, committing and pushing this catalogue as release 2.3.0 before commencing floor 4.
