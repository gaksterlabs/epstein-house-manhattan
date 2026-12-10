"""Checkpointed acquisition with a self-contained directory per source lot."""
from __future__ import annotations

from collections import Counter
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime, timezone
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import unquote, urlsplit
import warnings

from PIL import Image, ImageOps

from .adapters import ReviewRequired, adapter_for


def digest(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


def image_info(body: bytes):
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with Image.open(io.BytesIO(body)) as image:
            formats = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp", "TIFF": "tif", "GIF": "gif"}
            if image.format not in formats or getattr(image, "n_frames", 1) != 1:
                raise ValueError("Expected a supported still image")
            extension = formats[image.format]
            image.verify()
        with Image.open(io.BytesIO(body)) as image:
            image.load()
            width, height = ImageOps.exif_transpose(image).size
    return extension, width, height


def atomic_write(path: Path, body: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".auction-", suffix=".part", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(body)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def valid_record(root: Path, record: dict) -> bool:
    try:
        path = (root / record["file"]).resolve()
        if not path.is_relative_to(root.resolve()):
            return False
        return digest(path.read_bytes()) == record["sha256"]
    except (OSError, KeyError):
        return False


def save_manifest(root, manifest):
    manifest["updated_at"] = datetime.now(timezone.utc).isoformat()
    atomic_write(root / "manifest.json", (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))


def lot_folder(url: str, adapter: str = "") -> str:
    site = re.sub(r'[^a-z0-9]+', '-', (adapter or urlsplit(url).hostname or 'site').lower()).strip('-')[:24]
    slug = re.sub(r'[^a-z0-9]+', '-', unquote(urlsplit(url).path).rstrip('/').rsplit('/', 1)[-1].lower()).strip('-')[:48]
    return f"lots/{site}-{slug or 'lot'}-{digest(url.encode('utf-8'))[:12]}"


def within(root: Path, relative: str) -> Path:
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()) or path == root.resolve():
        raise ValueError(f"Path escapes output directory: {relative}")
    return path


def preserve_write(path: Path, body: bytes):
    if path.exists():
        if path.read_bytes() != body:
            raise ValueError(f"Preserved differing existing file: {path}")
    else:
        atomic_write(path, body)


def save_lot(root, item):
    if not item.get("folder"):
        return
    local = deepcopy(item)
    local["schema_version"] = 2
    local.pop("folder", None)
    if local.get("page_file"):
        local["page_file"] = Path(local["page_file"]).name
    for image in local.get("images", []):
        image["file"] = Path(image["file"]).name
    atomic_write(within(root, item["folder"] + "/lot.json"),
                 (json.dumps(local, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))


def migrate_layout(root, manifest, emit=print):
    """Copy and verify before changing paths; archive the complete v1 tree intact."""
    if manifest["schema_version"] == 1:
        emit("Organizing existing downloads into lot folders (offline); originals retained in _legacy-v1/.")
        updated = deepcopy(manifest)
        for url, item in updated["items"].items():
            if not item.get("page_file") and not item.get("images"):
                continue
            folder = lot_folder(url, item.get("adapter", ""))
            item["folder"] = folder
            if item.get("page_file"):
                body = within(root, item["page_file"]).read_bytes()
                relative = f"{folder}/page-{digest(body)}.html"
                preserve_write(within(root, relative), body)
                item["page_file"] = relative
            for image in item.get("images", []):
                body = within(root, image["file"]).read_bytes()
                if digest(body) != image["sha256"]:
                    raise ValueError(f"Image checksum mismatch; original manifest preserved: {image['file']}")
                relative = f"{folder}/{image['sha256']}{Path(image['file']).suffix}"
                preserve_write(within(root, relative), body)
                image["file"] = relative
            save_lot(root, item)
        # Preserve old metadata before publishing any new manifest paths.
        preserve_write(within(root, "_legacy-v1/manifest.json"), (root / "manifest.json").read_bytes())
        if (root / "report.csv").exists():
            preserve_write(within(root, "_legacy-v1/report.csv"), (root / "report.csv").read_bytes())
        updated["schema_version"] = 2
        updated["migration"] = {"from_schema": 1, "archive_pending": True}
        save_manifest(root, updated)
        manifest = updated
    if manifest.get("migration", {}).get("archive_pending"):
        # Paths are resolved/contained before each directory move on Windows.
        # No recursive delete; unreferenced old captures are retained as well.
        for name in ("images", "pages"):
            old = within(root, name)
            archive = within(root, "_legacy-v1/" + name)
            if old.exists():
                if archive.exists():
                    raise ValueError(f"Both old and archived {name} directories exist; preserved for review")
                old.rename(archive)
        manifest["migration"]["archive_pending"] = False
        save_manifest(root, manifest)
    return manifest


def report(root, manifest):
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(["url", "status", "title", "folder", "downloaded", "expected", "notes", "details"])
    for url, item in manifest["items"].items():
        writer.writerow([url, item["status"], item.get("title", ""), item.get("folder", ""), len(item.get("images", [])),
                         item.get("expected", ""), " | ".join(item.get("source", {}).get("notes", [])),
                         " | ".join(item.get("errors", []) + item.get("warnings", []))])
    body = buffer.getvalue().encode("utf-8-sig")
    path = root / "report.csv"
    # Avoid needless replacement, especially when an unchanged CSV is open in Excel.
    if not path.exists() or path.read_bytes() != body:
        atomic_write(path, body)


def acquire(source, root, manifest, network):
    url = source.url
    previous = manifest["items"].get(url, {})
    item = {"source": asdict(source), "status": "pending",
            "images": previous.get("images", []).copy(), "errors": []}
    adapter = adapter_for(url)
    manifest["items"][url] = item
    if not adapter:
        item.update(status="unsupported", errors=["No lot adapter: listing/search pages are not crawled"])
        return item
    item["adapter"] = adapter.name
    item["folder"] = previous.get("folder") or lot_folder(url, adapter.name)
    if previous.get("status") == "complete" and previous.get("images") and all(
            valid_record(root, image) for image in previous["images"]):
        item.update(previous)
        item["source"] = asdict(source)
        item["resumed"] = True
        return item
    try:
        html, final_url = network.page(url)
        page_path = item["folder"] + "/page-" + digest(html.encode("utf-8")) + ".html"
        preserve_write(within(root, page_path), html.encode("utf-8"))
        item.update(page_file=page_path, final_page_url=final_url)
        accepts = getattr(adapter, "accepts_page", lambda original, final, html: adapter.supports(final))
        if not accepts(url, final_url, html):
            raise ReviewRequired("Page redirect changed the supported lot route or primary lot identity")
        gallery = adapter.extract(url, html)
        if not gallery.photos or len({p.key for p in gallery.photos}) != len(gallery.photos):
            raise ReviewRequired("Gallery must contain uniquely identified photos")
        item.update(lot_id=gallery.lot_id, title=gallery.title, expected=len(gallery.photos), warnings=gallery.warnings)
        old_images = {image["key"]: image for image in previous.get("images", [])}
        item["images"] = []
        for photo in gallery.photos:
            old = old_images.get(photo.key)
            if old and valid_record(root, old) and old.get("source_url") in photo.urls:
                item["images"].append(old)
                save_lot(root, item)
                save_manifest(root, manifest)
                continue
            errors = []
            for index, image_url in enumerate(photo.urls):
                try:
                    body, final_image_url = network.get(image_url, referer=url)
                    extension, width, height = image_info(body)
                    checksum = digest(body)
                    relative = f"{item['folder']}/{checksum}.{extension}"
                    target = within(root, relative)
                    if target.exists():
                        if digest(target.read_bytes()) != checksum:
                            raise ValueError(f"Preserved differing existing file: {relative}")
                    else:
                        atomic_write(target, body)
                    item["images"].append({"key": photo.key, "source_url": image_url,
                                           "final_url": final_image_url, "file": relative,
                                           "sha256": checksum, "width": width, "height": height,
                                           "size_bytes": len(body), "fallback": index > 0,
                                           "attempt_errors": errors})
                    if index:
                        item["warnings"].append(f"Photo {photo.key}: used fallback; preferred source failed")
                    break
                except Exception as exc:
                    errors.append(f"{image_url}: {type(exc).__name__}: {exc}")
            else:
                item["errors"].append(f"Photo {photo.key}: " + " | ".join(errors))
            # A process interruption after any photo can resume without re-downloading it.
            item["status"] = "partial"
            save_lot(root, item)
            save_manifest(root, manifest)
        item["status"] = "complete" if not item["errors"] else "partial"
    except ReviewRequired as exc:
        item.update(status="review", errors=[str(exc)])
    except Exception as exc:
        item.update(status="error", errors=[f"{type(exc).__name__}: {exc}"])
    return item


@contextmanager
def output_lock(root):
    root.mkdir(parents=True, exist_ok=True)
    lock = root / ".auction-images.lock"
    # Exclusive creation prevents two writers losing each other's checkpoints.
    try:
        handle = lock.open("x", encoding="utf-8")
    except FileExistsError as exc:
        raise ValueError(f"Output is locked: {lock}. If no downloader is running, remove the stale lock.") from exc
    with handle:
        handle.write(str(os.getpid()))
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)


def load_manifest(root):
    path = root / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"schema_version": 2, "items": {}}
    if manifest.get("schema_version") not in {1, 2} or not isinstance(manifest.get("items"), dict):
        raise ValueError("Unsupported manifest schema; use a new output directory")
    return manifest


def organize(root: Path, emit=print):
    """Migrate existing output without constructing a network client."""
    if not (root / "manifest.json").is_file():
        raise ValueError("No manifest.json in output directory")
    with output_lock(root):
        manifest = migrate_layout(root, load_manifest(root), emit)
        for item in manifest["items"].values():
            save_lot(root, item)
        report(root, manifest)
    return manifest


def run(sources, root: Path, network, emit=print):
    with output_lock(root):
        manifest = migrate_layout(root, load_manifest(root), emit)
        counts = Counter()
        try:
            for source in sources:
                item = acquire(source, root, manifest, network)
                save_lot(root, item)
                save_manifest(root, manifest)
                report(root, manifest)
                counts[item["status"]] += 1
                emit(f"{item['status'].upper()}: {source.url} ({len(item['images'])}/{item.get('expected', '?')} photos)"
                     + (" [verified existing files]" if item.get("resumed") else ""))
        finally:
            for item in manifest["items"].values():
                save_lot(root, item)
            save_manifest(root, manifest)
            report(root, manifest)
        return counts
