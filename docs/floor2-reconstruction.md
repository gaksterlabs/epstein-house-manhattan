# Floor 2 reconstruction

Open the [Floor 2 overview](../.asset-work/floor2-reconstruction/index.html)
in Chrome or Edge. To rebuild it, double-click
`3d-models\preview-floor2.cmd` or run this command from the project root
after installing the room environment described in the [README](../README.md).

```cmd
.venv\Scripts\python tools\reconstruct_floor2.py
```

Select a room label or one of the J–O links for a closer view. **Top view**
shows the layout, **Cutaway** toggles wall height, and **Plan alignment**
shows the saved trace, footprints and opening markers. **Small details**
reveals smaller furnishings. The gallery links to the original photographs,
with 3D camera estimates where the annotation provides a position.

| Room | Modelled features | Representative local photographs |
| --- | --- | --- |
| J · Warming Kitchen | Counter runs, stove, sink, refrigerator and serving stands | EFTA00000104–106, EFTA00000999 |
| K · Study | Round table, red cane seating, suspended canopy and columns | EFTA00000108–113, EFTA00001006 |
| L · Library | White bookcases, blue sofas, piano, fireplace and seating group | EFTA00000115–121, EFTA00001007 |
| M · Powder Room | Sink, mirror, toilet compartment, seating and wall art | EFTA00000124–128, EFTA00001022–1023 |
| N · Powder Room | Separate toilet compartment and vanity | EFTA00000138–143 |
| O · Drawing Room | Red and white sofas, peach chairs, central tables, fireplace, cabinets and chandelier | EFTA00000145–153, EFTA00000692 |

The overview uses 24 saved plan regions and includes 106 furnishings and
fixtures from the current annotation set. It links 149 original photographs
and includes 61 saved camera estimates. Paper room signs, overlapping passage
markers and stair reference polygons remain available through Plan alignment.
The saved names include a Study with a table and canopy, and two distinct
Powder Rooms. The registered plan is EFTA00025133, sheet A-103.

The room camera datum is 5.172075 m above the first-floor finish, from the
second-floor drawing schedule on EFTA00258228. Wall heights, opening levels,
material colours, furnishing profiles and poses are display estimates. The
Library threshold places the marked doors on a wall across the rear of the
traced recess. The warming-kitchen outline differs from the older model.
Two door markers remain unresolved. Door 02 lies beyond the saved elevator
shaft region. Door 11 meets a generated wall at the warming-kitchen corridor.
Both remain visible in the plan and the build report.

Rebuild the [building preview](../.asset-work/building-reconstruction/index.html#floor=floor2)
to inspect the same furnished layout with the grand, spiral and service flights.
The standalone overview preserves the Room D upper opening, stair cores and lift
shaft. Its service core is schematic. The [building study](specifications/building-reconstruction.md)
documents the connected stair geometry.

Both ends of the grand-stair gallery have openings and continuous floor across
their thresholds in Walk. The gallery edge follows the stair rail.
[Decision 0055](decisions/0055-grand-stair-gallery-passages.md)

```cmd
.venv\Scripts\python tools\reconstruct_building.py
```

The builder captures all six rooms and their shared fittings in one read-only
annotation transaction. The report in `floor2-reconstruction\report.json`
lists checked sources, geometry warnings and the snapshot path. Use the
snapshot path to replay the build.

```cmd
.venv\Scripts\python tools\reconstruct_floor2.py --snapshot .asset-work/floor2-reconstruction/snapshots/<SHA256>.json --output .asset-work/floor2-replay
```

These commands check the room model, its building integration and the browser paths.

```cmd
.venv\Scripts\python -m unittest discover -s tests -p "test_*reconstruction*.py"
node tests\reconstruction-browser.cjs floor2
node tests\building-reconstruction-browser.cjs
```

## Red wall markup (2026-12-28)

`house-plan/_base-floorplans-v2/9E71-2nd-redwall-guides.png` now sets every
Floor 2 wall. It uses door symbols: 13 doors and 6 windows. The pale red stub
beside the door at about (1065, 1035) px counts as wall. Red walls are applied
before the grand-stair landing, so the gallery passages and guard still cut
through them. See [red-wall-markup.md](red-wall-markup.md).
