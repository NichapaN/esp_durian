"""Zenodo recordings -> tap windows matching the firmware (16 kHz, window starts at onset, 4096 samples)."""
import csv, glob, os, re, numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly, butter, sosfilt, find_peaks
D = glob.glob('data/zenodo/sound/**/metadata.csv', recursive=True)[0]; DIR = os.path.dirname(D)
LAB = {'unripe': 0, 'ripe': 1, 'overripe': 2}
hp = butter(4, 80, 'hp', fs=16000, output='sos')
X, y, g, f, T = [], [], [], [], []
for n in sorted(os.listdir(DIR)):
    if not n.endswith('.wav'): continue
    m = re.match(r'durian_(\d+)_(\w+)_android', n)
    sr, a = wavfile.read(os.path.join(DIR, n))
    a = a.astype(np.float32).mean(1) / 32768 if a.ndim > 1 else a.astype(np.float32) / 32768
    a = sosfilt(hp, resample_poly(a, 1, sr // 16000))
    env = np.abs(a); sm = np.convolve(env, np.ones(160) / 160, 'same')        # 10 ms envelope
    floor = np.median(sm) + 1e-6
    pk, _ = find_peaks(sm, height=max(15 * floor, 0.02), distance=int(0.4 * 16000))   # >=0.4 s apart
    for p in pk:
        s = p - 400                                   # onset ~25 ms before envelope peak
        s = np.argmax(env[max(0, s):p + 1] > 0.5 * env[p]) + max(0, s)
        if s + 4096 > len(a): continue
        X.append(a[s:s + 4096]); y.append(LAB[m.group(2)]); g.append(int(m.group(1))); f.append(n); T.append(s / 16000)
X = np.array(X, np.float32); np.savez('data/taps.npz', X=X, y=np.array(y), g=np.array(g), f=np.array(f), T=np.array(T))
print(X.shape, np.bincount(y), 'fruit:', len(set(g)), 'taps/file median:', int(np.median(list(np.unique(f, return_counts=True)[1]))))
