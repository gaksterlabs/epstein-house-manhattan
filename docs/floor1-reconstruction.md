# Floor 1 furnished previews

Built 2026-12-14. The six remaining labelled rooms, C/E/F/G/H/I, now have dedicated
offline 3D studies alongside A, B and D. A combined floor preview brings together
the nine rooms, all 19 saved physical spaces, 169 schematic objects and 297 photo
references. Room links appear above every preview. The grand staircase and its
separate floor 2 gallery remain available in D and in the floor overview.

The current [building preview](specifications/building-reconstruction.md) reuses
this same assembly, including its detailed walls, fittings, furnishings and stairs.
Rebuilding the building does not require previously exporting these room pages.

## Install, build and open

Use the existing room environment from `requirements-rooms.txt`; installation
instructions are in the project README. Save any editor drafts first. Double-click
`3d-models\preview-floor1.cmd`, or run from the project root:

```cmd
.venv\Scripts\python tools\reconstruct_floor1.py
```

Open `.asset-work\floor1-reconstruction\index.html` in Chrome or Edge. No server
or network is required. The navigation links open each larger room preview in
the same tab. **Overview**, **Top view**, orbit/zoom, **Cutaway**, original photo
links and saved camera estimates work throughout. The floor overview adds
**Room labels** and labelled physical regions in **Plan alignment**. Select a
room letter for a link to its detailed preview. **Floor 2 landing** hides or
restores the grand-stair gallery. **At the stairs** and **From floor 2** retain
their focus on Room D even in the full floor view.

The room-specific outputs remain at
`.asset-work\room-<letter>-reconstruction\index.html`. A single room can also be
rebuilt with the existing command, for example:

```cmd
.venv\Scripts\python tools\reconstruct_room.py --config house-plan/_reconstruction/room-g.json --output .asset-work/room-g-reconstruction
```

Use the floor launcher to refresh all room navigation links together. Rebuilding
with the single-room config produces that room's standalone study.

## New rooms and evidence

Counts describe selected/displayed source records, not verified architectural
measurements. More than one record can describe one physical fitting.

| Room | Photo references | Displayed objects | Supported openings | Photo-guided interpretation |
| --- | ---: | ---: | ---: | --- |
| C | 22 | 11 | 2 | Powder-room vestibule, separate WC, metal-legged vanity, basin, tall mirror, upholstered bench and wall pictures. EFTA00000043-50 and EFTA00000903-911 support the arrangement. |
| E | 17 | 14 | 2 | Separate WC, vanity/basin, striped bench, mirror, clock and dark picture panels. EFTA00000058-63, EFTA00000788-791 and EFTA00000933-937 provide the main views. |
| F | 32 | 32 | 6 | Dining table, eight patterned chairs, fireplace, consoles, gong, curtains and two window bays. EFTA00000064-68, EFTA00000783-786 and EFTA00000938-951 support the main arrangement. |
| G | 29 | 21 | 7 | Kitchen/servery partitions, rounded peninsula, stools, sink cutouts, range/hood, refrigerators, oven-like stainless unit and cupboards. EFTA00000070-74, EFTA00000955-966 and EFTA00001446-449 provide the main views. The saved “Dumbwaiter” footprint is displayed as a schematic double oven based on its linked photograph; the annotation name is unchanged. |
| H | 14 | 4 | 1 | Pantry cupboards with a counter gap, stool and optional step ladder. EFTA00000798-799 and EFTA00000971-975 show the cabinetry and room proportions. |
| I | 21 | 3 | 1 | Three coat rails/shelves with schematic hanging garments, wood-toned walls and floor. EFTA00000082-87 and EFTA00000976-984 show the cedar-lined coat room. |

The combined preview also displays eight selected shared-area fittings: B's
toilet, shower, basin, storage drawers and wall drawing, the two entrance picture
panels and an umbrella container. EFTA00000036, 00000038-39 and 00000829 were
visually checked for these details. Small objects are controlled by **Small
details**. Their stable internal IDs and display roles are stored in
`house-plan/_reconstruction/floor1.json`.

The shared shell includes Corridor, Entry Hallway, two vestibules, Service
Corridor, Service Lift, Elevator, Service Stairs, B Bathroom and B Storage.
The elevator remains a shaft opening. Shared door and passage markers retain
their structural candidate cuts and illustrative leaf poses. Four markers
deliberately unbound in the dedicated rooms (OpenSpace_05/07 entrance reveals
and OpenSpace_10/11 bay evidence) stay plan evidence rather than adding implicit
cuts to those rooms. The overview retains all 47 saved opening/passage records,
with 43 interpreted openings and these four plan-only records. The kitchen-to-
dining door cuts through both room walls. The service corridor finish extends to
the kitchen partition so the building preview's Walk mode can reach the service
stair landing. See [decision 0056](decisions/0056-floor1-walk-passages.md).
The standalone Floor 1 overview shows the service stair as a reference region.

