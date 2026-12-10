# Adding an auction-site adapter

Adapters translate **one known lot page** into a gallery. They do not download
files, decide output paths or change project records. The shared downloader handles
networking, validation, checksums, per-lot folders, original-byte storage, resume
and reports. Adapters need no output-layout logic.

## 1. Capture one representative lot page

Open a public lot page, identify its lot ID and count the gallery photos. Save
the HTML from the browser, or inspect a captured `lots/<lot-folder>/page-*.html` from a run. Search
the HTML for a known image filename, `application/json`, `__PRELOADED_STATE__`,
`__INITIAL_STATE__`, `__NEXT_DATA__`, `photos` or `images`. An original HTTP response
and a browser's rendered HTML can differ. For JavaScript-only galleries, inspect
the page's own network responses to understand where the gallery comes from;
this version's adapter interface receives HTML only, so state absent from rendered
HTML needs an explicit acquisition change, not a guessed URL collection.

Locate the **specific lot record**. Pages commonly contain recommendations,
seller logos and adverts alongside the real gallery. Record:

- The supported hostnames and lot URL path pattern.
- How the URL's lot ID matches the page's record.
- The gallery array and stable identifier for each photo.
- The preferred full-size URL and any real fallback URLs for each photo.
- Whether URLs expire or require the page's Referer/session.

Use actual original/large fields or a verified site URL convention. Do not invent
image numbers by probing until a 404, remove signatures, guess `_original`
filenames, or increase a resize parameter and assume it creates more detail.
Keep version/signature parameters. Never use `eval` or execute page scripts.

## 2. Add a small adapter

Create `src/auction_images/example_site.py`. This fictional example assumes a
JSON script containing a `lot` object. Replace its hosts, route and data fields
with what you observed:

```python
import re
from urllib.parse import urlsplit

from .adapters import Gallery, Photo, ReviewRequired, objects


class ExampleAuctions:
    name = "example-auctions"
    hosts = {"auctions.example", "www.auctions.example"}

    def supports(self, url):
        parts = urlsplit(url)
        return parts.hostname in self.hosts and bool(
            re.fullmatch(r"/lot/\d+/?", parts.path)
        )

    def extract(self, url, html):
        lot_id = urlsplit(url).path.rstrip("/").rsplit("/", 1)[-1]
        for state in objects(html):
            if not isinstance(state, dict):
                continue
            lot = state.get("lot")
            if not isinstance(lot, dict) or str(lot.get("id")) != lot_id:
                continue
            photos = []
            for photo in lot.get("gallery", []):
                if not isinstance(photo, dict):
                    raise ReviewRequired("Unexpected gallery entry")
                urls = [photo[key] for key in ("original", "large")
                        if isinstance(photo.get(key), str) and photo[key]]
                if not urls or not photo.get("id"):
                    raise ReviewRequired("A gallery entry lacks its ID/source")
                photos.append(Photo(str(photo["id"]), list(dict.fromkeys(urls))))
            if photos:
                return Gallery(lot_id, lot.get("title", lot_id), photos)
        raise ReviewRequired("Requested lot and its gallery were not found")
```

The contract is:

| Member | Responsibility |
| --- | --- |
| `name` | Stable, unique CLI site name. |
| `hosts` | Explicit set of supported DNS hostnames, for display and matching. |
| `supports(url)` | Match only real lot routes; reject category/search/login routes. |
| `extract(url, html)` | Return `Gallery` or raise `ReviewRequired`; no I/O. |
| `accepts_page(url, final_url, html)` | Optional redirect validator returning a boolean or raising `ReviewRequired` with details. Default: final URL must be supported. Override for canonical redirects, checking that the primary lot still matches the requested identity. |
| `Gallery.lot_id`, `.title` | Source lot identity and human-readable title. |
| `Gallery.photos` | Every declared photo, in gallery order. |
| `Photo.key` | Unique, stable identifier within this lot; used by resume. |
| `Photo.urls` | Absolute HTTP(S) URLs ordered preferred first, then fallbacks for that same photograph. |
| `Gallery.warnings` | Optional known limitations to show in the manifest/report. |

