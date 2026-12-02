# 0012: Room A reconstruction from annotation snapshots

- Date: 2026-12-02
- Status: Accepted and implemented for the local Room A trial
- Extends: decisions 0001, 0004, 0008, 0009, 0010 and 0011

## Context

The owner has nearly completed Room A curation and may continue placing doors across the first floor. The current viewer does not consume these annotations. Their value should be demonstrated in a bounded reconstruction trial before another exhaustive room pass. The live annotation store must remain usable while the trial is built and compared.

## Decision

Keep SQLite authoritative for owner annotations. Build Room A from a consistent local exported snapshot, recording its hash, selected stable IDs/revisions and source/transform references. Rebuilding a snapshot never writes to the live database. Capture a newer snapshot explicitly when incorporating subsequent owner edits.

Use the existing spatial adapters, Python geometry dependencies and embedded Three.js viewer components. Produce a separate local preview first. Keep reconstruction object selection, wall/opening bindings and estimated vertical dimensions in authored reconstruction configuration, separate from native-pixel annotation payloads and original source geometry.

Require an alignment preview before generating solids. Bind openings to explicit wall geometry and report ambiguous candidates. Replace affected legacy geometry in the preview so new openings are not occluded by old solid walls. Keep visual reconstruction and current permissive walkthrough semantics explicit; constrained navigation requires its own tested integration with the generated geometry.

Preserve evidence links and estimated status through simple 3D objects and selectable photograph viewpoints. Missing heights and camera calibration remain documented display assumptions. A plan footprint does not determine whether an object sits on the floor, wall or ceiling.

## Consequences

The owner can continue a lightweight first-floor door pass without waiting for the trial or changing existing records. Reconstruction builds remain reproducible as the database evolves. Portable snapshots and photograph-bearing previews stay local under existing publication rules. The trial requires no database migration; its compatible functionality is included in project release 2.7.0.

The trial introduces explicit object selection and wall bindings, which require validation and maintenance. It does not claim measured geometry, calibrated photograph projection, realistic circulation or a complete building reconstruction. Promotion into the main viewer follows the acceptance criteria in the [reconstruction plan](../room-reconstruction-plan.md). The [pilot report](../room-reconstruction-pilot.md) records implemented behavior and questions for owner review.
