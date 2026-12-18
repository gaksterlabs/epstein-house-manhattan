# Room extraction and evidence catalogue

Project release **2.5.0**, with pipeline **1.2.1** and unchanged metadata schema **1.0.0**. All seven floor catalogues are released, including floors 5-6 and cellar in 2.5.0, and have independently registered SVG/native-trace frames. Cellar metric/building alignment and the source-reference relationship remain unresolved. [Discovery](room-extraction-discovery.md), [decision 0004](decisions/0004-room-spatial-reference.md), [decision 0005](decisions/0005-floor-scoped-review-and-registration.md) and [decision 0006](decisions/0006-source-overlap-observations.md) document architecture and uncertainty.

## Install and run on Windows

Python 3.12 is the tested environment. Install the shared Pillow and the pinned Shapely, svgpathtools, jsonschema and NumPy dependencies:

```cmd
uv pip install --python .venv\Scripts\python.exe -r requirements-rooms.txt
.venv\Scripts\python tools\rooms.py extract --floor floor1
.venv\Scripts\python tools\rooms.py extract --floor floor2
.venv\Scripts\python tools\rooms.py extract --floor floor3
.venv\Scripts\python tools\rooms.py extract --floor floor4
.venv\Scripts\python tools\rooms.py extract --floor floor5
.venv\Scripts\python tools\rooms.py extract --floor floor6
.venv\Scripts\python tools\rooms.py extract --floor cellar
.venv\Scripts\python tools\rooms.py extract --room F1-F
.venv\Scripts\python tools\rooms.py extract --all
.venv\Scripts\python tools\rooms.py validate --all
.venv\Scripts\python tools\rooms.py contact-sheet --floor floor1
.venv\Scripts\python tools\rooms.py review --port 8765
```

Without uv, use `.venv\Scripts\python -m pip install -r requirements-rooms.txt` in an environment containing pip. Processing needs no network after installation. `--root` precedes the subcommand when targeting an isolated checkout. `--context-margin 32` changes extraction context. `--all` processes enabled floors only and records the per-floor gates; explicitly requesting any disabled floor returns an error. Room selection reconciles the whole parent floor so physical components, logical unions, indexes and contact sheets cannot disagree; unchanged entity assets are skipped using fingerprints and file hashes. Selected-floor runs preserve other processed floors' outputs and retain all completed floors in the aggregate manifest/report. Structured events go to stdout; validation/errors return nonzero on failures.

## Inputs and outputs

- `house-plan/_base-floorplans/`: existing immutable SVG/JPEG inputs. SVG letters are read only from the labels layer; no OCR or raster label reinterpretation. Closed top-level shapes in the spaces layer drive masks. Stair-tread decoration and title-block labels are excluded. Nested transforms, curves, holes and disconnected masks are supported; rounded rectangles or crossing subpaths require explicit paths/corrections instead of silent repair.
- `house-plan/_spatial-reference/`: authored building/floor configuration, stable space bindings and each enabled floor's independent registration measurements/checks. See [coordinate conventions](../house-plan/_spatial-reference/coordinate-system.md).
- `house-plan/_room-corrections/{floor}.json`: persistent authored boundary/review decisions, independent of generated outputs.
- `house-plan/_room-evidence/`: authored feature annotations, scan registrations and photograph overrides. Nothing writes into original photographs or SVGs.
- `house-plan/_room-extracts/`: ignored, reproducible outputs: inventory manifest, photograph catalogue, processing/validation reports; per-floor indexes, contact sheets, exact recomposition and full validation overlay; per-entity metadata and transparent trace crop, binary mask, original-command boundary SVG and rectangular context PNG.

Each crop uses the same native-pixel bounding box except context, which documents its separate margin and offset. Only presentation contact-sheet thumbnails are resampled. No source is rotated or mirrored. First-floor original-photo registration remains unresolved, so no misleading aligned `_plan.png` is emitted. Boundary SVG is an isolated boundary, not a fabricated drawing of missing doors/windows. Existing architectural annotations inside the mask survive; features crossing it must be inspected in context.

The current pilot produces nine logical groups A–I, nine labelled physical components and six unlabelled entities (hallway, elevator, stair, entry hall/steps and two uncertain spaces). These source descriptions remain uncertain classifications; they do not assert inhabitable floor slabs. Room function, historical names, verified dimensions, ceilings, camera estimates and undocumented features remain null/empty.

The approved [second-floor continuation](room-floor2-report.md) adds six logical groups J–O and ten physical spaces. O retains its uncertain SVG interpretation; four unlabelled stair/elevator entities remain distinct. Floor 2's existing estimated XY model frame is reused, while Z elevation remains unresolved.

