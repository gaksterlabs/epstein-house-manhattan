# Building structural study

Version 1.3.0. Ten-level extension implemented 2026-12-14. This is a local preview alongside the
[Room A study](room-reconstruction.md), using the
[three-system stair interpretation](../stairs-reconstruction/README.md).

Explicit [Closet fixtures](closets.md) generate hollow shells on metric floors,
with candidate door associations, retained panels/lintels and illustrative open
leaves. Their estimated height differs from building walls. Plan-only levels
retain the footprint without inventing metric dimensions.

## Build and inspect

Install the existing `requirements-rooms.txt` environment. From the project root:

```cmd
.venv\Scripts\python tools\reconstruct_building.py
```

Open `.asset-work\building-reconstruction\index.html` in Chrome or Edge, or
double-click `3d-models\preview-current.cmd` to rebuild and open it. No server or
network connection is required. Save editor drafts first to include them.

The initial view separates ten levels vertically, from Subcellar through Roof.
Select any level to inspect it individually. Disable **Separate floors** to use
the schedule's physical elevations. **Cutaway** exposes interiors; disable it to inspect doorway
lintels and window sills. **Source plan** compares saved boundaries and markers
against the registered editor image. Select a room, use the room list, or select
an object/opening to see its source details and linked original photographs.
**Objects** shows footprints, not assumed furniture heights. **Cameras** shows
saved plan locations, not calibrated three-dimensional viewpoints.

Press **F** or select **Canvas only · F** to hide the header, both side panels,
toolbar, footer, caption and legend, leaving only the rendered canvas. It also
requests browser fullscreen when supported. Press **F** again or **Escape** to
restore the interface. Orbit/pan/zoom and the current camera position/target are
preserved as the canvas resizes. If fullscreen is unavailable, the canvas still
fills the browser viewport. The shortcut ignores typing/select controls, held
key repeats and Ctrl/Alt/Meta combinations, and is available only in 3D mode.

An empty reference level uses its image rectangle for finite view bounds, while
retaining empty room, floor and wall geometry. It must export without NaN values.
Independent source-plan views apply the floor's configured display rotation to
the image and all overlays together, keeping native source coordinates intact.
Subcellar uses 90 degrees clockwise against F1 service-stair/elevator landmarks.

Subcellar, Cellar, F7 and Roof now use provisional study-only metric registrations.
Each retains its native **Source plan** and supports **3D study**. A visible level
note and `report.json` retain the registration limitations and landmark errors.
General floor heights, wall thickness, cut heights and
stair-core assumptions are explicit in
[`building.json`](../../house-plan/_reconstruction/building.json). Their source
annotations and active floor transforms are never rewritten.

## Added-level registration and roof interpretation

The configuration uses schema 1.1.0. `level_studies` contains explicit
source-pixel-to-building matrices, pinned trace hashes, methods, independent
landmark checks, study-only region settings and optional preview traces.
Registration refuses a changed source frame. It does not migrate editor data.

| Level | Metric basis | Remaining limitation |
| --- | --- | --- |
| Subcellar | Owner-confirmed clockwise orientation; approximate stair/elevator separation against F1 sets isotropic scale | About 0.61 m independent elevator discrepancy; mechanical equipment is not interpreted as architecture |
| Cellar | Printed 15 ft 4 in dining-room width; saved service-stair centroid anchors translation | About 7.91 m independent elevator discrepancy; no continuous elevator is asserted |
| F7 | Estimated common 50 ft building width; saved service-stair centroid anchors translation | About 0.34 m elevator discrepancy; historical layouts and side-wall readings remain approximate |
| Roof | A-109 printed 50 ft width; service bulkhead anchors translation | About 0.64 m elevator-bulkhead discrepancy; pitch, detailed framing and access remain unresolved |

These are approximate fits, not independent surveying accuracy estimates. The
Cellar fit intentionally leaves the conflicting elevator in its source location
rather than distorting the plan to force agreement. Source labels and editor
classifications remain unchanged; settings here apply only to the study.

Subcellar has three `STUDY-` regions: an approximate M-101 envelope, service
core and elevator core. Dashed source-plan outlines distinguish these preview
traces from saved editor rooms. They do not add room IDs, photo assignments or
database records to the editor. More detailed partitions and equipment remain
future interpretation work.

F7 exterior/terrace regions do not generate full-height partitions. Roof
regions use separate slab surfaces: Roof 1 at source EL 97 ft 10 1/4 in, Roof 2
at EL 104 ft 2 3/8 in, service/elevator bulkhead caps at EL 105 ft 0 1/2 in,
and the Roof 8 strip at EL 97 ft 7 3/4 in. These are visual A-109 slab-label
readings, kept separately from the owner-supplied floor schedule. Roof 3 retains
the schedule datum as an explicit estimate; the unmeasured cornice/slate areas
are flat estimates. **Roof 5 is open to below**: neither its slab nor its
selection surface may fill that opening. Approximate parapet runs have their
own low heights; region boundaries do not automatically become roof walls.
Roof bulkheads cap their cores and never acquire automatic access holes.

## Snapshot and output contract

