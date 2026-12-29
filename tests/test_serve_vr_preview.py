"""The House VR launcher serves one page on loopback and handles adb devices without guessing."""
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import serve_vr_preview as vr


def completed(stdout='', returncode=0, stderr=''):
    return subprocess.CompletedProcess([], returncode, stdout, stderr)


class Devices(unittest.TestCase):
    def test_parse_skips_headers_and_daemon_lines(self):
        output = ('* daemon not running; starting now at tcp:5037\n* daemon started successfully\n'
                  'List of devices attached\n1WMHH000000000\tdevice\n2G0YC000000000\tunauthorized\n\n')
        self.assertEqual(vr.parse_devices(output), [('1WMHH000000000', 'device'), ('2G0YC000000000', 'unauthorized')])

    def test_one_ready_headset_is_chosen(self):
        self.assertEqual(vr.choose_device([('Q1', 'device')]), ('Q1', None))
        self.assertEqual(vr.choose_device([('Q1', 'device'), ('X', 'unauthorized')]), ('Q1', None))

    def test_missing_unauthorised_offline_and_several(self):
        serial, reason = vr.choose_device([])
        self.assertIsNone(serial)
        self.assertIn('Allow USB debugging', reason)
        serial, reason = vr.choose_device([('Q1', 'unauthorized')])
        self.assertIsNone(serial)
        self.assertIn('accept the prompt', reason)
        self.assertIn('offline', vr.choose_device([('Q1', 'offline')])[1])
        serial, reason = vr.choose_device([('Q1', 'device'), ('Q2', 'device')])
        self.assertIsNone(serial)
        self.assertIn('--serial', reason)

    def test_serial_selects_among_several(self):
        devices = [('Q1', 'device'), ('Q2', 'device')]
        self.assertEqual(vr.choose_device(devices, 'Q2'), ('Q2', None))
        self.assertIn('not connected', vr.choose_device(devices, 'Q3')[1])

    def test_adb_found_in_sdk_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            tool = Path(folder) / 'platform-tools' / 'adb.exe'
            tool.parent.mkdir()
            tool.write_bytes(b'')
            self.assertEqual(vr.find_adb({'PATH': '', 'ANDROID_HOME': folder}), tool)
            self.assertIsNone(vr.find_adb({'PATH': ''}))

    def test_developer_hub_adb_is_preferred(self):
        with tempfile.TemporaryDirectory() as folder:
            sdk = Path(folder) / 'sdk' / 'platform-tools' / 'adb.exe'
            hub = Path(folder) / 'apps' / 'Meta VR Developer Hub' / 'resources' / 'bin' / 'adb.exe'
            for tool in (sdk, hub):
                tool.parent.mkdir(parents=True)
                tool.write_bytes(b'')
            env = {'PATH': '', 'ANDROID_HOME': str(Path(folder) / 'sdk'), 'ProgramFiles': str(Path(folder) / 'apps')}
            self.assertEqual(vr.find_adb(env), hub)


class Reverse(unittest.TestCase):
    def setUp(self):
        self.calls = []

    def runner(self, listed=''):
        def run(command, **kwargs):
            self.calls.append(command[1:])
            return completed(listed if command[-1] == '--list' else '')
        return run

    def test_creates_and_removes_only_its_own_mapping(self):
        run = self.runner()
        self.assertTrue(vr.start_reverse('adb', 'Q1', 8080, run=run))
        self.assertIn(['-s', 'Q1', 'reverse', 'tcp:8080', 'tcp:8080'], self.calls)
        vr.stop_reverse('adb', 'Q1', 8080, run=run)
        self.assertEqual(self.calls[-1], ['-s', 'Q1', 'reverse', '--remove', 'tcp:8080'])

    def test_existing_mapping_is_left_alone(self):
        run = self.runner('UsbFfs tcp:8080 tcp:8080\n')
        self.assertFalse(vr.start_reverse('adb', 'Q1', 8080, run=run))
        self.assertEqual(self.calls, [['-s', 'Q1', 'reverse', '--list']])

    def test_failure_is_reported(self):
        def run(command, **kwargs):
            return completed('', 0) if command[-1] == '--list' else completed('', 1, 'error: device unauthorized')
        with self.assertRaisesRegex(RuntimeError, 'unauthorized'):
            vr.start_reverse('adb', 'Q1', 8080, run=run)

    def test_quest_browser_launch(self):
        run = self.runner()
        self.assertTrue(vr.open_quest_browser('adb', 'Q1', 'http://localhost:8080/', run=run))
        self.assertEqual(self.calls[-1][-3:], ['-d', 'http://localhost:8080/', 'com.oculus.browser'])


