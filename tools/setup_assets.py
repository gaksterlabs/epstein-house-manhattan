"""Run with python tools/setup_assets.py --help (Windows and POSIX)."""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
import sys
import time

from asset_pipeline import (AssetError, CacheProvider, LocalArchiveProvider, load_manifest,
                            prepare, verify_document)

ROOT = Path(__file__).resolve().parents[1]


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest', type=Path, help='Override the selected acquisition manifest')
    p.add_argument('--scope', choices=['all', 'plans'], default='all', help='All 1,501 PDFs (default), or seven floor-plan sheets')
    p.add_argument('--root', type=Path, default=ROOT, help='Destination project root; use staging for validation')
    p.add_argument('--source', choices=['local', 'cache', 'doj'], default='cache')
    p.add_argument('--archive', type=Path, action='append', default=[], help='Recursively searched local archive; repeatable')
    p.add_argument('--cache', type=Path, help='Recursively searched verified PDF cache')
    p.add_argument('--download-dir', type=Path, help='Verified DOJ download destination (defaults to cache)')
    p.add_argument('--offline', action='store_true', help='Use configured local roots only; prohibit DOJ network access')
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--verify', action='store_true', help='Verify installed assets; no writes or network')
    mode.add_argument('--dry-run', action='store_true', help='Plan only; no writes or network')
    mode.add_argument('--report', action='store_true', help='Report installed/missing assets; no writes or network')
    p.add_argument('--document', action='append', default=[], help='Limit to a manifest EFTA ID; repeatable')
    p.add_argument('--pdfimages', default='pdfimages', help='Poppler pdfimages executable or path')
    p.add_argument('--concurrency', type=int, default=1, help='Concurrent document preparation/downloads, 1-4')
    p.add_argument('--interval', type=float, default=2.0, help='Minimum seconds between all DOJ requests (>=2)')
    p.add_argument('--retries', type=int, default=3, help='Retries for transient failures (0-5)')
    p.add_argument('--browser-channel', choices=['chrome', 'msedge', 'chromium'], default='chrome')
    p.add_argument('--manual-signal', type=Path, help='Optional fresh marker file created by a human after browser verification')
    p.add_argument('--log', type=Path, help='Append structured JSONL events (default: root/.asset-work/events.jsonl)')
    return p


async def run(args):
    if args.source == 'local' and not args.archive and not (args.verify or args.report or args.dry_run):
        raise AssetError('configuration', '--source local requires --archive')
    if args.offline and args.source == 'doj':
        raise AssetError('configuration', '--offline cannot use --source doj')
    if not 1 <= args.concurrency <= 4 or args.interval < 2 or not 0 <= args.retries <= 5:
        raise AssetError('configuration', 'Require concurrency 1-4, interval >=2, retries 0-5')
    manifest_path = args.manifest or ROOT / ('assets/reference-manifest.json' if args.scope == 'all' else 'assets/manifest.json')
    manifest = load_manifest(manifest_path)
    docs = manifest['documents']
    if args.document:
        unknown = set(args.document) - {d['id'] for d in docs}
        if unknown:
            raise AssetError('configuration', f'IDs absent from selected manifest: {sorted(unknown)}')
        docs = [d for d in docs if d['id'] in args.document]
    root = args.root.resolve()
    cache = args.cache or root / '.asset-cache/pdfs'
    download_dir = args.download_dir or cache
    read_only = args.dry_run or args.report or args.verify
    results = []

    def emit(doc, status, **fields):
        event = {'document': doc['id'], 'status': status,
                 'publication_status': doc['publication_status'], **fields}
        results.append(event)
        print(json.dumps(event), flush=True)
        if not read_only:
            log = args.log or root / '.asset-work/events.jsonl'
            log.parent.mkdir(parents=True, exist_ok=True)
            with log.open('a', encoding='utf-8') as out:
                out.write(json.dumps({'time_unix': time.time(), **event}) + '\n')

    if args.dry_run:
        for d in docs:
            emit(d, 'planned', source=args.source, targets=[x['target'] for x in [d, *d['images'], *d['transforms']]])
        return 0
    if args.verify or args.report:
        for d in docs:
            try:
                verify_document(d, root)
                emit(d, 'verified')
            except (AssetError, OSError) as exc:
                emit(d, 'error', code=getattr(exc, 'code', 'filesystem_error'), message=str(exc))
        return int(any(r['status'] == 'error' for r in results))

    roots = [download_dir, cache]
    roots.extend(args.archive)
    # Installed targets are reusable offline. Search only the selected PDF's exact
    # target directory rather than unreviewed imagery or unrelated PDF corpora.
    from asset_pipeline import safe_path
    roots.extend(safe_path(root, d['target']).parent for d in docs)
    local = CacheProvider(list(dict.fromkeys(roots)))
    archive = LocalArchiveProvider(args.archive) if args.archive else None
    pending = []
    # Build the filename index before workers share the read-only provider.
    provider = archive if args.source == 'local' else local
    provider.discover()
    slots = asyncio.Semaphore(args.concurrency)

    async def local_one(d):
        async with slots:
            try:
                try:
                    # Explicit local acquisition confirms archive availability.
                    pdf = await asyncio.to_thread(provider.get, d)
                except AssetError as exc:
                    if exc.code == 'missing_document' and args.source == 'doj':
                        pending.append(d)
                        return
                    raise
                changed = await asyncio.to_thread(prepare, d, pdf, root, args.pdfimages)
                emit(d, 'prepared' if changed else 'unchanged', created_files=changed, provider='local')
            except (AssetError, OSError) as exc:
                emit(d, 'error', code=getattr(exc, 'code', 'filesystem_error'), message=str(exc))

    await asyncio.gather(*(local_one(d) for d in docs))
    if pending:
        from doj_provider import DOJProvider
        try:
            async with DOJProvider(download_dir, interval=args.interval, retries=args.retries,
                                   concurrency=args.concurrency, channel=args.browser_channel,
                                   manual_signal=args.manual_signal) as provider:
                async def one(d):
                    try:
                        pdf = await provider.get(d)
                        async with slots:
                            changed = await asyncio.to_thread(prepare, d, pdf, root, args.pdfimages)
                        emit(d, 'prepared', created_files=changed, provider='doj')
                    except (AssetError, OSError) as exc:
                        emit(d, 'error', code=getattr(exc, 'code', 'filesystem_error'), message=str(exc))
                await asyncio.gather(*(one(d) for d in pending))
        except (AssetError, OSError) as exc:
            for d in pending:
                if not any(r['document'] == d['id'] for r in results):
                    emit(d, 'error', code=getattr(exc, 'code', 'filesystem_error'), message=str(exc))
    return int(any(r['status'] == 'error' for r in results))


def main(argv=None):
    p = parser()
    args = p.parse_args(argv)
    try:
        return asyncio.run(run(args))
    except (AssetError, OSError, ValueError, KeyError, ImportError) as exc:
        print(json.dumps({'status': 'error', 'code': getattr(exc, 'code', 'configuration'), 'message': str(exc)}), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('Cancelled; existing assets preserved.', file=sys.stderr)
        return 130


if __name__ == '__main__':
    raise SystemExit(main())
