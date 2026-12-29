"""Serve the generated building preview to Quest Browser over USB for House VR testing.

Serves one file, the preview's index.html, whose materials are embedded, on the loopback interface only.
The review editor, source plans, photographs and archives stay unserved. With one authorised Quest on USB,
`adb reverse` maps the headset's localhost port to this server, so Quest Browser sees a secure
http://localhost page. Only a mapping this script created is removed on exit.

With --wifi the same mapping runs over wireless adb: the script switches a USB-connected headset to
adb over TCP and connects to its Wi-Fi address, after which the cable can be unplugged. The headset
turns wireless adb off when it restarts, so connect the cable once after each restart.
"""
import argparse
import http.server
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import time
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
# A beta package ships this script next to its index.html; in the project the generated preview is used.
BESIDE_PAGE = Path(__file__).resolve().parent / 'index.html'
DEFAULT_PAGE = BESIDE_PAGE if BESIDE_PAGE.is_file() else ROOT / '.asset-work/building-reconstruction/index.html'
QUEST_BROWSER = 'com.oculus.browser'
VR_MARKER = 'function createBuildingXR'
WIFI_ADB_PORT = 5555


def adb_candidates(env=None):
    """Likely adb locations on Windows. Developer Hub's copy comes first: when Developer Hub runs, an adb of
    another version restarts the adb server, which drops the port mapping. Then PATH and the Android SDK."""
    env = os.environ if env is None else env
    for key in ('ProgramFiles', 'ProgramFiles(x86)'):
        if env.get(key):
            for hub in ('Meta VR Developer Hub', 'Meta Quest Developer Hub', 'Oculus Developer Hub'):
                yield Path(env[key]) / hub / 'resources/bin/adb.exe'
    found = shutil.which('adb', path=env.get('PATH'))
    if found:
        yield Path(found)
    for key in ('ANDROID_HOME', 'ANDROID_SDK_ROOT'):
        if env.get(key):
            yield Path(env[key]) / 'platform-tools' / 'adb.exe'
    if env.get('LOCALAPPDATA'):
        yield Path(env['LOCALAPPDATA']) / 'Android/Sdk/platform-tools/adb.exe'


def find_adb(env=None):
    return next((p for p in adb_candidates(env) if p.is_file()), None)


def parse_devices(output):
    """[(serial, state)] from `adb devices` output."""
    devices = []
    for line in output.splitlines():
        line = line.strip()
        if not line or line.startswith(('List of devices', '*')):
            continue
        parts = line.split()
        if len(parts) >= 2:
            devices.append((parts[0], parts[1]))
    return devices


def choose_device(devices, serial=None):
    """Return (serial, None) for one usable headset, or (None, reason). Never guesses between several."""
    if serial:
        state = dict(devices).get(serial)
        if state is None:
            return None, f'Headset {serial} is not connected. Connected: {", ".join(s for s, _ in devices) or "none"}.'
        devices = [(serial, state)]
    if not devices:
        return None, 'No headset found. Connect the Quest by USB, put it on and accept "Allow USB debugging".'
    ready = [s for s, state in devices if state == 'device']
    if len(ready) > 1:
        return None, ('Several devices are connected: ' + ', '.join(ready) +
                      '. Choose one with --serial SERIAL.')
    if ready:
        return ready[0], None
    serial, state = devices[0]
    if state == 'unauthorized':
        return None, (f'Headset {serial} has not allowed USB debugging. Put it on, accept the prompt '
                      '(tick "Always allow from this computer"), then run this again.')
    return None, f'Headset {serial} is {state}. Reconnect the USB cable, then run this again.'


def is_network(serial):
    """True for a wireless adb serial: host:port, or an mDNS name from wireless debugging."""
    return bool(re.fullmatch(r'[\w.-]+:\d+', serial)) or '._adb-tls-connect.' in serial


