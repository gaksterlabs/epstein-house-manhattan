"""Millea Bros (auctions.milleabros.com) lot galleries."""
from __future__ import annotations

from html.parser import HTMLParser
import re
from urllib.parse import urlsplit

from .adapters import Gallery, Photo, ReviewRequired

LOT_PATH = r'/auction-lot/[^/]+_([a-fA-F0-9]{10})/?'
IMAGE_HOST = "image.invaluable.com"


class Carousel(HTMLParser):
    """Collect carousel anchors, the page's canonical URL and the lot heading."""

    def __init__(self, html: str):
        super().__init__(convert_charrefs=True)
        self.canonical = self.og_url = self.title = ""
        self.links: list[dict[str, str]] = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = {k: v or "" for k, v in attrs}
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonical = attrs.get("href", "")
        elif tag == "meta" and attrs.get("property") == "og:url":
            self.og_url = attrs.get("content", "")
        elif tag == "meta" and attrs.get("property") == "og:title":
            self.title = attrs.get("content", "")
        elif tag == "a" and attrs.get("data-photoref"):
            self.links.append(attrs)


class MilleaBros:
    name = "milleabros"
    hosts = {"auctions.milleabros.com"}

    def supports(self, url: str) -> bool:
        parts = urlsplit(url)
        return parts.hostname in self.hosts and bool(re.fullmatch(LOT_PATH, parts.path))

    def lot_id(self, url: str) -> str:
        return re.fullmatch(LOT_PATH, urlsplit(url).path)[1].lower()

    def primary_id(self, page: Carousel) -> str | None:
        for candidate in (page.canonical, page.og_url):
            if candidate and self.supports(candidate):
                return self.lot_id(candidate)
        return None

    def accepts_page(self, url: str, final_url: str, html: str) -> bool:
        if not self.supports(final_url):
            return False
        primary = self.primary_id(Carousel(html))
        if primary and primary != self.lot_id(url):
            raise ReviewRequired(f"Requested Millea Bros lot {self.lot_id(url)}; page's canonical lot is {primary}")
        return self.lot_id(url) == self.lot_id(final_url)

    def extract(self, url: str, html: str) -> Gallery:
        lot_id = self.lot_id(url)
        page = Carousel(html)
        primary = self.primary_id(page)
        if primary != lot_id:
            raise ReviewRequired("Millea Bros page's canonical URL does not identify the requested lot")
        # The same photo appears in desktop, modal and mobile carousels:
        # group by photoref. Desktop/modal links use "_original"; mobile links do not.
        found: dict[str, dict] = {}
        for link in page.links:
            ref, number = link["data-photoref"], link.get("data-linknum", "")
            if not number.isdigit():
                raise ReviewRequired("Unexpected Millea Bros carousel position")
            entry = found.setdefault(ref, {"number": int(number), "urls": []})
            if entry["number"] != int(number):
                raise ReviewRequired("Millea Bros photo appears at conflicting positions")
            for source in (link.get("data-image"), link.get("href")):
                if not source:
                    continue
                parts = urlsplit(source)
                if parts.scheme != "https" or parts.hostname != IMAGE_HOST or not re.search(r'\.jpe?g$', parts.path):
                    raise ReviewRequired("Unexpected Millea Bros image source")
                if source not in entry["urls"]:
                    entry["urls"].append(source)
        numbers = sorted(e["number"] for e in found.values())
        if not found or numbers != list(range(len(found))):
            raise ReviewRequired("Millea Bros gallery is missing or has gaps; try --browser or inspect saved HTML")
        photos, warnings = [], []
        for ref, entry in sorted(found.items(), key=lambda item: item[1]["number"]):
            urls = sorted(entry["urls"], key=lambda u: not urlsplit(u).path.endswith("_original.jpg"))
            if not urlsplit(urls[0]).path.endswith("_original.jpg"):
                warnings.append(f"Photo {ref} has no _original source; using the standard image")
            photos.append(Photo(ref, urls))
        title = re.sub(r'^Lot\s*-\s*', '', page.title).strip() or lot_id
        return Gallery(lot_id, title, photos, warnings)
