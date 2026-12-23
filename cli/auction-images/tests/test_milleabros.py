from pathlib import Path
import unittest

from auction_images.adapters import ReviewRequired, adapter_for

URL = "https://auctions.milleabros.com/auction-lot/edwardian-leather-barrel-back-wing-chair_00642e39c6"
HTML = (Path(__file__).parent / "fixtures" / "milleabros.html").read_text()
BASE = "https://image.invaluable.com/housePhotos/MilleaBros/26/793226/H2037-L"


class MilleaBrosTests(unittest.TestCase):
    def test_routes(self):
        self.assertEqual(adapter_for(URL).name, "milleabros")
        for bad in ("https://auctions.milleabros.com/auctions",
                    "https://auctions.milleabros.com/auction-lot/chair",
                    "https://example.com/auction-lot/chair_00642e39c6"):
            self.assertIsNone(adapter_for(bad))

    def test_gallery_deduplicates_orders_and_prefers_original(self):
        gallery = adapter_for(URL).extract(URL, HTML)
        self.assertEqual(gallery.lot_id, "00642e39c6")
        self.assertEqual(gallery.title, "Edwardian leather barrel back wing chair")
        self.assertEqual([p.key for p in gallery.photos], ["ACF3051CB9", "6B49877D04", "664A402E07"])
        self.assertEqual(gallery.photos[1].urls, [BASE + "406904169_original.jpg", BASE + "406904169.jpg"])
        self.assertEqual(gallery.warnings, [])
        self.assertFalse(any("999999999" in u or "_thz" in u for p in gallery.photos for u in p.urls))

    def test_mobile_only_page_warns_about_fallback(self):
        html = "".join(line for line in HTML.splitlines(True) if "_original" not in line or "desktop" not in line)
        gallery = adapter_for(URL).extract(URL, html.replace("_original", ""))
        self.assertEqual(len(gallery.photos), 3)
        self.assertEqual(len(gallery.warnings), 3)

    def test_wrong_lot_missing_gallery_and_gap(self):
        adapter = adapter_for(URL)
        other = URL.replace("00642e39c6", "0000000000")
        with self.assertRaises(ReviewRequired):
            adapter.extract(other, HTML)
        with self.assertRaises(ReviewRequired):
            adapter.extract(URL, HTML.replace('data-photoref', 'data-x'))
        with self.assertRaises(ReviewRequired):
            adapter.extract(URL, HTML.replace('data-linknum="1"', 'data-linknum="7"'))

    def test_redirect_validation(self):
        adapter = adapter_for(URL)
        self.assertTrue(adapter.accepts_page(URL, URL, HTML))
        with self.assertRaises(ReviewRequired):
            adapter.accepts_page(URL.replace("00642e39c6", "0000000000"),
                                 URL.replace("00642e39c6", "0000000000"), HTML)


if __name__ == "__main__":
    unittest.main()
