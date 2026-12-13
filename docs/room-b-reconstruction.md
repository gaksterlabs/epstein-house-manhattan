# Room B 3D review

Built 2026-12-13 from the saved first-floor annotations using the existing room
reconstruction workflow. The study contains 38 selected plan records, 32
schematic furnishings/fixtures, 39 associated photographs and all 39 saved camera
estimates. Four openings are supported: Door_12, Door_13, Window_01 and the
OpenSpace_03 entrance passage. There are no build warnings; two individual
viewpoints carry placement warnings and remain available for photograph-only
inspection. Eight camera estimates lie outside the B outline and are retained.

## Build and open

Install the existing room environment as described in the project README, then
double-click `3d-models\preview-room-b.cmd`, or run from the project root:

```cmd
.venv\Scripts\python tools\reconstruct_room.py --config house-plan/_reconstruction/room-b.json --output .asset-work/room-b-reconstruction
```

Open `.asset-work\room-b-reconstruction\index.html` in Chrome or Edge. Orbit,
top view, cutaway, plan alignment, evidence selection and estimated photograph
viewpoints use the same controls as Room A. Rebuilding requires no further
photograph analysis. Only saved records are consumed; save editor drafts first.

The builder reads SQLite in a single read-only transaction. It does not alter
the live annotations, room geometry, original photographs or original model.
Generated previews and snapshots remain ignored under `.asset-work`.

To replay frozen input, take the relative snapshot path from the build's
`report.json` and run:

```cmd
.venv\Scripts\python tools\reconstruct_room.py --snapshot .asset-work/room-b-reconstruction/snapshots/<SHA256>.json --output .asset-work/room-b-replay
```

## Interpretation for review

`house-plan/_reconstruction/room-b.json` holds the stable selected IDs, explicit
opening bindings, display roles and estimates. The round perimeter and bay come
from the existing approximate F1-B trace. The adapted outline agrees with the
legacy model within approximately 2.1 mm; this checks coordinate consistency,
not architectural accuracy.

Each door binds to a reviewed group of curved perimeter segments. The straight
saved spans remain intact and cuts apply across the selected segments together,
retaining lintels. Their maximum distances from the traced curve are about
17 cm and 30 cm, accepted by B's explicit 30 cm display tolerance. These are
reconstruction interpretations. The window is projected to the bay's end wall
and shortened by 13 cm and 20 cm to clear its corners without changing the
saved marker. OpenSpace_03 cuts only its explicitly selected perimeter hosts;
other open-space records remain selectable plan evidence. The traced bay is
already connected to the round room.

The desk, circular table/rug, seating, curved shelving and remaining objects use
schematic geometry. Wall/object heights, 2.1 m opening heads, door poses,
camera height/pitch and perspective remain estimates. The neighboring bathroom,
storage and corridor are outside this room shell; associated photos remain
browseable. No camera was repositioned or recalibrated.

## Verification

```cmd
.venv\Scripts\python -m unittest discover -s tests -p test_reconstruction.py
node tests\reconstruction-browser.cjs room-b
node tests\reconstruction-browser.cjs
node --test tests\walkthrough.test.cjs tests\index.test.cjs
```

The 29 reconstruction tests cover source preservation, replay, single/curved
wall opening cuts, explicit passages and lintels. Browser workflows check both
Room B and Room A, including WebGL, native orbit, labels, plan/evidence
selection, original-photo loading, exact saved viewpoints, warnings and compact
layout. Screenshots remain local in `.asset-work\browser-previews\room-b-*.png`.
