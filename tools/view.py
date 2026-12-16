"""Live waveform + spectrogram of the board mic. python tools/view.py [port]   (close window to stop; saves last_capture.wav)
   python tools/view.py COM17 --test 5   -> no window, record 5 s and report."""
import sys, threading, time, wave, numpy as np, serial
import board
port = board.find_port(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else None); FS = 16000
s = serial.Serial(port, 115200, timeout=0.1)
s.write(b"stream 0\n"); time.sleep(0.3); s.reset_input_buffer(); s.write(b"stream 1\n")
raw = bytearray(); run = True
def reader():
    while run: raw.extend(s.read(4096))
th = threading.Thread(target=reader, daemon=True); th.start()
def samples(n=None):
    b = bytes(raw[:len(raw) // 2 * 2]); a = np.frombuffer(b, '<i2')
    return a if n is None else a[-n:]
try:
    if '--test' in sys.argv:
        sec = float(sys.argv[sys.argv.index('--test') + 1]); time.sleep(sec); a = samples()
        print(f'{len(a)} samples in {sec:.0f} s = {len(a) / sec:.0f}/s (expect {FS}); rms {a.astype(float).std():.0f}, peak {np.abs(a.astype(int) - int(a.mean())).max()}')
    else:
        import matplotlib.pyplot as plt
        from matplotlib.animation import FuncAnimation
        N = 3 * FS; fig, (w, sp) = plt.subplots(2, 1, figsize=(11, 7))
        def draw(_):
            a = samples(N).astype(float)
            if len(a) < 1024: return
            a -= a.mean(); w.cla(); sp.cla()
            w.plot(np.arange(len(a)) / FS, a, lw=0.5); w.set_ylim(-8000, 8000); w.set_title('waveform (last 3 s)')
            sp.specgram(a, NFFT=512, Fs=FS, noverlap=384, vmin=-10, vmax=50); sp.set_ylim(0, 4000); sp.set_ylabel('Hz')
        ani = FuncAnimation(fig, draw, interval=100, cache_frame_data=False); plt.show()
finally:
    run = False; th.join(); s.write(b"stream 0\n"); s.close()
    a = samples()
    with wave.open('last_capture.wav', 'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(FS); f.writeframes(a.tobytes())
    print('saved last_capture.wav', round(len(a) / FS, 1), 's')
