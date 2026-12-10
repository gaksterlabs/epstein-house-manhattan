import io
from urllib.error import HTTPError, URLError
import unittest
from unittest.mock import patch

from auction_images.network import FetchError, Network


class Response(io.BytesIO):
    url = "https://cdn.example/photo.png"


class NetworkTests(unittest.TestCase):
    @patch("auction_images.network.urlopen")
    def test_referer_and_bounded_body(self, urlopen):
        urlopen.return_value = Response(b"image-bytes")
        with Network(delay=0) as client:
            body, final = client.get("https://cdn.example/photo.png", referer="https://auction.example/lot/1", max_bytes=20)
        self.assertEqual(body, b"image-bytes")
        self.assertEqual(final, Response.url)
        request = urlopen.call_args.args[0]
        self.assertEqual(request.get_header("Referer"), "https://auction.example/lot/1")
        urlopen.return_value = Response(b"x" * 21)
        with self.assertRaisesRegex(FetchError, "byte limit"):
            Network(delay=0).get("https://cdn.example/photo.png", max_bytes=20)

    @patch("auction_images.network.time.sleep")
    @patch("auction_images.network.urlopen")
    def test_transient_error_retries_but_403_does_not(self, urlopen, sleep):
        urlopen.side_effect = [URLError("connection reset"), Response(b"ok")]
        self.assertEqual(Network(delay=0, retries=1).get("https://cdn.example/photo.png")[0], b"ok")
        self.assertEqual(urlopen.call_count, 2)
        urlopen.reset_mock()
        urlopen.side_effect = HTTPError("https://cdn.example/photo.png", 403, "Forbidden", {}, None)
        with self.assertRaisesRegex(FetchError, "403"):
            Network(delay=0, retries=2).get("https://cdn.example/photo.png")
        self.assertEqual(urlopen.call_count, 1)

    @patch("auction_images.network.urlopen")
    def test_invalid_url_never_requests(self, urlopen):
        for url in ["file:///C:/secret.png", "data:image/png;base64,abc", "/relative.png"]:
            with self.assertRaises(FetchError):
                Network(delay=0).get(url)
        urlopen.assert_not_called()


if __name__ == "__main__":
    unittest.main()
