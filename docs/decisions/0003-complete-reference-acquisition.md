# 0003: Complete reference acquisition and reorganized directories

- Date: 2026-11-30
- Status: Accepted; supersedes acquisition-scope/layout decisions in 0002

## Context

A fresh public checkout could restore only seven PDFs and 14 images, although the catalogue described 1,515 files from 1,501 distinct source documents. The owner requested full acquisition and supplied a reorganized reference checkout with `house-plan` and `3d-models`. Its EFTA filenames/placement match the original catalogue after applying the `house-plan` prefix.

## Decision

Use a schema-2 full manifest with pinned PDF sizes/checksums, image selectors, checksums, dimensions and RGB hashes. Default setup to all 1,501 explicitly catalogued documents. Preserve the architectural subset through `--scope plans`. Local acquisition eligibility is distinct from publication approval; photographs are not thereby visually reviewed or licensed for redistribution.

Reuse providers, validation, transformations and non-overwriting installation. Allow repeatable local archives. Extract photographs explicitly to PNG; retain native extraction and rotations for floor plans. Preserve descriptive filenames. Store source PDFs without a reference-folder PDF entry under `assets/pdfs`.

Adopt the supplied layout, update links/tests/tooling/manifests together, and retain root HTML redirects. Release as 2.0.0 because asset paths and default installation scope change intentionally. Preserve the supplied reference checkout, source archives and original model geometry.

## Consequences

Full reconstruction has 3,006 asset targets: 1,501 PDFs and 1,505 PNGs. Fresh online acquisition takes at least 50 minutes with conservative throttling. Local reconstruction validates extraction independently of the network; it cannot establish current official availability. Report live-network and offline evidence separately. Downloaded imagery, PDFs, environments and caches stay outside Git and source staging.
