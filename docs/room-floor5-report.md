# Fifth-floor extraction report

Date: 2026-12-01. Status: approved by the owner for source publication in release **2.5.0**. Initially extracted with pipeline 1.2.0; released with pipeline 1.2.1 and metadata schema 1.0.0. Extraction quality does not verify uncertain architectural interpretations.

## Source catalogue and identities

The immutable SVG/JPEG pair is `house-plan/_base-floorplans/floor5_plan.svg` and `floor5_trace_check.jpg`, citing **EFTA00000776 / A-106**. The SVG viewBox is 1860 × 2398; the JPEG is 1344 × 2400 native pixels. Seven logical designations **AA, BB, CC, DD, EE, FF, GG** cover nine labelled physical outlines; five additional outlines are unlabelled. All fourteen physical regions remain distinct.

FF has three disconnected components. `F5-FF-01` is the front large rectangle, `-02` the smaller middle-left outline, and `-03` the narrow middle-right outline, following source order. These are internal project component suffixes, not EFTA room labels. Their logical union retains transparent gaps and does not connect them across GG or unlabelled regions. Legacy BB notes describe three marks and smaller rooms inside that outline; no extra boundaries are supplied by the SVG spaces layer, so BB remains one source component.

The five unlabelled regions are an elevator, an undescribed black-boxed region, the handwritten “Utility Room” outline, the central outline and a stair outline. The central circular figure (`cx=545, cy=1238.4, rx=130, ry=130`) has radiating lines; the source explicitly cannot distinguish **stair from skylight**. Keep its classification and floor/void coverage unknown. The full extraction mask is a source region, not proof of a slab, stair geometry or skylight opening. “Utility Room” and FF's “to be lined” notes are source interpretations, not confirmed function or surface appearance.

## Independent registration

`house-plan/_spatial-reference/floor5-registration.json` pins both source hashes and records authored cyan-line windows, twelve controls spanning CC, FF-01 and the stair outline, and thirteen held-out checks spanning the remaining labelled/unlabelled regions and rear notches. No earlier raster transform was copied.

```text
source_x = 1.2000272022890484 * svg_x - 185.97680329690286
source_y = 1.1998371830226324 * svg_y - 310.0968540427334
```

Control RMS is **0.2271 px**; held-out RMS is **0.6084 px**, maximum **1.0474 px at AA's rear notch**. GG's check is **1.0130 px**. These describe agreement with existing trace edges, with approximately one-pixel line-center uncertainty and greater architectural tracing uncertainty. Original pixels and orientation are retained.

Each labelled component is separately reconciled against the existing estimated legacy XY frame within 0.02 ft, including distinct matches for all three FF outlines. The approximately **six-foot mansard setback** and dormer relationship remain inferred source interpretations. The adapter does not verify inter-floor alignment or roof geometry. Z elevation, ceiling heights and verified dimensions remain null. Original architectural-photo registration is unresolved, so no aligned original-plan PNG is emitted.

## Assets and photographs

The floor produces **21 extraction entities**: seven logical groups and fourteen physical spaces. Each has native trace crop, binary mask, original-command SVG boundary, context crop and metadata. Logical/physical contact sheets, validation overlay, exact recomposition and reports are under `house-plan/_room-extracts/floor5/`.

Existing owner-organized AA–GG photographs are reused, including the owner-reported BB sign image **EFTA00000291-000**. The sign identifies the logical designation; it does not assign a physical component, camera position/direction or all visible spaces. The gallery distinguishes the sign reference from appearance images and retains original filenames, provenance and review status. No bulk photographic analysis or source-image modification was performed.

## Validation and owner review

Review all three FF components and their combined mask, double-letter labels, BB's internal marks, the five unlabelled regions, AA/GG check residuals, the unresolved circular figure, handwritten interpretations and inferred setback. The original SVG has no positive-area physical-space overlaps; no overlap exemption is needed for this floor. Boundary-crossing details remain in context crops and the unregistered original.

The preservation baseline covers **468 existing output files across floors 1–4**, four correction files, fourteen SVG/JPEG inputs and photo overrides. All retain their original checksums; existing output modification times are also unchanged. The approved floor-4 release 2.4.0 was committed as `9668541d2f714be306bcb0d88b8f8277a9932960` and verified on `origin/main` before this continuation.

Verification completed: **69 Python tests**, **12 Node index/walkthrough tests** and the Chromium review smoke passed. The new synthetic test checks all three FF components, transparent gaps, intact double-letter labels, BB sign association scope, unknown circular-figure classification, null elevation/function and earlier-floor preservation. Browser checks retain all previous-floor assertions and add floor-5 groups/components, editable FF-03, BB sign provenance, unresolved camera assignment, circular-figure/setback warnings, direct links, rapid switching and compact layout.

Actual validation checked **109 entities across five floors with zero errors**. Architectural uncertainties remain warnings, including the existing floor-4 source conflict. Actual FF mask samples confirm all three component interiors and transparency both between components and across GG. Repeated `extract --room F5-FF` reported **zero changed entity files**, preserving hashes and modification times of all **112 floor-5 output files**. The physical contact sheet and desktop review screenshot were visually inspected; the live server exposes all five processed floors. The aggregate manifest retains them all, with floor 6 and cellar still gated.

Open `http://127.0.0.1:8765/?floor=floor5` after starting `.venv\Scripts\python tools\rooms.py review --port 8765`. The owner subsequently authorized floor 6 and then cellar; their separate reports record that work. The owner approved updating the changelog, committing and pushing all three catalogues as release 2.5.0 on 2026-12-01.
