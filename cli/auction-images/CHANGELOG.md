# Changelog

All notable changes follow Keep a Changelog and Semantic Versioning 2.0.0.

## [Unreleased]

### Added

- `organize --rename-lot-images` recursively names Millea Bros gallery images by
  auction and lot number and exports source notes and URLs to `lot-notes.txt`.
- Millea Bros (`milleabros`) lot adapter using carousel `_original` images, with offline fixture tests.

## [0.2.0] - 2026-12-09

### Changed

- Group each lot's page, original images and portable `lot.json` metadata in a
  readable subdirectory, with the folder included in the batch CSV report.
- Output manifest schema advances to 2; older application versions cannot read it.
  Schema 1 output migrates with the complete original layout retained in `_legacy-v1/`.

### Added

- Offline `organize` command with checksum verification, conflict preservation
  and interrupted-migration recovery, without downloading images again.

## [0.1.0] - 2026-12-09

### Added

- Standalone `auction-images` CLI with Invaluable and LiveAuctioneers lot adapters,
  optional browser rendering, saved-page inspection and adapter discovery.
- Markdown/text URL ingestion retaining source notes and deduplicating tracking URLs.
- Validated original-image downloads with measured dimensions, SHA-256 storage,
  per-photo checkpoints, verified resume, saved HTML, manifests and CSV reports.
- Adapter authoring guide with a copyable implementation and offline test examples.
