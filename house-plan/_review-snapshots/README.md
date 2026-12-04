# Saved review work — release 2.8.0

This directory preserves the owner's committed editor state for the 2026-12-04 release. Both open in-app editor tabs reported **No unsaved edits** before capture.

- `annotations.sqlite3`: a consistent snapshot made with SQLite's backup API, verified with `PRAGMA integrity_check`.
- `annotations.json`: readable export generated from that exact snapshot, including all revisions and deletion records.

The snapshot contains 155 camera records, 353 object records (341 current, 12 removed) and 616 history revisions. Removed records remain recoverable through saved history. It includes all levels represented in the live review database, including object names, geometry, notes, confidence, source frames and photograph links. Original source photographs are still supplied through the documented asset installation process.

The live database remains `house-plan/_review-data/annotations.sqlite3`, with its working files, exports and daily backups ignored by Git. These release snapshots are deliberate archival inputs, separate from those transient files. Floor-covering JSON, room/area assignments and all 20 imported original image assets are tracked separately under `house-plan/_floor-coverings/`; no restore step is needed for them.

## Restore into a new checkout

Stop the review server before restoring. From the checkout root, the following CMD commands copy the saved database only when no local database already exists:

```cmd
if not exist house-plan\_review-data mkdir house-plan\_review-data
if not exist house-plan\_review-data\annotations.sqlite3 copy /b house-plan\_review-snapshots\annotations.sqlite3 house-plan\_review-data\annotations.sqlite3
.venv\Scripts\python tools\rooms.py review
```

The conditional copy preserves an existing local database. When comparing with newer local work, use the JSON snapshot or copy the SQLite snapshot into a separate working directory and pass that copy with `review --annotations-db`; do not edit the archival snapshot directly. Starting the server does not automatically replace a local database.

## Future publication

Use **Save all annotations** before capturing another release. Create a fresh consistent SQLite snapshot and export its full history from that same file, then update the counts in this document. Commit both snapshots, all changed floor-covering configuration/images and other authored project files together. A Git push alone does not include edits still held as browser drafts or changes confined to the ignored live database.
