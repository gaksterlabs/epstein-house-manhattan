"""Manifest-driven acquisition; no network or optional packages imported at startup."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tempfile
from typing import Protocol
from urllib.parse import urlparse


class AssetError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def safe_path(root: Path, relative: str) -> Path:
    p = PurePosixPath(relative)
    if not relative or p.is_absolute() or '..' in p.parts or '\\' in relative or ':' in relative:
        raise AssetError('invalid_manifest', f'Unsafe relative path: {relative}')
    result = root.joinpath(*p.parts).resolve()
    if not result.is_relative_to(root.resolve()):
        raise AssetError('invalid_manifest', f'Path escapes root: {relative}')
    return result


def check_pdf(path: Path, doc: dict, mismatch: str = 'checksum_mismatch') -> None:
    with path.open('rb') as stream:
        head = stream.read(1024)
        stream.seek(max(0, path.stat().st_size - 1024))
        tail = stream.read()
    if not head.startswith(b'%PDF-'):
        code = 'verification_page' if is_verification(head) else 'invalid_pdf'
        raise AssetError(code, f'{path.name}: expected PDF signature; received non-PDF content')
    if b'%%EOF' not in tail:
        raise AssetError('invalid_pdf', f'{path.name}: truncated PDF (no EOF marker)')
    if path.stat().st_size != doc['size_bytes'] or sha256(path) != doc['sha256']:
        raise AssetError(mismatch, f'{path.name}: differs from pinned PDF; manual source review required')


def is_verification(body: bytes, url: str = '') -> bool:
    s = body[:16384].lower()
    return 'age-verify' in url or any(v in s for v in
        (b'age verification', b'age-verification', b'18 years', b'verify your age'))


def matches(path: Path, item: dict) -> bool:
    return path.is_file() and sha256(path) in {item['sha256'], *item.get('accepted_legacy_sha256', [])}


def install_file(source: Path, target: Path, item: dict) -> bool:
    """Validate before atomic creation; never replace any different existing bytes."""
    if target.exists():
        if matches(target, item):
            return False
        raise AssetError('existing_file_conflict', f'Preserved differing file: {target}')
    if sha256(source) != item['sha256']:
        raise AssetError('checksum_mismatch', f'Generated/downloaded file differs: {target.name}')
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.' + target.name + '.', suffix='.tmp', dir=target.parent)
    tmp = Path(name)
    try:
        with os.fdopen(fd, 'wb') as out, source.open('rb') as src:
            shutil.copyfileobj(src, out)
            out.flush()
            os.fsync(out.fileno())
        # Hard-link creation is atomic and fails if another process created target.
        # Windows and ordinary POSIX filesystems support this. No replace fallback.
        try:
            os.link(tmp, target)
        except FileExistsError:
            if not matches(target, item):
                raise AssetError('existing_file_conflict', f'Concurrent differing file: {target}')
            return False
        except OSError as exc:
            raise AssetError('atomic_write_unavailable', f'Cannot atomically create {target}: {exc}') from exc
    finally:
        tmp.unlink(missing_ok=True)
    return True


def load_manifest(path: Path) -> dict:
    m = json.loads(path.read_text(encoding='utf-8'))
    schema = m.get('schema_version')
    if schema not in (1, 2) or not isinstance(m.get('documents'), list):
        raise AssetError('invalid_manifest', 'Expected manifest schema_version 1 or 2 and documents')
    ids, targets = set(), set()
    for d in m['documents']:
        ident = d['id']
        if not re.fullmatch(r'EFTA\d{8}', ident) or ident in ids:
            raise AssetError('invalid_manifest', f'Invalid/duplicate document ID: {ident}')
        ids.add(ident)
        allowed_dataset = (d['dataset'] == 1 and 1 <= int(ident[4:]) <= 1498)
        if schema == 2 and d['dataset'] == 8 and ident in {'EFTA00257881', 'EFTA00258225', 'EFTA00258277'}:
            allowed_dataset = True
        if not allowed_dataset:
            raise AssetError('invalid_manifest', f'Outside supported reference corpus: {ident}')
        expected = f'https://www.justice.gov/epstein/files/DataSet%20{d["dataset"]}/{ident}.pdf'
        if d['official_url'] != expected or urlparse(expected).hostname != 'www.justice.gov':
            raise AssetError('invalid_manifest', f'Unexpected official URL: {ident}')
        allowed_reviews = {'architectural_reviewed'} if schema == 1 else {'architectural_reviewed', 'local_reference'}
        if d['review_status'] not in allowed_reviews or d['publication_status'] not in ('active', 'availability_unverified'):
            raise AssetError('review_required', f'{ident}: not approved for acquisition')
        if d.get('extraction_mode', 'native') not in ('native', 'png'):
            raise AssetError('invalid_manifest', f'Unsupported extraction mode: {ident}')
        if d['filename'] != ident + '.pdf' or not d['pages'] or any(type(p) is not int or p < 1 for p in d['pages']):
            raise AssetError('invalid_manifest', f'Invalid filename/pages: {ident}')
        for item in [d, *d['images'], *d['transforms']]:
            if not re.fullmatch('[a-f0-9]{64}', item['sha256']):
                raise AssetError('invalid_manifest', f'Invalid checksum: {ident}')
            if not isinstance(item['size_bytes'], int) or item['size_bytes'] < 1:
                raise AssetError('invalid_manifest', f'Invalid size: {ident}')
            safe_path(Path.cwd(), item['target'])
            if item['target'] in targets:
                raise AssetError('invalid_manifest', f'Duplicate target: {item["target"]}')
            targets.add(item['target'])
        for image in d['images']:
            if image['page'] not in d['pages'] or image['index'] < 0 or not image['extension'].isalnum():
                raise AssetError('invalid_manifest', f'Invalid image selector: {ident}')
        image_targets = {i['target'] for i in d['images']}
        for t in d['transforms']:
            if t['source'] not in image_targets or t['operation'] != 'rotate_rgb_png' or t['degrees_ccw'] not in (0, 90, 180, 270):
                raise AssetError('invalid_manifest', f'Unsupported transformation: {ident}')
    return m


class Provider(Protocol):
    def get(self, doc: dict) -> Path: ...


class CacheProvider:
    def __init__(self, roots: list[Path]):
        self.roots = roots
        self._index = None

    def discover(self):
        if self._index is None:
            self._index = {}
            for root in self.roots:
                if root.is_dir():
                    for p in root.rglob('*'):
                        if p.is_file() and re.fullmatch(r'EFTA\d{8}\.pdf', p.name, flags=re.I):
                            self._index.setdefault(p.name.lower(), []).append(p)
        return self._index

    def get(self, doc: dict) -> Path:
        candidates = self.discover().get(doc['filename'].lower(), [])
        if not candidates:
            raise AssetError('missing_document', f'{doc["id"]}: not found in configured local roots')
        # Do not silently choose one duplicate over a modified/mismatched copy.
        for path in candidates:
            check_pdf(path, doc)
        return sorted(candidates)[0]


class LocalArchiveProvider(CacheProvider):
    """Recursive, structure-independent discovery; same validation as cache."""


def pixel_sha256(path: Path) -> str:
    from PIL import Image
    with Image.open(path) as im:
        return hashlib.sha256(im.convert('RGB').tobytes()).hexdigest()


def validate_image(path: Path, item: dict) -> None:
    from PIL import Image
    if not matches(path, item):
        raise AssetError('checksum_mismatch', f'Image checksum differs: {path.name}')
    with Image.open(path) as im:
        if list(im.size) != item['dimensions']:
            raise AssetError('image_dimensions', f'Image dimensions differ: {path.name}')
    if item.get('rgb_sha256') and pixel_sha256(path) != item['rgb_sha256']:
        raise AssetError('pixel_mismatch', f'Image pixels differ: {path.name}')


def prepare(doc: dict, pdf: Path, root: Path, pdfimages: str) -> int:
    """Extract selected pages with Poppler; numbered outputs include mask entries."""
    count = int(install_file(pdf, safe_path(root, doc['target']), doc))
    images = doc['images']
    missing = [i for i in images if not matches(safe_path(root, i['target']), i)]
    if missing:
        with tempfile.TemporaryDirectory(prefix='house-images-') as directory:
            stage = Path(directory)
            for page in sorted({i['page'] for i in missing}):
                prefix = stage / f'{doc["id"]}-p{page:04d}'
                # png preserves Flate images without a lossy conversion; -all keeps
                # JPEG/JPX/JBIG2 encodings. No page rendering is used.
                try:
                    encoding = ['-png'] if doc.get('extraction_mode') == 'png' else ['-all', '-png']
                    subprocess.run([pdfimages, '-f', str(page), '-l', str(page), *encoding, str(pdf), str(prefix)],
                                   check=True, capture_output=True, timeout=180)
                except FileNotFoundError as exc:
                    raise AssetError('missing_tool', 'pdfimages not found; set --pdfimages or PATH') from exc
                except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
                    raise AssetError('extraction_failed', f'{doc["id"]}: pdfimages failed: {exc}') from exc
                for item in [i for i in missing if i['page'] == page]:
                    src = Path(f'{prefix}-{item["index"]:03d}.{item["extension"]}')
                    if not src.exists():
                        raise AssetError('missing_image', f'{doc["id"]}: selected embedded image not found')
                    validate_image(src, item)
                    count += int(install_file(src, safe_path(root, item['target']), item))
    for item in images:
        validate_image(safe_path(root, item['target']), item)
    for item in doc['transforms']:
        target = safe_path(root, item['target'])
        if target.exists():
            validate_image(target, item)
            continue
        from PIL import Image
        with tempfile.TemporaryDirectory(prefix='house-transform-') as directory:
            generated = Path(directory) / 'image.png'
            with Image.open(safe_path(root, item['source'])) as im:
                im.convert('RGB').rotate(item['degrees_ccw'], expand=True).save(generated, format='PNG', compress_level=6)
            validate_image(generated, item)
            count += int(install_file(generated, target, item))
    return count


def verify_document(doc: dict, root: Path) -> None:
    path = safe_path(root, doc['target'])
    if not path.is_file():
        raise AssetError('missing_document', f'{doc["id"]}: PDF target absent')
    check_pdf(path, doc)
    for item in [*doc['images'], *doc['transforms']]:
        p = safe_path(root, item['target'])
        if not p.is_file():
            raise AssetError('missing_image', f'Missing: {item["target"]}')
        validate_image(p, item)
