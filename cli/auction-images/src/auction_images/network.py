"""Bounded HTTP and optional rendered-page access with small retry budgets."""
from contextlib import AbstractContextManager
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


class FetchError(RuntimeError):
    pass


class Network(AbstractContextManager):
    def __init__(self, timeout=30, delay=1, retries=2, browser=False):
        self.timeout, self.delay, self.retries = timeout, delay, retries
        self.browser = browser
        self.last = 0.0
        self.playwright = self.context = self.instance = None

    def __enter__(self):
        if self.browser:
            try:
                from playwright.sync_api import sync_playwright
            except ImportError as exc:
                raise FetchError('Install the [browser] extra and run "auction-images install-browser"') from exc
            self.playwright = sync_playwright().start()
            try:
                self.instance = self.playwright.chromium.launch(headless=True)
                self.context = self.instance.new_context()
            except Exception:
                self.__exit__(None, None, None)
                raise
        return self

    def __exit__(self, *args):
        if self.instance:
            self.instance.close()
        if self.playwright:
            self.playwright.stop()

    def pause(self):
        time.sleep(max(0, self.delay - (time.monotonic() - self.last)))
        self.last = time.monotonic()

    def get(self, url, *, referer=None, max_bytes=64 * 1024 * 1024):
        if urlsplit(url).scheme not in {"http", "https"} or not urlsplit(url).hostname:
            raise FetchError("Only absolute HTTP(S) image URLs are supported")
        for attempt in range(self.retries + 1):
            self.pause()
            try:
                headers = {"User-Agent": "Mozilla/5.0 (compatible; AuctionImages/0.1)",
                           "Accept-Encoding": "identity"}
                if referer:
                    headers["Referer"] = referer
                if self.context:
                    response = self.context.request.get(url, headers=headers, timeout=self.timeout * 1000)
                    try:
                        if response.status >= 400:
                            raise FetchError(f"HTTP {response.status}: {url}")
                        # APIResponse buffers its body; Content-Length is an early guard.
                        if int(response.headers.get("content-length", 0)) > max_bytes:
                            raise FetchError("Response exceeds byte limit")
                        body = response.body()
                        final_url = response.url
                    finally:
                        response.dispose()
                else:
                    with urlopen(Request(url, headers=headers), timeout=self.timeout) as response:
                        body = response.read(max_bytes + 1)
                        final_url = response.url
                if len(body) > max_bytes:
                    raise FetchError("Response exceeds byte limit")
                return body, final_url
            except HTTPError as exc:
                if exc.code not in {408, 429, 500, 502, 503, 504}:
                    raise FetchError(f"HTTP {exc.code}: {url}") from exc
                error = exc
            except (URLError, TimeoutError, OSError, FetchError) as exc:
                error = exc
                if isinstance(exc, FetchError):
                    raise
            if attempt < self.retries:
                time.sleep(min(2 ** attempt, 8))
        raise FetchError(str(error))

    def page(self, url):
        if not self.context:
            body, final_url = self.get(url, max_bytes=8 * 1024 * 1024)
            return body.decode("utf-8-sig", errors="replace"), final_url
        self.pause()
        page = self.context.new_page()
        try:
            response = page.goto(url, wait_until="domcontentloaded", timeout=self.timeout * 1000)
            if response and response.status >= 400:
                raise FetchError(f"HTTP {response.status}: {url}")
            # State is normally server-rendered; allow bounded hydration time.
            page.wait_for_timeout(1500)
            html = page.content()
            if len(html.encode("utf-8")) > 8 * 1024 * 1024:
                raise FetchError("Rendered page exceeds byte limit")
            return html, page.url
        finally:
            page.close()