The Entry Hallway has a sunken street landing and eight limestone steps up to
the floor. The landing is 1.32 m below the floor, from Despont sheets A-206 and
A-291 (EL 0 ft 8 in against EL 5 ft 0 in). The steps fill the saved `Stairs_02`
marker and the two street doors start at the landing. Landing depth, lining
walls, handrails and the mat are estimates from the Entryway photographs. The
saved region, markers and door records are unchanged. See decision
[0050](decisions/0050-entry-steps-and-street-level.md).

Room D shows the bronze figure that hangs on a rope in the stair well, with its
lace dress and veil. Its size is from the auction listing; position and height
are photo-led estimates. See decision
[0049](decisions/0049-hanging-sculpture.md).

## Geometry choices and remaining uncertainty

The new room configs explicitly select current physical spaces. The builder
reads authored boundaries and corrections directly, so it does not require
regenerating room crops before a build. The coarse C/E outlines stop before
their photographed doorway reveals, and F/G outlines omit the tagged window
bays. Small, explicit shell extensions supply these areas. The original source
outline remains available in the scene and all authored coordinates are
unchanged. Window heads/sills, clear ceiling heights, material colours, furniture
heights, trim and detailed profiles are preview estimates.

The two WC partitions and the kitchen partitions are built from reviewed saved
wall runs. Entrance doors explicitly clear overlapping return-wall corners;
other hosts retain their walls. F's two bay windows and G's window are shortened
by 12 cm at each end in the generated geometry to clear bay corners. Saved spans
are preserved. The kitchen counter excludes its selected sink, refrigerator and
range footprints so it does not fill the fitted equipment. The powder-room
vanities similarly leave basin openings. These are explicit config bindings,
not rules inferred from object labels at runtime.

Room I has the only room build warning: its current corrected footprint differs
from the old legacy model by approximately **19.8 cm**. The preview follows the
saved correction; no annotation is moved to fit the old model. The combined
preview keeps that warning visible. The overview joins dedicated room geometry
to a shared-space shell; boundary-derived walls in the shared areas remain
structural interpretations. Use the individual room views and source photos for
closer review rather than treating the floor overview as a surveyed model.

The new clear wall-height estimates are 3.15 m in C/E/H/I and 3.55 m in F/G.
Door heads are estimated at 2.55 m in C/E and 2.35 m in F/G/H/I. Saved camera XY,
heading and source links are preserved at the existing illustrative eye height;
views are not photographically calibrated. Existing A/B/D height assumptions
and the Room D grand-stair interpretation are retained. Detailed surfaces use
geometric materials, not copied photo textures. Authored floor-covering
assignments and original samples are preserved but are not adopted as textures
by this study.

## Snapshot, replay and preservation

The floor builder reads the annotation database once in a read-only SQLite
transaction. The master snapshot stores that shared annotation/history payload
once, with frozen room configs and current physical-space geometry. Source
hashes are checked around capture and during replay. The builder never changes
live annotations, cameras, boundaries, source photos or the original viewer.
Outputs and snapshots remain ignored under `.asset-work`.

Take `snapshot_path` from the combined preview's `report.json`:

```cmd
.venv\Scripts\python tools\reconstruct_floor1.py --snapshot .asset-work/floor1-reconstruction/snapshots/<SHA256>.json --output .asset-work/floor1-replay
```

This rebuilds all nine room previews plus the overview from the frozen input,
without reading newer database records. Required source assets must still match
their hashes. Individual room snapshots use `tools\reconstruct_room.py --snapshot`
as before. Earlier A/B/D configs and snapshot formats remain supported.

## Verification

```cmd
.venv\Scripts\python -m unittest discover -s tests -p "test_*reconstruction*.py"
node --test tests\walkthrough.test.cjs tests\index.test.cjs
node tests\reconstruction-browser.cjs floor1
node tests\reconstruction-browser.cjs room-c
node tests\reconstruction-browser.cjs room-e
node tests\reconstruction-browser.cjs room-f
node tests\reconstruction-browser.cjs room-g
node tests\reconstruction-browser.cjs room-h
node tests\reconstruction-browser.cjs room-i
```

Run the same browser command for `room-a`, `room-b` and `room-d` for regression
coverage. Geometry checks cover connected shell extensions, multipart outlines,
counter cutouts, explicit return-wall clearance, all nine room selections,
supported openings, the elevator shaft, the retained grand stair and read-only
snapshot capture. Browser checks exercise WebGL, orbit, evidence selection,
photo loading, saved viewpoints, room links, labels, cutaway, gallery visibility,
alignment and compact layouts. Screenshots remain local in
`.asset-work\browser-previews\`.

## Red wall markup (2026-12-28)

`house-plan/_base-floorplans-v2/9E71-1st-redwall-guides.png` now sets every
Floor 1 wall. It uses door symbols: 24 doors and 6 windows. The front door gap
is a door, not a window. The scan's own red ink (the F, D and B letters and
old room outlines) is darker than the paint, so this floor extracts with
`red_value_min=175`. Two `add_door` corrections set the diagonal doors through
the oval room B wall. See [red-wall-markup.md](red-wall-markup.md).
