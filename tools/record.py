"""Collect labeled taps: python tools/record.py COM17 ripe fruit07   (Ctrl+C to stop). Needs pyserial."""
import sys, os, time, serial
port, label, fruit = sys.argv[1:4]
os.makedirs(f"data/{label}", exist_ok=True)
s = serial.Serial(port, 115200, timeout=1); s.write(b"dump 1\n"); n = 0
try:
    while True:
        l = s.readline().decode(errors="ignore").strip()
        if l.startswith("CLIP,"):
            open(f"data/{label}/{fruit}_{int(time.time()*1000)}.csv", "w").write(l[5:]); n += 1; print("saved", n)
        elif l: print(l)
finally:
    s.write(b"dump 0\n")
