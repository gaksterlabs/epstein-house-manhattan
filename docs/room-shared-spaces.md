# Shared spaces, floor references and stair connections

Unreleased pipeline **1.3.0**, compatible room/evidence metadata **1.0.0**. These additions organize the existing collection for later textured reconstruction and possible VR navigation. They do not add a textured mesh or solve camera poses.

## Review

```cmd
.venv\Scripts\python tools\rooms.py extract --all
.venv\Scripts\python tools\rooms.py review --port 8765
```

Open `http://127.0.0.1:8765/`. **Photo collection** offers seven floor-context collections, Outside, Entryway, grand stairs/mezzanine, service stairs and their connections, the spiral staircase, Subcellar, Roof and remaining unlocated references. **Source folder** filters a collection without moving or copying originals. A collection hides the unrelated room-edit panel and highlights only existing linked shapes on the displayed plan. Its **View space** buttons return to the corresponding physical-space selection.

Links can retain both a plan and a collection, for example `http://127.0.0.1:8765/?floor=floor3&collection=SPIRAL-STAIR`. The plan selector includes Subcellar, Cellar, F1-F7 and ROOF. Subcellar now has the M-101 mechanical plan and an approximately aligned M-100 piping comparison; [reference details](room-subcellar-report.md) describe its unchanged native frame and display orientation established from the F1 service-stair/elevator core. Roof has the EFTA00258227 plan. Both retain their photo collections and service-stair identifiers; neither has a verified elevation, and the plans do not independently verify stair connections. The [Estate Manual](estate-manual-levels.md) supports B2/Subcellar and B1/Cellar and calls its Zone 7 the Roof; the separate F7 drawing remains an unresolved numbering/date relationship.

## Floor catch-alls

`F1-OTHER` through `F6-OTHER` and `CELLAR-OTHER` contain general floor references from corridor, elevator, utility, somewhere, root-floor and unresolved-label folders. Original subgroups and filenames are preserved. Architectural plan images already present in root-floor folders remain contextual references; collection membership does not classify them as camera views of an interior.

An image may retain a room reference from its filename and a floor-context collection from its folder. Cellar PP keeps its unresolved logical association and appears in cellar general references; no PP shape is added. Unlabelled selections without a specific mapping display explicitly labelled floor-context references. The catch-all is **not** an uncovered-area mask or a claim that all remaining pixels are walkable floor.

## Owner-supplied mappings

| Collection | Existing physical references | Catalogue photographs |
|---|---|---:|
| Outside | Unmapped exterior | 24 |
| Entryway | Level and footprint unresolved | 16 |
| Grand stairwell | `F1-D-01`, plus mezzanine child collection | 59 total |
| Grand stairwell mezzanine | `F2-UNLABELLED-001` | 13 |
| Service stairs | Six upper-floor regions below | 84 |
| Ornate wooden spiral staircase, blue carpet | `F2-UNLABELLED-002`, `F3-UNLABELLED-014`, `F4-UNLABELLED-004` | 34 |
| Subcellar | M-101 plan and M-100 piping comparison; regions unassigned | 38 |
| Roof | A-109 plan; no dedicated photo folder | 0 directly assigned |

The grand stairwell's 59 total photographs comprise 46 in `Stair-well-(D)` and 13 in `Stair-well-2nd-Mezzanine`. The first folder additionally references `F1-D-01`; its original F1-D logical association remains. The mezzanine folder references its physical region. The entire spiral folder documents the system across three levels, without assigning each image to one flight or component. Existing SVG labels/descriptions remain unchanged.

| Level | Service-stair reference |
|---|---|
| Subcellar | Plan available; stair region unassigned |
| Cellar | Owner red-box crop below JJ, beside elevator; no registered shape |
| F1 | `F1-UNLABELLED-003` |
| F2 | `F2-UNLABELLED-004` |
| F3 | `F3-UNLABELLED-016` |
| F4 | `F4-UNLABELLED-006` |
| F5 | `F5-UNLABELLED-005` |
| F6 | `F6-UNLABELLED-003` |
| Roof | Plan available; stair region unassigned |

