"""Shared helpers: private virtualenv for the board tools, and finding the board by USB ID."""
import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENV = os.path.join(ROOT, '.venv-tools')
PY = os.path.join(VENV, 'Scripts', 'python.exe') if os.name == 'nt' else os.path.join(VENV, 'bin', 'python')
ESPRESSIF = 0x303A                      # ESP32-S3 built-in USB serial is 303A:1001

def ensure_venv():
    """Create .venv-tools, install requirements.txt, then re-run the calling script inside it."""
    if os.path.abspath(sys.prefix) == VENV: return
    req, stamp = os.path.join(ROOT, 'requirements.txt'), os.path.join(VENV, 'installed.txt')
    if not os.path.exists(PY):
        print('Creating', VENV); subprocess.check_call([sys.executable, '-m', 'venv', VENV])
    want = open(req).read()
    if not os.path.exists(stamp) or open(stamp).read() != want:
        print('Installing tools (first run only, needs internet)...')
        subprocess.check_call([PY, '-m', 'pip', 'install', '-q', '-r', req]); open(stamp, 'w').write(want)
    sys.exit(subprocess.call([PY] + sys.argv))

def find_port(port=None):
    """Return the board's serial port, or exit with what to try."""
    from serial.tools import list_ports
    if port: return port
    ports = list(list_ports.comports()); ours = [p for p in ports if p.vid == ESPRESSIF]
    if len(ours) == 1: return ours[0].device
    if ours:
        sys.exit('Several Espressif boards: ' + ', '.join(f'{p.device} ({p.serial_number})' for p in ours) + '\nPick one with --port.')
    print('No Espressif board (USB vendor 303A) found. Serial ports seen:')
    for p in ports: print(f'  {p.device}  {p.description}  [{p.hwid}]')
    if not ports: print('  none')
    sys.exit('''Try:
  - a data-capable USB-C cable (many only charge)
  - another USB port, without a hub
  - download mode: hold BOOT, press RESET (or replug while holding BOOT), release BOOT
  - Linux: sudo usermod -aG dialout $USER, then log in again''')

def status(port, tries=10):
    """Ask the firmware for its status line; None if it does not answer."""
    import serial, time
    for _ in range(tries):              # the port vanishes for a moment after a reset
        try:
            with serial.Serial(port, 115200, timeout=1) as s:
                s.write(b'stream 0\n'); time.sleep(0.3)
                for line in s.read(s.in_waiting or 1).decode(errors='ignore').splitlines():
                    if 'thr=' in line: return line[line.index('dump='):] if 'dump=' in line else line
        except serial.SerialException: pass
        time.sleep(0.5)
    return None
