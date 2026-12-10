"""Read URLs as data; retain adjacent research notes without interpreting them."""
from dataclasses import dataclass, field
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


@dataclass
class Source:
    url: str
    original_urls: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    lines: list[int] = field(default_factory=list)


def canonical_url(url: str) -> str:
    parts = urlsplit(url)
    dropped = {"queryid", "algindex", "objectid"} if parts.hostname in {
        "invaluable.com", "www.invaluable.com"} and parts.path.startswith("/auction-lot/") else set()
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if not k.lower().startswith("utm_") and k.lower() not in dropped]
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path, urlencode(query), ""))


def read_sources(text: str) -> list[Source]:
    sources: dict[str, Source] = {}
    current = None
    for line_number, line in enumerate(text.splitlines(), 1):
        matches = re.findall(r'https?://[^\s<>\]\)]+', line)
        if matches:
            for raw in matches:
                url = canonical_url(raw)
                current = sources.setdefault(url, Source(url))
                if raw not in current.original_urls:
                    current.original_urls.append(raw)
                current.lines.append(line_number)
        elif not line.strip() or line.lstrip().startswith(("#", "**")):
            current = None
        elif current and (note := line.strip().lstrip("* ")) and note not in current.notes:
            current.notes.append(note)
    return list(sources.values())
