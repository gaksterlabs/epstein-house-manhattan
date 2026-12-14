# 3D review bundle 2.19.0

[Open all reviews](index.html). Eleven ready-to-open reviews include the ten-level
building, furnished first-floor overview and Rooms A–I. Embedded Three.js runs
offline in Chrome/Edge. Keep this directory in the checkout: source-plan images
and original photo URLs resolve to project files. Install the reference assets
using the project README for original photographs. Acquired EFTA photos and
working caches are not bundled here.

`manifest.json` pins every packaged file. `replay-inputs.zip` retains each exact
frozen input at the snapshot path recorded by its review's report. Extract it
into this directory to restore those JSON inputs. Rebuild into `.asset-work`,
preserving the published reviews. For example, from the project root:

```cmd
.venv\Scripts\python tools\reconstruct_building.py --snapshot "3d-models/reviews/2.19.0/<building snapshot path>" --output .asset-work/building-replay
.venv\Scripts\python tools\reconstruct_floor1.py --snapshot "3d-models/reviews/2.19.0/<floor1 snapshot path>" --output .asset-work/floor1-replay
```

The source references required for replay are pinned in each report/snapshot.
Room configs, wall/camera dimensions, provisional registrations and the Cellar
elevator discrepancy remain estimates as described in the project specifications.
The archive also includes the individual room inputs for standalone replay with
`tools/reconstruct_room.py --snapshot ... --output .asset-work/room-replay`.

To create a new version after rebuilding all working previews:
`.venv\Scripts\python tools\package_3d_reviews.py --version <new-version>`.
Existing release directories are never overwritten.
