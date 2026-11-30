# Room extraction and evidence pilot

Project release **2.1.0**; pipeline/schema version remains **1.0.0**. The first-floor main level is the pilot; remaining floor extraction is deliberately gated. [Discovery and revised plan](room-extraction-discovery.md) and [decision 0004](decisions/0004-room-spatial-reference.md) document architecture and source conflicts.

## Install and run on Windows

Python 3.12 is the tested environment. Install the shared Pillow and the pinned Shapely, svgpathtools, jsonschema and NumPy dependencies:

```cmd
uv pip install --python .venv\Scripts\python.exe -r requirements-rooms.txt
.venv\Scripts\python tools\rooms.py extract --floor floor1
.venv\Scripts\python tools\rooms.py extract --room F1-F
.venv\Scripts\python tools\rooms.py extract --all
.venv\Scripts\python tools\rooms.py validate --all
.venv\Scripts\python tools\rooms.py contact-sheet --floor floor1
.venv\Scripts\python tools\rooms.py review --port 8765
```

Without uv, use `.venv\Scripts\python -m pip install -r requirements-rooms.txt` in an environment containing pip. Processing needs no network after installation. `--root` precedes the subcommand when targeting an isolated checkout. `--context-margin 32` changes extraction context. `--all` processes enabled floors only and records the pending-review gate; explicitly requesting floor2 or another unenabled floor returns an error. Room selection reconciles the whole parent floor so physical components, logical unions, indexes and contact sheets cannot disagree; unchanged entity assets are skipped using fingerprints and file hashes. Structured events go to stdout; validation/errors return nonzero on failures.

## Inputs and outputs

- `house-plan/_base-floorplans/`: existing immutable SVG/JPEG inputs. SVG letters are read only from the labels layer; no OCR or raster label reinterpretation. Closed top-level shapes in the spaces layer drive masks. Stair-tread decoration and title-block labels are excluded. Nested transforms, curves, holes and disconnected masks are supported; rounded rectangles or crossing subpaths require explicit paths/corrections instead of silent repair.
- `house-plan/_spatial-reference/`: authored building/floor configuration and stable first-floor space bindings. See [coordinate conventions](../house-plan/_spatial-reference/coordinate-system.md).
- `house-plan/_room-corrections/floor1.json`: persistent authored boundary/review decisions, independent of generated outputs.
- `house-plan/_room-evidence/`: authored feature annotations, scan registrations and photograph overrides. Nothing writes into original photographs or SVGs.
- `house-plan/_room-extracts/`: ignored, reproducible outputs: inventory manifest, photograph catalogue, processing/validation reports; per-floor indexes, contact sheets, exact recomposition and full validation overlay; per-entity metadata and transparent trace crop, binary mask, original-command boundary SVG and rectangular context PNG.

Each crop uses the same native-pixel bounding box except context, which documents its separate margin and offset. Only presentation contact-sheet thumbnails are resampled. No source is rotated or mirrored. First-floor original-photo registration remains unresolved, so no misleading aligned `_plan.png` is emitted. Boundary SVG is an isolated boundary, not a fabricated drawing of missing doors/windows. Existing architectural annotations inside the mask survive; features crossing it must be inspected in context.

The current pilot produces nine logical groups A–I, nine labelled physical components and six unlabelled entities (hallway, elevator, stair, entry hall/steps and two uncertain spaces). These source descriptions remain uncertain classifications; they do not assert inhabitable floor slabs. Room function, historical names, verified dimensions, ceilings, camera estimates and undocumented features remain null/empty.

## Review workflow

Start the loopback server, then open [127.0.0.1:8765](http://127.0.0.1:8765/). The interface offers floor/room selection, source/overlays, zoom/pan, trace/boundary/mask/context previews, approximate orientation, coordinates, uncertainty and owner-associated photo galleries. Unprocessed floors expose their inventory and gallery, without pretending their image transforms are resolved. Contrast/grayscale/brightness/inversion are temporary CSS viewing aids; the unfiltered original remains linked separately.

Choose a **physical space**, open the review panel, and drag existing vertices or edit Polygon/MultiPolygon GeoJSON to add/remove vertices, holes or components. Record reviewer, note and status, then save. Regenerate explicitly to refresh all dependent unions and artifacts. Logical unions are never independently edited. A changed boundary requested as verified is saved as manually corrected; verify it on a subsequent inspection. Source/configuration checksum mismatches reject stale corrections until explicitly reconciled. Earlier correction records are retained in history. Confidence remains independent of review status; reviewing a shape does not establish historical certainty.

`schemas/room.schema.json` validates spatial records. `schemas/evidence.schema.json` defines photographs, features, scan registrations and texture surfaces. GeoJSON coordinates use the explicitly named project frame, not longitude/latitude. Schemas are versioned and deliberately extensible; geometry validity, identity consistency and source bounds are also checked in code.

## Existing photographs and sign authority

The import reuses `assets/efta-catalog.json`, including exact owner folder paths and annotated filenames. It does not move, rename, enhance or classify image content automatically. Source checksums are computed, with an ignored size/mtime hash cache for subsequent runs. Acquisition manifest page and URL provenance is reused where available; absent information stays null. Direct sign evidence from Addendum 02 is recorded as owner-reported, independently unreviewed: J/EFTA00000670-000, HH/EFTA00000348-000, BB/EFTA00000291-000, R/EFTA00000179-000.

Folder placement imports a `project_owner_confirmed` association with unknown classification confidence and unreviewed import status. This records who supplied the association; it does not claim an independent image review. Explicit filename room references are retained without interpreting camera location. A sign's target, camera-containing room and visible rooms are separate fields. Multiple candidate rooms, classifications, evidence observations, interpretations, temporal qualifiers and alternative associations remain possible. `Cellar/PP` has photographs but no PP label in the base SVG; its floorplan link is unresolved.

Add authored changes to `photograph-overrides.json`, keyed by original image ID. Overrides take precedence on every import; they cannot change filename, document ID, path or checksum. Associations are lists, so preserve both conflicting observations when appropriate. The generated report lists missing photos, unresolved floorplan links and images without a room association. Gallery gold borders distinguish owner-reported sign evidence; appearance images remain separately classified or unclassified. Per-photo annotations and association provenance are expandable.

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
