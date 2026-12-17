# Bedroom spiral stair, floors 2–4

The current building generator reconstructs one octagonal stair system, using
the owner's 2026-12-15 clarification that the lettered Spiral regions help map
photographs and are not individual rooms. Their identities, names, native
outlines, corrections and photo assignments remain intact. The 3D interpretation
removes inferred radial walls and substitutes one perimeter with floor access.
Explicit authored wall annotations remain evidence and are not deleted.

## Drawing evidence

The ten supplied single-page PDFs were rendered and reviewed locally. A-216
([EFTA00258236](../_other-floorplans/EFTA00258236.pdf)) and A-217
([EFTA00258238](../_other-floorplans/EFTA00258238.pdf)) show the vertical stair
sequence. A-218 ([EFTA00258240](../_other-floorplans/EFTA00258240.pdf)) and A-219
([EFTA00258241](../_other-floorplans/EFTA00258241.pdf)) show the octagonal plan,
winders and floor access. A-217a
([EFTA00258239](../_other-floorplans/EFTA00258239.pdf)) shows landings and typical
tread/soffit construction. A-216a
([EFTA00258237](../_other-floorplans/EFTA00258237.pdf)) is context above F4;
it does not establish another bedroom-stair flight to F5. The remaining detail
sheets 243, 244, 245 and 248 inform schematic wood/handrail construction; their
decorative moulding profiles are not reproduced exactly.

| Location | Drawing elevation | Adopted rise/count |
| --- | --- | --- |
| F2 elevator vestibule | 21 ft 11 5/8 in | Starting building level |
| Stair base | 23 ft 9 in | 21 3/8 in / 0.542925 m; 3 access risers |
| First intermediate landing | 33 ft 3 in | 16 risers from raised base |
| F3 | 40 ft 11 3/4 in | 13 risers from intermediate landing |
| Second intermediate landing | 48 ft 10 1/4 in | 13 risers above F3 |
| F4 | 57 ft 11 1/2 in | 15 risers from intermediate landing |

A-217's rounded per-riser notes do not sum exactly to all marked levels.
Each flight uses the marked riser count with a uniform rise calculated from its
two marked elevations. Building Z is rebased by subtracting 5 ft / 1.524 m.
The model has 57 winding risers plus three vestibule access risers.

## Interpretation and limits

Configuration lives in `spiral_reconstruction` in
`house-plan/_reconstruction/building.json`. An estimated common XY centre
(12.65, 14.18 m), outer apothem 1.94 m and inner apothem 0.62 m reconcile the
existing approximate floor registrations. The open well and flat octagonal
faces follow the plan form. Two winding flights per storey connect via a flat
intermediate landing; the floor landing closes the west sector. Angular tread
spacing, landing extents, entrance poses (especially F4's northwest vestibule),
the radial placement of the F2 access steps, rail profiles and colours remain
interpretations requiring visual refinement. No photo assignment is required.

F3/F4 slab openings clear the whole flight route and central well, retaining
the floor landing. F2 retains the floor under its raised stairs and opens the
central well. Surface overlays are clipped to the same slab so they cannot
hide a void. Flights belong to their lower floor, with upper endpoints exactly
at the next schedule level; they stay visible when Objects is disabled.
Exploded mode intentionally separates floor groups, breaking the visual joins.
The focused review starts stacked. Cutaway hides tall walls, not stair geometry.
Full-height perimeter walls continue through each storey; the ceiling cap,
precise panelling and detailed joinery remain unfinished.

The building capture hashes all ten source PDFs and freezes the interpretation,
floor data and annotations. Existing snapshots without `spiral_reconstruction`
continue to use the earlier structural-core interpretation. The furnished F3
overview shares the corrected shell/void interpretation; detailed winding
geometry is displayed in the building and focused stair reviews.

## Build and verification

Install `requirements-rooms.txt` into the room environment as described in the
root README, then run from the repository root in CMD:

```bat
.venv\Scripts\python tools\reconstruct_building.py
.venv\Scripts\python -m unittest discover -s tests -p test_spiral_stairs.py
.venv\Scripts\python -m unittest discover -s tests -p test_building_reconstruction.py
.venv\Scripts\python -m unittest discover -s tests -p test_floor3_reconstruction.py
node tests\building-reconstruction-browser.cjs
node tests\spiral-stair-browser.cjs
```

Open `.asset-work\spiral-stair-reconstruction\index.html` for the connected stair,
or `.asset-work\building-reconstruction\index.html` for its building placement.
Both are offline HTML. Their `report.json` files identify the frozen snapshot and
build sources. Replay using `--snapshot <saved snapshot.json>` and an output
subdirectory of `.asset-work`. Browser checks save review images under
`.asset-work\browser-previews`.
