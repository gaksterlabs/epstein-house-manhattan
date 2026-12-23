"""Site-specific discovery only; no networking or file writes in adapters."""
from __future__ import annotations

from dataclasses import dataclass, field
from html.parser import HTMLParser
import json
import re
from urllib.parse import urlencode, urlsplit


class ReviewRequired(ValueError):
    """The page does not establish the requested lot's complete gallery."""


@dataclass
class Photo:
    key: str
    urls: list[str]  # Preferred source first; remaining URLs are fallbacks.


@dataclass
class Gallery:
    lot_id: str
    title: str
    photos: list[Photo]
    warnings: list[str] = field(default_factory=list)


class Scripts(HTMLParser):
    def __init__(self, html: str):
        super().__init__(convert_charrefs=False)
        self.scripts: list[str] = []
        self.meta: dict[str, str] = {}
        self.current: list[str] | None = None
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag == "meta":
            attrs = dict(attrs)
            self.meta[attrs.get("property") or attrs.get("name")] = attrs.get("content", "")
        if tag == "script":
            self.current = []

    def handle_data(self, data):
        if self.current is not None:
            self.current.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.current is not None:
            self.scripts.append("".join(self.current))
            self.current = None


def objects(html: str):
    """Read JSON scripts and the two sites' JSON state assignments, never eval JS."""
    decoder = json.JSONDecoder()
    for script in Scripts(html).scripts:
        try:
            yield json.loads(script)
            continue
        except ValueError:
            pass
        for match in re.finditer(r'(?:window\.)?__(?:PRELOADED_STATE|INITIAL_STATE)__\s*=\s*', script):
            try:
                yield decoder.raw_decode(script[match.end():])[0]
            except ValueError:
                continue


def mappings(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from mappings(child)
    elif isinstance(value, list):
        for child in value:
            yield from mappings(child)


class Invaluable:
    name = "invaluable"
    hosts = {"invaluable.com", "www.invaluable.com"}

    def supports(self, url: str) -> bool:
        return urlsplit(url).hostname in self.hosts and bool(
            re.fullmatch(r'/auction-lot/[^/]+-c-[a-fA-F0-9]+/?', urlsplit(url).path))

    def extract(self, url: str, html: str) -> Gallery:
        reference = urlsplit(url).path.rstrip("/").rsplit("-c-", 1)[-1].upper()
        for state in objects(html):
            for lot in mappings(state):
                if str(lot.get("lotRef", "")).upper() != reference:
                    continue
                photos = []
                for i, item in enumerate(lot.get("photos", []), 1):
                    if not isinstance(item, dict):
                        raise ReviewRequired("Unexpected Invaluable photo structure")
                    urls = list(dict.fromkeys(v for k in ("large", "medium")
                                              if isinstance((v := item.get(k)), str) and v))
                    if not urls:
                        raise ReviewRequired("An Invaluable gallery photo has no source URL")
                    photos.append(Photo(str(item.get("ref") or i), urls))
                if photos:
                    return Gallery(str(lot.get("lotId", reference)), lot.get("lotTitle", reference), photos)
        raise ReviewRequired("Requested Invaluable lot/gallery not found; try --browser or inspect saved HTML")


class LiveAuctioneers:
    name = "liveauctioneers"
    hosts = {"liveauctioneers.com", "www.liveauctioneers.com"}

    def supports(self, url: str) -> bool:
        return urlsplit(url).hostname in self.hosts and bool(
            re.fullmatch(r'(?:/item/\d+(?:_[^/]+)?/?|/price-result/[^/]+/?)', urlsplit(url).path))

    def primary_id(self, html: str) -> str | None:
        # Social-preview metadata identifies the primary lot, unlike recommendations.
        image = Scripts(html).meta.get("og:image", "")
        match = re.search(r'/(\d+)_\d+_x\.', urlsplit(image).path)
        return match[1] if match else None

    def requested_id(self, url: str, html: str) -> str | None:
        match = re.match(r'/item/(\d+)', urlsplit(url).path)
        return match[1] if match else self.primary_id(html)

    def accepts_page(self, url: str, final_url: str, html: str) -> bool:
        if not self.supports(final_url):
            return False
        requested = self.requested_id(url, html)
        final = self.requested_id(final_url, html)
        if requested and final and requested != final:
            raise ReviewRequired(f"Requested LiveAuctioneers item {requested}; redirected page's primary item is {final}")
        return bool(requested and requested == final)

    def extract(self, url: str, html: str) -> Gallery:
        item_id = self.requested_id(url, html)
        primary = self.primary_id(html)
        if not item_id or (primary and primary != item_id):
            raise ReviewRequired("LiveAuctioneers primary page image does not identify the requested item")
        for state in objects(html):
            for node in mappings(state):
                lot = node.get("itemSummary", {}).get("byId", {}).get(item_id) if isinstance(
                    node.get("itemSummary"), dict) else None
                if not isinstance(lot, dict):
                    continue
                if str(lot.get("itemId")) != item_id:
                    raise ReviewRequired("LiveAuctioneers item ID mismatch")
                seller, catalog = str(lot.get("sellerId", "")), str(lot.get("catalogId", ""))
                numbers = lot.get("photos", [])
                if not seller.isdigit() or not catalog.isdigit() or not isinstance(numbers, list):
                    raise ReviewRequired("Unexpected LiveAuctioneers gallery structure")
                photos = []
                for number in numbers:
                    if not str(number).isdigit():
                        raise ReviewRequired("Unexpected LiveAuctioneers photo number")
                    base = f"https://p1.liveauctioneers.com/{seller}/{catalog}/{item_id}_{number}_x.jpg"
                    query = urlencode({"version": lot["imageVersion"]}) if lot.get("imageVersion") else ""
                    photos.append(Photo(str(number), [base + ("?" + query if query else "")]))
                if photos:
                    return Gallery(item_id, lot.get("title", item_id), photos)
        raise ReviewRequired("Requested LiveAuctioneers lot/gallery not found; try --browser or inspect saved HTML")


from .millea_bros import MilleaBros

ADAPTERS = [Invaluable(), LiveAuctioneers(), MilleaBros()]


def adapter_for(url: str):
    return next((adapter for adapter in ADAPTERS if adapter.supports(url)), None)
