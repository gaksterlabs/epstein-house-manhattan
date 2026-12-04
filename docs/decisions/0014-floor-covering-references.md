# 0014: Portable floor covering references beneath review annotations

- Date: 2026-12-04
- Status: Accepted; floor-covering schema 1.0.0
- Extends: decisions 0004 and 0008

## Context

Distinctive flooring is useful for orienting source photographs against room plans. The SVG review editor already has registered native-pixel reference frames and stable physical-space IDs. Existing camera/object edits use a private SQLite store, while authored spatial configuration uses portable JSON. The request requires version-controlled original texture assets and associations suitable for later reuse independently of 2D rendering.

## Decision

Store floor coverings as separate authored JSON and SHA-256-named original still PNG/JPEG/WebP assets in `house-plan/_floor-coverings/`. Deduplicate byte-identical images, retain source bytes and never delete shared assets when replacing/removing assignments. Store stable floor/space IDs, a relative-path asset registry, rendering settings, optional provenance and trace frames/checksums. Missing data is an empty layer; reject unsupported versions without replacing them. No existing data migration or 3D change is needed.

Reuse the loopback server's host/origin/token protection and serialized mutations. Validate image bytes/settings/room identity before assignment, use atomic file replacement, and require each assignment's expected revision and current trace checksum. Removal leaves a revisioned empty assignment so stale tabs cannot recreate it unnoticed. Debounced saves keep newer edits made during requests; failures/conflicts retain the draft. Run one review server per checkout, as for existing authored correction JSON. Use Git history for the portable inputs; these files are independent of SQLite's backups and exports.

Render SVG `pattern` fills in `userSpaceOnUse` coordinates on the original physical-room paths with even-odd fill for holes. Transform the pattern, not room geometry. Put the non-interactive group immediately after the blueprint image and before existing overlays. A separate checkbox, global opacity and room opacity do not alter annotation visibility. Store view preferences in browser localStorage; source assignments remain project files. Suppress stale-frame rendering until reviewed. Logical rooms target their sole physical component only; multiple components require explicit selection.

Native paste events supply image files without active clipboard reads or new permissions. Ignore text inputs and unfinished gestures, and capture the room before asynchronous import. Upload and drop use the same validated import path; imported assets can be reused across rooms and floors.

## Consequences

The feature adds no runtime dependencies, build system, inferred geometry or textured 3D model. Rendering parameters are illustrative native-pixel settings, not measured material dimensions. The original image, optional provenance and stable room association can later be consumed separately by reconstruction tools. Imported evidence and its metadata remain eligible for Git but require separate publication review; automatic clean-checkout staging includes the implementation and schema, not live evidence assets.
