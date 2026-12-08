# Changelog

All notable changes to this package are documented here using Keep a Changelog
conventions and Semantic Versioning 2.0.0. Package versions are independent of
the model viewer.

## [Unreleased]

## [0.2.0] - 2026-12-09

### Fixed

- Use an ASCII progress spinner so pausing for image previews also works with
  Windows cp1252 output streams.
- Retry transient Windows sharing locks briefly during atomic publication and
  PNG staging cleanup; retain the original failure when cleanup is also locked.

### Added

- Live `mcat` previews after each committed PNG export in interactive terminals,
  with `--image-preview auto|always|never`, a `--no-image-preview` shortcut and
  nonfatal fallback when the optional viewer is unavailable or fails.
- Optional `efta process --extract-images` renders every validated page to a
  sibling EFTA-named PNG at 150 dpi while retaining PDF rename/split behavior.
  Visible page text and redactions remain in the exported image. Preview,
  no-overwrite checks, atomic PNG publication and per-page journal/report records
  cover exports; rename undo leaves images intact.
- `efta process` automatically splits multi-page PDFs or renames single-page PDFs
  in one preview-first scan, sharing validation, collision checks, reporting and
  journals with the existing commands. Mixed-run undo restores renames only.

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
