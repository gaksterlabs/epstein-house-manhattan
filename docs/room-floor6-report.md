# Sixth-floor extraction report

Date: 2026-12-01. Status: approved by the owner for source publication in release **2.5.0**. The owner authorized proceeding from floor 5 to floor 6 and then cellar, and subsequently requested updating the changelog, committing and pushing all three catalogues.

## Source and identities

Immutable inputs `house-plan/_base-floorplans/floor6_plan.svg` and `floor6_trace_check.jpg` cite EFTA00000777 / A-107. The SVG viewBox is 1860 × 2398 and native JPEG is 1344 × 2400. Two logical groups HH/II cover four labelled components; five additional outlines are unlabelled. HH is one irregular source region, including the east-side notch interpreted as a chimney in source notes. II has three disconnected components; internal `-01/02/03` suffixes do not replace its EFTA designation.

The unlabelled source entities are an elevator, two stair regions, **LIGHT COURT (OPEN TO BELOW)** and **TERRACE**. Their provisional classifications remain elevator shaft, vertical circulation, open-to-below and exterior respectively. Extraction masks preserve source evidence regions; they do not create occupied slabs, close the court, establish landing elevations or turn the terrace into an interior room. Source references to paving, parapet, mansard and an inferred five-foot setback do not establish materials, roof geometry or surveyed inter-floor alignment. II-01's “Laundry Room” / “NO WALL” handwriting remains an uncertain source observation; no partition or confirmed room function is inferred.

## Registration and assets

The independently fitted axis-aligned transform is `[1.1995236595391874,0,0,1.2000755054411625,-185.8564950480311,-310.13871508000193]`. Twelve controls span II-01, the court and one stair outline; eleven held-out checks cover HH and its notch, both remaining II components, elevator, stairs and terrace. Control RMS is **0.3174 px**; held-out RMS **0.6271 px**, maximum **1.2163 px at the terrace bottom-right corner**. II-03's check is 1.0130 px. These measure agreement with colored trace edges, with approximately one-pixel line-center uncertainty, not architectural survey accuracy.

Authored windows, source hashes and residuals are recorded in `floor6-registration.json`. Each labelled component is reconciled separately to the existing estimated legacy XY frame within 0.02 ft; the five-foot setback remains inferred. Z elevation, ceiling heights and verified dimensions remain null. Original-photo registration is unresolved. All original pixels and orientation are preserved.

There are **11 extraction entities**: two logical groups and nine physical spaces, with native trace/mask/context crops, original-command boundary SVGs, metadata, contact sheets, validation overlay and exact recomposition. Owner-organized HH/II photographs are reused, including owner-reported HH sign image **EFTA00000348-000**. Group association does not establish camera position/direction, physical-component assignment or all visible spaces. No bulk photographic analysis or source-image modification was performed.

## Validation and review

Editor background update, 2026-12-08: the review editor displays the native
1900 x 1425 image from EFTA00025136, rotated 90 degrees clockwise and registered
to the original 1344 x 2400 trace rectangle with one bicubic projective
resampling. Distributed architectural corners initialize a local-contrast fit;
the full plan and detailed overlays were visually checked, including HH's notch,
the light court, stairs, lift, II components and terrace. Registration remains
provisional and retains approximate source distortions. This display change
does not alter the original PDF, trace, SVG, metric transforms, room extraction,
saved annotations, authored boundaries or coverings. The original-photo
registration discussed above remains unresolved. Provenance and the replayable
matrix are in `house-plan/_spatial-reference/floor6-editor-reference.json`;
`tools/prepare_floor6_reference.py` rebuilds the included PNG from the local PDF.
Verification passed all 38 room pipeline tests and the Chromium editor test,
including F6's display/source paths, unchanged canvas and frame hash, and a
saved overlay reloaded from disposable annotation storage. F1, F2 and F5 display
checks also passed. The rebuild reproduced the reviewed PNG exactly, and the
original trace hash, dimensions, floor-scoped review basis and PDF hash remained
unchanged. The browser screenshot with boundaries and the saved overlay was
visually inspected; no owner annotation stores were written.

Review HH's notch, all three II components, handwritten annotations, the court/terrace classification and inferred setback. The SVG has no positive-area physical-space overlap. All **580 earlier floor-1–5 output files** retain their hashes and modification times; the five earlier correction files, fourteen SVG/JPEG sources and photo overrides are unchanged.

Final verification passed **71 Python tests**, **12 Node index/walkthrough tests** and real Chromium review checks across all seven floor catalogues. The new floor-6 test checks original source entities, all three II components and transparent gaps, HH sign association, separate court/terrace classifications, null elevations/ceilings and preservation of earlier outputs. Browser checks cover matching references, deep links, HH sign, void/terrace labels, repeated groups, restored approximate upper-floor bearings and compact layouts.

Combined validation checked **136 entities across seven floors with zero errors**. Architectural/source uncertainties remain warnings. Repeated `extract --room F6-II` changed **zero entity files**. The first repeat after the pipeline 1.2.1 processor update refreshed only the derived generation-fingerprint cache; all 61 other floor-6 artifacts remained unchanged. A subsequent repeat preserved hashes and modification times of all **62 floor-6 files**, confirming full idempotence. The physical contact sheet and desktop review were visually inspected. Cellar processing preserved the earlier architectural assets and authored reviews.

The local review entry is `http://127.0.0.1:8765/?floor=floor6`. The owner requested cellar next; its separate source conflict does not change floor-6 geometry. Source publication in release 2.5.0 does not resolve the architectural uncertainties above.
