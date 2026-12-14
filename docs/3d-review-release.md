# Released 3D reviews

Version 2.19.0, 2026-12-14. Open
[`3d-models/reviews/index.html`](../3d-models/reviews/index.html) in Chrome/Edge.
The versioned bundle includes eleven offline reviews: the ten-level building,
furnished first floor and Rooms A–I. Each includes embedded rendering libraries,
scene data, a validation report and a build summary. The catalog and room links
connect the reviews. These are deliberate release deliverables; `.asset-work`
continues to hold ignored development builds, old snapshots and browser caches.

Original EFTA photographs remain in the existing installable reference
collection. Source-plan images are tracked project assets. Keep the review
directory in the checkout so both kinds of project-relative URL resolve.
The models and source plans can be viewed before restoring the photographs.
The original standalone viewer and GLB/DAE exports retain their previous form.

## Build and package

Install `requirements-rooms.txt` as described in the project README. Save editor
drafts, then rebuild the working studies from a fixed saved-editor database:

```cmd
.venv\Scripts\python tools\reconstruct_floor1.py --database house-plan\_review-snapshots\2.19.0\annotations.sqlite3
.venv\Scripts\python tools\reconstruct_building.py
.venv\Scripts\python tools\package_3d_reviews.py --version <new-version>
```

The 2.19.0 release used the archived 2.19.0 database for both the building and
floor/room captures. The building command normally captures the current saved
live database; replay its packaged frozen input to reproduce the exact release.
The packager validates scene/snapshot hashes, emits correctly rebased local
URLs, compresses exact frozen inputs and writes a checksum manifest. It refuses
to overwrite an existing version. It does not copy acquired photographs, live
SQLite files, browser profiles or arbitrary working-directory contents.

`replay-inputs.zip` uses Git LFS. After `git lfs pull`, extract it into the
versioned review directory to restore the snapshot paths listed by the reports.
Use `--snapshot` with the corresponding builder and write replays into
`.asset-work`. All nine rooms can be rebuilt together from the floor1 snapshot.
The source-reference checksums still apply, so retain/install the pinned
references required by the selected study.

## Verification and limits

Run Python unit discovery with `.venv\Scripts\python -m unittest discover -s tests`.
The reconstruction browser workflow accepts `RECONSTRUCTION_PREVIEW_ROOT` for
the released directory, for example in CMD:

```cmd
set RECONSTRUCTION_PREVIEW_ROOT=3d-models\reviews\2.19.0
node tests\reconstruction-browser.cjs floor1
set RECONSTRUCTION_PREVIEW_ROOT=
set BUILDING_PREVIEW_DIR=3d-models\reviews\2.19.0\building-reconstruction
node tests\building-reconstruction-browser.cjs
set BUILDING_PREVIEW_DIR=
```

The release verification checks every manifest entry, frozen ZIP input,
source-plan/photo URL, room navigation target and real WebGL startup. A fresh
allowlisted checkout includes the new builders/configs, released reviews and
archived editor state. Browser tests use disposable pages and never open the
writable editor server.

The 2.19.0 release passed 214 Python tests, 100 Node tests and all eleven
packaged-review Chromium workflows. All eleven scene files reproduced byte for
byte from the packaged frozen inputs. The 47 manifest files, eleven ZIP members
and 2,224 image/navigation URLs verified. A 373-file allowlisted candidate
included the package, builders and saved-editor archive. Its legacy index/viewer
checks use the seven source plans restored from checksum-verified installed
files; no fresh Poppler extraction or live DOJ download was part of this release.

Building alignment, wall/fixture heights, detailed furniture and camera views
remain estimates. Cellar retains its historic elevator discrepancy; Subcellar
is schematic. Roof slopes/access and detailed service/spiral stair flights
remain unfinished. See the building and room specifications for source limits.
