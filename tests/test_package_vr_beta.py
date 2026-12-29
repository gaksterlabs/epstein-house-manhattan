from datetime import datetime, timezone
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import package_vr_beta as beta  # noqa: E402

PAGE = '<!DOCTYPE html><script>function createBuildingXR(){}</script>'


class Entries(unittest.TestCase):
    def test_newest_entry_and_whats_new(self):
        text = ('# Changes\n\n## [0.4.0] - 2027-01-02\n\n### Added\n\n- Grip to crouch.\n\n### Fixed\n\n- A stair.\n\n'
                '## [0.3.0] - 2026-12-29\n\n- Older.\n')
        version, date, body = beta.newest_entry(text)
        self.assertEqual((version, date), ('0.4.0', '2027-01-02'))
        self.assertEqual(beta.whats_new(body), '- Grip to crouch.\n- A stair.')
        with self.assertRaises(SystemExit):
            beta.newest_entry('# Changes\n\nNothing yet.\n')

    def test_the_project_change_log_and_template_are_usable(self):
        version, _, body = beta.newest_entry((beta.BETA / 'CHANGES.md').read_text(encoding='utf-8'))
        readme = beta.fill_readme((beta.BETA / 'README.md').read_text(encoding='utf-8'), version, 'now', None,
                                  beta.whats_new(body))
        self.assertNotRegex(readme, r'\{(version|built|greeting|whats_new)\}')
        self.assertIn(f'Version {version}, built now.', readme)
        self.assertIn('This is a work-in-progress', readme)
        self.assertIn('Ada, this is a work-in-progress',
                      beta.fill_readme('{greeting} a work-in-progress', '1', 'now', 'Ada', ''))

    def test_local_user_paths_are_refused(self):
        with self.assertRaises(SystemExit):
            beta.check_private('<img src="' + Path.home().as_posix() + '/plan.png">')
        beta.check_private(PAGE)


class Package(unittest.TestCase):
    def test_zip_contents_version_and_no_silent_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / 'index.html'
            page.write_text(PAGE, encoding='utf-8')
            when = datetime(2026, 12, 29, 12, 0, tzinfo=timezone.utc)
            target, version = beta.package(page, tmp, tester='Ada', now=when, state='abc1234+uncommitted')
            self.assertEqual(target.name, f'9E71-house-vr-{version}.zip')
            with zipfile.ZipFile(target) as z:
                folder = f'9E71-house-vr-{version}/'
                self.assertEqual(sorted(z.namelist()), sorted(folder + n for n in (
                    'README.md', 'CHANGES.md', 'VERSION', 'start-vr.cmd', 'serve_vr_preview.py', 'index.html')))
                stamp = z.read(folder + 'VERSION').decode()
                self.assertIn(f'version: {version}\nbuilt: 2026-12-29 12:00 UTC\nsource: abc1234+uncommitted\n', stamp)
                self.assertIn('Ada, this is', z.read(folder + 'README.md').decode())
                self.assertEqual(z.read(folder + 'serve_vr_preview.py'),
                                 (beta.ROOT / 'tools/serve_vr_preview.py').read_bytes())
                self.assertIn(b'\r\n', z.read(folder + 'start-vr.cmd'))
            with self.assertRaises(SystemExit):
                beta.package(page, tmp, now=when, state='x')
            beta.package(page, tmp, now=when, state='x', force=True)


if __name__ == '__main__':
    unittest.main()