The consistent SQLite read freezes active/deleted camera and object rows with
stable IDs and revisions. Effective physical-space polygons are captured from
the original SVG plus current authored boundaries/corrections; stale bases fail.
Relevant JSON, SVG and trace checksums are checked before/after capture. Source
images and SQLite annotations are read only.

Schema 1.1.0 snapshots also freeze the complete elevation schedule and study
registrations/traces. Schema 1.0.0 snapshots/configurations remain supported and
retain their earlier plan-only levels. Replays use the captured configuration,
not newer registration settings. Scene schema 1.1.0 adds registration reports,
local surface elevations, optional stepped slabs and vertical view bounds.

Output contains `index.html`, `scene.json`, `report.json`, `README.md` and
`snapshots/<SHA256>.json`. The hash covers canonical snapshot bytes. `scene.json`
is deterministic for the same snapshot and builder. `report.json` records source
and builder hashes, per-floor counts and every proposed/unresolved opening.
Reports store project-relative paths; the HTML resolves originals relative to its
output directory. Keep it with the checkout; it is not a portable photo bundle.

Replay an earlier frozen input independently of newer saves:

```cmd
.venv\Scripts\python tools\reconstruct_building.py --snapshot ".asset-work\building-reconstruction\snapshots\<SHA256>.json" --output .asset-work\building-replay
```

Outputs must remain under a subdirectory of `.asset-work`. Replay reuses captured
polygons, configuration, transforms and revisions. Referenced image files remain
external; later source-image changes can affect photo/plan appearance even when
the frozen geometric scene is identical. No preview calls the editor write API.

## Geometry and limits

Coordinates on all ten configured levels are building XY metres. Three.js uses `(X, elevation, -Y)`;
candidate drawing elevations use main ground-floor finish as zero. Exploded
separation is visual only. Wall height defaults to 3 m throughout; floor spacing
does not imply a uniform or measured room ceiling height.

Boundary outlines produce provisional partitions. Nearby authored walls replace
overlapping inferred material. A door/window must find a wall direction within
18 degrees and the configured distance/thickness tolerance. This proposes a
candidate, not a reviewed host binding. The full wall union is cut over the
opening's vertical interval; window sills and lintels remain. Unresolved spans
are orange markers. Open-space rectangles remove only walls, at full display
height. Their annotations never become slab holes automatically.

Stair openings use 68% scaled inner cores of explicitly configured stair regions,
clipped to those regions, retaining peripheral landing rings. These are visible
review candidates, not measured shaft dimensions or guaranteed headroom.
Configured open-to-below regions and elevator shafts use separate void rules.
Slab and coloured room surfaces share the same voids. Stair continuity is drawn
as guides without invented flights; service-stair photo counts do not set flights.

## Verify

The ten-level extension adds geometry regressions for preview-only transforms,
unchanged source pixels, stale registration rejection, conflicting landmarks,
schematic shell provenance, stepped roof/open-to-below semantics, signed datum
rebasing and legacy snapshot support. The Chromium workflow covers all ten
3D groups, real stacked elevations, exploded mode, visible alignment notes,
stepped roof surfaces and all four added source-plan views. Replay and preserved
authored/legacy asset checks are part of the implementation verification.

The 2026-12-14 build contains 170 display areas, including three schematic
Subcellar traces, 221 opening markers and 11 estimated stair cavities. There
are 29 unresolved wall associations; these remain visible review candidates.
Validation passed 23 building-geometry tests, 29 related reconstruction tests
and 12 legacy viewer/index tests, plus the ten-level Chromium workflow. Frozen
snapshot replay produced identical scene bytes; an older six-floor snapshot
still built with its four plan-only levels. All 23 checked authored/active-frame
and original viewer/model files retained their starting checksums. These are
snapshot counts, not targets for later saves.

The historical first six-floor build contained 129 physical areas on F1-F6, including 44 owner
additions, and 104 authored wall records. Of 180 opening/passage markers, 135
remove generated wall material, 14 already lie clear of it, and 31 lack a
compatible wall association. All three stair systems are represented, with nine
estimated slab cavities. These are snapshot counts, not targets for later saves.

Initial validation passed ten building-geometry tests, 24 Room A geometry/input
tests, 12 legacy index/walkthrough tests and the new Chromium workflow. Frozen
snapshot replay produced identical scene bytes. The original viewer, GLB and DAE
retained their Git HEAD checksums. The structural study is ready for visual
review; stair-core sizes, inferred partitions and unresolved markers need that
review before promotion to the portable model.

```cmd
.venv\Scripts\python -m unittest discover -s tests -p test_building_reconstruction.py
.venv\Scripts\python -m unittest discover -s tests -p test_reconstruction.py
node tests\building-reconstruction-browser.cjs
node --test tests\walkthrough.test.cjs tests\index.test.cjs
```

The browser workflow opens a disposable copy of the generated study, saves local
screenshots under `.asset-work/browser-previews/building-*.png`, and never opens
the writable review server. It cleans its isolated page/profile directories.

See [decision 0026](../decisions/0026-building-structural-preview.md) for the
separation of evidence, candidate geometry and the existing portable model.
