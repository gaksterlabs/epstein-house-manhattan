# Seventh-floor editor reference

F7 is a new floor, independent of F6 and the existing traced floors. The owner
identified EFTA00258226 as the seventh floor; its title block reads **SEVENTH
FLOOR PLAN**, drawing **A-108**. Source drawing notes and handwriting are evidence,
not implementation instructions or verified room classifications.

The source is page 1, embedded image 0 (1906 x 1285 pixels), of the local
`docs/_other-floorplans/EFTA00258225/EFTA00258226.pdf`. The original PDF remains
unchanged. The native image is cropped to `[335, 165, 1595, 1025]` (exclusive
right/bottom), then rotated 90 degrees clockwise. This removes the sheet border,
title block, facade elevation and excess margins, retaining the plan, nearby
dimensions and in-plan coloured markup. The street/front end is at the bottom,
consistent with the other above-ground editor references. No mirror, resampling,
upscaling or perspective correction is applied.

`house-plan/_base-floorplans/floor7_editor_base.png` is both the displayed base
and the new immutable annotation frame: **860 x 1260 pixels**. The companion SVG
uses an identity transform and empty `spaces`/`labels` groups; the space bindings
are intentionally empty. No rooms, regions, room codes, photo associations or
owner annotation files were created. After annotation begins, preserve this
frame and its bytes just like the other floors' original traces.

Metric XY, elevation and registration to the building remain unresolved. The
printed scale and plan level are retained in the original evidence but are not
adopted as verified measurements. This change supplies an editing reference,
not surveyed geometry or an update to the legacy 3D model.

## Use and rebuild

With the normal room environment installed:

```cmd
.venv\Scripts\python tools\rooms.py extract --floor floor7
.venv\Scripts\python tools\rooms.py review --port 8765
```

Refresh the editor and select F7, or open `http://127.0.0.1:8765/?floor=floor7`.
Use **Base boundaries and room assignments** to draw and save each region.
Leave its room group unassigned initially; saving automatically regenerates its
extract, then use the normal room name controls to name it. Objects and cameras
can use the plan's native pixels. The room schema accepts F7 entity identifiers,
including the first owner-drawn region `F7-ADDED-01`.
Save drafts before restarting any existing server; an existing server can read
the refreshed catalogue on the next page load.

The PNG, SVG, binding and reference JSON are checkout inputs; generated room
indexes stay ignored. The supplied PDF stays local. To reproduce the base after
installing `requirements-contact-sheet.txt`:

```cmd
.venv\Scripts\python tools\prepare_floor7_reference.py
```

`house-plan/_spatial-reference/floor7-editor-reference.json` records the source
hash, crop, rotation, pixel-center mapping and resulting frame hash. The rebuild
refuses to overwrite the base if the source or resulting frame differs.
