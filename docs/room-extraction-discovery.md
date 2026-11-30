# Room extraction discovery and pilot plan

Date: 2026-11-30. Scope: first-floor pilot only. Existing working-tree changes predate this work and are preserved.

## Sources and existing architecture

The project is a static HTML/Three.js viewer with Python asset tools and unittest/Node tests. There is no room extraction service. `house-plan/9E71_all_floors_geometry.json` is the existing hand-traced model in feet. Its front-left property/building-line intersection, +X across the building and +Y rearwards, already matches the proposed horizontal origin. Its descriptions of east/north are approximate, not surveyed bearings. The viewer converts plan Y to rendering -Z and uses vertical elevations in feet, with first-floor main level at 9.5 ft and the lowered entrance at 4.4 ft.

`house-plan/_base-floorplans/` contains cellar and floors 1–6: seven trace-check JPEGs, seven SVGs and seven schematic PNGs. Floors 1–6 JPEGs are 1344 × 2400; cellar is 1400 × 2450. All SVG viewBoxes are 1860 × 2398. Schematics have independent dimensions and must not be treated as registered source photographs. `1st/floor1_slice` is an extensionless Photoshop document, not a mask specification. It is left untouched.

The older model uses EFTA00000771 (older basement design, stored as Cellar), EFTA00000772 (first floor), through EFTA00000777 (sixth). **The base cellar SVG instead cites EFTA00001491-000**, a material source conflict. Do not equate these drawings or merge cellar/basement storeys without review. Raw/upright photo derivatives and PDFs live in the existing floor folders. Three additional architectural PDFs are in `_Other-floorplans`. Existing floor-specific SVG/JPEG copies also exist outside the base directory. No source files are modified or silently replaced.

## Geometry and registration

First-floor SVG `g#spaces` has 15 closed paths: nine lettered zones, an unlettered hallway, entry hall, elevator, stair and two uncertain small rooms. Letters in `g#labels` are separate text; paths have no room IDs. Pilot bindings associate A–I with path ordinals 9, 11, 14, 3, 2, 0, 1, 5, 6 (zero-based among paths), checked against existing JSON zones and SVG label positions. Addendum 01 expands the pilot to retain all six unlabelled entities and physical components as well as the nine logical room groups.

SVG coordinates are `u = 215 + 20*x_ft`, `v = 2178.4 - 20*y_ft`. Pilot trace-check coordinates are `x = 72 + 24*x_ft`, `y = 2304 - 24*y_ft`; equivalently SVG→trace is `[1.2, 0, 0, 1.2, -186, -310.08]`. Visible blue trace edges at F's right wall (~782 px), D's top (~948 px), C's top (~1471 px) and A's top (~1680 px) support this registration to about one raster pixel. This is a provisional registration of an existing hand trace, not a measured survey. The extraction overlay is the review artifact. Each other floor gets its own unresolved transform record; matching image sizes do not establish alignment.

The original EFTA photograph is 1152 × 769, with different orientation, crop and perspective. No documented homography registers it to the trace-check frame. Therefore `_plan.png` is omitted in the pilot; the original filename, checksum and dimensions are retained, and review provides an unregistered original reference. No reorientation or invented source image is substituted.

## Limits requiring review

- Search-zone letters are stable evidence labels, not necessarily single functional rooms.
- SVG walls are residual mass between traces. Doors and windows are explicitly not traced. Exact masks can clip annotations crossing boundaries; separate context crops retain surrounding evidence.
- Room B and its claimed window bay are approximate. The round shape is a sampled polyline, not an authenticated analytic circle; the source image shows features requiring human interpretation.
- Hall connections, unlabelled spaces and some upper-floor alignments remain unresolved.
- Horizontal scale derives from nominal 50 ft lot width / 92.5 ft depth and old hand tracing (about ±6 in at best); metric coordinates remain estimated. No floor-to-floor heights are established by the source sheets.
- Source integrity is recorded with SHA-256; original-plan registration and all other-floor image registrations remain unresolved.

## Implementation plan

1. Add versioned project/floor spatial configuration, affine transform helpers, explicit pilot room bindings and a coordinate decision record. Preserve the existing feet model and reconcile it with metres/Z-up in an adapter.
2. Build deterministic mask extraction from closed SVG paths, including curves, holes and disconnected components. Keep polygon corrections in a separate authored directory. Save common-frame transparent PNGs, boundary SVGs, metadata, contact sheet, recomposition and validation overlays, inventory and reports. Track checksums and skip unchanged outputs.
3. Add loopback review UI with floor inventory, zoom/pan, overlays, previews, coordinates, status and editable geometry. Reject stale or invalid corrections, retain originals and regenerate explicitly.
4. Validate synthetic cases and first-floor artifacts, inspect contact sheet/overlay and exercise review persistence. Document commands, schemas and unresolved issues. Stop for first-floor human review before enabling remaining floors.

## Addenda 01 and 02: revised source authority and scope

The addenda supersede conflicting assumptions in the original request. SVG text is authoritative for source labels; no OCR or raster reinterpretation is used. Raster trace-checks are the current visual source for untraced architectural details. Empty feature lists mean undocumented, never absent. Scanned owner annotations are anticipated as separate evidence with control-point registration and residual errors; their absence does not block extraction.

Logical rooms retain source labels (including double letters and repeats); physical spaces receive internal component suffixes. Unlabelled entities have internal UNLABELLED IDs and no invented source letter. A closed polygon alone cannot establish occupied floor area. Repeated labels occur on floor 3 (P, R), floor 4 (X, Z), floor 5 (FF), floor 6 (II), and cellar (JJ, NN). The cellar SVG draws each polygon twice for styling; exact duplicate geometry is one physical component, not an extra room. Physical entities and logical aggregates must both survive regeneration.

There are existing owner-organized photo folders A–I (D is `Stair-well-(D)`), J–O, P–V, W–Z, AA–GG, HH–II and cellar groupings. These are placement assertions, not independently verified camera positions. Preserve the original paths and filenames; import their associations without overwriting later manual decisions. `Cellar/PP` has no explicit PP label in the base SVG, so its floorplan association is unresolved. `somewhere`, `Not-sure`, `_Unknown`, corridors, stairs and exterior folders retain their original contextual classification and uncertainty. The four owner-reported sign examples are recorded as direct photographic identification **reported by the owner**, separately from independent image review. No bulk photographic recognition is performed.

The revised implementation adds a photo-association catalogue and per-room gallery, evidence/feature/scan/surface schemas, and independent authored annotation/correction inputs. Room-sign target, camera room and visible rooms remain separate nullable fields. Confidence, review status, observation, inference and temporal qualifiers remain independent. First-floor extraction proceeds without speculative door/window reconstruction; all other floor extractions remain gated.

The eleven existing `_room-by-room/*.docx` owner references were also inspected non-destructively for text and package structure. Their headings preserve the same floor/room organization (including PP in the cellar document and principal stairs D in Extras); their visible text has no explicit EFTA document identifiers. They contain embedded illustrations, whose individual EFTA associations have not been inferred from document order or image appearance. These original documents remain additional owner evidence, with embedded-image linkage explicitly unresolved. The geographic-location document includes a location reference, which is not treated as surveyed metric registration.

Generated extracts are ignored and rebuilt locally; configurations, corrections, schemas, code and documentation are versioned. The existing publication staging allowlist does not publish this pilot.
