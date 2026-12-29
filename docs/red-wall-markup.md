# Red wall markup

A red wall plan sets every wall of a floor in the 3D previews: the room
studies, the floor overview and the building study. It replaces walls built
from Wall and Wall polygon annotations and from room outlines. Saved
annotations are not changed.

Floors in use: Floors 1 to 6.

## Drawing a red wall plan

- Export at 1,600 x 2,800 px, aligned to the footprint guide, as
  `house-plan/_base-floorplans-v2/9E71-<floor>-redwall-guides.png`.
- Paint every impassable wall solid red. Pale red also counts as wall.
- Leave a gap in the red at each door, window and open passage.
- Mark each door with a green door symbol (leaves and arcs) at its gap.
  A symbol beside a room-sized gap (deeper than 120 px) or a notch with red
  on a face is ignored, so hatched elevator cars do not become doors.
- Paint red on top of the old marker outlines. Black ink is not read as
  wall, so a wall left unpainted under black ink is open.
- Street and rear wall gaps become windows automatically. A face gap with a
  door symbol, such as the front door, is a door.
- A gap with no door symbol is an open passage, full height.
- Other colours (orange fireplaces, highlight fills, guide lines, labels) are
  ignored. Keep highlight fills away from pure green line work.

Floor 3 uses the older white-lines style: a white line across each gap marks
the opening. New plans use door symbols.

Floor 5 uses both. Its white lines mark the windows and most doors, and a
green symbol adds a door only where no white line marks it. See
[Floor 5 options](#floor-5-options).

## Extract and build

```cmd
.venv\Scripts\python tools\red_walls.py floor2 house-plan/_base-floorplans-v2/9E71-2nd-redwall-guides.png --preview .asset-work\floor2-redwalls.png
.venv\Scripts\python tools\reconstruct_floor2.py
```

Review the preview image. Red is wall, green is a door head, blue is a
window, magenta is a marker with no red at both ends.

The extractor writes `house-plan/_reconstruction/<floor>-redwalls.json`. It
pins the plan's SHA-256. The build refuses a changed plan until you extract
again. Re-extraction keeps the marker style, the `corrections` list and any
parameter overrides.

If the scan has its own red ink (old marker outlines or room letters), raise
the red brightness cutoff for that floor. Floor 1 uses this:

```cmd
.venv\Scripts\python tools\red_walls.py floor1 house-plan/_base-floorplans-v2/9E71-1st-redwall-guides.png --set red_value_min=175
```

A floor builder uses the plan once its script calls `red_walls.capture_spec`
and `red_walls.apply_floor`. Floors 1, 2 and 3 do, and the shared builder
for Floors 4 to 6 does once a floor has a red wall spec. Floor 5 applies red
after its reviewed A-106 shell, so red replaces the reviewed walls too.

## Floor 5 options

Floor 5 is set back from the street and rear, has bay windows at the front
and windows onto the light court. It sets these parameters with `--set`:

| Parameter | Floor 5 value | Effect |
| --- | --- | --- |
| `red_value_min` | `175` | Ignores the scan's red ink (FF letters, CC and FF outlines) |
| `dim_paint_zones_px` | `[[199,2400,1400,2500],[335,1835,362,1872]]` | Keeps the base cutoff where paint lies over dark hatching: the front wall and bays, and one jamb in Room FF |
| `face_rear_px`, `face_street_px` | `483.5`, `2431.5` | The Floor 5 rear and front faces. `null` turns a face off |
| `white_line_openings` | `true` | Reads white lines as openings. Face gaps are then not searched, and lines longer than `max_marker_px` (400) are guide lines |
| `window_zones_px` | `[[200,1220,915,1760],[200,2440,1400,2520]]` | White lines inside these boxes are windows: the light court walls and the front bays |

A white line within `window_face_distance_px` (45) of a face is a window. A
green symbol door within 24 px of a white-line opening is dropped as the same
door.

## Floor 6 options

Floor 6 reads green door symbols and white lines. Its outer walls were drawn
slightly off, so outline fixes move them onto the Floor 5 shell. Interior
walls stay as painted.

| Option | Floor 6 value | Effect |
| --- | --- | --- |
| `clear_zones_px` | rear caps, front parapet, five ink boxes | Erases paint inside each box `[x0, y0, x1, y1]` |
| `shift_zones_px` | `[[190,458,1410,484,0,25]]` | Moves the rear wall 25 px onto the Floor 5 rear face (y 483.5) |
| `face_rear_px` | `483.5` | Rear wall gaps are windows |
| `face_street_px` | `null` | The terrace front has no windows; its gaps carry door symbols |
| `white_line_openings` | `true` | White lines are openings |
| `face_windows_with_lines` | `true` | Rear gaps, which have no white lines, are still windows |
| `window_zones_px` | `[[230,1185,925,1785]]` | White lines on the light court walls are windows |

The terrace parapet is erased from the red walls, so the 0.96 m estimated
parapet stays. The ink boxes remove the scan's red outlines and II letters
around Room II. Floor 6 keeps the normal brightness cutoff, because some of
its paint is semi-transparent and as dim as the ink.

`window_faces_px` adds window faces anywhere: `[axis, edge_px, step, lo_px, hi_px]`.
Floor 6 does not need it, because its court gaps have white lines.

## Heights

| Gap | Wall kept |
| --- | --- |
| Door | Above the head: the floor's door height, or the tallest saved door or open space inside the gap |
| Window | Below the sill and above the head (the floor's window estimates) |
| Passage | None |

## Review lists in each floor report

`report.json` in the floor's preview folder has a `red_walls` section:

- `openings_overlapping_red_walls`: saved doors, windows and open spaces that
  overlap red wall by 0.1 ft or more, within their own height. Use it for the
  annotation sweep. An open space that overlaps by about the wall thickness is
  blocked by red.
- `unbounded_markers`: markers with no red jamb at both ends. They stay open.
- `superseded_wall_annotations`: Wall objects the build now ignores.
- `corrections`: owner corrections, such as Door_13 into the Floor 3 P suite
  shower, and the east terrace door on Floor 6. Extraction stops if a correction no longer crosses red; delete that
  correction once the paint is fixed.

## Corrections

Add a correction to the spec's `corrections` list, then extract again.

| Action | Use | Fields |
| --- | --- | --- |
| `open_door` | Red closes a real door. The build cuts the red along the line, 36 px wide unless `depth_px` gives the wall thickness. | `line_px`, optional `depth_px` |
| `add_door` | A marked gap that the symbol search cannot read, such as a diagonal door through a curved wall. | `line_px`, `depth_px` |
| `add_wall` | A wall the plan leaves unpainted. List it before any `open_door` that cuts through it. | `line_px`, `depth_px` |

A correction replaces any automatic opening at the same gap.

Door leaves still come from the saved door objects.