The downloader uses the first URL that returns a decodable still image. It does
not download every alternative and compare resolution. Therefore the adapter must
order alternatives using the site's actual quality fields. A fallback gets an
explicit warning. Empty galleries, missing sources and identity mismatches must
raise `ReviewRequired`; do not silently return fewer photos than the site declares.

`objects(html)` reads JSON script contents regardless of their script ID and the
two recognized JavaScript state assignments. `mappings(value)` walks dictionaries
inside JSON. If your site uses another assignment, extend this parser with a
specific fixture; never use a broad regular expression over every image in HTML.

## 3. Register the adapter

At the **bottom** of `adapters.py`, import and instantiate it after the shared
types/helpers have been defined:

```python
from .example_site import ExampleAuctions

ADAPTERS = [Invaluable(), LiveAuctioneers(), ExampleAuctions()]
```

Replace the existing `ADAPTERS` declaration rather than creating two registries.
The CLI's `adapters` output, `--site` choices and downloader dispatch all use this
one list. The two initial implementations live in `adapters.py`; separate modules
keep additional site logic easy to find. If the project grows enough to make this
import arrangement awkward, move shared types to a separate module then.

## 4. Add offline tests before a live run

Create a small synthetic HTML fixture under `tests/fixtures/` that reproduces
the relevant page structure. Include a second, unrelated lot/recommendation with
images so the tests demonstrate correct exclusion. Omit cookies, access tokens,
personal account data and unnecessary page content.

Add tests to `tests/test_auction_images.py` or a new `test_<site>.py`:

```python
import unittest
from auction_images.adapters import adapter_for, ReviewRequired


class ExampleTests(unittest.TestCase):
    def test_gallery_ignores_other_lots(self):
        url = "https://auctions.example/lot/123"
        html = '''<script type="application/json">{
          "lot": {"id": 123, "title": "Desk", "gallery": [
            {"id": "front", "original": "https://cdn.example/desk.jpg"}
          ]},
          "recommendations": [{"id": 999, "image": "wrong.jpg"}]
        }</script>'''
        result = adapter_for(url).extract(url, html)
        self.assertEqual(result.lot_id, "123")
        self.assertEqual(len(result.photos), 1)
        self.assertEqual(result.photos[0].urls, ["https://cdn.example/desk.jpg"])
        with self.assertRaises(ReviewRequired):
            adapter_for(url).extract(url, html.replace('"id": 123', '"id": 999'))
```

Also cover missing gallery data, malformed entries, all photo numbers, preferred
URL ordering, thumbnail exclusion, meaningful URL queries and unsupported routes.
Run all package tests:

```cmd
uv run --project cli\auction-images python -m unittest discover -s cli\auction-images\tests -v
auction-images inspect "https://auctions.example/lot/123" --html path\to\saved-lot.html
```

Then put one real lot URL in a text file and run it to a **new** output directory:

```cmd
auction-images download example-urls.txt --output auction-downloads\example-check --limit 1
```

Compare downloaded photo count with the website, open the downloaded photos and
check dimensions/provenance in `manifest.json`. Run again and confirm files verify
without network fetches. Add another lot with several images to catch assumptions
about a particular seller or catalog. Browser mode is optional and does not make
an incorrect adapter correct.

## 5. Document and maintain

Update the supported-sources table, package changelog and relevant tests. Follow
Semantic Versioning: a new adapter can be an additive minor release; a compatible
parser repair is normally a patch. Breaking manifest or command changes need
explicit migration instructions and must never silently discard existing records.

If a site changes, use its saved HTML and `inspect` to debug offline. A `review`
result is preferable to downloading unrelated images. The batch report lets the
rest of the sites continue while one adapter is being repaired.
