# Floor 3 detailed room build out

Initial pass built 2026-12-15. Seven offline room previews P–V and a combined
Floor 3 preview now consume the saved room outlines, object footprints and photo
evidence. The current building preview uses the same assembly. This is a
schematic, inspectable first pass; architectural dimensions and detailed surfaces
remain subject to review.

## Build and inspect

Install the existing room environment using the project README and
`requirements-rooms.txt`. Save editor drafts, then double-click
`3d-models\preview-floor3.cmd`, or run from the project root:

```cmd
.venv\Scripts\python tools\reconstruct_floor3.py
```

Open `.asset-work\floor3-reconstruction\index.html` in Chrome or Edge. Navigation
links lead to `.asset-work\room-p-reconstruction\index.html` through
`room-v-reconstruction\index.html`. Use **Top view**, orbit/zoom, **Cutaway**,
**Room labels**, **Plan alignment**, original photo links and estimated camera
viewpoints. Small ornaments are available through **Small details**. The seven
3D letters identify the primary spaces; plan alignment retains all saved physical
regions, including ancillary spaces.

Rebuild the building independently with:

```cmd
.venv\Scripts\python tools\reconstruct_building.py
```

Its Floor 3 uses the same walls, openings, fixtures, furnishings and surface
colours. **Objects** controls the furniture. No room HTML exports are required
before a building build. Generated work stays under ignored `.asset-work`;
published 2.19.0 reviews are unchanged.

Current builds treat the lettered Spiral regions as photo-mapping sectors without
radial partitions, with a continuous stairwell opening and solid floor landing.
The building adds the [drawing-led bedroom flights](stairs-reconstruction/bedroom-spiral.md)
after embedding this room assembly; the dedicated F3 overview retains the shell
and opening without detailed flights.

## Evidence and scope

These counts describe the 2026-12-15 saved input, not verified architectural
measurements or targets for later editor saves.

| Room | Photo references | Displayed objects | Supported openings | Interpretation and checked sources |
| --- | ---: | ---: | ---: | --- |
| P | 64 | 23 | 7 of 8 | Exercise/massage room, table, shelving, curtains, speakers, black-marble wet suite, steam enclosure, shower, basin, bench and toilet. EFTA00000164, 168, 170–173. |
| Q | 20 | 4 | 3 of 3 | Dressing-room vanity, basin unit with sink cutout and white chair. EFTA00000175 and 177. |
| R | 13 | 0 | No saved markers | Separate bath and vestibule outlines; EFTA00000180 shows work in progress. No fixtures invented. |
| S | 15 | 6 | 3 of 3 | Two cupboard banks, drawers, long red bench, chair and curtain. EFTA00000186. |
| T | 20 | 0 | No saved markers | Vestibule and owner-associated bathroom court. EFTA00000192 shows protective sheeting/scaffolding; the court's enclosure remains an interpretation. |
| U | 17 | 21 | 4 of 6 | Blue-and-white seating, glass table, lamps, pedestals and art; includes the saved ancillary toilet/shower/pantry regions. EFTA00000205, 00001084, 1086 and 1088. |
| V | 44 | 16 | 6 of 6 | Bed, bedside cabinets, lamps, circular seat, wicker furniture, curtains and dressing cabinet. EFTA00000209 and 211. |

The overview contains 76 unique displayed objects, including six shared hall
fittings. Its 120 source annotations include all current Floor 3 object records,
30 opening/passage markers and paper room-label evidence. The eight paper labels
remain selectable plan evidence, explicitly excluded from solid furnishings.
There are 198 unique gallery references and 86 saved camera estimates. Photograph
associations retain their logical-group scope, including P/R's multiple components.

The shared hall's pictures and statue follow EFTA00000213–216. A linked
cross-floor plan photograph remains available as evidence; its Floor 1 camera
is not reused as a Floor 3 viewpoint. Existing saved XY/headings and confidence
remain authoritative. Camera height/pitch and field of view remain illustrative;
unsafe placements stay photo-only.

**Naming discrepancy:** V is saved as “Sitting Room,” while its photos and saved
objects include a bed. U is saved as “Bedroom,” while its main photos show
seating. Both authored names and photo associations are preserved. This build
does not decide a new room designation.

## Geometry and remaining review

P/R retain distinct physical components. The builder also reads associated
ancillary spaces directly from current authored boundaries and corrections.
Explicit configuration joins P's saved wall stubs across tagged wet-suite doors;
it does not reinterpret all review-region boundaries as verified architecture.
Q's doorway has a small shell extension beyond the coarse outline. A local U/V
reveal spans the two saved connecting-door markers across the outline gap.
These are generated shell interpretations, with original outlines retained in
the scene. They do not change the saved plan geometry.

