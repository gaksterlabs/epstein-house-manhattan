# 0054 — 3D building issue reports

The local building preview lets reviewers record a proposed correction from the
view where they noticed it. An issue stores a surface pin, a note, optional
reference images and the viewpoint at placement. Capturing an issue leaves the
reconstruction and the plan annotation records intact.

SQLite schema 5 adds `building_issues` to the local evidence review database.
The existing review server token authorizes saves. The issue and its original
images and thumbnails save in one transaction, using the same content-addressed
image table as the evidence editor. A repeat with the same ID and payload returns
the saved record. Database backups include the issues and images. Plan JSON
exports and frozen reconstruction inputs retain their existing contract.

Each pin and its related viewpoint use metres in their respective floor groups.
The pin therefore follows its floor in joined, separated and single-floor views.
An issue stores the source snapshot hash, floor visibility, camera position,
target and field of view. Walk views also save standing height and orientation.
The Walk controller checks support, wall clearance and headroom on return. If a
rebuild moved the geometry so that walking cannot resume at the saved spot, the
viewer restores the saved camera in orbit mode.

Issue controls are available in the working building preview on the loopback
review server. Standalone and packaged views remain usable offline.

Tests cover migration and backup, reconstruction input compatibility, idempotent
saves, reference images and validation.
