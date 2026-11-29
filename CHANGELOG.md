# Changelog

All notable changes are recorded here using Keep a Changelog conventions. This project follows Semantic Versioning 2.0.0; the supplied viewer was unversioned before this update.

## [Unreleased]

### Added

- Folder-by-folder EFTA catalogue and JSON snapshot covering 1,515 files in 85 folders, with the 21 current acquisition targets identified separately from reference-only files.
- Catalogue links in setup documentation and inclusion in the explicit checkout allowlist.
- Rebuildable PDF image contact sheets with exact filename labels, folder bookmarks, a linked index, explicit missing-image handling and optional pinned PDF dependencies.
- Published 172-page PDF contact sheet in `docs/efta-contact-sheet.pdf`, covering all 1,505 images and linked from the README and catalogue.

## [1.3.0] - 2026-11-29

### Added

- Pinned provenance manifest for seven reviewed architectural floor-plan documents and 31 retained original/authoring artefacts.
- Recursive local archive/cache providers and a visible Playwright DOJ provider with manual age verification, conservative throttling, retries, PDF/checksum validation and range checkpoints.
- Deterministic Poppler extraction, lossless rotation, non-overwriting atomic installation, offline/verify/dry-run/report commands, structured event logs and isolated tests.
- Storage audit, reproducibility report, publication allowlist/staging command, rights review checklist and architecture decision.
- Git attributes preserve exact file bytes across checkouts so retained asset checksums remain valid on Windows.

### Fixed

- File-index, test and geometry-refresh paths now follow the actual floor, model and root geometry directories.
- Browser smoke previews go into ignored staging rather than overwriting existing documentation images.

Existing source photographs, PDFs, authored geometry, modelling files and traces are preserved. No textured mesh exporter was present to regenerate; the unreviewed reference corpus remains local.

## [1.2.0] - 2026-11-28

### Added

- Local `index.html` with floor-by-floor SVG, trace-check, source image and PDF previews, image zoom and direct file links.
- A 3D viewer tab that preserves its camera and walkthrough state when switching to floor plans.
- Download links for GLB/DAE models, geometry data and a return link in the standalone viewer.
- File-link/source-mapping tests and browser coverage for index navigation and compact layout.

## [1.1.0] - 2026-11-28

### Added

- Human-height first-person walkthrough with arrow keys, optional WASD movement, drag-to-look and walking over the existing entrance surfaces.
- Page Up/Page Down and R/F floor switching, direct floor selection and safe arrival positions across seven levels.
- A persistent current search-zone letter indicator using the traced room polygons, including unlabelled and repeated-code areas.
- Clickable floor map showing position and heading, and a zone jump selector.
- Navigation boundary checks for floor edges and shaft openings, with partition fading to allow exploration of the existing doorless model.
- Geometry regression tests, a real Chrome/WebGL smoke test, source-data embedding utility, user instructions and an architecture decision record.

### Changed

- Walkthrough temporarily uses full-height walls, a single unspread floor, a wider camera field of view and a close near plane; exit restores the original orbit presentation.

The existing exported model files and original source plans are unchanged.
