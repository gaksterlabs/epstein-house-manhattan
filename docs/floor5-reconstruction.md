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
Plan alignment. The registered source leaves the central radiating figure
unresolved between a stair and a skylight. The scene leaves its surface
coverage unspecified. See the [registered source report](room-floor5-report.md).

Rebuild the [whole-building preview](../.asset-work/building-reconstruction/index.html#floor=floor5)
to see the same furnished layout with the connected service stairs. The
standalone preview keeps the stair core and elevator shaft open.

```cmd
.venv\Scripts\python tools\reconstruct_building.py
```

The builder reads the annotations in a single transaction. The generated
`report.json` lists the sources, opening checks and frozen snapshot path.
Replay that snapshot into a new directory with the same project assets.

```cmd
.venv\Scripts\python tools\reconstruct_floor5.py --snapshot .asset-work/floor5-reconstruction/snapshots/SNAPSHOT_HASH.json --output .asset-work/floor5-replay
.venv\Scripts\python -m unittest discover -s tests -p "test_*reconstruction*.py"
node tests\reconstruction-browser.cjs floor5
node tests\building-reconstruction-browser.cjs
```
