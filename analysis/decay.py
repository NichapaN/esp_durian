import numpy as np, csv, re
from scipy.signal import butter, sosfiltfilt, hilbert
from sklearn.metrics import roc_auc_score
d = np.load('data/taps.npz'); X, y, g = d['X'], d['y'], d['g']
ch = {}
for x in csv.DictReader(open('data/zenodo/durian_characteristics_cleaned.csv')):
    m = re.search(r'_(\d+)$', x['Code'])
    if m and x['Firmness_AVE']: ch[int(m.group(1))] = (float(x['Firmness_AVE']), x['Ripeness'].lower())
k = np.array([gi in ch for gi in g]); X, y, g = X[k], y[k], g[k]
fm = np.array([ch[gi][0] for gi in g]); match = np.array([['unripe','ripe','overripe'][a] == ch[b][1] for a, b in zip(y, g)])
X, g, fm = X[match], g[match], fm[match]; hard = fm > 2
X = X / (np.abs(X).max(1, keepdims=True) + 1e-9)
FS = 16000; t = np.arange(4096) / FS
def decay(x, lo, hi):
    """dB/s slope of the log Hilbert envelope from its peak to 200 ms (less negative = rings longer); also T-to-half-energy ms."""
    sos = butter(3, [lo, hi], 'bp', fs=FS, output='sos'); e = np.abs(hilbert(sosfiltfilt(sos, x)))
    e = np.convolve(e, np.ones(64) / 64, 'same')                       # 4 ms smoothing
    p = int(np.argmax(e[:1600])); seg = e[p:p + 3200]; tt = t[:len(seg)]
    db = 20 * np.log10(seg + 1e-6); slope = np.polyfit(tt, db, 1)[0]
    return slope
bands = [(200, 400), (400, 800), (800, 1600), (1600, 3200), (100, 4000)]
print(f'matched taps {len(g)}, firm fruit {len(set(g[hard]))}, soft fruit {len(set(g[~hard]))}\n')
print('band Hz        median slope dB/s: firm   soft | AUC(firm decays slower)  per-tap  per-fruit')
F = {}
for lo, hi in bands:
    s = np.array([decay(x, lo, hi) for x in X]); F[(lo, hi)] = s
    gs = np.unique(g); fa = np.array([s[g == a].mean() for a in gs]); fh = np.array([hard[g == a][0] for a in gs])
    print(f'{lo:5d}-{hi:4d}   {np.median(s[hard]):24.0f} {np.median(s[~hard]):6.0f} | {roc_auc_score(hard, s):27.2f} {roc_auc_score(fh, fa):9.2f}')
# does decay add anything beyond the spectrum ratio?
fr = np.fft.rfftfreq(4096, 1 / FS); S = np.abs(np.fft.rfft(X * np.hanning(4096), axis=1)) ** 2
q = np.log10(S[:, (fr >= 600) & (fr < 4000)].sum(1) / S[:, (fr >= 200) & (fr < 400)].sum(1))
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.preprocessing import StandardScaler; from sklearn.pipeline import make_pipeline
D = np.stack([F[b] for b in bands], 1)
for name, M in (('ratio only', q[:, None]), ('decay only (5 bands)', D), ('ratio + decay', np.c_[q, D])):
    p = cross_val_predict(make_pipeline(StandardScaler(), LogisticRegression(class_weight='balanced')), M, hard, groups=g, cv=GroupKFold(5), method='predict_proba')[:, 1]
    gs = np.unique(g); fa = np.array([p[g == a].mean() for a in gs]); fh = np.array([hard[g == a][0] for a in gs])
    print(f'{name:22s} AUC per-tap {roc_auc_score(hard, p):.2f}  per-fruit {roc_auc_score(fh, fa):.2f}')
