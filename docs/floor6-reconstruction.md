# Floor 6 reconstruction

## First-pass alignment with Floor 5

Open the [Floor 6 alignment review](../.asset-work/floor6-alignment/index.html).
Choose a feature to zoom. **Plan** switches between A-107, the saved Floor 6
trace and A-106 below. Teal outlines are samples picked from the registered
A-107 editor image. Orange outlines come from the coordinated Floor 5 model.
Turn on **Saved Floor 6 outlines** to compare with the existing trace geometry.

| Feature | Result in the shared grid |
| --- | --- |
| Service stair | 83% of the Floor 6 flight sample lies above the Floor 5 slab opening. Its centre is 0.24 m away, mostly towards the rear. The west approach is shown separately. |
| Lift shaft | 89% of the Floor 6 shaft sample lies above the Floor 5 opening. The centres are about 0.07 m apart. The registered Floor 6 trace primarily follows the smaller car symbol. |
| Front terrace | The paving sits over the Floor 5 main slab in this comparison. The set-back room wall is about 2.29 m behind the Floor 5 slab front edge. The terrace paving reaches to about 0.27 m behind that edge. |
| Light court | 97% of the Floor 6 open-to-below outline lies over the A-106 Master Bath Court roof outline. The centres are 0.27 m apart, mostly across the building. |

The A-203 section schedule places Floor 6 finish 3.508 m above Floor 5 finish.
The section dates and plan registration still limit the accuracy of these
comparisons. In particular, the Floor 6 lift sill is partly obscured and the
court roof section and terrace construction remain unresolved.

The [native-pixel samples](../house-plan/_reconstruction/floor6-alignment.json)
are separate from the authored room traces. Rebuild this offline review and
run its regression checks from CMD with the existing room environment.

```cmd
.venv\Scripts\python.exe tools\inspect_floor6.py
.venv\Scripts\python.exe -m unittest discover -s tests -p test_floor6_alignment.py
.venv\Scripts\python.exe tests\floor6_alignment_browser.py
```

## Furnished preview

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

## Interior wall review

In the [whole-building viewer](../.asset-work/building-reconstruction/index.html#floor=floor6&walls=f6),
**F6 interior wall review** shows six saved footprints in teal and 22 A-107
runs in blue. The first pass covers the court wall piers, stair and closet
returns, corridor beside the shed roof, and lift enclosure. Authored wall
footprints take priority. The new masonry clears the traced stair, lift,
court and terrace areas and the saved door and window spans. Switch to
**Source plan** to inspect the individual runs. **Cutaway** lowers the
review solids from their provisional 2.78 m height.

Use the checkbox to compare with the existing furnished shell. Heavy
markup conceals some Room II partition faces. The source footprints and
review notes are in [the A-107 wall inputs](../house-plan/_reconstruction/floor6-interior-a107.json).
Rebuilding the whole-building preview captures those inputs with the Floor 6
study. Earlier snapshots without a wall review still open in their original mode.

## Red wall markup (2026-12-29)

`house-plan/_base-floorplans-v2/9E71-6th-redwall-guides.png` now sets every
Floor 6 wall in the overview, the room studies and the building study. The
6 saved Wall annotations are superseded. The estimated terrace parapet
stays.

The plan has 11 doors and 14 windows: five rear and nine onto the light court.
The interior walls match the reviewed alignment of the court, lift, stair and
terrace within about 12 px. The outer walls were drawn slightly off, so the
extractor moves the rear wall 25 px onto the Floor 5 rear face and drops the
front parapet, which ran 27 px past the Floor 5 front face. See
[red-wall-markup.md](red-wall-markup.md#floor-6-options).

One correction, `floor6-red-correction-01`, adds the east terrace door below
the II bath. Its white line is too faint to read.
