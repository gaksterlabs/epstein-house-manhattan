# Second-floor extraction report

Status: approved by the owner for release **2.2.0** on **2026-12-01**, pipeline **1.1.0**, schema **1.0.0**. Extraction review approval does not promote uncertain architectural interpretations to verified geometry. No other-floor bulk extraction or photographic recognition is performed.

## Sources and entities

Preferred inputs are the unchanged `house-plan/_base-floorplans/floor2_plan.svg` and paired 1344 × 2400 trace-check JPEG. The SVG cites EFTA00000773 / sheet A-103 and has a 1860 × 2398 viewBox. Its labels provide **J, K, L, M, N, O**. Ten source boundaries yield six logical groups and ten physical-space extracts (six labelled components plus four unlabelled entities).

The unlabelled source descriptions are stair hall, back stair/landing, elevator and stair. Their classification is an uncertain source interpretation, not proof of occupied floor coverage, void shape or landing elevation. The SVG explains that O is the trace author's reading of a circled printed tag. Keep O unchanged and flag that uncertainty; do not reinterpret the raster label through OCR.

## Independent registration

`floor2-registration.json` records source hashes, eight control points from K/O trace corners and four held-out checks from M, N, J and the stair hall. Narrow authored windows select existing cyan overlay pixels; their mean coordinates define the measured trace-edge centers. This is alignment to the existing overlay, not automatic inference or verification of room architecture.

The positive axis-aligned least-squares fit is approximately:

```text
source_x = 1.199204814164443 * svg_x - 185.82045467476314
source_y = 1.2001315826557826 * svg_y - 310.8840421031987
```

Control-point RMS residual: **0.3695 px**. Held-out RMS: **0.4254 px**; maximum: **0.8074 px**. JPEG line-center uncertainty is approximately one pixel. Small residuals do not establish survey accuracy or remove the source hand-trace limitations. No first-floor raster transform was copied, and no source image is rotated, mirrored or resampled.

The labelled SVG boundaries reconcile with the existing geometry JSON's estimated XY feet frame to within 0.02 ft. The metric adapter retains that existing frame rather than introducing new building geometry. Dimensions remain unverified. Second-floor elevation stays **null**, because the older viewer's inferred level is not a measured elevation. The unregistered original architectural photograph does not produce an aligned `_plan.png`.

## Outputs and photographic evidence

`house-plan/_room-extracts/floor2/` contains per-entity trace PNG, binary mask, native-command boundary SVG, context crop and room metadata, plus logical/physical contact sheets, validation overlay, exact recomposition, index and processing report. Corresponding assets share native crop frames; context records its separate margin and offset.

The gallery reuses the existing owner folders J–O. J's owner-reported physical sign evidence, EFTA00000670-000, remains prominently distinct from appearance images. Room sign target, camera room, visible spaces and camera direction remain separate; no photo was localized automatically.

## Preservation and review

The first floor's trace/mask/context/SVG and contact-sheet/overlay pixels survive the basis migration unchanged. A floor-scoped baseline is then checked while extracting floor 2: first-floor file hashes/mtimes and authored corrections must remain unchanged. The aggregate catalogue retains both processed floors. Synthetic tests cover independent transforms, repeated cross-floor labels, negative/unknown elevations, stale/legacy correction handling, preserved histories and general review routes.

Verification: **65 Python tests** and **12 Node index/walkthrough tests** passed. Actual catalogue validation checked **40 entities across floors 1 and 2 with zero errors**. All **127 first-floor output files** retained their hashes/mtimes through second-floor processing; its post-migration authored correction file and all seven original SVG/JPEG pairs retained their hashes. A repeat `extract --room F2-J` reconciled floor 2 with **zero changed entity files**. Remaining warnings explicitly cover hand tracing, unresolved original-photo registration, nominal metric scale, unknown elevation, O's interpretation and unprocessed-floor gates.

The browser review now waits for the selected floor image before showing it with its matching boundary layer. This prevents previous-floor imagery appearing under new-floor boundaries during slow loads or rapid selections. Room previews likewise hide stale content while loading.

The real Chromium review smoke test passed both floors' source/overlay display, previews, editing controls, direct links, rapid floor changes, J's sign evidence, unregistered-floor gating and compact layout. Its inspected floor-2 screenshot is `.asset-work/browser-previews/rooms-floor2-desktop.png`.

Review J–O, all four unlabelled outlines, context needed for crossing architectural features, and O's designation warning. Check the full-floor overlay before any further floor is enabled. Room functions, internal doors/windows, solid-floor coverage and vertical geometry remain unresolved where the evidence does not establish them.

## Display background replacement, 2026-12-08

The editor now displays the native 1900 x 1425 embedded image from
EFTA00025133, rotated 90 degrees clockwise and registered with a homography
into the existing 1344 x 2400 trace rectangle. Distributed architectural
landmarks initialize local-contrast refinement; the full-floor blend was
visually reviewed at the outer walls, stair hall, lift and drawing room.
The fit remains provisional and does not establish survey accuracy.

`house-plan/_spatial-reference/floor2-editor-reference.json` records the PDF
and frame hashes, initialization points, replayable matrix and output hash.
`tools/prepare_floor2_reference.py` rebuilds from the unchanged local PDF.
Only F2's `editor_image` changes: extraction still uses the original trace/SVG;
geometry, transforms, room names, cameras, objects, boundaries and coverings
are preserved. This extends decision 0019 without changing its frame contract.
