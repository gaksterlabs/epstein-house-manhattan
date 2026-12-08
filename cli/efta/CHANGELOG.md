# Changelog

All notable changes to this package are documented here using Keep a Changelog
conventions and Semantic Versioning 2.0.0. Package versions are independent of
the model viewer.

## [Unreleased]

## [0.1.0] - 2026-12-08

### Added

- Preview-first `efta rename` with geometric stamp extraction, preserved filename
  prefixes/suffixes, single-page validation and no-overwrite collision checks.
- `efta split` with independent page stamp validation, discrepancy reporting,
  consecutive-number checks, verified PDF page extraction and atomic publication
  of each complete source's output folder.
- Rich progress/results, persistent CSV reports, durable JSONL journals,
  checksum-checked `efta undo`, recursive scanning and explicit colour controls.
- Isolated Python packaging and synthetic-PDF behavioural tests.