def prefer_transport(devices, wifi):
    """Keep one transport when a headset is listed over both USB and Wi-Fi: Wi-Fi with --wifi, else USB.
    Falls back to the full list when the preferred transport has no ready device."""
    network = [d for d in devices if is_network(d[0])]
    usb = [d for d in devices if not is_network(d[0])]
    chosen = network if wifi else usb
    return chosen if any(state == 'device' for _, state in chosen) else devices


def adb(path, serial, *args, run=subprocess.run):
    command = [str(path), *(['-s', serial] if serial else []), *args]
    return run(command, capture_output=True, text=True, timeout=20)


def reverse_exists(path, serial, port, run=subprocess.run):
    listed = adb(path, serial, 'reverse', '--list', run=run)
    return f'tcp:{port} tcp:{port}' in (listed.stdout or '')


def start_reverse(path, serial, port, run=subprocess.run):
    """Map the headset's localhost port to this computer. Returns True when this call created the mapping."""
    if reverse_exists(path, serial, port, run=run):
        return False
    done = adb(path, serial, 'reverse', f'tcp:{port}', f'tcp:{port}', run=run)
    if done.returncode != 0:
        raise RuntimeError((done.stderr or done.stdout or 'adb reverse failed').strip())
    return True


def stop_reverse(path, serial, port, run=subprocess.run):
    adb(path, serial, 'reverse', '--remove', f'tcp:{port}', run=run)


def open_quest_browser(path, serial, url, run=subprocess.run):
    done = adb(path, serial, 'shell', 'am', 'start', '-a', 'android.intent.action.VIEW', '-d', url, QUEST_BROWSER, run=run)
    return done.returncode == 0 and 'Error' not in (done.stdout or '') + (done.stderr or '')


def wlan_address(path, serial, run=subprocess.run):
    out = adb(path, serial, 'shell', 'ip', '-f', 'inet', 'addr', 'show', 'wlan0', run=run).stdout or ''
    found = re.search(r'inet (\d+\.\d+\.\d+\.\d+)/', out)
    return found.group(1) if found else None


def enable_wifi(path, serial, port=WIFI_ADB_PORT, run=subprocess.run, sleep=time.sleep, tries=10):
    """Switch a USB-connected headset to adb over TCP and connect to it. Returns the network serial."""
    address = wlan_address(path, serial, run=run)
    if not address:
        raise RuntimeError('The headset has no Wi-Fi address. Connect it to Wi-Fi, then run this again.')
    done = adb(path, serial, 'tcpip', str(port), run=run)
    if done.returncode != 0:
        raise RuntimeError((done.stderr or done.stdout or 'adb tcpip failed').strip())
    target = f'{address}:{port}'
    for _ in range(tries):
        sleep(1)
        out = adb(path, None, 'connect', target, run=run)
        if 'connected to' in (out.stdout or '') + (out.stderr or ''):
            if dict(parse_devices(adb(path, None, 'devices', run=run).stdout or '')).get(target) == 'device':
                return target
    raise RuntimeError(f'adb could not connect to {target}. Put this computer and the headset on the same network.')


def check_page(page):
    page = Path(page)
    if not page.is_file():
        raise SystemExit(f'Preview not found: {page}. Run tools\\reconstruct_building.py first.')
    if VR_MARKER not in page.read_text(encoding='utf-8', errors='replace'):
        raise SystemExit(f'{page} has no VR support. Rebuild it with tools\\reconstruct_building.py.')
    return page


def make_server(page, port, host='127.0.0.1'):
    """A loopback server for exactly one page, at / and /index.html. Everything else is 404."""
    page = Path(page)

    class Handler(http.server.BaseHTTPRequestHandler):
        server_version = 'HouseVR'
        sys_version = ''

        def send_page(self, body):
            path = self.path.split('?', 1)[0].split('#', 1)[0]
            if path not in ('/', '/index.html'):
                self.send_error(404)
                return
            data = page.read_bytes()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.end_headers()
            if body:
                self.wfile.write(data)

        def do_GET(self):
            self.send_page(True)

        def do_HEAD(self):
            self.send_page(False)

        def log_message(self, format, *args):
            sys.stderr.write('  %s %s\n' % (self.command, args[1] if len(args) > 1 else ''))

    return http.server.ThreadingHTTPServer((host, port), Handler)


