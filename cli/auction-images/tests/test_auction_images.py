import contextlib
from dataclasses import asdict
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from auction_images.adapters import ADAPTERS, Gallery, Photo, ReviewRequired, adapter_for
from auction_images.cli import main
from auction_images.download import digest, image_info, lot_folder, organize, run
from auction_images.sources import read_sources

FIXTURES = Path(__file__).parent / "fixtures"
INV = "https://www.invaluable.com/auction-lot/bed-1197-c-1e34a09a2c"
LIVE = "https://www.liveauctioneers.com/item/206999552_chair"


def png(color="red", size=(1200, 800)):
    stream = io.BytesIO()
    Image.new("RGB", size, color).save(stream, format="PNG")
    return stream.getvalue()


class FakeNetwork:
    def __init__(self, html=None, failures=None):
        self.html = html or (FIXTURES / "invaluable.html").read_text()
        self.failures = failures or {}
        self.pages = []
        self.images = []

    def page(self, url):
        self.pages.append(url)
        if "page" in self.failures:
            raise self.failures["page"]
        return self.html, url

    def get(self, url, **kwargs):
        self.images.append(url)
        if url in self.failures:
            raise self.failures[url]
        return png("blue" if "back" in url else "red"), url


class SourceTests(unittest.TestCase):
    def test_deduplicate_tracking_preserve_notes_and_significant_queries(self):
        rows = read_sources(f"# Research\n* {INV}?objectID=123&queryID=abc\n0209\n\n{INV}\n??? unsure\n\nhttps://example.com/list?page=2&utm_source=x\nhttps://example.com/list?page=3\n")
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0].url, INV)
        self.assertEqual(rows[0].notes, ["0209", "??? unsure"])
        self.assertEqual(len(rows[0].lines), 2)
        self.assertEqual(rows[1].url, "https://example.com/list?page=2")

    def test_markdown_links_and_blank_line_end_notes(self):
        rows = read_sources(f"[lot]({INV})\n209\n\nAnother heading\n{LIVE}\n")
        self.assertEqual(rows[0].notes, ["209"])
        self.assertEqual(rows[1].notes, [])


class AdapterTests(unittest.TestCase):
    def test_invaluable_excludes_recommendations_and_keeps_all_photos(self):
        gallery = adapter_for(INV).extract(INV, (FIXTURES / "invaluable.html").read_text())
        self.assertEqual(len(gallery.photos), 2)
        self.assertEqual(gallery.photos[0].urls, ["https://images.example/bed-front.jpg", "https://images.example/bed-front_mid.jpg"])
        self.assertNotIn("unrelated", json.dumps(asdict(gallery)))

    def test_live_excludes_recommendations_and_removes_thumbnail_resizing(self):
        gallery = adapter_for(LIVE).extract(LIVE, (FIXTURES / "liveauctioneers.html").read_text())
        self.assertEqual([photo.key for photo in gallery.photos], ["1", "2", "3"])
        self.assertEqual(gallery.photos[-1].urls, ["https://p1.liveauctioneers.com/188/374105/206999552_3_x.jpg?version=1747801719"])

    def test_wrong_lot_and_missing_gallery_require_review(self):
        for adapter, url, fixture in [(ADAPTERS[0], INV.replace("1e34a09a2c", "abcdef"), "invaluable.html"),
                                      (ADAPTERS[1], LIVE.replace("206999552", "123"), "liveauctioneers.html")]:
            with self.assertRaises(ReviewRequired):
                adapter.extract(url, (FIXTURES / fixture).read_text())

    def test_listing_and_lookalike_hosts_not_supported(self):
        for url in ["https://www.liveauctioneers.com/price-guide/alberto-pinto/",
                    "https://www.liveauctioneers.com/price-result/chair/not-a-lot",
                    "https://invaluable.com.evil.test/auction-lot/bed-c-abc"]:
            self.assertIsNone(adapter_for(url))

    def test_live_price_result_and_redirect_validate_primary_lot(self):
        html = (FIXTURES / "liveauctioneers.html").read_text()
        result_url = "https://www.liveauctioneers.com/price-result/swivel-chair/"
        adapter = adapter_for(result_url)
        self.assertTrue(adapter.accepts_page(LIVE, result_url, html))
        self.assertEqual(adapter.extract(result_url, html).lot_id, "206999552")
        wrong_html = html.replace('/206999552_1_x.jpg', '/999999999_1_x.jpg')
        with self.assertRaisesRegex(ReviewRequired, "206999552.*999999999"):
            adapter.accepts_page(LIVE, result_url, wrong_html)
        with self.assertRaises(ReviewRequired):
            adapter.extract(LIVE, wrong_html)
        without_meta = html.replace('property="og:image"', 'property="unrelated"')
        self.assertFalse(adapter.accepts_page(LIVE, result_url, without_meta))

    def test_invalid_gallery_does_not_silently_omit_photo(self):
        html = (FIXTURES / "invaluable.html").read_text().replace('"large":"https://images.example/bed-back.jpg"', '"other":"no URL"')
        with self.assertRaises(ReviewRequired):
            adapter_for(INV).extract(INV, html)


class DownloadTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.sources = read_sources(INV + "\n209\n")

    def tearDown(self):
        self.temp.cleanup()

    def execute(self, network, sources=None):
        counts = run(sources or self.sources, self.root, network, emit=lambda _: None)
        return counts, json.loads((self.root / "manifest.json").read_text(encoding="utf8"))["items"][INV]

    def test_download_originals_and_verified_resume_without_network(self):
        network = FakeNetwork()
        counts, item = self.execute(network)
        self.assertEqual(counts, {"complete": 1})
        self.assertEqual(len(item["images"]), 2)
        self.assertEqual((item["images"][0]["width"], item["images"][0]["height"]), (1200, 800))
        self.assertEqual((self.root / item["images"][0]["file"]).read_bytes(), png())
        self.assertEqual(item["source"]["notes"], ["209"])
        resumed = FakeNetwork(failures={"page": AssertionError("Must not fetch")})
        _, item = self.execute(resumed)
        self.assertTrue(item["resumed"])
        self.assertEqual(resumed.pages, [])
        self.assertTrue((self.root / "report.csv").is_file())

    def test_partial_run_retries_missing_photo_only(self):
        network = FakeNetwork(failures={"https://images.example/bed-back.jpg": OSError("offline")})
        _, item = self.execute(network)
        self.assertEqual(item["status"], "partial")
        second = FakeNetwork()
        _, item = self.execute(second)
        self.assertEqual(item["status"], "complete")
        self.assertEqual(second.images, ["https://images.example/bed-back.jpg"])

    def test_failed_page_preserves_previous_partial_records(self):
        self.execute(FakeNetwork(failures={"https://images.example/bed-back.jpg": OSError("offline")}))
        _, item = self.execute(FakeNetwork(failures={"page": OSError("offline")}))
        self.assertEqual(item["status"], "error")
        self.assertEqual(len(item["images"]), 1)
        second = FakeNetwork()
        self.execute(second)
        self.assertEqual(second.images, ["https://images.example/bed-back.jpg"])

    def test_missing_image_is_reacquired(self):
        _, item = self.execute(FakeNetwork())
        (self.root / item["images"][0]["file"]).unlink()
        second = FakeNetwork()
        _, item = self.execute(second)
        self.assertEqual(item["status"], "complete")
        self.assertEqual(second.images, ["https://images.example/bed-front.jpg"])

    def test_changed_existing_image_preserved_and_reported(self):
        _, item = self.execute(FakeNetwork())
        path = self.root / item["images"][0]["file"]
        path.write_bytes(b"owner-edited")
        _, item = self.execute(FakeNetwork())
        self.assertEqual(path.read_bytes(), b"owner-edited")
        # Medium fallback has different URL but identical bytes; conflict remains explicit.
        self.assertEqual(item["status"], "partial")
        self.assertIn("Preserved differing", str(item["errors"]))

    def test_html_instead_of_image_uses_fallback_with_warning(self):
        network = FakeNetwork()
        original = network.get
        def get(url, **kwargs):
            return (b"<html>access denied</html>", url) if url.endswith("front.jpg") else original(url, **kwargs)
        network.get = get
        _, item = self.execute(network)
        self.assertEqual(item["status"], "complete")
        self.assertTrue(item["images"][0]["fallback"])
        self.assertIn("used fallback", str(item["warnings"]))

    def test_duplicate_bytes_use_one_image_file(self):
        network = FakeNetwork()
        network.get = lambda url, **kwargs: (png(), url)
        _, item = self.execute(network)
        self.assertEqual(len(item["images"]), 2)
        self.assertEqual(len(list((self.root / item["folder"]).glob("*.png"))), 1)

    def test_page_images_and_portable_metadata_share_lot_folder(self):
        _, item = self.execute(FakeNetwork())
        folder = self.root / item["folder"]
        self.assertEqual((self.root / item["page_file"]).parent, folder)
        self.assertTrue(all((self.root / image["file"]).parent == folder for image in item["images"]))
        local = json.loads((folder / "lot.json").read_text(encoding="utf8"))
        self.assertEqual(local["status"], "complete")
        self.assertEqual(local["source"]["notes"], ["209"])
        self.assertTrue((folder / local["page_file"]).is_file())
        self.assertTrue(all((folder / image["file"]).is_file() for image in local["images"]))

    def test_unsupported_pages_do_not_fetch(self):
        network = FakeNetwork()
        counts = run(read_sources("https://example.com/lot"), self.root, network, emit=lambda _: None)
        self.assertEqual(counts, {"unsupported": 1})
        self.assertEqual(network.pages, [])

    def test_interruption_checkpoints_and_releases_lock(self):
        network = FakeNetwork(failures={"https://images.example/bed-back.jpg": KeyboardInterrupt()})
        with self.assertRaises(KeyboardInterrupt):
            self.execute(network)
        self.assertFalse((self.root / ".auction-images.lock").exists())
        second = FakeNetwork()
        _, item = self.execute(second)
        self.assertEqual(item["status"], "complete")
        self.assertEqual(second.images, ["https://images.example/bed-back.jpg"])

    def test_existing_lock_and_unknown_manifest_preserved(self):
        lock = self.root / ".auction-images.lock"
        lock.write_text("other process")
        with self.assertRaisesRegex(ValueError, "locked"):
            self.execute(FakeNetwork())
        lock.unlink()
        path = self.root / "manifest.json"
        path.write_text('{"schema_version":99}')
        with self.assertRaisesRegex(ValueError, "schema"):
            self.execute(FakeNetwork())
        self.assertEqual(path.read_text(), '{"schema_version":99}')

    def test_redirect_outside_lot_route_requires_review(self):
        network = FakeNetwork()
        network.page = lambda _: (network.html, "https://www.invaluable.com/login")
        _, item = self.execute(network)
        self.assertEqual(item["status"], "review")
        self.assertEqual(network.images, [])

    def test_live_canonical_redirect_downloads_the_same_lot(self):
        network = FakeNetwork(html=(FIXTURES / "liveauctioneers.html").read_text())
        network.page = lambda _: (network.html, "https://www.liveauctioneers.com/price-result/swivel-chair/")
        counts = run(read_sources(LIVE), self.root, network, emit=lambda _: None)
        self.assertEqual(counts, {"complete": 1})
        self.assertEqual(len(network.images), 3)


