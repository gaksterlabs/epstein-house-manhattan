# Floor 5 reconstruction

Open the [Floor 5 overview](../.asset-work/floor5-reconstruction/index.html) in
Chrome or Edge. To rebuild, save editor drafts and double-click
`3d-models\preview-floor5.cmd` after installing the
[room environment](../README.md#rebuild-the-current-3d-studies). You can also
build from the project root.

```cmd
.venv\Scripts\python tools\reconstruct_floor5.py
```

Choose a room label or a room link to inspect the individual reconstruction.
Use **Top view** for layout, **Cutaway** for wall height, **Small details** for
small fittings, and **Plan alignment** for the revised registered drawing
and saved annotations.
The gallery links to original photographs and saved camera estimates.

| Room | Modelled features | Representative local photographs |
| --- | --- | --- |
| AA · Living room | Ochre carpet, cream sofa, green chairs, credenza and lamps | EFTA00000288, EFTA00001147 |
| BB · Bedroom and bath | Blue walls, bed, dressing recess and bathroom fittings | EFTA00000296, EFTA00001152–1154 |
| CC · Kitchen | Refrigerator, stove, sink, dishwasher, worktop appliances and estimated fitted cabinets | EFTA00000301–302 |
| DD · Bedroom and bathroom | Bed, seating, television, adjacent bathtub and partition | EFTA00000306–308, EFTA00000311 |
| EE · Storage rooms | Cupboards, shelves, luggage and small display models | EFTA00000314–320, EFTA00000576 |
| FF · Office, anterooms and bath | Desk, computer, wide-format printer, bookcase, vanities and shower | EFTA00000324–330 |
| GG · Closet and filing room | Binder shelves, drawers, boxes and work surface | EFTA00000333–337, EFTA00000582 |

The captured overview contains 20 saved regions, 133 schematic furnishings
and fittings, and 167 original photograph references. FF retains three
source components. Its main component has the saved name Bedroom and is
shown with the office furnishings visible in the photographs.

Drawing EFTA00258229 places this floor 19.9898 m above the main first-floor
finish. Wall and fixture heights, finishes and camera poses are estimates.
The DD and FF outlines differ from the legacy model and can be compared in
Plan alignment. A-106 identifies the central radiating figure as the Master
Bath Court roof. The scene leaves its surface coverage unspecified while the
roof and slab section are reviewed. See the [Stage 6 review](incremental-reconstruction.md#stage-6-circulation-and-penetration-review)
and the [registered source report](room-floor5-report.md).

Rebuild the [whole-building preview](../.asset-work/building-reconstruction/index.html#floor=floor5)
to walk through the same corrected shell with the connected service stairs.
Both overviews use the reviewed A-106 wall footprints, doors, passages, glazing
and fitted slab holes. The standalone overview shows the service-stair opening
and lift shaft. The individual room links open the photo-based studies.
The building places the service flights through the corrected opening and
retains the west approach. The flight layout, headroom and fit at adjacent
levels are estimates.

```cmd
.venv\Scripts\python tools\reconstruct_building.py
```

The builders read the annotations in a single transaction and capture the
reviewed shell in the snapshot. The generated `report.json` lists the sources,
opening checks and frozen snapshot path. See the
[geometry integration decision](decisions/0067-floor5-reviewed-furnished-shell.md).
Replay that snapshot into a new directory with the same project assets.

```cmd
.venv\Scripts\python tools\reconstruct_floor5.py --snapshot .asset-work/floor5-reconstruction/snapshots/SNAPSHOT_HASH.json --output .asset-work/floor5-replay
.venv\Scripts\python -m unittest discover -s tests -p "test_*reconstruction*.py"
node tests\reconstruction-browser.cjs floor5
node tests\building-reconstruction-browser.cjs
```

## Red wall markup (2026-12-29)

`house-plan/_base-floorplans-v2/9E71-5th-redwall-guides.png` now sets every
Floor 5 wall. It replaces the reviewed A-106 shell walls in the overview, the
room studies and the building study. The reviewed openings, slab and voids
stay.

The plan has 18 doors and 16 windows: six rear, three front bay windows and
seven onto the light court. Floor 5 reads white lines as openings and needs
its own parameters; see
[red-wall-markup.md](red-wall-markup.md#floor-5-options).

The first markup closed Door_15 from Anteroom 5-07 to the lift lobby, so a
correction reopened it. The owner's revised markup (2026-12-29) paints that
door open, so the correction is gone. The revision also closes the two
rear-side light-court windows by bathroom 5-09 and adds a door to closet 5-14.

The owner deleted Wall_15 to Wall_21 from the annotations. Room DD's config no
longer names them or the two wall hosts built from them.
