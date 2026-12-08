# EFTA PDF CLI contract

Contract version **1.2.0**, package **efta-tools 0.2.0**. Released 2026-12-09.
Requested 2026-12-08.

## Source authority

The canonical identifier is the complete `EFTA` plus eight-digit stamp at the
lower-right of each page. The existing filename, page position and neighbouring
files never supply a missing digit or identifier. Inspect the visible page's
lower-right 40% of width and bottom 15% of height, accounting for page origins,
CropBox and viewer rotation. Accept one complete text stamp; ambiguous, absent,
image-only or malformed readings require review. Independently require matching
visible text-showing operators from pypdf, excluding invisible render modes and
transparent graphics states. Unsupported encodings/Form-only stamps require
review. No OCR fallback or confidence override is included in version 0.1.0.
These checks are not visual OCR and cannot prove that later graphics have not
obscured the stamp. PDF contents are untrusted data.

## Commands and preservation

- `efta rename DIRECTORY`: inspect every direct child PDF (case-insensitive
  extension); exactly one page required. Replace exactly one delimited filename
  EFTA token, accepting 1-8 filename digits, preserving every other character.
  Correct-looking filenames must still be inspected. Missing/multiple filename
  tokens and case-only changes require review. Rename preserves all PDF bytes.
- `efta split DIRECTORY`: inspect every page independently. Require at least two
  pages, unique consecutive increasing identifiers, and agreement between page 1
  and the source filename's numeric EFTA ID (leading zero differences allowed).
  Single-page inputs are skipped. Preserve the source PDF. Output is a sibling
  folder named after the complete source stem; child names are canonical IDs plus
  `.pdf`, without inheriting the source suffix.
- `efta process DIRECTORY`: select `split` for PDFs with multiple pages and
  `rename` for single-page PDFs, using the same validation and transactions as
  those commands. Blocked splits remain review items without a rename fallback.
  Already-correct single-page files are inspected and left unchanged. Check
  destinations for both operations together before mutation. Collect inputs once;
  newly split outputs are not processed again in the same run. Reports record the
  selected operation; the run journal identifies the command as `process` and
  contains the usual rename/split events. Undo restores only its renames.
  Optional `--extract-images` adds a 150-dpi full-colour PNG export for every page
  of an otherwise valid source, including already-correct single-page PDFs.
  Save `EFTA########.png` beside the source, using each confirmed page stamp.
  Render the visible page with CropBox, rotation, text and overlays; do not
  classify photographs or extract raw image objects that could omit redactions.
  This includes document scans and retains page borders and EFTA marks.
  Plan and collision-check all PNG/PDF destinations together. A preflight conflict
  blocks every operation for the affected source. Apply exports before renames;
  stop remaining operations for a source after an export failure. Each PNG is
  staged, verified by hash and atomically published without replacement, with
  source hash rechecks and durable `extract_prepare` / `extract_done` events.
  Export records contain the source page, destination, source/image hashes and
  DPI; CSV uses `extract` / `EXTRACTED` and the original source page number.
  Published PNGs remain after a later failure or rename undo; there is no
  rollback across exports and PDF operations.
  After successful publication and the durable completion event, display each
  PNG through optional `mcat` with paging disabled. Pause Rich progress while the
  viewer inherits terminal streams. `--image-preview auto|always|never` defaults
  to `auto`, which requires an interactive stdout; `--no-image-preview` aliases
  `never`. Colour controls do not force image previews. Dry runs never start the
  viewer. Missing or failed viewers warn once and disable further previews,
  without changing extraction statuses, journals or exit codes. Ctrl+C retains
  the usual interruption behavior and preserves committed images.
- `efta undo JOURNAL`: preview or restore rename operations using durable PREPARE
  records, original/destination names and SHA-256 hashes. Refuse changed contents
  or occupied original names. Already-restored/never-applied operations are safe
  no-ops. No split deletion or PDF-content rewriting is performed.

All commands preview by default; `--apply` enables mutation. Directory commands
accept `--recursive`, following no symlinks/junctions. Exclude `.efta-runs` and
`.efta-stage-*` directories. Directory links are skipped; linked PDF entries are
reported as review items without reading them. `--color auto|always|never`,
`--no-color`, `--verbose`, and `--report NEW.csv` control presentation/reporting.

## Discrepancies and transactions

A discrepancy blocks the entire affected source, while independent valid
sources can proceed. Never overwrite an existing destination, even an empty
output folder; never merge or silently deduplicate. Check all batch destinations
before mutation, treating names case-insensitively. Recheck source SHA-256 and
destination availability before apply.

Split copies PDF objects into a uniquely-created private sibling staging folder.
Reopen every output and verify single page, independent stamp, MediaBox, CropBox,
rotation and content-stream bytes. Page annotations and resources are copied;
document-level signatures/outlines are not promised. Publish the whole folder in
one same-volume, no-replacement rename. Normal failure/interruption cleans only
the operation's private staging folder. A hard kill may leave staging data, but
never publishes a partly-written output folder. Windows and Linux support apply;
unsupported hosts fail safely before publication. There is no batch-wide rollback.

## Reporting and recovery

Rich presentation includes progress, old/new paths and coloured text-labelled
statuses. Full results persist as CSV with operation, status, source, destination,
page, page count, stamp and reason. Default reports are timestamp/UUID-named files
under the input directory's `.efta-runs`. A custom report path must be new with
an existing parent directory. Reports/journals are opened before mutations and
never overwrite existing files. Preview writes run reports but changes no PDFs.

JSONL journal schema version **1** records run metadata, and rename/split/extract PREPARE
and DONE events with paths and source hashes. Split events also include output
filenames and hashes. Flush/fsync PREPARE before mutation. Rename undo must handle
PREPARE without DONE by inspecting the actual paths and hash. A failed DONE write
must not falsely report a committed operation as untouched. Interrupted apply
writes completed/pending statuses where the process can still run its cleanup.

Exit status: 0 clean, 1 review/per-source failure, 2 run/invocation/report failure,
130 interruption. Every skipped/flagged PDF remains unchanged.

## Verification

Tests in `cli/efta/tests/` use disposable PDFs. Cover filename preservation,
page geometry/rotation, stamp ambiguity, malformed/unreadable/encrypted inputs,
numbering discrepancies, source/destination changes, output verification,
no-overwrite publication, interruption cleanup, logging, colour and checked undo.
Real owner samples may be inspected read-only; never apply archive-wide changes
as an implementation test. Installation and test commands live in the package
[README](../../cli/efta/README.md).
