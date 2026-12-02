# Additional-floor continuation plan

Baseline: project **2.5.0**, room pipeline **1.2.1**, schema **1.0.0**. Floors 1-4 were approved for earlier releases. The owner authorized floor 6 and then cellar on 2026-12-01, and subsequently approved updating the changelog, committing and pushing [floor 5](room-floor5-report.md), [floor 6](room-floor6-report.md) and [cellar](room-cellar-report.md) as release 2.5.0. All seven catalogues are independently image-registered. Cellar source-reference and metric/building alignment remain unresolved. Positive extraction review does not turn approximate architectural evidence into verified geometry.

## Sequence and source expectations

After the seven-floor catalogue, the [shared-space pass](room-shared-spaces.md) records floor-context photo collections and the owner's grand, service and spiral-stair mappings. Its 11 connections support later reconstruction planning; Subcellar/Roof plans, cellar stair registration and metric stair geometry remain unresolved. The owner has nearly completed Room A curation in the SQLite-backed visual editor. The [next-phase reconstruction plan](room-reconstruction-plan.md) now prioritises a Room A 3D trial, with an optional independent door pass across the first floor; the earlier Excel pilot is no longer the active workflow.

Process one floor at a time, in order **floor2 → floor3 → floor4 → floor5 → floor6 → cellar**. Cellar comes last because its SVG and the older model cite different source drawings. Counts below are discovery baselines, not targets to enforce by inventing geometry.

| Stage | SVG logical labels | Physical / unlabelled spaces | Particular review concerns |
| --- | --- | --- | --- |
| Floor 2 | J–O | 10 / 4 | Preserve stair hall, back stair, elevator and stair; link owner-reported J sign EFTA00000670-000 without locating the camera. |
| Floor 3 | P, Q, R, S, T, U, V | 25 / 16 | P and R each span two source components; retain all sixteen unlabelled entities; R sign EFTA00000179-000. |
| Floor 4 | W, X, Y, Z | 12 / 6 | X and Z repeat; front setback is inferred in the older model. Preserve W-to-X filename evidence without inferring camera direction. |
| Floor 5 | AA–GG | 14 / 5 | Double letters remain intact; FF has three components. Utility/hall/skylight interpretations stay uncertain; BB sign EFTA00000291-000. |
| Floor 6 | HH, II | 9 / 5 | II has three components. Distinguish light court/open-to-below, terrace, stairs and elevator from solid occupied floor; HH sign EFTA00000348-000. |
| Cellar | JJ, KK, LL, MM, NN, OO | 10 / 1 | JJ has three components, NN two. Deduplicate styling polygons. Resolve EFTA00001491 versus legacy EFTA00000771; PP photo grouping has no explicit SVG label. Do not merge drawings or invent a storey relationship. |

## Shared preparation completed for floor 2

1. Generalize the review API's correction/regeneration routes to any explicitly enabled floor. Keep unregistered floors blocked. Preserve the first-floor browser assertions and add a second-floor fixture.
2. Make manifests and aggregate reports retain all processed floors when extracting a selected floor/room. Confirm existing first-floor artifacts, authored reviews and photo overrides survive another floor's extraction.
3. Narrow correction-basis dependencies to the relevant floor, source bindings and applicable building-frame values. The original whole-`floors.json` hash would unnecessarily stale first-floor reviews; floor-scoped checksums now avoid this. Migrate any authored correction basis explicitly with an audit record; never discard reviews or silently accept changed geometry.
4. Reuse the source-label discovery, stable binding format, logical/physical entities and masks. Add synthetic cross-floor tests for separate scales/offsets, identical labels on different floors, repeated components, unresolved transforms and negative/unknown elevations.
5. Confirm source asset hashes and catalogue availability. Continue using existing owner folder/filename associations and source page/URL pins; do not run bulk image recognition.

These are focused additions to the current pipeline, not a new coordinate model. Increment compatible behavior within the 1.x pipeline/schema series; use the next project minor release for additional-floor capability, patch releases for corrections, and a major version only for an unavoidable documented breaking change. Adding floors must not renumber any established room/space IDs.

## Repeatable procedure for each floor

1. **Inspect and bind.** Read its actual SVG layer structure and labels, source notes and paired JPEG. Reconcile with the legacy JSON without overriding the preferred SVG. Record source hashes, explicit label-to-boundary associations, repeated groups, unlabelled entities and unresolved spatial classifications in a floor-specific binding file.
2. **Register independently.** Select corresponding permanent landmarks/trace corners in SVG and native JPEG coordinates. Fit the simplest justified transform; store control points, transform parameters, residuals and review notes. Check additional landmarks not used to fit. Retain an unresolved metric transform if reliable scale or inter-floor alignment is unavailable. Do not copy the first-floor transform merely because image dimensions match.
3. **Extract only that floor.** Enable it only once its source registration and bindings are concrete. Generate individual physical-space and logical-group assets at native resolution, plus metadata, both contact sheets, exact recomposition, validation overlay and processing report. Preserve source orientation and unknown architectural details. Produce aligned original-plan crops only if an independently supported original-photo registration exists.
4. **Validate.** Check every SVG-supported entity, stable ID uniqueness, source hashes, valid in-bounds geometry, overlaps, masks/alpha, crop transforms and exact pixel repositioning. Test affected CLI/review paths, regeneration/idempotence and preservation of all previously processed floors and authored corrections. Record unresolved image/metric registrations as explicit warnings.
5. **Review the floor.** Inspect contact sheets, full-floor overlay, component/group associations and architectural uncertainty in the local UI. Record corrections separately. Owner review concerns extraction quality and source interpretation; confidence and verified status remain separate decisions.
6. **Record and release.** Update the floor report, README and changelog, documenting residual errors and unresolved issues. Commit/push only when authorized for that continuation work. Then proceed to the next floor's registration/review cycle; do not silently turn an unregistered floor on through `--all`.

## Acceptance gate

A floor is ready for review when every supported labelled/unlabelled source entity is represented, repeats have collision-free physical IDs under unchanged logical designations, all generated assets preserve native source coordinates, validation has no unexplained errors, and previously reviewed floors/corrections are unchanged. Architectural unknowns may remain; they must be visible and traceable. No inferred doors, windows, room functions, camera poses, void infill or texture details are introduced to satisfy a count or make a plan look complete.

Following all floor extractions, building-wide alignment and source conflicts still require a separate review before a unified calibrated reconstruction. The next-phase plan permits a bounded first-floor trial using its existing estimated adapter and explicitly approximate camera placements. Future owner scans/annotations remain independently ingestible evidence throughout.
