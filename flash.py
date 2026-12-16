#!/usr/bin/env python3
"""Build and load the firmware:  python flash.py [--port X] [--build-only]
The first build downloads the ESP32 toolchain (large; can take 30 minutes on a slow link)."""
import argparse, os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools'))
import board
a = argparse.ArgumentParser(description=__doc__); a.add_argument('--port'); a.add_argument('--build-only', action='store_true'); args = a.parse_args()
board.ensure_venv()
cmd = [sys.executable, '-m', 'platformio', 'run', '-d', board.ROOT]
if not args.build_only:
    port = board.find_port(args.port); print('Loading onto', port); cmd += ['-t', 'upload', '--upload-port', port]
if subprocess.call(cmd):
    sys.exit('Failed. If upload could not connect: close viewers/monitors, then hold BOOT, press RESET, release BOOT, and retry.')
if args.build_only: sys.exit(0)
s = board.status(board.find_port(args.port))
print('Firmware running:' if s else 'Loaded, but no reply yet: press RESET, then run start.py.', s or '')