The approved [third-floor catalogue](room-floor3-report.md) adds seven logical groups P–V and 25 physical spaces, including repeated P/R components and sixteen unlabelled entities. Its gallery and optional `photograph_scope` metadata make logical-group association explicit; physical-component assignment remains unresolved. Earlier schema-1.0 records without this optional field remain valid.

The approved [fourth-floor catalogue](room-floor4-report.md) adds four logical groups W–Z and twelve physical spaces, with repeated X/Z components and six unlabelled outlines. The stair-hall extraction region contains an open-to-below annotation; its mask does not establish solid floor coverage. W's uncertain reading, handwritten function and inferred front setback remain traceable. Existing W-to-X filename evidence retains logical associations without a camera pose. The W/X-02 source overlap remains an explicit unresolved conflict: binding observations pin the exact source intersection; changed or unobserved intersections are still errors. See [decision 0006](decisions/0006-source-overlap-observations.md).

The [fifth-floor catalogue](room-floor5-report.md) adds AA–GG and fourteen physical regions. FF has three disconnected components; five outlines have no alphabetical label. The central radiating circle remains unresolved between stair and skylight. The handwritten utility description and inferred six-foot mansard setback do not establish room function, roof geometry or solid floor coverage. BB sign evidence remains at logical-group level.

The [sixth-floor catalogue](room-floor6-report.md) retains HH/II, all three II components, open-to-below court, exterior terrace and circulation. The [historic Cellar catalogue](room-cellar-report.md) retains JJ–OO, ten original physical regions and the unlabelled green zone. Cellar review opens on the [2019 reconstruction](cellar-layout-review.md) with its own 21 physical outlines. Both use the original native-image frame. Source-to-floor and building transforms, elevation, orientation and bearings remain unresolved. PP folder associations stay unresolved against the SVG.

## Review workflow

The [visual camera/furnishing editor](room-annotation-editor.md) adds persistent photo curation beside the reference plan. SQLite stores these owner annotations independently of source room corrections and generated extracts; [decision 0008](decisions/0008-sqlite-review-annotations.md) defines the coordinate, persistence and provenance contract.

Pipeline **1.3.0** adds the [shared-space and connection catalogue](room-shared-spaces.md). It preserves room/evidence schema 1.0.0 with optional collection memberships and physical-space references, while keeping floor catch-alls and unplanned levels outside room geometry. Use **Photo collection** to browse Outside, Entryway, stair systems, inter-level connections, general floor references, Subcellar and Roof; **Source folder** retains the owner's original subgroups. [Decision 0007](decisions/0007-shared-photo-collections.md) documents the separation between connectivity and unresolved 3D geometry.

