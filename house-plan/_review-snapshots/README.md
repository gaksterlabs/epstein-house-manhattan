# Saved review work

## Latest backup — 2026-12-20

[`2026-12-20/`](2026-12-20/) contains a standalone backup of the saved editor
database. The folder includes the verified SQLite copy and a portable JSON
export from that copy, both stored with Git LFS. See
[`snapshot.json`](2026-12-20/snapshot.json) for the capture time, record counts
and checksums. Use this SQLite copy to recover the latest saved editor state.

## Latest release snapshot — 2.19.0

`2.19.0/` preserves saved editor state captured on 2026-12-14 using SQLite's
backup API. `PRAGMA integrity_check` passed. Both database and portable JSON use
Git LFS; `snapshot.json` records file checksums, sizes, capture time and counts.

It includes 815 camera records, 1,139 object records (1,094 current, 45 removed),
three plan annotations, 2,535 history revisions, 49 photo relevance records and
206 original reference images. The released 3D reviews were rebuilt from this
same saved database snapshot. Browser drafts are not part of saved state.

## Historical snapshot — release 2.18.0

`2.18.0/` preserves saved editor state captured on 2026-12-12 with SQLite's
backup API. `PRAGMA integrity_check` passed. The database and JSON export use
Git LFS; run `git lfs pull` before restoring. `2.18.0/snapshot.json` records
capture time, checksums, file sizes and counts.

The snapshot contains 813 camera records, 1,117 object records (1,081 current,
36 removed), three plan annotations, 2,480 history revisions, 49 photo relevance
records and 203 original object reference images. `annotations.json` was exported
from that exact database snapshot with full history and original image bytes.
It captures saved state; browser drafts are outside its scope. Room boundaries,
corrections, names, photo assignments and floor coverings are tracked separately.

## Historical snapshot — release 2.8.0

This directory preserves the owner's committed editor state for the 2026-12-04 release. Both open in-app editor tabs reported **No unsaved edits** before capture.

- `annotations.sqlite3`: a consistent snapshot made with SQLite's backup API, verified with `PRAGMA integrity_check`.
- `annotations.json`: readable export generated from that exact snapshot, including all revisions and deletion records.

The snapshot contains 155 camera records, 353 object records (341 current, 12 removed) and 616 history revisions. Removed records remain recoverable through saved history. It includes all levels represented in the live review database, including object names, geometry, notes, confidence, source frames and photograph links. Original source photographs are still supplied through the documented asset installation process.

The live database remains `house-plan/_review-data/annotations.sqlite3`, with its working files, exports and daily backups ignored by Git. These snapshots are deliberate archives of saved database state. Floor-covering JSON, room/area assignments and imported original image assets are tracked separately under `house-plan/_floor-coverings/`.

## Restore into a new checkout

Stop the review server before restoring. Run `git lfs pull` in a Git checkout.
From the checkout root, the following CMD commands copy the latest backup only
when no local database already exists:

```cmd
if not exist house-plan\_review-data mkdir house-plan\_review-data
if not exist house-plan\_review-data\annotations.sqlite3 copy /b house-plan\_review-snapshots\2026-12-20\annotations.sqlite3 house-plan\_review-data\annotations.sqlite3
.venv\Scripts\python tools\rooms.py review
```

For the packaged 2.19.0 release, use `2.19.0` in the copy command. The conditional copy preserves an existing local database. When comparing with newer local work, use the JSON snapshot or copy the SQLite snapshot into a separate working directory and pass that copy with `review --annotations-db`; do not edit the archival snapshot directly. Starting the server does not automatically replace a local database.

## Future publication

Use **Save all annotations** before capturing another release. Create a fresh consistent SQLite snapshot and export its full history from that same file, then update the counts in this document. Commit both snapshots, all changed floor-covering configuration/images and other authored project files together. A Git push alone does not include edits still held as browser drafts or changes confined to the ignored live database.