class CliTests(unittest.TestCase):
    def test_organize_command_never_constructs_network(self):
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / "manifest.json").write_text('{"schema_version":2,"items":{}}')
            with patch("auction_images.cli.Network") as network, contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["organize", "--output", temp]), 0)
            network.assert_not_called()

    def test_browser_install_uses_this_python_environment(self):
        with patch("importlib.util.find_spec", return_value=object()), patch("subprocess.call", return_value=0) as call:
            self.assertEqual(main(["install-browser"]), 0)
        self.assertEqual(call.call_args.args[0][1:], ["-m", "playwright", "install", "chromium"])

    def test_inspect_outputs_gallery_json(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = main(["inspect", LIVE, "--html", str(FIXTURES / "liveauctioneers.html")])
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(output.getvalue())["photos"]), 3)

    def test_download_exit_status_and_limit(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "urls.md"
            path.write_text(INV + "\nhttps://example.com/lot\n")
            with patch("auction_images.cli.Network") as mock, contextlib.redirect_stdout(io.StringIO()):
                mock.return_value.__enter__.return_value = FakeNetwork()
                self.assertEqual(main(["download", str(path), "--output", temp, "--limit", "1"]), 0)
                self.assertEqual(main(["download", str(path), "--output", temp]), 1)

    def test_invalid_bytes_rejected(self):
        with self.assertRaises(Exception):
            image_info(b"not an image")


if __name__ == "__main__":
    unittest.main()
