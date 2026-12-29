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

## Master bathroom court update (2026-12-18)

This update replaces the R and T rows of the table above. Sources: Alberto
Pinto, Master Bathroom 3-18 proposals 1 and 2, 14 November 2017 (EFTA00805611,
EFTA00522983), checked against the Despont plan (EFTA00000774), Despont A-292
(EFTA00258301) and the 2019 photographs.

The two Pinto sheets have the same walls and differ only in the bath. The walls
agree with the Despont room numbers and with the 19 ft 2 in court dimension. The
model treats the walls as the existing state in 2017 (probable, not surveyed).
The two bath designs are a 2017 proposal. The 2019 photographs show the earlier
bath, so the model keeps the 2019 bath.

| Item | Records | State and confidence |
| --- | --- | --- |
| Passage doors to Vestibules 3-19 and 3-09 | Door_21, Door_22 | Drawn 2017, seen 2019. Probable. |
| Toilet 3-16 door and partition | Door_23, `toilet-3-16-partition` | Drawn 2017, seen 2019. Probable. Partition thickness is an estimate. |
| Toilet 3-07 door | Door_24 | Drawn 2017. Possible; the photograph link is an interpretation. |
| Closet 3-23 door | Door_25, `closet-3-23-frame` | Drawn 2017. Possible. |
| Closet 3-13, 3-14, 3-15 double doors | Door_26 to Door_28 | Drawn 2017. Probable. Swing is a guess. |
| Shower 3-12 glass doors | Door_29 | Drawn 2017. Probable. Swing is a guess. |
| Blind bays, court east and south walls | Window_08 to Window_11 | Drawn as recesses. Possible. Glass, mirror or panel is unverified. |
| Open bays and bath alcove openings | OpenSpace_09 to OpenSpace_13, shell extensions | Drawn 2017. Probable. EFTA00001068 shows the Vestibule 3-19 bay. |
| Bath, two curtains, bust | Bathtub_01, Bath_curtain_01/02, Bust_on_pedestal | 2019 photographs. Bath and curtains probable; bust position is a guess. |
| Toilet 3-16 fixtures | Toilet_03, Bidet_01 | Drawn 2017. Possible. Bidet is an interpretation. |
| Toilet 3-07 basin | Sink_03 | Drawn 2017. Possible. |
| Closet rails | Closet_rail_01 to 03 | One closet photographed. Possible; size and position are a guess. |

Saved outlines are unchanged. Shape changes are shell extensions, one shell
cutout (the thick wall north of the bath) and two explicit partitions in
`room-r.json`, `room-t.json` and `room-u.json`. Positions are scaled from the
Pinto sheets to each saved outline. The saved outlines are about 6% smaller than
the Pinto dimensions (court 6.70 x 5.49 m saved, 6.86 x 5.84 m drawn).

Conflicts and items not modelled:

- The Despont plan shows a vanity island in the court. The Pinto sheets and the
  2019 photographs do not. It is not modelled.
- The Pinto sheets put the pantry passage door (Door_18) about 0.8 m east of its
  saved line. The saved line is unchanged.
- The saved Shower region is about 0.6 m wider and 1.4 m deeper than the Pinto
  shower. It is unchanged.
- Toilet 3-10 is not on the Pinto sheets. It is unchanged.
- The Pinto baths, the hollow piers and the vestibule niches are not modelled.

## Red wall markup (2026-12-28)

See [red-wall-markup.md](red-wall-markup.md) for the shared workflow.

The owner's red wall plan, `house-plan/_base-floorplans-v2/9E71-3rd-redwall-guides.png`,
now sets every Floor 3 wall in the room, floor and building previews. It
replaces walls built from Wall and Wall polygon annotations and from room
outlines. The saved annotations are not changed. The report lists them under
`red_walls.superseded_wall_annotations`.

- Red paint is wall, full height (3.55 m).
- A white line across a gap is an opening. On the street or rear face it is a
  window, with wall below the sill (0.65 m) and above the head (3.1 m).
  Elsewhere it is a door, with wall above the head (2.35 m).
- A gap without a white line is an open passage.
- White lines with no red jamb at both ends stay open. The report lists them
  under `red_walls.unbounded_markers`.
- Door leaves still come from the saved door objects. Saved openings that
  overlap red wall by 0.1 ft or more are listed under
  `red_walls.openings_overlapping_red_walls`. Use that list for the annotation
  sweep.

Extract the plan again after you edit it, then rebuild:

```cmd
.venv\Scripts\python tools\red_walls.py floor3 house-plan/_base-floorplans-v2/9E71-3rd-redwall-guides.png --preview .asset-work\floor3-redwalls.png
.venv\Scripts\python tools\reconstruct_floor3.py
```

The result is `house-plan/_reconstruction/floor3-redwalls.json`. It pins the
plan's SHA-256, so the build refuses a changed plan until you extract again.
Its `corrections` list survives extraction. The first correction opens Door_13
into the P suite shower: the markup closed it off by mistake.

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
