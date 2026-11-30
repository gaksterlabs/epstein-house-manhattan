# 0006 — Preserve documented source overlaps without accepting edited conflicts

Date: 2026-12-01. Status: accepted for floor-4 release 2.4.0. Pipeline 1.2.0; metadata schema remains 1.0.0.

## Context

The authoritative floor-4 SVG's W and X-02 boundaries overlap in a small triangle. Clipping either boundary would silently change source geometry. Treating every overlap as a new extraction error also obscures the distinction between a source conflict and a later editing error.

## Decision

Stable binding files may record explicit `source_overlap_observations`: a pair of physical IDs, a checksum of their intersection in original SVG coordinates and a rationale. Existing source and component checksums still apply. This is an unresolved observation, not a verified architectural relationship or owner approval.

The pipeline verifies the intersection checksum against the original source geometries. Only the identical intersection after SVG-to-native-pixel transformation is reported as `unresolved_source_overlaps` in the processing report and as a validation warning. Unobserved overlaps, changed intersections and invalid pins remain errors. Equal intersection area alone is insufficient: a shifted or reshaped intersection remains an error. Removed overlaps need no exemption.

The source boundaries, masks and context remain intact, with the conflict visible in affected room warnings. The existing `unexpected_overlaps` report field remains available. Earlier binding files without observations retain their prior validation behavior. The catalogue is an extraction/evidence tool; it does not produce a floor slab from these source regions.

## Verification

Synthetic tests cover unobserved conflicts, pinned source intersections, changed intersections with the same area, invalid checksums and earlier-floor preservation. Actual floor-4 validation retains the W/X-02 source conflict for owner review.
