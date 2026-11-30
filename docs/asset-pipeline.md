# Asset acquisition and provenance

## Scope and layout

This is a static application. `house-plan/index.html` links to floor plans, sources, geometry JSON and the viewer in `3d-models`. Root HTML entry points redirect to their relocated versions. The viewer embeds geometry and navigation; reference photographs are not mesh textures.

The default specification, `assets/reference-manifest.json` (schema 2), includes **1,501 source PDFs and 1,505 PNGs**: EFTA00000001–EFTA00001498 plus EFTA00257881, EFTA00258225 and EFTA00258277. Every source has a pinned size/SHA-256. Images also pin dimensions, RGB pixels and embedded-image selectors. Seven reviewed floor sheets retain their existing lossless rotations and accepted legacy encodings.

`assets/manifest.json` (schema 1) retains the seven architectural sheets and 31 original authoring assets. `--scope plans` selects it. Schema 2 permits explicitly catalogued `local_reference` acquisition; this status does not assert visual review or redistribution rights. Withdrawn/disabled entries remain rejected. Offline verification does not establish current official availability.

`assets/efta-catalog.json` preserves the reorganized 1,515-file reference layout in `folders`. Its `acquisition_targets` contains all **3,006** installed targets: those 1,515 files plus 1,491 PDFs under `assets/pdfs`. Ten PDFs already belong in reference folders. DOJ downloads also use an ignored cache under `.asset-cache/pdfs`.

## Install and inspect

Install pinned dependencies and Poppler as described in the README. `pdfimages` must be on PATH or supplied with `--pdfimages`. The pinned extractor is Poppler 26.09.0. Only online acquisition needs Playwright and Chrome/Edge.

```cmd
.venv\Scripts\python tools\setup_assets.py --source doj
.venv\Scripts\python tools\setup_assets.py --source local --archive "path\to\archive" --archive "path\to\other-pdfs"
.venv\Scripts\python tools\setup_assets.py --offline --cache "path\to\pdf-cache"
.venv\Scripts\python tools\setup_assets.py --verify
.venv\Scripts\python tools\setup_assets.py --dry-run
.venv\Scripts\python tools\setup_assets.py --report
```

Default scope is `all`. Add `--scope plans` for the seven-sheet subset. `--document` selects IDs (repeatable); `--manifest` overrides the selected manifest. `--root` selects an isolated destination. Explicit relative paths follow the terminal directory; defaults follow the checkout. Dry-run/report/verification perform no writes or downloads; report/verification exit nonzero for missing or invalid files.

Local archives are searched recursively regardless of directory structure, including uppercase PDF extensions. Every duplicate candidate must match the pin. `--source local` searches the explicit archive roots. `--source doj` first reuses verified local cache/archive/installed PDFs and opens a browser only for missing sources. Differing targets are reported and preserved. A completed repeat installation creates no assets and requires no network.

`--concurrency 4` also allows four local documents to be prepared together, avoiding serial extractor startup overhead while keeping the default at one. Online request throttling remains global.

## Official source and manual verification

The [official DOJ disclosures](https://www.justice.gov/epstein/doj-disclosures) link to the [Data Set 1 listing](https://www.justice.gov/epstein/doj-disclosures/data-set-1-files) and other datasets. Source routes use `www.justice.gov/epstein/files/DataSet%20N/EFTA########.pdf`. A route or HTTP 200 does not prove a valid PDF: signature, EOF, size and SHA-256 must match the pin.

Visible temporary Chrome opens for age verification. Complete the prompt yourself, then press Enter in the terminal. `--browser-channel msedge` selects Edge. Bundled Chromium requires `.venv\Scripts\python -m playwright install chromium` and `--browser-channel chromium`. No browser cookies/profiles are saved; the provider neither answers age prompts nor fabricates session state. Playwright's request context shares the manually verified browser cookie jar.

Expired verification redirects return the browser to manual verification, up to two further prompts per document. `--manual-signal` accepts a fresh acknowledgement marker after human interaction; stale markers are rejected. Cancellation preserves completed verified files.

Requests start at least two seconds apart globally; concurrency defaults to one (configurable 1–4). A fresh 1,501-document acquisition takes at least 50 minutes plus transfer/extraction. Bounded exponential retries cover transport failures, 429 and selected 5xx responses. Retry-After is respected; delays beyond 60 seconds stop the run. Access denials stop further access. Missing/changed official documents are reported without mirror fallback or silent archive substitution.

Validated 1 MiB ranges use Content-Range, ETag/Last-Modified and If-Range. `.part` checkpoints record hashes, offsets and validators. Inconsistent partials are preserved and rejected. Unsupported ranges fall back to a full response validated against the original pin. Playwright buffers response bodies; no streaming-memory guarantee is claimed.

## Extraction and preservation

Reference photographs use `pdfimages -f 1 -l 1 -png`, decoding embedded images to PNG without page rendering or resampling. Renamed images such as `EFTA00001114-000-W-to-X.png` retain their descriptive names; the source selector is independent of the filename.

Architectural sheets retain native extraction (`-all -png`). Six upright images use a 270-degree counterclockwise RGB rotation; the first-floor image uses zero rotation. New transformed PNGs use Pillow RGB/compression level 6; accepted legacy palette/timestamp hashes remain valid. Different existing bytes are never overwritten.

Preparation verifies image checksums, dimensions and RGB pixels. Installation uses same-directory temporary files and exclusive atomic hard-link creation. A failed extraction/conflict preserves existing sources and destinations. Structured events are appended to ignored `.asset-work/events.jsonl`.

Original GLB/DAE, SVG/JSON tracing, trace-check JPEGs and Visio work remain retained. Their complete authoring process was not supplied. `tools/embed_walk_data.py` refreshes navigation from `house-plan/9E71_all_floors_geometry.json`; it does not regenerate meshes or textures.

## Maintainer commands and tests

The manifest builder reads an existing reorganized reference checkout and PDF archives. It writes new candidate files exclusively and never edits the reference checkout. Validate every extraction selector with the candidate before adopting it:

```cmd
.venv\Scripts\python tools\build_reference_manifest.py --reference "path\to\reference-checkout" --archive "path\to\archive" --archive "path\to\other-pdfs" --output candidate-manifest.json --catalog-output candidate-catalog.json
.venv\Scripts\python tools\setup_assets.py --manifest candidate-manifest.json --root .asset-work\reconstructed --source local --archive "path\to\archive" --archive "path\to\other-pdfs"
.venv\Scripts\python tools\stage_checkout.py --stage .asset-work\clean-checkout
.venv\Scripts\python -m unittest discover -s tests -p "test_*.py"
node --test tests\index.test.cjs tests\walkthrough.test.cjs
node tests\browser-smoke.cjs
```

Contact-sheet tests require `requirements-contact-sheet.txt`; Node/browser tests require plan assets installed. Staging includes both manifests and the catalogue, without downloaded PDFs/PNGs or caches. See [installation evidence](installation-report.md) for actual coverage and live-network limits. Older reports remain historical evidence of the seven-sheet pipeline.