class Wifi(unittest.TestCase):
    def test_network_serials_and_transport_preference(self):
        self.assertTrue(vr.is_network('192.168.1.40:5555'))
        self.assertTrue(vr.is_network('adb-2G0Y-abc._adb-tls-connect._tcp'))
        self.assertFalse(vr.is_network('1WMHH000X00000'))
        both = [('1WMHH000X00000', 'device'), ('192.168.1.40:5555', 'device')]
        self.assertEqual(vr.prefer_transport(both, wifi=False), [('1WMHH000X00000', 'device')])
        self.assertEqual(vr.prefer_transport(both, wifi=True), [('192.168.1.40:5555', 'device')])
        usb_only = [('1WMHH000X00000', 'device'), ('192.168.1.40:5555', 'offline')]
        self.assertEqual(vr.prefer_transport(usb_only, wifi=True), usb_only)
        self.assertEqual(vr.choose_device(vr.prefer_transport(usb_only, wifi=True)), ('1WMHH000X00000', None))

    def test_enable_wifi_switches_to_tcp_and_connects(self):
        calls = []

        def run(command, **kwargs):
            args = command[1:]
            calls.append(args)
            if 'ip' in args:
                return completed('3: wlan0: <UP>\n    inet 192.168.1.40/24 brd 192.168.1.255 scope global wlan0\n')
            if args[:1] == ['connect']:
                return completed('connected to 192.168.1.40:5555')
            if args == ['devices']:
                return completed('List of devices attached\nQ1\tdevice\n192.168.1.40:5555\tdevice\n')
            return completed('restarting in TCP mode port: 5555')
        self.assertEqual(vr.enable_wifi('adb', 'Q1', run=run, sleep=lambda s: None), '192.168.1.40:5555')
        self.assertIn(['-s', 'Q1', 'tcpip', '5555'], calls)
        self.assertIn(['connect', '192.168.1.40:5555'], calls)

    def test_enable_wifi_reports_no_address_and_no_connection(self):
        def no_wifi(command, **kwargs):
            return completed('')
        with self.assertRaisesRegex(RuntimeError, 'no Wi-Fi address'):
            vr.enable_wifi('adb', 'Q1', run=no_wifi, sleep=lambda s: None)

        def refused(command, **kwargs):
            if 'ip' in command:
                return completed('inet 10.0.0.7/24')
            if 'connect' in command:
                return completed('failed to connect to 10.0.0.7:5555')
            return completed('')
        with self.assertRaisesRegex(RuntimeError, 'same network'):
            vr.enable_wifi('adb', 'Q1', run=refused, sleep=lambda s: None, tries=3)


class Server(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        root = Path(self.folder.name)
        self.page = root / 'preview' / 'index.html'
        self.page.parent.mkdir()
        self.page.write_text('<!doctype html><script>function createBuildingXR(){}</script>', encoding='utf-8')
        (root / 'preview' / 'report.json').write_text('{}', encoding='utf-8')
        (root / 'secret.txt').write_text('private', encoding='utf-8')
        self.server = vr.make_server(self.page, 0)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.folder.cleanup()

    def fetch(self, path, method='GET'):
        request = urllib.request.Request(f'http://127.0.0.1:{self.port}{path}', method=method)
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return response.status, response.headers, response.read()
        except urllib.error.HTTPError as error:
            return error.code, error.headers, b''

    def test_loopback_only(self):
        self.assertEqual(self.server.server_address[0], '127.0.0.1')

    def test_serves_the_page_at_root_and_index(self):
        for path in ('/', '/index.html', '/?vr=1'):
            status, headers, body = self.fetch(path)
            self.assertEqual(status, 200, path)
            self.assertIn('createBuildingXR', body.decode())
            self.assertEqual(headers['Cache-Control'], 'no-store')
            self.assertTrue(headers['Content-Type'].startswith('text/html'))
        status, _, body = self.fetch('/', 'HEAD')
        self.assertEqual((status, body), (200, b''))

    def test_nothing_else_is_served(self):
        for path in ('/report.json', '/secret.txt', '/../secret.txt', '/preview/index.html', '/%2e%2e/secret.txt', '/index.html/'):
            self.assertEqual(self.fetch(path)[0], 404, path)
        self.assertEqual(self.fetch('/', 'POST')[0], 501)

    def test_page_without_vr_is_refused(self):
        self.page.write_text('<!doctype html>', encoding='utf-8')
        with self.assertRaises(SystemExit) as raised:
            vr.check_page(self.page)
        self.assertIn('no VR support', str(raised.exception))
        with self.assertRaises(SystemExit):
            vr.check_page(self.page.parent / 'missing.html')


if __name__ == '__main__':
    unittest.main()