Start the loopback server, then open [127.0.0.1:8765](http://127.0.0.1:8765/). The interface offers floor/room selection, source/overlays, zoom/pan, trace/boundary/mask/context previews, approximate orientation, coordinates, uncertainty and owner-associated photo galleries. Unprocessed floors expose their inventory and gallery, without pretending their image transforms are resolved. Contrast/grayscale/brightness/inversion are temporary CSS viewing aids; the unfiltered original remains linked separately.

Use the [floor 2 direct link](http://127.0.0.1:8765/?floor=floor2), [floor 3 direct link](http://127.0.0.1:8765/?floor=floor3), [floor 4 direct link](http://127.0.0.1:8765/?floor=floor4), [floor 5 direct link](http://127.0.0.1:8765/?floor=floor5), [floor 6 direct link](http://127.0.0.1:8765/?floor=floor6) or [cellar direct link](http://127.0.0.1:8765/?floor=cellar) to open their reviews. Correction and regeneration routes support any explicitly registered, enabled floor; other floors remain blocked.

Click a blue plan region to select its **physical space** in the Room/space dropdown and refresh the highlight, preview and gallery. Dragging pans the plan without changing selection. Regions are also keyboard-focusable: Enter or Space selects the focused region. Keep Boundaries enabled to use these plan shortcuts.

Choose a **physical space**, open the review panel, and drag existing vertices or edit Polygon/MultiPolygon GeoJSON to add/remove vertices, holes or components. Record reviewer, note and status, then save. Regenerate explicitly to refresh all dependent unions and artifacts. Logical unions are never independently edited. A changed boundary requested as verified is saved as manually corrected; verify it on a subsequent inspection. Source/configuration checksum mismatches reject stale corrections until explicitly reconciled. Earlier correction records are retained in history. Confidence remains independent of review status; reviewing a shape does not establish historical certainty.

`schemas/room.schema.json` validates spatial records. `schemas/evidence.schema.json` defines photographs, features, scan registrations and texture surfaces. GeoJSON coordinates use the explicitly named project frame, not longitude/latitude. Schemas are versioned and deliberately extensible; geometry validity, identity consistency and source bounds are also checked in code.

## Correction basis migration

Pipeline 1.0 hashed the complete floors.json into each authored review. Pipeline 1.1 uses canonical floor-scoped checksums so a different floor's registration does not invalidate an unchanged review. The selected floor's frame, source SVG/JPEG, bindings and building frame still participate. Unknown or stale checksums are never accepted automatically.

For legacy authored corrections, migrate **before editing floors.json**, then refresh that floor's metadata:

```cmd
.venv\Scripts\python tools\rooms.py migrate-correction-basis --floor floor1
.venv\Scripts\python tools\rooms.py extract --floor floor1
```

The command requires the old source/configuration checksum and pinned bindings to match. It preserves geometry, reviewer, notes, review status and prior history, and records old/new bases plus the legacy floors checksum. It does not promote architectural confidence or verified status. The current project's first-floor corrections were empty; a zero-record migration audit documents this.

If other floors have already changed, `--legacy-floors path\to\exact-older-floors.json` can supply a byte-exact prior snapshot. Its checksum must match the legacy review, and the selected floor frame must still equal the current frame. A changed source, binding or local coordinate frame is rejected for explicit reconciliation. Fresh inputs already using the current scheme do not need migration.

## Existing photographs and sign authority

The import reuses `assets/efta-catalog.json`, including exact owner folder paths and annotated filenames. It does not move, rename, enhance or classify image content automatically. Source checksums are computed, with an ignored size/mtime hash cache for subsequent runs. Acquisition manifest page and URL provenance is reused where available; absent information stays null. Direct sign evidence from Addendum 02 is recorded as owner-reported, independently unreviewed: J/EFTA00000670-000, HH/EFTA00000348-000, BB/EFTA00000291-000, R/EFTA00000179-000.

Folder placement imports a `project_owner_confirmed` association with unknown classification confidence and unreviewed import status. This records who supplied the association; it does not claim an independent image review. Explicit filename room references are retained without interpreting camera location. A sign's target, camera-containing room and visible rooms are separate fields. Multiple candidate rooms, classifications, evidence observations, interpretations, temporal qualifiers and alternative associations remain possible. `Cellar/PP` has photographs but no PP label in the base SVG; its floorplan link is unresolved.

Add authored changes to `photograph-overrides.json`, keyed by original image ID. Overrides take precedence on every import; they cannot change filename, document ID, path or checksum. Associations are lists, so preserve both conflicting observations when appropriate. The generated report lists missing photos, unresolved floorplan links and images without a room association. Gallery gold borders distinguish owner-reported sign evidence; appearance images remain separately classified or unclassified. Per-photo annotations and association provenance are expandable.

### Reassigning a photograph to another room or floor

Open a photograph from its room gallery or Remaining photos, then expand
**Reassign room** below the image. The floor defaults to the photo's assigned
floor (or the current plan for unlocated references). Choose the destination
room by ID/name and click **Reassign room** (save/link icon). **Reassign & next**
saves and advances through the original photo queue. Change **Floor** to move
between levels. Unlettered spaces are available; components of a lettered room
share their logical room destination. Floors need an extracted room or drawn
space before they can receive photographs.

The move replaces previous room and collection associations. Galleries, shared
collection membership and remaining-photo counts update immediately without
refreshing or discarding camera/object drafts. Original filenames, paths, sign
evidence, observations, saved cameras and object links remain unchanged.
**Undo room reassignment** restores the preceding assignment, including earlier
manual overrides and collection membership; undo history survives server restarts.
If another tab saves first, use **Reload saved assignment** and retry. Reload
retains your destination choice.

Assignments and their revision/undo history are authored in
`house-plan/_room-evidence/photograph-overrides.json`. They take effect in the
editor immediately and are also applied during the next extraction. Regenerate
affected floors when updating exported room JSON/reports/contact sheets.
The optional review-server `--photo-overrides-file PATH` isolates this file for
testing; the CLI extraction command continues to use the project's normal file.

For tentative or more detailed associations, manually edit
`house-plan/_room-evidence/photograph-overrides.json`, using the image ID without
`.png` as the key. Set `candidate_floor` (for example `F4`), `candidate_rooms`
and `associations` (for example `F4-Y`). Include the association's source,
rationale, method, confidence and review status. Use `possible` / `unreviewed`
for a tentative identification. Set `collection_memberships` to `[]` when
replacing an imported general-floor collection with a room association.
Source paths and original folders stay intact; camera placements are separate.

For example, EFTA00001359-000 and EFTA00001360-000 have tentative owner-supplied
F4-Y overrides while retaining their original `5th/5th-somewhere` source paths.
To refresh exported floor catalogues for those manual overrides:

```cmd
.venv\Scripts\python tools\rooms.py extract --floor floor4
.venv\Scripts\python tools\rooms.py extract --floor floor5
```

## Independent features and annotated scans

Add feature records to `_room-evidence/features.json`. Each includes stable ID, source references, floor/space IDs, floor-local geometry, interpretation method, confidence, review status, alternative interpretations, temporal qualifier and notes. Door existence, width, hinge, swing, type and presence in the photographed period can independently be null. Feature records do not alter source geometry or require re-extracting room images. No doorway/window recognition or historic reconstruction was attempted. UI drawing of architectural features and camera cones is deferred; independent JSON data is supported now.

Run `.venv\Scripts\python tools\rooms.py annotations-validate` to validate these independent records without running extraction. Use `space_ids` for physical components and optional `room_ids` for logical groups.

When owner scans arrive, preserve the original scan and select corresponding architectural control points. Example points file (floor-local coordinates use the configured units):

```json
[
  {"scan_px":[100,200],"floor_local":[0,0],"landmark":"front-left corner","confidence":"possible"},
  {"scan_px":[900,200],"floor_local":[15.24,0],"landmark":"front-right corner","confidence":"possible"},
  {"scan_px":[100,1700],"floor_local":[0,28.194],"landmark":"rear-left corner","confidence":"possible"}
]
```

```cmd
.venv\Scripts\python tools\register_plan_scan.py "path\to\scan.png" --scan-id owner-floor1-r1 --floor floor1 --points "path\to\points.json" --kind affine
```

Affine fitting needs at least three noncollinear pairs; homography needs four and supports perspective. Extra points expose residual errors; minimal exact fits do not validate the chosen landmarks. The tool stores an unchanged original copy under ignored `_annotation-scans/originals/` and versionable registration metadata with scan hash, dimensions, matrix, control points and pixel/floor residuals. It refuses conflicting evidence IDs or overwritten registrations; revisions get new IDs. It does not resample or enhance evidence. Nonuniform distortion requires a separately reviewed future warp. Manual scan point-picking UI and scan-derived annotation interpretation are deferred.

Future photo matching can store building camera position/yaw separately from geographic bearing, pitch, roll, field of view, uncertainty, visible wall IDs and landmarks. Future surface records separate verified/inferred geometry and documented/inferred/unknown appearance, with UVs, homographies, camera projections, occlusion masks, blends, coverage and photograph provenance. Empty fields represent unknown information, not a speculative 3D reconstruction.

## Validation and unresolved issues

```cmd
.venv\Scripts\python -m unittest discover -s tests -p "test_rooms.py"
node tests\rooms-browser-smoke.cjs
.venv\Scripts\python tools\rooms.py validate --all
```

Tests use synthetic sources for shapes, curves, holes, disconnected/repeated components, unlabelled IDs, affine/SVG frames, native masks and transparency, exact crop repositioning, schemas, manual correction history/staleness, photo overrides, sign/camera separation and review HTTP persistence. Browser smoke checks the actual review UI and writes ignored desktop/compact previews.

Human review must resolve provisional SVG→trace alignment, room B's approximate curve/bay, uncertain boundaries and classifications, context needed for crossing architectural annotations, original-photo homography, nominal metric scale and absent vertical dimensions. The cellar SVG cites EFTA00001491 while the older model cites EFTA00000771; their relationship is unresolved. SVG compass descriptions use assumed north while the project bearing is now approximate NE; no old source compass is rewritten. Floor-specific image registrations and source bindings must be established before enabling other floors. No source photographs have been localized, no missing architecture invented, and no bulk extraction or photographic analysis is authorized by this pilot.

Generated assets stay local and outside the publication staging allowlist. Release 2.1.0 staging includes the pilot tools, schemas, authored configuration/correction inputs and fourteen paired base SVG/JPEG sources needed to rebuild it; downloaded EFTA files, generated room assets, unrelated authoring documents and archives remain excluded. The owner approved committing and pushing this release after reviewing the pilot. Review each additional floor's contact sheet and overlay before proceeding to the next floor.

See the [additional-floor continuation plan](room-continuation-plan.md) for sequencing and acceptance criteria.

The [third-floor report](room-floor3-report.md) documents repeated P/R components and sixteen unlabelled outlines. Photograph association scope remains the logical room group; the optional `photograph_scope` field records that no specific physical component has been assigned. The review gallery states this scope for both group and component selections.
