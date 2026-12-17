# Room D: entry hall and grand staircase

Built 2026-12-14 as a local, offline study. Three connected wooden flights and
two turning platforms ascend from F1 to the floor 2 gallery. The gallery slab
ends beside the stair: the full flight route and central well remain open.
The original building preview and authored review records are preserved.

## Build and inspect

Install the room environment from `requirements-rooms.txt` as described in the
project README. Save editor drafts, then double-click
`3d-models\preview-room-d.cmd`, or run:

```cmd
.venv\Scripts\python tools\reconstruct_room.py --config house-plan/_reconstruction/room-d.json --output .asset-work/room-d-reconstruction
```

Open `.asset-work\room-d-reconstruction\index.html` in Chrome or Edge. No server
or network is required. Drag to orbit and scroll to zoom. **At the stairs** and
**From floor 2** provide illustrative inspection views. **Floor 2 landing** hides
or restores the gallery, guard and schematic library to expose the hall below.
**Cutaway** lowers perimeter walls but retains the complete stair. Turn it off
for the tall shell; **At the stairs** gives an interior view through that shell.
Select the staircase for its linked evidence. The photo browser includes all
46 Room D photographs and 13 mezzanine references. The 45 saved F1 cameras are
preserved; upstairs references remain unplaced in this study.

The preview contains 22 selected annotations, 17 schematic furnishings and two
supported entrance passages. The three stair annotations produce connected
flights rather than solid rectangular placeholders. The builder reads a single
SQLite transaction in read-only mode and never saves annotations or cameras.

## Evidence and interpretation

| Evidence | Use in this study |
| --- | --- |
| Owner-supplied `docs/_other-floorplans/EFTA258284.pdf`, page 1 | Visually inspected. Its actual stamp is **EFTA00258300**, drawing **A-291, Entry Hall 1-15, Section and Stone Details**. It shows limestone entrance steps and stone profiles, with ground/entrance datums around 0 ft 8 in and 5 ft. These are not a dimensioned section of the three-flight wooden grand stair; their step dimensions are not transferred to it. |
| F1 plan and saved Stairs_03, Stairs_05, Stairs_04; EFTA00000055 | Ascent starts on the viewer's left when facing the fireplace: image-left along the upper edge, image-down along the left wall, then image-right along the lower edge. Each flight binds to its original internal annotation ID. |
| F2 registered plan / F2-UNLABELLED-001 | Confirms the stair hall, open well and gallery on the right of the arrival flight. The gallery outline is an explicit interpretation in the F1 frame, not a new F2 registration. |
| EFTA00000053, 00000054, 00000826 | Overall flight arrangement, open sloping soffits, wood treads, scroll rails and hall furnishings. |
| EFTA00000089, 00000090, 00000820 | Flight/landing junctions, wooden nosings and ornamental metalwork. |
| EFTA00000129, 00000130, 00000131 | Upper gallery guard, bookcases and blue upper wall fields. |
| EFTA00258228 / EFTA00258229 and `level-elevations.json` | Ground finish at 5 ft and second floor at 21 ft 11 5/8 in: candidate ground-relative rise **5.172075 m**. Adopted only in this study; active floor adapters are unchanged. |

Source files and every available photograph are checksummed in the frozen input.
The PDF's text extraction is poor; the interpretation above follows its rendered
page, labels and stone section rather than its filename or OCR.

The ascent direction was corrected against EFTA00000055 on 2026-12-14. The
flight order, travel directions, inner rail sides, turning-platform order and
gallery guard opening now follow that photograph. Stair footprints, saved
annotations and camera estimates are preserved. Rebuild the current previews
to apply this correction; the released 2.19.0 review bundle is a frozen snapshot.

The model uses **34 estimated risers**, split **12 / 10 / 12**, giving about
152 mm per riser. The photo views support the arrangement and material families;
they do not establish a surveyed count or camera calibration. The nominal clear
flight width is about 1.42 m with estimated goings of 0.287-0.295 m. Two level
turning platforms join flight endpoints at matching elevations. The separate
upper gallery retains its solid landing while the rest of the hall footprint
stays open at floor 2. No ceiling cap is placed across that opening.

The three independently drawn stair rectangles overlap room walls or miss one
another slightly. Explicit flight reconciliation is limited to 30 native pixels;
the largest current Hausdorff adjustment is about 28.16 px (36 cm at the existing
estimated scale). Original annotation coordinates remain intact. Changes beyond
the configured tolerance fail the build and require reviewing the interpretation.

Rounded starting nosings, repeated lyre/scroll rail panels, the 0.94 m guard,
0.20 m gallery slab, 8.1 m shell and 3.1 m passage heads are estimates. Floor
diamond insets, cream armchairs, the octagonal chess table, consoles, fireplace,
blue upper fields and gold mouldings are schematic visual context. The preview
contains geometric materials; it does not invent or apply photo textures.

Saved camera XY/heading estimates are reused at the existing 1.65 m eye height.
Photos taken on the stair will therefore not align vertically as calibrated
camera views. The two inspection buttons are separate illustrative views.
Navigation is free orbit, without collision or constrained walking.

## Replay and verification

Take the snapshot path from `report.json`, then replay without reading newer
database records:

```cmd
.venv\Scripts\python tools\reconstruct_room.py --snapshot .asset-work/room-d-reconstruction/snapshots/<SHA256>.json --output .asset-work/room-d-replay
.venv\Scripts\python -m unittest discover -s tests -p "test_reconstruction*.py"
node tests\reconstruction-browser.cjs room-d
```

Geometry checks cover matching risers/landings, the floor 2 arrival, a clear
upper slab, sloping soffits, rail junctions and rejected disconnected/displaced
inputs. Local integration checks cover read-only source preservation, additional
reference hashes and deterministic snapshot replay. Browser checks cover WebGL,
orbit, stair selection/evidence, upper-floor visibility, both inspection views,
original-photo links, alignment, saved cameras and compact layout. Screenshots
remain local under `.asset-work\browser-previews\room-d-*.png`.
