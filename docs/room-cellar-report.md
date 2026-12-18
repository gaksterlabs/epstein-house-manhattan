# Cellar extraction report

> The marked Cellar sheet shows the house before the 1989-91 renovation. For the
> layout in the 2019 photographs, see the [Cellar layout review](cellar-layout-review.md)
> and the **2019 layout (reconstructed)** plan layer. The report below describes
> the historic boundary set, available under **FBI-marked historic plan**.

Date: 2026-12-01. Status: approved by the owner for source publication in release **2.5.0**. The owner explicitly requested cellar after floor 6, and subsequently requested updating the changelog, committing and pushing all three catalogues. Pipeline 1.2.1; metadata schema remains 1.0.0.

## Editor background replacement

An optional **Plan layer → Labelled historic plan (approx.)** displays the
owner-supplied “Basement Floor Plan” image. Its original author/date are unknown.
The complete image is preserved as `cellar_historic_source.png`; a single
projective resampling maps distributed landmarks into the current 1400 × 2450
trace frame. The courtyard and caption fall outside that frame and remain
accessible through **Full drawing**. This is a schematic comparison with visible
differences in room proportions, pantry/serving partitions and stairs; the
alignment remains provisional. The active layer displays that limitation.
Switching layers retains saved data and the current view. See
`house-plan/_spatial-reference/cellar-historic-reference.json` for landmark
correspondences, source/output hashes and the replayable matrix. Rebuild with
`.venv\Scripts\python tools\prepare_cellar_alternative.py`. The original trace
hash and floor-scoped basis remain unchanged.

The editor displays the native EFTA00025137 scan, rotated clockwise to match the
existing display and registered into the unchanged 1400 x 2450 trace rectangle.
The fit remains provisional, with local distortion around lower room edges and
lavatory junctions. Metric scale, street orientation, inter-floor alignment and
elevation remain unresolved. The original trace, SVG, authored boundaries,
corrections and saved annotation frames are preserved. See
`house-plan/_spatial-reference/cellar-editor-reference.json` for source/frame
hashes, landmark initialization and the reviewed homography. Rebuild from the
local replacement PDF with `.venv\Scripts\python tools\prepare_cellar_reference.py`.

Verification on 2026-12-09: all 38 room pipeline tests and the Chromium editor
workflow passed, including CELLAR's display/source paths, decoded 1400 x 2450
image, original annotation frame hash, saved overlay reload and floor switching.
The full-plan browser screenshot and blended architectural-landmark crops were
reviewed. Rebuilding reproduces the PNG bytes. The trace checksum remains
`7a8fab49f4bdae077e334132d8e56ac045dc180ec69811b5dac212e4ac15304b`;
the floor-scoped review basis remains
`940dd43d599bf1dcb2b0f6405070ea82ad6614d8147abb511125529cfccee426`.
All 967 existing asset/data files other than the edited floor configuration
retained their checksums, including authored records and generated manifests.
Tests used disposable annotation, covering and room-name storage.

## Sources and authority

The immutable `cellar_plan.svg` / `cellar_trace_check.jpg` pair in `house-plan/_base-floorplans/` cites **EFTA00001491**. The viewBox is 1860 × 2398; the trace is **1400 × 2450** native pixels. Its SVG states that perspective correction has already been applied and that dimensions/scale are unverified. The existing correction matrix and original-photo registration are unknown; no new correction or original-plan homography is invented.

The original is linked explicitly as `house-plan/Cellar/EFTA00001491-000.png`. The legacy basement JSON cites **EFTA00000771**, whose original is retained separately. Manual visual comparison suggests two photographs of the same annotated basement plan, with different viewpoints, perspectives and orientations; it does not verify equivalence of the legacy geometry or any image transform. Both originals' filenames, dimensions, checksums, observation and possible interpretation are recorded in `cellar-registration.json`. Source-reference reconciliation remains unresolved. The SVG supplies the extraction boundaries; the older model supplies neither replacement geometry nor metric calibration.

## Stable identities and photographs

