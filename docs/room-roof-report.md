# Roof-level editor reference

ROOF is a separate selectable reference from the owner-supplied
`docs/_other-floorplans/new-acquires/EFTA00258227.png`. Its title block reads
**ROOF PLAN**, drawing **A-109**. Drawing notes are source evidence, not instructions
to implement building work or classify editor regions.

The native PNG is 2979 x 2068 pixels. Crop `[245, 280, 2505, 1620]` (exclusive
right/bottom) removes the title block, facade elevation, sheet border and excess
margins while retaining the plan and nearby dimensions. A 90-degree clockwise
quarter-turn puts the street/front at the bottom, consistent with F7 and the
other above-ground references. There is no mirroring, interpolation, upscaling
or perspective correction. The original PNG remains unchanged.

`house-plan/_base-floorplans/roof_editor_base.png` is both the displayed reference
and the independent **1340 x 2260 pixel** annotation frame. The SVG maps directly
to those pixels and has empty `spaces`/`labels` groups. The bindings are empty:
the numbered ROOF areas printed on the source are not traced or assigned as
editor regions. The owner will draw and name regions in the editor.

Metric XY, building alignment and elevation remain unresolved. Printed levels
and scale are not adopted as verified measurements. No access openings, walkable
geometry, photo positions or legacy 3D model changes are inferred.

## Existing Roof references

The existing `ROOF` identity is promoted from a collection-only level into the
floor catalogue. Its former null-plan record is preserved in the reference JSON
as provenance; it is removed from the separate unplanned-level list to prevent
a duplicate identity. `ROOF-REFERENCES`, `SERVICE-F6-ROOF`, their memberships and
the existing F6-to-Roof connection remain intact. The connection is retained as
authored evidence; this plan does not resolve its route through F7.

## Use and rebuild

```cmd
.venv\Scripts\python tools\rooms.py extract --floor roof
.venv\Scripts\python tools\rooms.py review --port 8765
```

Refresh the editor and select **ROOF**, or open `?floor=roof`. Under **Base
boundaries and room assignments**, draw a physical region, leave its room group
unassigned and save with reviewer, evidence and notes. Saving regenerates its
extract; the first region receives `ROOF-ADDED-01`. Select and name it using the
normal room controls. No owner boundary or correction files are seeded.

The PNG, SVG, bindings and reference JSON are checkout inputs. Generated room
indexes stay ignored. Save drafts before restarting any existing review server.
The current server reads the refreshed catalogue on the next page load.

```cmd
.venv\Scripts\python tools\prepare_roof_reference.py
```

The rebuild uses Pillow in the room environment and the unchanged supplied PNG.
`house-plan/_spatial-reference/roof-editor-reference.json` records the source and
frame hashes, crop, rotation and pixel-center mapping. Rebuild refuses to replace
the saved frame if the source or resulting hash differs. Preserve the frame's
path and bytes after annotation begins.
