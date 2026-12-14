# 0033: Publish frozen 3D reviews as versioned release deliverables

- Date: 2026-12-14
- Status: Implemented for 2.19.0
- Extends: 0026, 0031, 0032

## Context

The owner requested a release that includes the 3D reviews and a GitHub push.
Working reviews and their accumulated snapshots are ignored under `.asset-work`.
Committing builders alone would leave a new checkout without ready-to-open
reviews and would require restoring saved editor state before rebuilding.

## Decision

Publish eleven explicit review outputs under `3d-models/reviews/<version>/`:
the building, furnished first-floor overview and Rooms A–I. Retain embedded
rendering libraries, scenes, reports and a catalog. Rebase source-plan/photo URLs
to their project assets. Original acquired EFTA photographs stay in the existing
installable collection, following the project's publication scope.

Compress exact frozen review inputs into one Git LFS ZIP, preserving their
original report-relative snapshot paths on extraction. Record file checksums,
snapshot identities and package provenance in a manifest. Include only these
manifest-pinned files in clean-checkout staging. Refuse to overwrite an existing
version. Keep development caches, old working snapshots and browser profiles
under their ignored paths.

Archive the latest saved-editor SQLite and full-history portable JSON separately,
using the established Git LFS snapshot convention. Rebuild the released studies
from that fixed database so room and building inputs describe the same saved
state. Browser drafts remain outside the saved-state contract.

## Consequences

A clone can inspect the released models and tracked source plans immediately.
Original photo evidence requires the normal asset installation. Frozen replay
requires Git LFS inputs and the corresponding checksum-pinned source references.
Versioned review files are deliberate release artifacts, distinct from generated
caches; the original standalone viewer and model exports remain available.
