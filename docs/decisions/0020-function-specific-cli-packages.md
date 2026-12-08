# 0020: Function-specific CLI packages and conservative EFTA PDF transactions

Date: 2026-12-08. Status: accepted for EFTA tools 0.1.0.

## Context

The owner needs canonical single-page EFTA filenames and page-by-page extraction
of multi-page PDFs, with Rich colour and no mutation when evidence is uncertain.
More function-specific CLIs are expected. Existing `tools/` scripts primarily
support the room editor and asset pipeline; they should not become the packaging
boundary for unrelated commands.

## Decision

Use independently installable Python packages under `cli/<purpose>/`, beginning
with `cli/efta/`. EFTA commands share a package, geometric stamp reader, plans,
transaction operations, reporting and one argparse/Rich entry point. Use src
layout and an independent 0.1.0 Semantic Version; record user-visible changes in
both the package changelog and the repository's Unreleased section. Track the uv
lockfile, while excluding virtual environments and build metadata. Use uv for
isolated development/installation without adding editor dependencies.

Use pdfplumber for positional text extraction and pypdf for page copying. Initial
support accepts text stamps only, cross-checking visible text-showing operators
with a second reader; image-only, invisible OCR and unsupported encodings are
reported for review. Do not infer identifiers or offer a confidence override.
Preview is the default. Do not rewrite content when renaming. A split transaction
is one source PDF: stage and verify all single-page PDFs before atomically
publishing the entire new folder. Keep source PDFs and never replace destinations.
Use Windows native no-replacement rename and Linux renameat2(RENAME_NOREPLACE).
Other hosts can preview and fail safely on apply.

Persist a CSV and fsynced PREPARE/DONE JSONL events. Check source hashes again at
apply; provide checked rename undo from PREPARE records so interruption between
rename and DONE is recoverable. Split undo/deletion is unnecessary because the
source is preserved. Do not make the whole input directory one transaction.

## Consequences

Future independent CLIs can have different dependencies and release schedules
without imposing a generic plugin framework. Users install one `efta` command or
run it through uv. Conservative extraction flags some legitimate PDFs and
nonconsecutive source documents instead of making speculative changes. Reports
are written even for preview runs; PDFs are not changed without `--apply`.
Operations are recoverable per source, with no promise of batch-wide rollback.
