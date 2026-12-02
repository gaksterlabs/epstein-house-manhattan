# 0011: Bathroom fixture and stair plan symbols

- Date: 2026-12-02
- Status: Accepted; annotation/export schema 1.3.0, unchanged SQLite schema version 1
- Extends: decisions 0008, 0009 and 0010

## Decision

Add `toilet`, `sink`, `bidet` and `stairs` to plan-object `shape_type`. Each has its own accessible toolbar button, live drawing preview, default name prefix and visible classification. Use the existing rectangle gesture, movement, keyboard rotation/nudging and constrained corner resizing. The server requires four perpendicular, non-degenerate corners for every new type.

Keep four ordered, unclosed native-pixel vertices as the canonical geometry. Derive each symbol's SVG paths within a 100 × 100 local frame and map them into the saved rectangle using its first, second and fourth corners. The same transform controls position, scale and rotation for every symbol detail. Symbol paths are presentation code, not duplicated payload geometry or raster assets. Stroke widths remain legible at different plan zoom levels, and a transparent footprint permits selection throughout the symbol bounds.

The toilet has a separate cistern and bowl, the sink a basin and tap, and the bidet a bowl and tap without a cistern. Stairs show illustrative treads and an arrow ascending toward the top of their local frame. Rotation controls the indicated direction. These are drawn plan aids, without a claim of compliance with an architectural symbol standard.

Continue using SQLite kind `furnishing`, the `furnishings` export collection, existing revision/conflict checks, evidence links, notes/confidence, recoverable deletion and history. Annotation/export schema 1.3.0 advertises the additional variants. Existing records retain their meanings, IDs, data and revisions; no database migration is required. Existing running servers must be restarted to load the expanded validator.

## Consequences

Owners can distinguish fixtures and stair flights from generic furniture. Symbols follow their footprint through resize, rotation, save, history restoration and restart, with walls remaining beneath them. Treads do not establish measured counts, riser heights or inter-floor connections; fixtures do not establish plumbing, metric dimensions or 3D meshes.
