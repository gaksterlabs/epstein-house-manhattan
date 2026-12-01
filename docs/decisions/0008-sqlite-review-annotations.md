# 0008: Persistent visual annotations in SQLite

- Date: 2026-12-01
- Status: Accepted; annotation/export schema 1.0.0, SQLite schema version 1
- Extends: decisions 0004 and 0007

## Context

The owner found per-photo spreadsheet entry too onerous and requested direct camera placement/aiming and simple furnishing footprints in the existing room-review interface. Camera positions may be outside an associated room or on another reference level. Browser-only storage would not provide the desired project persistence, history, backups or portable review. A loopback Python server already exists, and the project's L: drive reports as a local fixed drive.

## Decision

Use Python's standard-library SQLite support in the existing server. The default database is `house-plan/_review-data/annotations.sqlite3`; an explicit `review --annotations-db` override supports a different local file and isolated browser tests. Keep the live directory, journals, automatic exports and backups out of Git and the source publication allowlist. SQLite is the authoritative working annotation store; JSON exports are snapshots rather than a second editable source. Existing room-boundary corrections remain separate authored JSON inputs.

Store camera estimates and furnishing footprints as validated JSON payloads in two named record kinds, with stable IDs, revisions, reference-floor keys and timestamps. Camera IDs are existing image IDs; furnishing IDs are opaque `OBJ-` tokens while display names can change. A camera's reference-level placement does not reassign its photograph's imported folder or logical-room association. No camera-containing physical space is inferred automatically from a point.

Coordinates use the selected trace image's native pixels: X right, Y down; camera heading is clockwise from image top. Record the trace's path, dimensions and SHA256. Save requests must identify the current trace checksum; changed references reject stale edits. Camera payloads also retain the supporting image checksum. Placement coordinates may extend beyond the image rectangle for exterior estimates, but are finite and bounded. They do not establish building metres, Z, lens calibration or a projection matrix. Subcellar and Roof still lack reference plans and therefore cannot receive invented pixel placements.

Furnishings are simple rectangle/polygon footprints with immutable IDs, mutable labels, confidence, notes and supporting image IDs/checksums. Polygon boundaries must be valid and have positive area; rectangles retain perpendicular corners through rotation/resizing. These are owner estimates of a working arrangement, not room-boundary corrections, measurements or textured meshes.

Each write uses a transaction and an expected revision. Conflicting tabs receive HTTP 409 and retain their local draft. The UI marks an annotation saved only after a committed response; edits made while a request is in flight remain dirty. Unchanged saves do not create extra revisions. Removing an annotation creates a tombstone; restoring a historical payload appends a revision without silently rebasing its original reference frame. Local undo applies to unsaved edits; saved changes have separate historical restore controls.

After changes, create an atomic `latest-export.json` snapshot with complete history and a verified daily SQLite backup on the first successful write of the Brisbane day. Manual backups are available at any time. SQLite's backup API provides a consistent live snapshot; a backup failure is reported separately from an already committed annotation. Database timestamps are UTC; history display and dated backup names use Australia/Brisbane (AEST). Unknown database schema versions or unrelated existing database files are rejected without replacement.

## Consequences

Closing/restarting the browser or server does not remove committed edits. The browser holds unsaved drafts only, with explicit dirty state and unload protection. Photo selection remains independent of plan/room selection; persistent storage is not localStorage or a generated extraction directory. Original photo bytes, source traces and existing room corrections remain unchanged.

There is no additional database service or dependency. SQLite access stays on the server's local filesystem. The current setup does not supply multi-user authentication or a shared PostgreSQL deployment. A later renderer can consume versioned JSON exports and join source frames to the established spatial adapters; it must retain uncertainty and validate checksums rather than interpreting these estimates as calibrated cameras.

Browser harnesses use explicit isolated database files and graceful Chrome/server shutdown to release Windows handles before removing their own temporary profiles. The token/origin-protected test shutdown route is enabled only by an explicit hidden test flag; a normal review server returns 404 for that route.

References: [SQLite application use cases](https://www.sqlite.org/whentouse.html), [SQLite online backups](https://www.sqlite.org/backup.html).
