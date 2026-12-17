# 0035: Floor 3 room studies and shared building assembly

Accepted 2026-12-15.

Floor 3 has saved room/ancillary boundaries, object footprints and photo evidence,
but the building preview only supplies a structural shell. Extend the existing
room renderer and floor assembly to P–V with explicit stable-ID configs and one
read-only annotation capture. Reuse this same write-free assembly in the building.
Keep F1's defaults and all previously captured snapshot formats supported.

Use an optional room-config `elevation_reference` to freeze the third-floor
drawing schedule as a preview adapter. Its 10.96645 m offset must not migrate the
active editor floor or invalidate authored native-frame hashes. Pin the schedule
bytes used to calculate it. Clear ceiling and furniture heights remain estimates.

Preserve disconnected P/R components and saved names even where photographs
suggest a naming conflict. Keep R/T sparse where evidence shows building work.
Explicit doorway reveals, selected host/corner clearances, plan-only paper labels
and per-space display colours are interpretation data, separate from annotations.
Compare labelled components to the matching legacy set for alignment, excluding
newly selected ancillary regions from that diagnostic.

The Floor 3 master input uses kind `floor3-room-studies`, schema 1.0.0. Building
snapshot/scene schema 1.3.0 adds `floor3_study` alongside F1, sharing the existing
frozen annotation payload. Older snapshots keep their previous floor detail.
Generated room/building pages and snapshots remain ignored local output; the
published release reviews are immutable.

This adds source requirements to new building captures. Tests verify preservation,
frozen replay, source validation, actual opening clearance, all source annotations,
building conversion/voids and browser evidence/navigation. Four unsupported doors,
P/Q's legacy discrepancies and unresolved stair flights remain visible limitations.