Clear wall height is provisionally 3.55 m, door head 2.35 m, and window sill/head
0.65/3.10 m. The room-study adapter uses the third-floor schedule elevation
10.96645 m above F1 main finish. This is a floor elevation, not a measured clear
ceiling height; the active spatial catalogue keeps its unresolved vertical field.
Furniture heights, mounting heights, colour samples, bedding, upholstery, cabinet
profiles and door poses are estimates. Saved object spans are retained even where
they appear oversized. The exercise room has a pale floor and the wet suite a
separate dark surface; these colours are display choices, not authored covering
assignments. Floral wallpaper and carpet motifs are not photo textures.

Two saved doors remain unresolved:

| Marker | Stable ID | Outstanding interpretation |
| --- | --- | --- |
| Door_07 | `OBJ-4A91CDD0D66C` | P's wet-suite entrance lacks a compatible explicit supporting run. |
| Door_20 | `OBJ-9B3334569FB9` | Elevator-vestibule marker has no compatible structural wall association. |

Door_18 and Door_19 close the U pantry passage wall to wall. Each now has an
explicit door-frame partition on its saved line (`door-18-frame`,
`door-19-frame` in `room-u.json`), supported by the plan and EFTA00001084.
Frame thickness and end trims are estimates.

The two remaining doors stay visible markers rather than claimed clear routes. All 28 supported
markers have empty opening spans through the combined generated walls. Service
and spiral cores preserve the structural stair cavities and landing areas;
detailed flights and collision-constrained walking remain future work.

Alignment compares corresponding labelled physical components against their
legacy counterparts. Associated closets, court and pantry areas do not inflate
that diagnostic. P and Q retain warnings where their current corrected boundaries
differ from the older model. No saved geometry is moved to eliminate a warning.

## Snapshot, replay and preservation

One read-only SQLite transaction supplies all seven rooms and the shared study.
The master snapshot kind is `floor3-room-studies`, version 1.0.0. It stores
annotation/history once, explicit frozen configs, current physical-space geometry,
source hashes and the display elevation adapter. Capturing and replaying never
writes to SQLite, room names, source photos, corrections or active floor adapters.

Take the snapshot path from `floor3-reconstruction/report.json` and replay:

```cmd
.venv\Scripts\python tools\reconstruct_floor3.py --snapshot .asset-work/floor3-reconstruction/snapshots/<SHA256>.json --output .asset-work/floor3-replay
```

Required source assets must still match their pinned hashes. Replays use captured
configs and annotations even after newer saves. Building snapshot/scene schema
1.3.0 adds this study alongside F1; earlier building snapshots retain their prior
behaviour. Existing room snapshot/config schema 1.0.0 remains supported.

## Verification

```cmd
.venv\Scripts\python -m unittest discover -s tests -p "test_*reconstruction*.py"
node --test tests\walkthrough.test.cjs tests\index.test.cjs
node tests\reconstruction-browser.cjs floor3
node tests\reconstruction-browser.cjs room-p
node tests\reconstruction-browser.cjs room-q
node tests\reconstruction-browser.cjs room-r
node tests\reconstruction-browser.cjs room-s
node tests\reconstruction-browser.cjs room-t
node tests\reconstruction-browser.cjs room-u
node tests\reconstruction-browser.cjs room-v
node tests\building-reconstruction-browser.cjs
```

Checks cover exact source-record coverage, separate components, clear opening
spans, unchanged SQLite/authored inputs, the drawing-schedule adapter, stale
references, deterministic replay, building-unit conversion and shaft/stair voids.
Browser checks cover WebGL, native orbit, evidence/photo loading, available camera
estimates, unplaced photographs, room links/labels, cutaway and compact layouts.
Screenshots stay local under `.asset-work/browser-previews/`.

Initial verification passed 80 reconstruction Python tests, four release-package
tests and 12 Node index/walkthrough tests. Chromium workflows passed for all seven
rooms, the Floor 3 overview, the rebuilt Floor 1 overview and the building preview.
The eight Floor 3 scenes and the building scene replayed byte-for-byte from their
frozen inputs. All 217 pinned Floor 3 source checksums matched; SQLite, authored
room data and original viewer preservation checks passed. P/Q alignment differences
are approximately 0.251/0.671 m against the older model, not survey error bounds.
