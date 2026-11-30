# First-floor room pilot report

Date: 2026-11-30. Status: implementation complete for the first-floor pilot; **architectural/human review pending**. No remaining-floor extraction, bulk photographic analysis, commit, push or publication was performed. Existing working-tree changes were preserved.

## Delivered references

The pilot creates nine logical groups (`F1-A` through `F1-I`) and fifteen physical-space records, including six unlabelled entities. Each has transparent native-resolution trace PNG, binary mask, original-command boundary SVG, contextual crop and schema-versioned metadata. Logical and physical contact sheets, full-floor validation overlay, transparent recomposition and processing/validation reports are under `house-plan/_room-extracts/floor1/`. Generated assets are ignored and reproducible.

All masks recompose pixel-exactly into the parent JPEG coordinate frame. Validation reports no unexpected first-floor physical-space overlaps, missing/duplicate IDs, out-of-bounds polygons or missing corresponding pilot assets. This proves raster placement and consistency, not independently verified architecture. Room B remains an approximate source trace.

## SVG inventory (no other-floor raster extraction)

| Source | Physical spaces | Unlabelled | Explicit SVG labels (component count when repeated) |
| --- | ---: | ---: | --- |
| Cellar | 10 | 1 | JJ ×3, KK, LL, MM, NN ×2, OO |
| First | 15 | 6 | A, B, C, D, E, F, G, H, I |
| Second | 10 | 4 | J, K, L, M, N, O |
| Third | 25 | 16 | P ×2, Q, R ×2, S, T, U, V |
| Fourth | 12 | 6 | W, X ×2, Y, Z ×2 |
| Fifth | 14 | 5 | AA, BB, CC, DD, EE, FF ×3, GG |
| Sixth | 9 | 5 | HH, II ×3 |

Exact duplicate cellar polygons used for styling count once. Decorative stair treads are excluded. No alphabet is completed by inference, and no PP label is invented for the existing cellar photo folder.

## Photographic associations

The catalogue imports **1,505 PNG references** from existing owner-organized folders, with original names, SHA-256, acquisition page and URL provenance. No referenced image is missing locally. Of these, 349 have no room association; they retain their original context/folder and remain unclassified or contextually classified. Ten PP-folder references have an unresolved SVG-floorplan link. Three annotated corridor filenames retain their explicit room references. Four owner-reported sign examples remain distinct from independently reviewed evidence, camera location and visible-space assertions.

The first floor has 280 owner-associated references, including D's existing stairwell folder. Source photographs are unchanged. Author overrides, evidence observations and interpretations survive reimport independently of outputs.

## Verification

The synthetic Python suite covers rectangular/irregular/curved masks, holes, islands and disconnected components; SVG and pixel/metric/bearing transforms; common crop coordinates, native dimensions and transparency; logical groups, repeated/double letters and unlabelled IDs; schema validation, source preservation, idempotence and incremental output; persistent corrections, staleness and unregenerated review detection; overlap/duplicate/missing asset failures; photo overrides/sign separation; independent uncertain doorway records; affine/projective scan registration and non-destructive ingestion; local review persistence and cross-origin rejection.

Existing asset/contact-sheet Python tests and twelve Node index/walkthrough tests pass. A real hidden Chromium smoke test checks 24 first-floor entities, fifteen overlays, trace/SVG/mask/context previews, editing controls, zoom, enhancement toggle, owner photo gallery, sign evidence on an inventoried floor, and desktop/compact layouts. Screenshots are in `.asset-work/browser-previews/rooms-review-desktop.png` and `rooms-review-compact.png`. The headless test uses the existing repository's `--no-sandbox` browser-test convention because renderer startup is restricted in this execution environment; it never writes source assets or authored corrections.

Final verification: **59 Python tests passed** (22 room/spatial/evidence tests), **12 Node tests passed**, review browser smoke passed, and actual first-floor validation checked **24 entities with zero errors**. An unchanged repeat extraction reported **zero changed entity files**. Eleven warnings cover architectural uncertainty and the six unprocessed floors' unresolved registrations; they are not silently promoted to verified geometry.

## Open architectural/source issues

1. Review provisional SVG→trace alignment; the approximately one-pixel estimate is not a fitted survey residual. Metric scale derives from nominal legacy tracing and remains estimated.
2. Review B's circular outline/bay, other uncertain boundaries and unlabelled classifications. Closed polygons do not prove occupied floor slabs.
3. Resolve doors, windows and other details incrementally from poor-resolution drawings, photographs and future owner annotations. Lack of a discernible feature is not evidence of absence.
4. Establish an original-photo homography before generating aligned original-plan crops. The current original photo has different orientation, resolution and perspective, so `_plan.png` is intentionally absent.
5. Reconcile cellar SVG source EFTA00001491 with legacy basement source EFTA00000771, without conflating the drawings or inventing a separate storey relationship.
6. Review PP photographic association against cellar geometry. No source SVG label PP is present.
7. Establish each other floor's image/metric transform and stable bindings before enabling extraction; source dimensions alone are insufficient.
8. Camera positions/bearings, wall/feature catalogues, ceiling heights, temporal architectural changes and texture reconstruction remain unresolved. Schemas accommodate them without filling speculative values.
9. Existing owner DOCX references preserve room headings and embedded illustrations but no visible-text EFTA identifiers. Their embedded-image links remain unresolved; no new image associations were guessed from document order.

The review UI and independent annotation/scan-registration inputs are ready for incremental evidence. Full feature-drawing UI, scan control-point picking UI, camera cones and texture projection are deferred. Review the first-floor contact sheet and overlay before authorizing further-floor extraction.

Release note: the owner subsequently reviewed the pilot positively and authorized version 2.1.0, changelog updates, commit and push. This supersedes the implementation-stage no-publication statement above for the curated release inputs; downloaded imagery and generated outputs remain local. The [continuation plan](room-continuation-plan.md) documents each remaining floor without enabling bulk extraction.
