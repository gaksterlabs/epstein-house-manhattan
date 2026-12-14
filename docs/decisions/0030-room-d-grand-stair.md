# 0030: Explicit connected grand-stair study for Room D

Date: 2026-12-14. Status: accepted for the local reconstruction preview.

## Context

The room builder rendered single-floor shells and schematic furnishings. Room D
requires a continuous route through three flights, two quarter-turn platforms
and the F2 gallery. A solid upper room slab would obstruct the stairs. Existing
annotations supply three separate footprint estimates, not surveyed flight
dimensions. The supplied PDF is stamped EFTA00258300 and details limestone
entrance steps; it does not define the complete wooden stair geometry.

## Decision

Extend the existing read-only room builder with an optional `staircase` config
and a small dedicated geometry module. Explicit native-pixel flight axes, widths,
counts and landing bounds are separate from the source annotation payloads.
Each flight binds to a selected saved stair ID and validates displacement against
an explicit tolerance. Validate continuous turns, exact rise/arrival elevations
and the clear upper slab before rendering. Generate closed step wedges with
level tops and sloping soffits, separate nosings, platforms and metal/wood rails.

Adopt the documented 5.172075 m ground-to-second finish-floor difference only
for this preview. Keep 34 risers and detailed profiles labelled estimates. The
upper slab consists of the gallery beside the opening; no uncut ceiling or floor
cap is added behind it. Include the supplied PDF, elevation evidence and F2 plan
in frozen checksummed sources; include mezzanine photos as additional references
without inventing placements for them. Snapshot replay remains self-contained
apart from verified local source assets. Older Room A/B snapshots retain their
existing behavior.

## Consequences

Room D has its own rebuild/open launcher and offline preview with two inspection
views and a gallery visibility toggle. Photo-guided rail motifs and hall details
are schematic geometry. No global spatial adapter, live annotation, database,
other staircase system or building export changes. The configured landing/flight
interpretation needs explicit revision if better dimensional evidence arrives.
This adds no dependency and makes no claim of surveyed headroom or walkability.
