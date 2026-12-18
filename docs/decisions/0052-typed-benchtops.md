# 0052 Typed benchtop fixtures

Status accepted.

The editor needs a distinct footprint for kitchen worktops and vanities.
Existing furnishing annotations can represent the same plan area with different
vertical uses, so names and unmarked overlaps are insufficient to classify them.

Store a rectangular benchtop and optional upper cupboards flag in the existing
annotation transaction. Let rectangular and polygonal annotations opt in to
worktop placement. Associate sinks and opted-in objects with one enclosing
benchtop at build time. Generate parts once in metric geometry and reuse them
in room, combined-floor and building previews. Keep room-evidence selection
and the source plan geometry in native pixels.

The export schema advances additively to 1.9.0. Estimate cupboard dimensions
and basin depth for display. Report ambiguous placement and retain saved
geometry and evidence for review.
