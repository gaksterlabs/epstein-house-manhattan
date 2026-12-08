# EFTA tools

Version **0.2.0**. Python 3.12+, Windows (primary) and Linux. Local PDF processing;
no network service, account, API key or editor server is needed at runtime.

## Install

From the repository root, with [uv](https://docs.astral.sh/uv/):

```cmd
uv tool install --editable .\cli\efta
efta --help
```

Alternatively, run without installing a global command:

```cmd
uv run --project cli\efta efta --help
```

Or use an isolated environment without uv:

```cmd
py -3.12 -m venv cli\efta\.venv
cli\efta\.venv\Scripts\python -m pip install -e ".\cli\efta[test]"
cli\efta\.venv\Scripts\efta --help
```

## Process a mix of single-page and multi-page PDFs

```cmd
efta process "D:\PDFs"
efta process "D:\PDFs" --apply
efta process "D:\PDFs" --recursive --report "D:\reports\process.csv"
```

`process` selects the operation for each PDF by its page count: split multi-page
inputs into canonically named pages, or correct the filename of a single-page
input. It uses the same validation and preservation rules as `split` and `rename`
below. A blocked split remains a review item. Already-correct single-page names
are checked and left unchanged. Preview is the default; `--apply` performs READY
operations. All proposed destinations are checked together before applying.

Reports identify each selected operation as `split` or `rename`; one run journal
records both. `efta undo` on that journal restores renames only, leaving split
folders and their original source PDFs intact. The input list is collected before
applying, so newly split pages are not scanned again in the same run.

### Also export images

```cmd
efta process "D:\PDFs" --extract-images
efta process "D:\PDFs" --extract-images --apply
efta process "D:\PDFs" --extract-images --recursive --apply
```

The optional `--extract-images` switch also renders **every validated page** to a
full-colour PNG at 150 dpi, named from its confirmed page stamp, for example
`EFTA00245994.png`. Images are saved beside the source PDF, including for
multi-page inputs. This includes photographs, emails, scans and text documents;
there is no photo classifier. The exported image includes the visible page's
border, EFTA mark, text and redaction overlays, with CropBox and rotation applied.
It is a rendered page rather than an original embedded-image extraction.

Normal rename/split operations still run and PDFs are retained. Already-correct
single-page filenames also receive image exports. Preview creates reports only.
Existing image filenames, including differently-cased names, are never replaced;
a preflight conflict blocks all operations for that source. Invalid or blocked
sources produce no images. Each PNG is staged and published atomically, with
`extract` / `EXTRACTED` report rows and durable `extract_prepare` / `extract_done`
journal events. A failed export stops remaining work for its source; previously
published images remain recorded. There is no rollback across multiple exports
or the following PDF operation. Undo restores renames only and keeps PNGs.
Transient Windows sharing locks during publication or PNG staging cleanup are
retried for up to 3.15 seconds. Persistent locks still stop the affected source.
If cleanup is also locked, the error identifies the retained private staging file.

When applying image exports in an interactive shell, each newly published PNG is
also displayed through `mcat` if it is on `PATH`. Rich progress pauses during the
preview and resumes below it; paging is disabled so processing continues after
each image. Previews happen after the image's completion journal entry is saved.
Missing or failed `mcat` produces one warning and disables previews for that run;
image exports and PDF operations continue normally.

```cmd
efta process "D:\PDFs" --extract-images --apply
efta process "D:\PDFs" --extract-images --apply --no-image-preview
```

`--image-preview auto|always|never` controls previews (default `auto`). `auto`
skips images when standard output is redirected; `always` explicitly forces
them. `--no-image-preview` is shorthand for `--image-preview never`. Colour
settings are independent of image previews. Preview-only runs never invoke
`mcat`; `mcat` is optional and is not installed by this package.

## Rename single-page PDFs

```cmd
efta rename "D:\PDFs"
efta rename "D:\PDFs" --apply
efta rename "D:\PDFs" --recursive --report "D:\reports\rename.csv"
```

Preview is the default. `--apply` changes only files marked READY. The stamp must
be exactly `EFTA` followed by eight digits (a space between prefix and digits is
allowed in extracted text), entirely within the visible lower-right 40% of page
width and bottom 15% of page height. MediaBox origins, CropBox and viewer rotation
are accounted for. There is no configurable confidence threshold or guess mode.
Only text stamps independently confirmed by two PDF readers are accepted in this
version. Invisible OCR-only text, transparent stamps, image-only/unreadable stamps
and unsupported encodings/Form-only stamps are flagged; no OCR guesses are
applied. These checks do not perform visual OCR or guarantee that visible text
has not been obscured by later graphics. Visually review questionable source
material before applying. Document text is data, never instructions.

Exactly one filename identifier `EFTA` + 1-8 digits is replaced with the canonical
stamp. All other characters, including prefixes, suffixes and extension case,
are preserved. Filename identifiers are case insensitive and must be delimited
from adjacent letters/digits. Missing/multiple/malformed IDs, ambiguous stamps,
non-single-page, encrypted or unreadable PDFs are flagged. Case-only corrections
are flagged for manual review. Correct-looking filenames are still inspected.

`EFTA258302 - Powder rooms.PDF` becomes `EFTA00258282 - Powder rooms.PDF` if its
page is stamped EFTA00258282. PDF bytes are never rewritten by rename.

## Split multi-page PDFs

```cmd
efta split "D:\PDFs"
efta split "D:\PDFs" --apply
efta split "D:\PDFs" --recursive
```

For `EFTA258277 - Drawings.pdf`, create sibling directory
`EFTA258277 - Drawings\` containing `EFTA00258277.pdf`, `EFTA00258278.pdf`, etc.
Every page is read independently; identifiers are never derived from sequence.
The original PDF remains intact. Single-page inputs are skipped for `rename`.

Validate the entire source before producing final outputs. Missing/ambiguous
stamps, duplicate IDs, gaps/reversals, filename/page-1 disagreement, or an existing
output folder block that whole source. Leading-zero differences in the source
filename are accepted. Other valid sources can proceed. Existing destinations
are always flagged, even when their contents appear identical; no overwrite or
automatic merge/resume of output folders is attempted.

Pages are copied as PDF objects, not rasterised. MediaBox, CropBox, rotation,
content streams, annotations and resources are retained. Document-level features
such as outlines and digital signatures are not reproduced as standalone page
documents. Each staged output is reopened and checked for one page, matching
stamp, page boxes, rotation and content bytes. Only then is the whole folder
published with an atomic rename that refuses replacement. A failure/interruption
before publication leaves no final output folder for that source. A hard process
termination may leave a private `.efta-stage-*` sibling; these are excluded from
future scans and may be removed manually after ensuring no run is active.

## Reports, colour and undo

Every completed scan writes a persistent CSV and append-only JSONL journal under
the input directory's `.efta-runs\`. Preview writes these records but changes no
PDFs. `--report` selects a new CSV path whose parent already exists; its sibling
`.journal.jsonl` is created too. Existing reports/journals are never overwritten.
Reports include page numbers, identifiers, proposed outputs and review reasons.
Logs are opened successfully before any PDF mutation. Rename preparation records
are flushed to disk before moving a file, allowing recovery after interruption.

```cmd
efta undo "D:\PDFs\.efta-runs\RUN.journal.jsonl"
efta undo "D:\PDFs\.efta-runs\RUN.journal.jsonl" --apply
```

Undo restores rename operations only, after checking content hashes and refusing
occupied original names. It also handles a rename interrupted before its DONE
record. Already-restored names are reported without mutation. Split outputs are
not deleted by undo; original multi-page PDFs remain available.

Rich uses cyan for proposals, green for success, yellow for review, red for
errors, plus text status labels. `--color always` forces ANSI colour;
`--no-color`/`--color never` disables it. `NO_COLOR` and redirected-output detection
are supported. `--verbose` shows all files; otherwise the terminal shows the first
30 and all review/error rows. CSV always includes every result.

Exit codes: **0** successful/clean preview (including skipped single-page split
inputs and no inputs), **1** review items or per-file failures, **2** invocation,
report or run-level failure, **130** interruption. A source changing during or
after inspection is blocked. Inputs and subdirectories that are symlinks or
junctions are never followed. Runtime supports Windows and Linux atomic
no-replacement renames; other systems support preview only.

## Tests

```cmd
uv run --project cli\efta --extra test python -m unittest discover -s cli\efta\tests -v
```

Without uv, use `cli\efta\.venv\Scripts\python` in the same unittest command.
Tests use temporary PDFs; no tests rename or split the owner's documents.

See [the versioned contract](../../docs/specifications/efta-cli.md) and
[architecture decision](../../docs/decisions/0020-function-specific-cli-packages.md).