Six logical groups **JJ, KK, LL, MM, NN, OO** cover nine labelled outlines. JJ has three disconnected components, NN two; one further region is unlabelled. Internal suffixes preserve source order without inventing new EFTA designations. All ten physical regions are retained, including the slightly sloped edges and irregular NN outline. Their classifications remain unknown; printed room descriptions are source observations, not confirmed historical/present-day functions or evidence of solid floor coverage.

The SVG explicitly leaves the green zone's code untranscribed. It remains **CELLAR-UNLABELLED-001**. Existing owner **PP** photo associations are retained with unresolved floorplan links; no CELLAR-PP geometry is invented and no PP images are silently reassigned to the green region. Existing shipping-room, corridor, unsure and other owner folders retain filenames, associations and evidence scope. Camera room/direction and visible-space identities are not inferred. No bulk photographic analysis or original-image modification occurred.

## Independent registration and nullable coordinates

The axis-aligned SVG-to-native-trace transform is `[1.3605159212780666,0,0,1.3597389622990157,-263.1210582899039,-416.2798952777505]`. Twelve controls span JJ-03, OO, NN-02, LL and the unlabelled region. Thirteen held-out checks span the remaining components and rear edges. Control RMS is **0.5919 px**; held-out RMS **0.7559 px**, maximum **1.0298 px at LL's top-right corner**. These measure colored trace alignment, not survey accuracy.

Authored narrow windows select cyan line segments; least-squares X-on-Y / Y-on-X fits intersect at corners, respecting the source's sloping edges. Windows, threshold, fitted slopes/intercepts and source hashes are recorded. No upper-floor transform was reused. Original pixels and orientation remain unchanged.

`source_to_floor`, `floor_to_building`, Z elevation, verified dimensions and ceilings remain **null**. Building orientation and rear bearing are also null for this unaligned source. The review legend and contact sheets state that building alignment/bearings are unresolved. The SVG's street-end interpretation does not establish a verified geographic bearing. Pixel-registered geometry remains reviewable/editable without metric calibration. No aligned original-plan PNG is produced.

## Assets, validation and review

There are **16 extraction entities**: six logical groups and ten physical spaces, each with native trace crop, binary mask, native-command SVG boundary, context and metadata. Logical/physical contact sheets, validation overlay, exact recomposition and reports are under `house-plan/_room-extracts/cellar/`. The SVG has no positive-area physical-space overlap.

All earlier image, geometry, metadata and review artifacts across floors 1–6 remain unchanged. Of the **642 earlier output files**, **641** retain their original checksums and modification times. The sole exception is floor 6's derived `generation-state.json` cache: a selected-floor repeat refreshed processor fingerprints after the pipeline 1.2.1 code change, with zero changed entity files. Its before/after hashes are recorded locally in `.asset-work/floor6-cache-refresh.json`. All six earlier correction files, fourteen SVG/JPEG inputs, photo overrides and both original cellar photographs retain their checksums. Review the repeated groups, all source descriptions, unlabelled green region, PP's unresolved association and the unresolved source-reference/metric relationship.

Final verification passed **71 Python tests**, **12 Node index/walkthrough tests** and real Chromium review checks. The cellar test checks all sixteen entities, native dimensions, JJ/NN component counts, null metric/building transforms, null elevation/orientation/bearing, the retained unlabelled region and an unmapped owner PP association with unresolved camera location. Browser checks cover all seven floors, source-image alignment, repeated masks, PP preservation, original EFTA00001491 linkage, unresolved-bearing legend, deep links, rapid switching and compact layout.

Combined validation checked **136 entities across seven floors with zero errors**. W/X's existing source conflict, provisional architectural interpretations and cellar calibration/source-reference uncertainty remain warnings. Repeated `extract --room CELLAR-JJ` changed **zero entity files** and preserved all **87 cellar output files**, including modification times. Contact sheets, original photographs and desktop review were visually inspected. The allowlisted reproducible checkout now contains 135 support/retained files; generated derivatives and original EFTA downloads remain excluded from source publication.

Open `http://127.0.0.1:8765/?floor=cellar`. The cellar and floors 5-6 are included in release 2.5.0. All seven floor catalogues are now pixel-registered; this does not establish building-wide metric or vertical registration.