## Connections and directional folders

The owner's [stair reconstruction references](stairs-reconstruction/README.md),
reviewed 2026-12-12, explain the three continuous stair systems and link the
spiral/service photo-assignment sheets. Floor/direction folder separation is an
artefact of initial file organisation. The next building model must account for
stairwell openings through slabs and ceilings as well as flights and landings;
the owner reports these cavities were missing from the first model.

The eight service connections run from Subcellar–Cellar through F6–Roof. Both direction folders for a pair refer to the same connection, retaining `from_level`, `to_level` and the owner's `direction_hint` independently. Existing landings can show references from either adjacent connection; that is not a per-image camera assignment.

| Connection | Original folder(s) | Photographs |
|---|---|---:|
| Subcellar ↔ Cellar | `Stairs-cellar-down-subcellar` | 9 |
| Cellar ↔ F1 | `Stairs-1st-down-cellar` | 4 |
| F1 ↔ F2 | `Stairs-1st-up-2nd`; `Stairs-2nd-down-1st` | 15 |
| F2 ↔ F3 | `Stairs-2nd-up-3rd`; `Stairs-3rd-down-2nd` | 9 |
| F3 ↔ F4 | `Stairs-3rd-up-4th`; `Stairs-4th-down-3rd` | 24 |
| F4 ↔ F5 | `Stairs-4th-up-5th`; `Stairs-5th-down-4th` | 8 |
| F5 ↔ F6 | `Stairs-5th-up-6th`; `Stairs-6th-down-5th` | 12 |
| F6 ↔ Roof | `Stairs-6th-up-roof` | 3 |

The grand stair has an F1–F2 connection and the spiral stair has F2–F3 and F3–F4 connections, giving **11 connections** altogether. Those three connection records have no individually assigned photographs; their parent systems retain the appropriate space/system references. Their zero counts do not mean photographic evidence is absent.

The cellar annotation is preserved in `house-plan/_room-evidence/owner-annotations/cellar-service-stairs.png`. The red rectangle is recorded as `[170,193,316,341]` in this **362 × 357** crop. Those coordinates locate an annotation in the crop; `annotation_to_trace` is null. Neither this marker nor the other stair outlines establishes treads, intermediate landings, openings, headroom, dimensions or walkability.

## Reproducibility and curation

The authored collection specification is versioned separately from geometry in `house-plan/_room-evidence/collections.json`. Extraction regenerates `_room-extracts/collections.json` with photograph IDs and source-folder groups. Optional `collection_memberships` in photographs retain scope and provenance; per-image manual overrides take precedence. Room metadata records related photo IDs and `photograph_collection_ids`. A `photograph_scope.physical_space_id` is populated only for an explicit single-space reference; system/connection membership does not populate it.

There are **27 collections** covering **1,505 existing images** together with the retained room associations. No image lacks both kinds of association. This is coverage of organization, not photographic camera localization. The existing `unassociated_photographs` report still means no logical-room association; `uncollected_photographs` identifies images with neither room nor collection association.

The F1-A/B curation workbook remains a separate pilot. No workbook notes are automatically imported, and no source photographs are modified. See [decision 0007](decisions/0007-shared-photo-collections.md).

```cmd
.venv\Scripts\python -m unittest discover -s tests -p "test_room*.py"
node tests\rooms-browser-smoke.cjs
```

Verification on 2026-12-01 passed **79 Python tests**, **12 Node index/walkthrough tests** and real Chromium checks for all seven plans, 27 collections, directional folder filtering, mapped physical selections, collection links and compact layouts. Catalogue validation checked **136 entities with zero errors**; 48 existing architectural/source uncertainty warnings remain. Repeated full extraction changed zero entity files and preserved checksums and modification times of all **734 derived files**. All **608 baseline source/spatial/correction and rendered-image files** retained their checksums. Local verification records and screenshots are under ignored `.asset-work/`.
