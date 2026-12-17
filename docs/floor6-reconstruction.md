# Floor 6 reconstruction

Open the [Floor 6 overview](../.asset-work/floor6-reconstruction/index.html)
in Chrome or Edge. To rebuild, save editor drafts and double-click
`3d-models\preview-floor6.cmd` after installing the
[room environment](../README.md#rebuild-the-current-3d-studies). You can also
build from the project root.

```cmd
.venv\Scripts\python tools\reconstruct_floor6.py
```

Choose HH or II for its room view. Use **Top view** to inspect the layout,
**Cutaway** to lower the walls, and **Plan alignment** to see the saved trace
and markers. The galleries link to the original photos and saved viewpoints.

| Area | Modelled features | Representative local photographs |
| --- | --- | --- |
| HH · Mechanical Equipment Room | Blue air-handling units, ducts, pipe banks, flat files and lockers | EFTA00000349–351, EFTA00000546 |
| II · Sitting room, washroom and kitchenette | Seating, mirrors, checked rug, colourful desk, sink, cabinets and dishwasher | EFTA00000366–372 |
| Terrace and shared areas | Planters, table and chairs, low parapet, glazed terrace doors and corridor fittings | EFTA00000344–346, EFTA00000371, EFTA00000376 |

The captured overview includes 13 saved regions, 53 modeled furnishings and
fittings, and 101 original photo references. II retains three physical
components. Its saved outline differs from the legacy model and can be
compared in Plan alignment. The light court is open to below. The shed roof
beside the service stair is a flat reference surface.

Drawing EFTA00258229 places the floor 23.498175 m above first-floor finish.
Equipment dimensions and routing, clear heights, terrace thresholds and
parapet, materials, and camera poses are schematic estimates. See the
[registered source report](room-floor6-report.md).

Rebuild the [whole-building preview](../.asset-work/building-reconstruction/index.html#floor=floor6)
to see the same layout with the connected service stairs. The standalone
overview shows the stair opening and lift shaft.

```cmd
.venv\Scripts\python tools\reconstruct_building.py
```

The builder reads the annotations in one transaction. The generated
`report.json` records source checksums, opening checks and the frozen snapshot
path. Replay that snapshot into a new directory.

```cmd
.venv\Scripts\python tools\reconstruct_floor6.py --snapshot .asset-work/floor6-reconstruction/snapshots/SNAPSHOT_HASH.json --output .asset-work/floor6-replay
.venv\Scripts\python -m unittest discover -s tests -p "test_*reconstruction*.py"
node tests\reconstruction-browser.cjs floor6
node tests\building-reconstruction-browser.cjs
```
