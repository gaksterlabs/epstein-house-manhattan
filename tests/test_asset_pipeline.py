"""Isolated correctness/security regression tests; no network or working asset writes."""
import argparse
import asyncio
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from asset_pipeline import (AssetError, CacheProvider, LocalArchiveProvider, check_pdf,
                            install_file, load_manifest, prepare, safe_path, sha256, verify_document)
from doj_provider import DOJProvider, classify, retry_delay
from setup_assets import main, parser, run

ROOT = Path(__file__).resolve().parents[1]
PDF = b'%PDF-1.7\nsynthetic fixture\n%%EOF\n'


def record(data, target='floor/EFTA00000771.pdf'):
    return {'target': target, 'sha256': hashlib.sha256(data).hexdigest(), 'size_bytes': len(data)}


def document():
    return {**record(PDF), 'id': 'EFTA00000771', 'dataset': 1, 'filename': 'EFTA00000771.pdf',
            'official_url': 'https://www.justice.gov/epstein/files/DataSet%201/EFTA00000771.pdf',
            'review_status': 'architectural_reviewed', 'publication_status': 'active',
            'pages': [1], 'images': [], 'transforms': []}


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.doc = document()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, data):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        return p

    def assert_code(self, code, fn, *args):
        with self.assertRaises(AssetError) as caught:
            fn(*args)
        self.assertEqual(caught.exception.code, code)

    def test_recursive_archive_and_uppercase_filename(self):
        p = self.write('archive/unexpected/deep/EFTA00000771.PDF', PDF)
        self.assertEqual(LocalArchiveProvider([self.root / 'archive']).get(self.doc), p)

    def test_missing_and_conflicting_duplicate(self):
        provider = CacheProvider([self.root])
        self.assert_code('missing_document', provider.get, self.doc)
        self.write('a/EFTA00000771.pdf', PDF)
        self.write('b/EFTA00000771.pdf', PDF + b'changed')
        self.assert_code('checksum_mismatch', CacheProvider([self.root]).get, self.doc)

    def test_pdf_signature_html_gate_and_truncation(self):
        p = self.write('bad.pdf', b'<html>Are you 18 years old?</html>')
        self.assert_code('verification_page', check_pdf, p, self.doc)
        p.write_bytes(b'<html>an unrelated page</html>')
        self.assert_code('invalid_pdf', check_pdf, p, self.doc)
        p.write_bytes(b'%PDF-1.7\ntruncated')
        self.assert_code('invalid_pdf', check_pdf, p, self.doc)
        p.write_bytes(PDF.replace(b'fixture', b'changed'))
        self.assert_code('checksum_mismatch', check_pdf, p, self.doc)

    def test_atomic_creation_idempotence_and_conflict_preservation(self):
        src = self.write('source', PDF)
        target = self.root / 'new/file.pdf'
        self.assertTrue(install_file(src, target, record(PDF)))
        before = target.stat().st_mtime_ns
        self.assertFalse(install_file(src, target, record(PDF)))
        self.assertEqual(before, target.stat().st_mtime_ns)
        target.write_bytes(b'important original')
        self.assert_code('existing_file_conflict', install_file, src, target, record(PDF))
        self.assertEqual(target.read_bytes(), b'important original')
        self.assertFalse(list(target.parent.glob('*.tmp')))

    def test_failed_validation_never_creates_target(self):
        src = self.write('source', b'wrong')
        target = self.root / 'dest'
        self.assert_code('checksum_mismatch', install_file, src, target, record(PDF))
        self.assertFalse(target.exists())

    def test_path_traversal_and_windows_paths(self):
        for name in ['../outside', '/outside', 'C:/outside', 'folder/../../outside', r'..\outside']:
            self.assert_code('invalid_manifest', safe_path, self.root, name)

    def test_review_and_pinning_required(self):
        p = self.write('manifest.json', json.dumps({'schema_version': 1, 'documents': [self.doc]}).encode())
        self.assertEqual(load_manifest(p)['documents'][0]['id'], self.doc['id'])
        for key, value, code in [('review_status', 'unreviewed', 'review_required'),
                                 ('publication_status', 'withdrawn', 'review_required'),
                                 ('official_url', 'https://example.com/file.pdf', 'invalid_manifest'),
                                 ('sha256', '', 'invalid_manifest')]:
            d = {**self.doc, key: value}
            p.write_text(json.dumps({'schema_version': 1, 'documents': [d]}))
            self.assert_code(code, load_manifest, p)

    def test_dry_run_and_report_create_no_files(self):
        p = self.write('manifest.json', json.dumps({'schema_version': 1, 'documents': [self.doc]}).encode())
        for mode in ['--dry-run', '--report', '--verify']:
            dest = self.root / mode[2:]
            args = parser().parse_args(['--manifest', str(p), '--root', str(dest), mode])
            with redirect_stdout(io.StringIO()):
                code = asyncio.run(run(args))
            self.assertEqual(code, 0 if mode == '--dry-run' else 1)
            self.assertFalse(dest.exists())

    def test_offline_refuses_doj_before_import_or_network(self):
        with redirect_stdout(io.StringIO()), patch('sys.stderr', io.StringIO()):
            self.assertEqual(main(['--offline', '--source', 'doj']), 1)

    def test_page_and_mask_selection_preserves_encoding(self):
        from PIL import Image
        im = self.root / 'fixture.png'
        Image.new('RGB', (3, 2), (12, 34, 56)).save(im)
        item = {**record(im.read_bytes(), 'floor/image.png'), 'dimensions': [3, 2],
                'page': 2, 'index': 1, 'extension': 'png'}
        self.doc.update(pages=[2], images=[item])
        pdf = self.write('input.pdf', PDF)
        def extract(command, **kwargs):
            self.assertIn('-all', command)
            self.assertEqual(command[1:5], ['-f', '2', '-l', '2'])
            # Slot 0 stands for a mask/other image; only requested slot 1 installed.
            Path(command[-1] + '-000.png').write_bytes(b'unselected mask')
            Path(command[-1] + '-001.png').write_bytes(im.read_bytes())
        with patch('asset_pipeline.subprocess.run', side_effect=extract) as poppler:
            self.assertEqual(prepare(self.doc, pdf, self.root / 'out', 'pdfimages'), 2)
            self.assertEqual(prepare(self.doc, pdf, self.root / 'out', 'pdfimages'), 0)
            self.assertEqual(poppler.call_count, 1)
        verify_document(self.doc, self.root / 'out')
        self.assertFalse(list((self.root / 'out').rglob('*000.png')))

    def test_manifest_seven_sheets_and_retained_assets(self):
        m = load_manifest(ROOT / 'assets/manifest.json')
        self.assertEqual([d['id'] for d in m['documents']], [f'EFTA{i:08d}' for i in range(771, 778)])
        for item in m['retained_assets']:
            self.assertEqual(sha256(ROOT / item['target']), item['sha256'])

    def test_efta_catalog_covers_manifest_and_preserves_reference_layout(self):
        catalog = json.loads((ROOT / 'assets/efta-catalog.json').read_text(encoding='utf-8'))
        self.assertEqual(catalog['schema_version'], 1)
        manifest = load_manifest(ROOT / catalog['acquisition_manifest'])
        managed = {item['target'] for doc in manifest['documents']
                   for item in [doc, *doc['images'], *doc['transforms']]}
        self.assertEqual(catalog['acquisition_targets'], sorted(managed))
        paths = []
        for folder, names in catalog['folders'].items():
            self.assertEqual(names, sorted(set(names)))
            for name in names:
                self.assertRegex(name, r'^EFTA\d{8}(?:-[^.]+)?\.(?:pdf|png)$')
                relative = f'{folder}/{name}'
                safe_path(self.root, relative)
                paths.append(relative)
        self.assertEqual(len(paths), len(set(paths)))
        self.assertEqual(len(paths), 1515)
        self.assertEqual(len(manifest['documents']), 1501)
        self.assertEqual(managed - set(paths), {
            f'assets/pdfs/EFTA{i:08d}.pdf' for i in range(1, 1499) if not 771 <= i <= 777})
        self.assertTrue(set(paths) <= managed)
        self.assertIn('house-plan/4th/Corridors/EFTA00001114-000-W-to-X.png', paths)
        self.assertIn('house-plan/6th/Corridors/EFTA00001210-000-HH-look-to-II.png', paths)
        self.assertIn('house-plan/Cellar/Corridors/EFTA00001245-000-look-to-JJ.png', paths)
        self.assertIn('house-plan/4th/4th-somehwere', catalog['folders'])
        self.assertEqual(len([p for p in paths if p.startswith('house-plan/_Other-floorplans/')]), 3)

    def test_default_scope_is_full_collection_and_plans_is_explicit(self):
        for options, count in [([], 1501), (['--scope', 'plans'], 7)]:
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(main([*options, '--dry-run']), 0)
            self.assertEqual(len(output.getvalue().splitlines()), count)

    def test_reference_schema_requires_pins_and_rejects_withdrawals(self):
        doc = {**self.doc, 'review_status': 'local_reference', 'extraction_mode': 'png'}
        p = self.write('references.json', json.dumps({'schema_version': 2, 'documents': [doc]}).encode())
        self.assertEqual(load_manifest(p)['documents'][0]['extraction_mode'], 'png')
        for key, value, code in [('sha256', '', 'invalid_manifest'),
                                 ('publication_status', 'withdrawn', 'review_required'),
                                 ('extraction_mode', 'render', 'invalid_manifest')]:
            p.write_text(json.dumps({'schema_version': 2, 'documents': [{**doc, key: value}]}))
            self.assert_code(code, load_manifest, p)

    def test_reference_extraction_decodes_to_png_and_keeps_descriptive_filename(self):
        from PIL import Image
        image = self.root / 'fixture.png'
        Image.new('RGB', (3, 2), (12, 34, 56)).save(image)
        target = 'house-plan/4th/Corridors/EFTA00000771-000-W-to-X.png'
        item = {**record(image.read_bytes(), target), 'dimensions': [3, 2],
                'page': 1, 'index': 0, 'extension': 'png'}
        self.doc.update(images=[item], extraction_mode='png')
        pdf = self.write('input.pdf', PDF)
        def extract(command, **kwargs):
            self.assertIn('-png', command)
            self.assertNotIn('-all', command)
            Path(command[-1] + '-000.png').write_bytes(image.read_bytes())
        with patch('asset_pipeline.subprocess.run', side_effect=extract) as poppler:
            self.assertEqual(prepare(self.doc, pdf, self.root / 'out', 'pdfimages'), 2)
            self.assertEqual(prepare(self.doc, pdf, self.root / 'out', 'pdfimages'), 0)
            self.assertEqual(poppler.call_count, 1)
        self.assertEqual((self.root / 'out' / target).read_bytes(), image.read_bytes())

    def test_multiple_archives_are_supported(self):
        p = self.write('manifest.json', json.dumps({'schema_version': 1, 'documents': [self.doc]}).encode())
        archive = self.write('second/deep/EFTA00000771.pdf', PDF)
        output = self.root / 'installed'
        options = ['--manifest', str(p), '--source', 'local', '--root', str(output),
                   '--archive', str(self.root / 'empty'), '--archive', str(archive.parents[1])]
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(options), 0)
        self.assertEqual((output / self.doc['target']).read_bytes(), PDF)

    def test_local_concurrency_prepares_distinct_documents_together(self):
        second = {**self.doc, 'id': 'EFTA00000772', 'filename': 'EFTA00000772.pdf',
                  'target': 'floor/EFTA00000772.pdf',
                  'official_url': self.doc['official_url'].replace('771', '772')}
        manifest = self.write('manifest.json', json.dumps({'schema_version': 1,
                             'documents': [self.doc, second]}).encode())
        self.write('archive/EFTA00000771.pdf', PDF)
        self.write('archive/EFTA00000772.pdf', PDF)
        barrier = threading.Barrier(2)
        original = prepare
        def together(*args):
            barrier.wait(timeout=3)
            return original(*args)
        with patch('setup_assets.prepare', side_effect=together), redirect_stdout(io.StringIO()):
            self.assertEqual(main(['--manifest', str(manifest), '--source', 'local',
                '--archive', str(self.root / 'archive'), '--root', str(self.root / 'out'),
                '--concurrency', '2']), 0)
        for doc in [self.doc, second]:
            self.assertEqual((self.root / 'out' / doc['target']).read_bytes(), PDF)

    def test_checkout_allowlist_includes_catalogue_but_not_reference_files(self):
        from stage_checkout import plan
        paths = {item['target'] for item in plan(ROOT)}
        self.assertTrue({'assets/efta-catalog.json', 'docs/efta-catalog.md',
                         'docs/efta-contact-sheet.pdf'} <= paths)
        self.assertTrue({'tools/rooms.py', 'tools/room_review.py', 'tools/room-review.html',
                         'schemas/room.schema.json', 'requirements-rooms.txt',
                         'house-plan/_spatial-reference/floor1-spaces.json',
                         'docs/room-continuation-plan.md'} <= paths)
        self.assertTrue({'tools/room_collections.py','tools/room-collections.js','schemas/collections.schema.json',
                         'house-plan/_room-evidence/collections.json',
                         'house-plan/_room-evidence/owner-annotations/cellar-service-stairs.png',
                         'docs/room-shared-spaces.md','tests/test_room_collections.py'} <= paths)
        self.assertTrue({'tools/photo_assignments.py','tools/plan-markups.js',
                         'docs/specifications/plan-markups.md'} <= paths)
        scripts = set(re.findall(r'<script src="/([^"]+)"', (ROOT/'tools/room-review.html').read_text(encoding='utf-8')))
        self.assertTrue(scripts <= paths, f'Editor scripts missing from staged checkout: {scripts - paths}')
        corrections = {p.relative_to(ROOT).as_posix() for p in (ROOT/'house-plan/_room-corrections').glob('*.json')}
        self.assertTrue(corrections <= paths, f'Authored corrections missing from staged checkout: {corrections - paths}')
        self.assertTrue({'tools/reconstruct_floor1.py', 'tools/reconstruction_stairs.py',
                         'tools/reconstruction-furnishings.js', 'tools/package_3d_reviews.py',
                         'house-plan/_room-evidence/level-elevations.json',
                         '3d-models/reviews/index.html',
                         '3d-models/reviews/2.19.0/index.html',
                         '3d-models/reviews/2.19.0/replay-inputs.zip',
                         'house-plan/_review-snapshots/2.19.0/annotations.sqlite3'} <= paths)
        for floor in ['cellar', 'floor1', 'floor2', 'floor3', 'floor4', 'floor5', 'floor6']:
            for suffix in ['plan.svg', 'trace_check.jpg']:
                self.assertIn(f'house-plan/_base-floorplans/{floor}_{suffix}', paths)
        self.assertFalse(any('/_room-extracts/' in p or p.startswith('.asset-') for p in paths))
        self.assertFalse(any(re.search(r'(?:^|/)EFTA\d{8}.*\.(?:pdf|png)$', p) for p in paths))


class DOJTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.doc = document()

    async def asyncTearDown(self):
        self.tmp.cleanup()

    def provider(self):
        return DOJProvider(self.root)

    async def test_cancel_during_browser_setup_preserves_cancellation_if_driver_closed(self):
        page = SimpleNamespace(goto=AsyncMock(side_effect=asyncio.CancelledError()))
        context = SimpleNamespace(new_page=AsyncMock(return_value=page))
        browser = SimpleNamespace(new_context=AsyncMock(return_value=context),
                                  close=AsyncMock(side_effect=RuntimeError('driver disconnected')))
        playwright = SimpleNamespace(chromium=SimpleNamespace(launch=AsyncMock(return_value=browser)),
                                     stop=AsyncMock(side_effect=RuntimeError('driver disconnected')))
        start = SimpleNamespace(start=AsyncMock(return_value=playwright))
        with patch('playwright.async_api.async_playwright', return_value=start):
            with self.assertRaises(asyncio.CancelledError):
                await self.provider().__aenter__()
        browser.close.assert_awaited_once()
        playwright.stop.assert_awaited_once()

    async def test_authenticated_request_path_and_full_body_pin(self):
        p = self.provider()
        p.request = AsyncMock(return_value=(200, self.doc['official_url'], {'content-type': 'application/pdf'}, PDF))
        result = await p.get(self.doc)
        check_pdf(result, self.doc)
        self.assertEqual(p.request.await_count, 1)
        await p.get(self.doc)
        self.assertEqual(p.request.await_count, 1)

    async def test_invalid_download_and_modified_document_are_not_installed(self):
        for status, body, code in [(200, b'<html>oops</html>', 'html_response'),
                                   (404, b'missing', 'missing_official_document'),
                                   (403, b'denied', 'access_failure'),
                                   (200, PDF.replace(b'fixture', b'changed'), 'modified_document')]:
            p = self.provider()
            p.request = AsyncMock(return_value=(status, self.doc['official_url'], {}, body))
            with self.assertRaises(AssetError) as caught:
                await p.get(self.doc)
            self.assertEqual(caught.exception.code, code)
            self.assertFalse((self.root / self.doc['filename']).exists())

    async def test_resume_uses_range_if_range_and_strict_content_range(self):
        p = self.provider()
        part = self.root / (self.doc['filename'] + '.part')
        part.write_bytes(PDF[:10])
        part.with_suffix('.part.json').write_text(json.dumps({'url': self.doc['official_url'],
            'expected_sha256': self.doc['sha256'], 'part_sha256': sha256(part), 'offset': 10, 'validator': '"v1"'}))
        p.request = AsyncMock(return_value=(206, self.doc['official_url'],
            {'content-range': f'bytes 10-{len(PDF)-1}/{len(PDF)}', 'etag': '"v1"'}, PDF[10:]))
        result = await p.get(self.doc)
        self.assertEqual(result.read_bytes(), PDF)
        headers = p.request.call_args.args[1]
        self.assertEqual(headers['Range'], f'bytes=10-{len(PDF)-1}')
        self.assertEqual(headers['If-Range'], '"v1"')
        self.assertFalse(part.exists())

    async def test_modified_range_validator_preserves_partial(self):
        p = self.provider()
        part = self.root / (self.doc['filename'] + '.part')
        part.write_bytes(PDF[:10])
        part.with_suffix('.part.json').write_text(json.dumps({'url': self.doc['official_url'],
            'expected_sha256': self.doc['sha256'], 'part_sha256': sha256(part), 'offset': 10, 'validator': '"v1"'}))
        p.request = AsyncMock(return_value=(206, self.doc['official_url'],
            {'content-range': f'bytes 10-{len(PDF)-1}/{len(PDF)}', 'etag': '"v2"'}, PDF[10:]))
        with self.assertRaises(AssetError) as caught:
            await p.get(self.doc)
        self.assertEqual(caught.exception.code, 'modified_document')
        self.assertEqual(part.read_bytes(), PDF[:10])

    async def test_untrusted_partial_never_overwritten(self):
        part = self.root / (self.doc['filename'] + '.part')
        part.write_bytes(b'unknown original')
        p = self.provider()
        p.request = AsyncMock()
        with self.assertRaises(AssetError) as caught:
            await p.get(self.doc)
        self.assertEqual(caught.exception.code, 'partial_conflict')
        p.request.assert_not_awaited()
        self.assertEqual(part.read_bytes(), b'unknown original')

    async def test_expired_session_requests_manual_interaction(self):
        p = self.provider()
        p.page = type('Page', (), {'goto': AsyncMock()})()
        p.manual = AsyncMock()
        p.request = AsyncMock(side_effect=[
            (200, 'https://www.justice.gov/age-verify', {}, b'18 years'),
            (200, self.doc['official_url'], {}, PDF)])
        await p.get(self.doc)
        p.manual.assert_awaited_once()
        p.page.goto.assert_awaited_once()

    async def test_shared_browser_request_context_is_used(self):
        p = self.provider()
        response = type('Response', (), {'status': 200, 'headers': {}, 'url': self.doc['official_url'],
                                         'body': AsyncMock(return_value=PDF), 'dispose': AsyncMock()})()
        request = type('Request', (), {'get': AsyncMock(return_value=response)})()
        p.context = type('Context', (), {'request': request})()
        result = await p.request(self.doc['official_url'], {})
        self.assertEqual(result[3], PDF)
        request.get.assert_awaited_once()
        response.dispose.assert_awaited_once()

    async def test_access_denial_stops_other_documents(self):
        p = self.provider()
        p.request = AsyncMock(return_value=(403, self.doc['official_url'], {}, b'denied'))
        for doc in [self.doc, {**self.doc, 'id': 'EFTA00000772', 'filename': 'EFTA00000772.pdf'}]:
            with self.assertRaises(AssetError) as caught:
                await p.get(doc)
            self.assertEqual(caught.exception.code, 'access_failure')
        self.assertEqual(p.request.await_count, 1)

    async def test_range_unsupported_valid_full_response_can_complete_resume(self):
        p = self.provider()
        part = self.root / (self.doc['filename'] + '.part')
        part.write_bytes(PDF[:10])
        part.with_suffix('.part.json').write_text(json.dumps({'url': self.doc['official_url'],
            'expected_sha256': self.doc['sha256'], 'part_sha256': sha256(part), 'offset': 10, 'validator': '"v1"'}))
        p.request = AsyncMock(return_value=(200, self.doc['official_url'], {}, PDF))
        self.assertEqual((await p.get(self.doc)).read_bytes(), PDF)

    async def test_stale_manual_signal_does_not_count_as_verification(self):
        p = self.provider()
        p.manual_signal = self.root / 'already-there.signal'
        p.manual_signal.touch()
        with self.assertRaises(AssetError) as caught:
            await p.manual('Human verification required')
        self.assertEqual(caught.exception.code, 'stale_manual_signal')
        self.assertEqual(p.generation, 0)

    async def test_retry_after_and_backoff_before_success(self):
        p = self.provider()
        def response(status, headers, body):
            return type('Response', (), {'status': status, 'headers': headers, 'url': self.doc['official_url'],
                'body': AsyncMock(return_value=body), 'dispose': AsyncMock()})()
        request = type('Request', (), {'get': AsyncMock(side_effect=[response(429, {'retry-after': '4'}, b'wait'), response(200, {}, PDF)])})()
        p.context = type('Context', (), {'request': request})()
        with patch('doj_provider.asyncio.sleep', new_callable=AsyncMock) as sleep:
            self.assertEqual((await p.request(self.doc['official_url'], {}))[3], PDF)
            self.assertIn(4, [call.args[0] for call in sleep.await_args_list])
        self.assertEqual(request.get.await_count, 2)

    async def test_retry_backoff_rate_limit_and_stop_on_long_retry_after(self):
        p = self.provider()
        response = type('Response', (), {'status': 429, 'headers': {'retry-after': '120'},
            'url': self.doc['official_url'], 'body': AsyncMock(return_value=b'wait'), 'dispose': AsyncMock()})()
        request = type('Request', (), {'get': AsyncMock(return_value=response)})()
        p.context = type('Context', (), {'request': request})()
        with self.assertRaises(AssetError) as caught:
            await p.request(self.doc['official_url'], {})
        self.assertEqual(caught.exception.code, 'retry_later')
        self.assertEqual(retry_delay({}, 3), 8)
        self.assertEqual(retry_delay({'retry-after': '10'}, 1), 10)


if __name__ == '__main__':
    unittest.main()
