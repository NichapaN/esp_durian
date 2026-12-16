#!/usr/bin/env python3
"""Start here on a new machine:  python start.py [--port X] [--view] [--flash]
Finds the board, checks it runs the durian firmware, and offers to flash it if not."""
import argparse, os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools'))
import board
a = argparse.ArgumentParser(description=__doc__); a.add_argument('--port'); a.add_argument('--view', action='store_true', help='open the live viewer'); a.add_argument('--flash', action='store_true', help='flash without asking if the firmware is missing'); args = a.parse_args()
board.ensure_venv()
port = board.find_port(args.port); print('Board on', port)
s = board.status(port, tries=3)
if not s:
    import serial
    try: serial.Serial(port).close()          # busy port is not a missing firmware: don't offer to overwrite
    except serial.SerialException as e: sys.exit(f'Cannot open {port}: {e}\nClose other viewers/monitors (Linux: check the dialout group).')
    print('The board is not answering as durian firmware.')
    if not args.flash:
        if not sys.stdin.isatty() or input('Flash it now? This replaces what is on the board. [y/N] ').strip().lower() != 'y':
            sys.exit('Not flashed. Run:  python flash.py')
    if subprocess.call([sys.executable, os.path.join(board.ROOT, 'flash.py'), '--port', port]): sys.exit(1)
    port = board.find_port(args.port); s = board.status(port)
    if not s: sys.exit('Flashed, but still no reply. Press RESET and run start.py again.')
print('Firmware running:', s)
if args.view: sys.exit(subprocess.call([sys.executable, os.path.join(board.ROOT, 'tools', 'view.py'), port]))
print('Next:  python start.py --view')
