"""Package the House VR preview as a versioned beta zip for a tester.

The version comes from the newest entry in docs/house-vr-beta/CHANGES.md: add an entry before each
new zip. The zip holds one folder with the generated index.html, the same serve_vr_preview.py the
project uses, start-vr.cmd, README.md (filled from docs/house-vr-beta/README.md), CHANGES.md and
VERSION. An existing zip of the same version is never replaced without --force.

The tester's name, if given, goes only into the zip's README, not into the project.
"""
import argparse
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import serve_vr_preview as vr  # noqa: E402

BETA = ROOT / 'docs/house-vr-beta'
PAGE = ROOT / '.asset-work/building-reconstruction/index.html'
OUT = ROOT / '.asset-work/share'
NAME = '9E71-house-vr'
VERSION_HEADING = re.compile(r'^## \[(\d+\.\d+\.\d+)\] - (\d{4}-\d{2}-\d{2})\s*$', re.M)

START_CMD = """@echo off
rem Serves index.html to Quest Browser. Options: --wifi, --port N, --serial SERIAL, --no-adb, --no-launch, --open-desktop
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (python serve_vr_preview.py %*) else (py -3 serve_vr_preview.py %*)
if errorlevel 1 pause
"""


def newest_entry(changes):
    """(version, date, body) of the first entry in a Keep a Changelog file."""
    found = list(VERSION_HEADING.finditer(changes))
    if not found:
        raise SystemExit('CHANGES.md has no "## [X.Y.Z] - YYYY-MM-DD" entry.')
    first = found[0]
    end = found[1].start() if len(found) > 1 else len(changes)
    return first.group(1), first.group(2), changes[first.end():end].strip()


def whats_new(body):
    """The entry's bullet lines, without its ### headings, for the README."""
    lines = [line for line in body.splitlines() if line.startswith('- ')]
    return '\n'.join(lines) or '- No user-visible changes.'


def source_state(run=subprocess.run):
    """Short commit id, with "+uncommitted" when the working tree differs from it."""
    try:
        commit = run(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        dirty = run(['git', 'status', '--porcelain'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except OSError:
        return 'unknown'
    return (commit or 'unknown') + ('+uncommitted' if dirty else '')


def private_markers():
    """Strings that would reveal this computer's user folders if a build embedded them."""
    home = Path.home()
    return sorted({str(home), home.as_posix(), str(home).replace('\\', '\\\\')})


def check_private(text):
    leaked = [m for m in private_markers() if m and m in text]
    if leaked:
        raise SystemExit('index.html contains a local user path; rebuild it before packaging.')


def fill_readme(template, version, built, tester, notes):
    greeting = f'{tester}, this is' if tester else 'This is'
    return (template.replace('{version}', version).replace('{built}', built)
            .replace('{greeting}', greeting).replace('{whats_new}', notes))


def package(page=PAGE, out=OUT, tester=None, force=False, now=None, state=None):
    page = vr.check_page(page)
    html = page.read_text(encoding='utf-8')
    check_private(html)
    changes = (BETA / 'CHANGES.md').read_text(encoding='utf-8')
    version, _, body = newest_entry(changes)
    target = Path(out) / f'{NAME}-{version}.zip'
    if target.exists() and not force:
        raise SystemExit(f'{target.name} already exists. Add a CHANGES.md entry for a new version, or use --force.')
    now = now or datetime.now(timezone.utc)
    built = now.strftime('%Y-%m-%d %H:%M UTC')
    digest = hashlib.sha256(page.read_bytes()).hexdigest()
    version_file = (f'version: {version}\nbuilt: {built}\nsource: {state or source_state()}\n'
                    f'index.html sha256: {digest}\n')
    readme = fill_readme((BETA / 'README.md').read_text(encoding='utf-8'), version, built, tester, whats_new(body))
    folder = f'{NAME}-{version}'
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix('.zip.part')
    with zipfile.ZipFile(temp, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr(f'{folder}/README.md', readme)
        z.writestr(f'{folder}/CHANGES.md', changes)
        z.writestr(f'{folder}/VERSION', version_file)
        z.writestr(f'{folder}/start-vr.cmd', START_CMD.replace('\n', '\r\n'))
        z.write(ROOT / 'tools/serve_vr_preview.py', f'{folder}/serve_vr_preview.py')
        z.write(page, f'{folder}/index.html')
    temp.replace(target)
    return target, version


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--tester', help="tester's first name for the README greeting")
    parser.add_argument('--page', type=Path, default=PAGE, help='generated preview to package')
    parser.add_argument('--out', type=Path, default=OUT, help='folder for the zip (default .asset-work/share)')
    parser.add_argument('--force', action='store_true', help='replace an existing zip of the same version')
    args = parser.parse_args(argv)
    target, version = package(args.page, args.out, args.tester, args.force)
    print(f'House VR beta {version}: {target} ({target.stat().st_size // 1024} KiB)')


if __name__ == '__main__':
    main()
