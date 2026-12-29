# Floor 4 reconstruction

Open the [Floor 4 overview](../.asset-work/floor4-reconstruction/index.html) in
Chrome or Edge. To rebuild, save editor drafts and double-click
`3d-models\preview-floor4.cmd` after installing the
[room environment](../README.md#rebuild-the-current-3d-studies). You can also
build from the project root.

```cmd
.venv\Scripts\python tools\reconstruct_floor4.py
```

Select a room label or one of the W–Z links. Use **Top view** for layout,
**Cutaway** for wall height, **Small details** for smaller fittings and
**Plan alignment** for the source trace and saved markers. The gallery links
to the original photos and offers a 3D viewpoint when the saved estimate fits
the reconstructed room.

| Room | Modelled features | Representative local photographs |
| --- | --- | --- |
| W · Guest Bedroom | Pink walls, bed, cabinet, stools, day lounge, dressing recess and shower | EFTA00000228–234 |
| X · Guest Bedroom and Guest Bathroom | Blue bedroom, bed, sofa and ottoman, shared threshold, bathroom partitions and fixtures | EFTA00000239, EFTA00000246–248 |
| Y · Gym Room | Mirrored walls, cross trainer, upright bike, strength equipment, weights and hanging bag | EFTA00000258–259, EFTA00000626 |
| Z · Meditation Room and Bathroom | Wood-floored exercise room, bikes, stacked mats, rings, bathroom partitions, bathtub and shower | EFTA00000266, EFTA00000269–274 |

The overview includes 17 saved spaces, 116 schematic furnishings and fixtures,
and 130 linked photos in the captured workspace. The name Meditation Room
follows the catalogue. The photographs show exercise equipment. X and Z each
retain two physical components, and the small source overlap between W and
X-02 remains unresolved. See the [registered plan and overlap report](room-floor4-report.md).

Drawing EFTA00258229 places the floor at 16.1417 m above the main first-floor
finish. Interior wall heights, opening heights, finishes, object profiles and
camera poses are estimates. The three unsupported Room Z door spans (07, 10
and 23) remain selectable plan evidence. Door 12 is marked tentative. The
stair-hall opening follows the building's existing estimated cavity.

Rebuild the [building preview](../.asset-work/building-reconstruction/index.html#floor=floor4)
to see the same furnished layout with the connected spiral and service stairs.
Both previews retain the stair cores and lift shaft. The building report flags
where the service stair estimate extends beyond the saved region.

```cmd
.venv\Scripts\python tools\reconstruct_building.py
```

The builder reads the annotation database in one read-only transaction.
`report.json` lists checked sources, the opening review and the snapshot path.
To replay the capture, supply that path and a new output directory.

```cmd
.venv\Scripts\python tools\reconstruct_floor4.py --snapshot .asset-work/floor4-reconstruction/snapshots/SNAPSHOT_HASH.json --output .asset-work/floor4-replay
.venv\Scripts\python -m unittest discover -s tests -p "test_*reconstruction*.py"
node tests\reconstruction-browser.cjs floor4
node tests\building-reconstruction-browser.cjs
```

Doors 07, 10 and 23 in Room Z fill the closet and dressing-area openings wall to
wall. Each has an explicit door-frame partition on its saved line
(`door-07-frame`, `door-10-frame`, `door-23-frame` in `floor4.json`), supported by
the plan and EFTA00000271 and EFTA00000279. Frame thickness and end trims are
estimates. No Floor 4 opening remains unresolved.

## Red wall markup (2026-12-28)

`house-plan/_base-floorplans-v2/9E71-4th-redwall-guides.png` now sets every
Floor 4 wall. It uses door symbols: 24 doors and 8 windows. The plan leaves
the wall between Room Z (4-08) and Room Y (4-07) unpainted but draws a double
door in it. An `add_wall` correction adds that wall, and an `open_door`
correction cuts the double door back out. See
[red-wall-markup.md](red-wall-markup.md).
