# Auction image downloader

Version **0.2.0**, Python 3.12+, Windows (primary) and Linux. Downloads complete
known-lot galleries using explicit site adapters. No AI service, API key or AI
tokens are used at runtime. Downloaded image bytes are preserved without resizing
or re-encoding. This package is independent of the room editor and EFTA CLI.

## Install

From the repository root, with [uv](https://docs.astral.sh/uv/):

```cmd
uv tool install --editable .\cli\auction-images
auction-images --version
auction-images adapters
```

Alternatively run commands without a global installation:

```cmd
uv run --project cli\auction-images auction-images --help
```

Without uv:

```cmd
py -3.12 -m venv cli\auction-images\.venv
cli\auction-images\.venv\Scripts\python -m pip install -e .\cli\auction-images
cli\auction-images\.venv\Scripts\auction-images --help
```

## Download a batch

Start with a small sample, then remove `--limit`. These commands perform network
requests and write local results immediately:

```cmd
auction-images download docs\research\STILL_TO_EXTRACT-3.md --limit 2
auction-images download docs\research\STILL_TO_EXTRACT-3.md
```

The default output is `auction-downloads\` relative to the current directory.
Use the **same output directory** to resume. You can also choose a destination
and filter to one or more supported sites:

```cmd
auction-images download urls.md --output D:\Research\AuctionImages --site liveauctioneers --site invaluable
auction-images download urls.md --delay 2 --timeout 45 --retries 2
```

The input is UTF-8 text or Markdown with HTTP(S) URLs. URLs are deduplicated;
Invaluable lot tracking parameters and general `utm_*` parameters are removed.
Significant query parameters, such as pagination, remain. Original URLs and line
numbers are retained. Nonempty note lines immediately following a URL are kept
until a blank line, heading or another URL. For example:

```text
https://www.invaluable.com/auction-lot/example-123-c-abcdef
0209
??? possible bedroom reference
```

Numbers and uncertain labels are stored as research notes. They are not assumed
to be permanent Object IDs, and downloads do not change any editor records.

## Supported sources and resolution

| Adapter | Supported URL | Image selection |
| --- | --- | --- |
| `invaluable` | `/auction-lot/...-c-<reference>` | Matching `lotRef` in embedded state; every `photos` entry, `large` first, `medium` fallback. |
| `liveauctioneers` | `/item/<number>_...` and `/price-result/<slug>/` | Matching item in embedded `itemSummary.byId`; primary-image metadata validates canonical redirects and identifies price-result lots. All declared photo numbers use original `_x.jpg` sources with version and no thumbnail resize parameters. |
| `milleabros` | `auctions.milleabros.com/auction-lot/<slug>_<10-hex-id>` | Photos in the lot carousel, grouped by `data-photoref` in `data-linknum` order; the canonical URL must match the requested lot. `_original.jpg` first, standard image as fallback. Plain HTTP requests may get "Access Denied"; use `--browser`. |

The initial adapters were checked against the supplied leather-bed and swivel-chair
pages, which declared seven and eight photos. Their first preferred images were
1000 x 1000 and 1100 x 1100 pixels. Other lots may have different source sizes.
The tool fetches the preferred source exposed by each adapter; it cannot guarantee
that a website has exposed its private master image. Dimensions are measured from
downloaded bytes, with EXIF orientation applied to the reported size only.

Search, artist and price-guide pages are reported as `unsupported`.
They are not expanded into additional lots. Other hosts need an adapter; there is
no broad fallback that might mistake advertisements or recommendations for the
requested furniture. See [the adapter authoring guide](ADAPTERS.md).

## Output, resume and reporting

```text
auction-downloads/
  manifest.json       Source notes, lot metadata, per-photo provenance and status
  report.csv          One summary row per URL, including its folder
  lots/<site>-<lot-name>-<url-hash>/
    lot.json          Portable source notes, metadata and local file paths
    page-<sha256>.html Captured lot page
    <sha256>.jpg       Original gallery images beside their page
```

Each photo records its stable gallery key, requested/final URLs, SHA-256, relative
file path, measured dimensions, byte size and whether a fallback was used. Page
HTML is content-addressed too. Repeated runs update the generated manifest/report;
source lists, existing different image bytes and authored project data are preserved.
Each source URL gets a stable folder derived from its site, a shortened readable
URL slug and a URL hash. Identical photos within one lot can share a file; separate
lots keep their own copies so each directory is self-contained. `lot.json` uses
filenames relative to that lot folder; the batch manifest uses batch-relative paths.

To migrate older flat output entirely offline:

```cmd
auction-images organize --output auction-downloads
```

Version 0.2.0 writes manifest schema 2 and automatically migrates schema 1 before
downloading. Migration copies and verifies referenced files into lot folders before
publishing new paths. The complete original `images/`, `pages/`, manifest and report
are retained under `_legacy-v1/`, including older unreferenced page captures. No
images are fetched again. Additional disk space is needed for the copies. Checksum
failures or destination conflicts stop migration and preserve the original manifest.
An interrupted archive resumes by repeating the command. Re-running `organize` on
schema 2 is safe. Keep `_legacy-v1/` until satisfied; 0.1.0 cannot read schema 2.

Completed lots are skipped only after all their recorded image hashes match.
Partial lots are fetched again, reusing verified photos whose keys and source URLs
still match. Missing images are downloaded again. If an existing image file has
different bytes, it is preserved and the conflict is reported. Move that altered
file elsewhere before retrying if you want the original downloaded again.

Progress is checkpointed after each photo and URL. Ctrl+C exits with code 130;
repeat the command to resume. Only one process may write an output directory at
a time. After a hard crash, remove `.auction-images.lock` **only after checking
that no downloader is still using that directory**.

| Status | Meaning |
| --- | --- |
| `complete` | Every declared photo downloaded or verified. Check warnings for smaller fallbacks. |
| `partial` | Gallery discovered, but one or more photos failed. Re-run to retry. |
| `review` | Lot identity/gallery could not be established, or the page redirected elsewhere. |
| `unsupported` | No adapter for that host/route, including listing pages. |
| `error` | Page/network/file operation failed. Details are in the report. |

Exit codes: **0** all selected URLs complete; **1** at least one selected URL needs
attention; **2** configuration/startup failure; **130** interrupted. Reports include
previously processed URLs in the same output directory; exit status summarizes
only this invocation's selected URLs. Completed lots are not refreshed to discover
newly added photos. Use a new output directory to recheck a completed gallery or
retry a preferred source after a successful smaller fallback.

The repository ignores the default `auction-downloads/` directory. Custom output
directories should be outside source control or explicitly ignored. Saved HTML and
source URLs can contain website metadata; review before sharing. Failed temporary
image writes never become published images. Do not run inside an unrelated output
directory containing its own `manifest.json` or `report.csv`.

## Rename Millea Bros lot images

```cmd
auction-images organize --output "L:\EPSTEIN\epstein-auctions\auction-images\auction-downloads\processed_lots" --rename-lot-images
```

The switch scans the base folder and its subdirectories for `lot.json` and works
offline. A folder such as `milleabros-select-lot-1107-...` gets filenames such as
`milleabros-select-lot-1107_001.jpg`. It preserves each extension and uses the
recorded gallery order, followed by any extra images in filename order. It
keeps existing numbered names and updates references in `lot.json` and matching
entries in the download manifest.

Older Millea Bros folders can take the auction type from a `select-lots` or
`estate-lots` parent and the lot number from a `Lot <number>:` note. If either
value is unavailable, the CLI reports the folder and skips its image renames.

The command writes UTF-8 `lot-notes.txt` in the base folder, with each lot's
`source.notes` lines followed by `source.url` and a blank line between lots.
It includes readable source metadata from skipped folders and exits with code 1
if any folder is skipped. Repeat the command to refresh the report.

## Optional browser mode

Direct HTTP is the default. If a supported page requires JavaScript rendering:

```cmd
uv tool install --editable ".\cli\auction-images[browser]"
auction-images install-browser
auction-images download urls.md --browser
```

For local development instead:

```cmd
uv sync --project cli\auction-images --extra browser
uv run --project cli\auction-images auction-images install-browser
uv run --project cli\auction-images auction-images download urls.md --browser
```

This uses an isolated headless Chromium session and that session's request client
for images. It does not use your signed-in browser, import cookies, solve access
challenges or perform login steps. Persistent blocks remain report items. Standard
HTTP requests retry transient network failures and HTTP 408/429/5xx errors within
the configured budget; browser errors are reported without repeated navigation.
Requests are sequential, with a default one-second minimum spacing, a 30-second
timeout and two retries. HTML is limited to 8 MiB, images to 64 MiB; the optional
browser request client buffers response bodies before the final size check when
Content-Length is unavailable.

## Tests and adapter development

```cmd
uv run --project cli\auction-images python -m unittest discover -s cli\auction-images\tests -v
auction-images inspect "https://www.liveauctioneers.com/item/206999552_chair" --html cli\auction-images\tests\fixtures\liveauctioneers.html
```

Tests use synthetic saved-page fixtures and fake network responses; no live site
or credentials are required. They cover gallery identity, recommendation exclusion,
tracking deduplication, note preservation, original-byte validation, fallback
warnings, per-lot grouping, migration/recovery, partial/interrupted resume, conflicts and CLI
exit codes. The adapter guide includes a copyable starting implementation and a
checklist for testing a new site.