MANUAL = """Manual USB setup:
  1. Enable developer mode for the headset in the Meta Horizon phone app.
  2. Connect the Quest by USB, put it on and accept "Allow USB debugging".
  3. On this computer: adb reverse tcp:{port} tcp:{port}
  4. In Quest Browser open {url}
  Remove the mapping afterwards: adb reverse --remove tcp:{port}
  Over Wi-Fi: with the cable connected, run adb tcpip 5555, then adb connect HEADSET-IP:5555,
  unplug the cable and use -s HEADSET-IP:5555 in step 3."""


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--port', type=int, default=8080, help='loopback port, also used on the headset (default 8080)')
    parser.add_argument('--page', type=Path, default=DEFAULT_PAGE, help='generated preview to serve')
    parser.add_argument('--serial', help='headset serial when several devices are connected')
    parser.add_argument('--wifi', action='store_true',
                        help='map the port over wireless adb; the first run after a headset restart needs the USB cable')
    parser.add_argument('--no-adb', action='store_true', help='serve only; do not touch adb')
    parser.add_argument('--no-launch', action='store_true', help='do not open Quest Browser on the headset')
    parser.add_argument('--open-desktop', action='store_true', help='also open the page in the desktop browser')
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(line_buffering=True)
    page = check_page(args.page)
    try:
        server = make_server(page, args.port)
    except OSError as exc:
        raise SystemExit(f'Port {args.port} is unavailable ({exc}). Choose another with --port.')
    url = f'http://localhost:{args.port}/'
    print(f'Serving {page.relative_to(ROOT) if page.is_relative_to(ROOT) else page} on 127.0.0.1 only.')
    print(f'Desktop: {url}')
    path = serial = None
    created = False
    if not args.no_adb:
        path = find_adb()
        if path is None:
            print('adb not found. Install Android platform-tools or Meta Quest Developer Hub, or add adb to PATH.')
            print(MANUAL.format(port=args.port, url=url))
        else:
            try:
                devices = parse_devices(adb(path, None, 'devices').stdout or '')
                if not args.serial:
                    devices = prefer_transport(devices, args.wifi)
                serial, reason = choose_device(devices, args.serial)
                if args.wifi and serial and not is_network(serial):
                    print(f'Headset {serial}: switching to wireless adb...')
                    serial = enable_wifi(path, serial)
                    print(f'Wireless adb connected to {serial}. You can unplug the USB cable.')
            except RuntimeError as exc:
                serial, reason = None, f'Wireless adb failed: {exc}'
            except (OSError, subprocess.SubprocessError) as exc:
                serial, reason = None, f'adb did not run ({exc}).'
            if reason:
                print(reason)
                print(MANUAL.format(port=args.port, url=url))
            else:
                try:
                    created = start_reverse(path, serial, args.port)
                    print(f'Headset {serial}: localhost:{args.port} now reaches this computer'
                          + ('' if created else ' (mapping already present; it will be left in place)') + '.')
                    if not args.no_launch:
                        opened = open_quest_browser(path, serial, url)
                        print(f'Quest Browser {"opened at" if opened else "did not open. In the headset, open"} {url}')
                    else:
                        print(f'In Quest Browser open {url}')
                except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
                    print(f'adb reverse failed: {exc}')
                    print(MANUAL.format(port=args.port, url=url))
    print('Then select Enter VR. Press Ctrl+C here to stop.')
    if args.open_desktop:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if created:
            try:
                stop_reverse(path, serial, args.port)
                print(f'Removed the adb mapping for port {args.port}.')
            except (OSError, subprocess.SubprocessError, KeyboardInterrupt) as exc:
                print(f'Could not remove the adb mapping ({type(exc).__name__}). Run: adb reverse --remove tcp:{args.port}')


if __name__ == '__main__':
    main()
