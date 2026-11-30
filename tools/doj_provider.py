"""Visible Playwright browser; only the human may answer DOJ age verification."""
from __future__ import annotations

import asyncio
from contextlib import suppress
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import json
from pathlib import Path
import re
import time
from urllib.parse import urlparse

from asset_pipeline import AssetError, check_pdf, install_file, is_verification, sha256

LISTING = 'https://www.justice.gov/epstein/doj-disclosures/data-set-1-files'
TRANSIENT = {429, 500, 502, 503, 504}


def retry_delay(headers: dict, attempt: int) -> float:
    value = headers.get('retry-after', '')
    try:
        delay = float(value)
    except ValueError:
        try:
            delay = (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds()
        except (ValueError, TypeError, OverflowError):
            delay = 0
    return max(2 ** attempt, delay, 0)


def classify(status: int, url: str, headers: dict, body: bytes) -> None:
    if is_verification(body, url):
        raise AssetError('verification_page', 'Manual DOJ age verification required')
    if status in (404, 410):
        raise AssetError('missing_official_document', f'Official source returned {status}; may be withdrawn; no substitution')
    if status in (401, 403):
        raise AssetError('access_failure', f'Official source denied access ({status}); stopping')
    if status not in (200, 206):
        raise AssetError('http_error', f'Unexpected HTTP status {status}')
    if urlparse(url).hostname != 'www.justice.gov':
        raise AssetError('access_failure', 'Official source redirected outside www.justice.gov')
    content_type = headers.get('content-type', '').lower()
    if 'html' in content_type or body.lstrip().lower().startswith((b'<!doctype', b'<html')):
        raise AssetError('html_response', 'HTML response rejected; HTTP 200 is not proof of a PDF')


class DOJProvider:
    def __init__(self, cache: Path, *, interval=2.0, retries=3, concurrency=1,
                 channel='chrome', manual_signal: Path | None = None, manual_timeout=900):
        self.cache = cache
        self.interval = interval
        self.retries = retries
        self.channel = channel
        self.manual_signal = manual_signal
        self.manual_timeout = manual_timeout
        self.rate_lock = asyncio.Lock()
        self.manual_lock = asyncio.Lock()
        self.slots = asyncio.Semaphore(concurrency)
        self.last_request = 0.0
        self.generation = 0
        self.blocked = None

    async def __aenter__(self):
        try:
            from playwright.async_api import async_playwright
        except ImportError as exc:
            raise AssetError('missing_dependency', 'Install requirements-assets.txt for Playwright') from exc
        self.pw = await async_playwright().start()
        try:
            options = {'headless': False}
            if self.channel != 'chromium':
                options['channel'] = self.channel
            self.browser = await self.pw.chromium.launch(**options)
            self.context = await self.browser.new_context()
            self.page = await self.context.new_page()
            await self.page.goto(LISTING, wait_until='domcontentloaded')
            await self.manual('Complete the DOJ age verification in the visible browser.')
        except BaseException as exc:
            await self.close()
            if isinstance(exc, (AssetError, KeyboardInterrupt, asyncio.CancelledError)):
                raise
            raise AssetError('browser_failure', f'Visible browser/DOJ navigation failed: {exc}') from exc
        return self

    async def __aexit__(self, *args):
        await self.close()

    async def close(self):
        # Ctrl+C can disconnect the driver before cleanup. Preserve the original
        # cancellation/download error instead of replacing it with a close error.
        if hasattr(self, 'browser'):
            with suppress(Exception):
                await self.browser.close()
        with suppress(Exception):
            await self.pw.stop()

    async def manual(self, reason: str):
        print(reason, flush=True)
        if self.manual_signal:
            # A fresh signal is required on every prompt. No cookie fabrication,
            # automated button clicks, or programmatic age answers.
            if self.manual_signal.exists():
                raise AssetError('stale_manual_signal', f'Remove stale signal before starting: {self.manual_signal}')
            print(f'After completing the browser interaction, create: {self.manual_signal}', flush=True)
            deadline = time.monotonic() + self.manual_timeout
            while not self.manual_signal.exists():
                if time.monotonic() > deadline or self.page.is_closed():
                    raise AssetError('manual_verification_required', 'Manual verification was not completed')
                await asyncio.sleep(0.5)
            self.manual_signal.unlink()
        else:
            try:
                await asyncio.to_thread(input, 'Press Enter only after completing verification (Ctrl+C cancels): ')
            except EOFError as exc:
                raise AssetError('manual_verification_required', 'Interactive terminal or --manual-signal required') from exc
        self.generation += 1

    async def request(self, url: str, headers: dict):
        from playwright.async_api import Error as PlaywrightError
        for attempt in range(self.retries + 1):
            async with self.rate_lock:
                if self.blocked:
                    raise self.blocked
                await asyncio.sleep(max(0, self.interval - (time.monotonic() - self.last_request)))
                self.last_request = time.monotonic()
            try:
                response = await self.context.request.get(url, headers=headers, timeout=60000, fail_on_status_code=False)
            except PlaywrightError as exc:
                if attempt == self.retries:
                    raise AssetError('network_failure', 'DOJ request failed after retries') from exc
                await asyncio.sleep(2 ** attempt)
                continue
            status, response_headers, final_url = response.status, response.headers, response.url
            try:
                body = await response.body()
            except PlaywrightError as exc:
                if attempt == self.retries:
                    raise AssetError('network_failure', 'DOJ response body failed after retries') from exc
                await asyncio.sleep(2 ** attempt)
                continue
            finally:
                await response.dispose()
            if status in TRANSIENT:
                if attempt == self.retries:
                    exc = AssetError('rate_limited' if status == 429 else 'http_error', f'DOJ returned {status}; retries exhausted')
                    if status == 429:
                        self.blocked = exc
                    raise exc
                delay = retry_delay(response_headers, attempt)
                # Very long Retry-After values stop this run rather than ignoring them.
                if delay > 60:
                    self.blocked = AssetError('retry_later', f'DOJ requests a {delay:.0f}s wait; retry later')
                    raise self.blocked
                await asyncio.sleep(delay)
                continue
            return status, final_url, response_headers, body
        raise AssertionError('unreachable')

    async def get(self, doc: dict) -> Path:
        async with self.slots:
            if self.blocked:
                raise self.blocked
            self.cache.mkdir(parents=True, exist_ok=True)
            target = self.cache / doc['filename']
            if target.exists():
                check_pdf(target, doc)
                return target
            part = self.cache / (doc['filename'] + '.part')
            meta_path = part.with_suffix(part.suffix + '.json')
            offset, validator = 0, ''
            if part.exists() or meta_path.exists():
                try:
                    meta = json.loads(meta_path.read_text())
                    if (meta['url'] != doc['official_url'] or meta['expected_sha256'] != doc['sha256']
                            or meta['part_sha256'] != sha256(part) or meta['offset'] != part.stat().st_size
                            or not meta['validator']):
                        raise ValueError('partial metadata differs')
                    offset, validator = meta['offset'], meta['validator']
                    if not 0 < offset <= doc['size_bytes']:
                        raise ValueError('invalid partial size')
                except (OSError, KeyError, ValueError) as exc:
                    raise AssetError('partial_conflict', f'Preserved unverified partial: {part}') from exc
            prompts = 0
            while offset < doc['size_bytes']:
                end = min(offset + 1024 * 1024, doc['size_bytes']) - 1
                headers = {'Range': f'bytes={offset}-{end}', 'Accept': 'application/pdf', 'Accept-Encoding': 'identity'}
                if offset:
                    headers['If-Range'] = validator
                generation = self.generation
                status, url, h, body = await self.request(doc['official_url'], headers)
                try:
                    classify(status, url, h, body)
                except AssetError as exc:
                    if exc.code == 'access_failure':
                        self.blocked = exc
                    if exc.code != 'verification_page' or prompts >= 2:
                        raise
                    async with self.manual_lock:
                        if generation == self.generation:
                            if 'age-verify' in url and urlparse(url).hostname == 'www.justice.gov':
                                await self.page.goto(url, wait_until='domcontentloaded')
                            else:
                                await self.page.goto(LISTING, wait_until='domcontentloaded')
                            await self.manual('Session requires further manual verification in the visible browser.')
                    prompts += 1
                    continue
                received_validator = h.get('etag', '')
                if received_validator.startswith('W/'):
                    received_validator = ''
                received_validator = received_validator or h.get('last-modified', '')
                if status == 206:
                    match = re.fullmatch(r'bytes (\d+)-(\d+)/(\d+)', h.get('content-range', ''))
                    if (not match or int(match[1]) != offset or int(match[2]) != end
                            or int(match[3]) != doc['size_bytes'] or len(body) != end - offset + 1):
                        raise AssetError('modified_document', 'Range/size differs from pinned document')
                    if offset and validator != received_validator:
                        raise AssetError('modified_document', 'Remote validator changed during resumed download')
                else:
                    # Server does not support ranges, or If-Range failed. Validate
                    # full response against pin before replacing only our partial.
                    if len(body) != doc['size_bytes']:
                        raise AssetError('modified_document', 'Official PDF size changed')
                    offset = 0
                if offset == 0 and not body.startswith(b'%PDF-'):
                    raise AssetError('invalid_pdf', 'Official response lacks PDF signature')
                # Validate a full response before persisting it over a partial.
                if status == 200:
                    import hashlib
                    if hashlib.sha256(body).hexdigest() != doc['sha256']:
                        raise AssetError('modified_document', 'Official PDF checksum changed; no substitution')
                with part.open('ab' if offset else 'wb') as stream:
                    stream.write(body)
                offset += len(body)
                validator = received_validator
                meta = {'url': doc['official_url'], 'expected_sha256': doc['sha256'],
                        'part_sha256': sha256(part), 'offset': offset, 'validator': validator}
                # Only generated checkpoint metadata is replaced, never asset targets.
                tmp_meta = meta_path.with_suffix('.json.tmp')
                tmp_meta.write_text(json.dumps(meta), encoding='utf-8')
                tmp_meta.replace(meta_path)
                print(f'{doc["id"]}: {offset}/{doc["size_bytes"]} bytes', flush=True)
            check_pdf(part, doc, mismatch='modified_document')
            install_file(part, target, doc)
            part.unlink()
            meta_path.unlink(missing_ok=True)
            return target
