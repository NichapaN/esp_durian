import numpy as np, csv, re
from sklearn.metrics import roc_auc_score
d = np.load('data/taps.npz'); X, y, g = d['X'], d['y'], d['g']
ch = {}
for x in csv.DictReader(open('data/zenodo/durian_characteristics_cleaned.csv')):
    m = re.search(r'_(\d+)$', x['Code'])
    if m and x['Firmness_AVE']: ch[int(m.group(1))] = (float(x['Firmness_AVE']), x['Ripeness'].lower())
k = np.array([gi in ch for gi in g]); X, y, g = X[k], y[k], g[k]
fm = np.array([ch[gi][0] for gi in g]); match = np.array([['unripe','ripe','overripe'][a] == ch[b][1] for a, b in zip(y, g)])
X, y, g, fm = X[match], y[match], g[match], fm[match]; hard = fm > 2
X = X / (np.abs(X).max(1, keepdims=True) + 1e-9)
fr = np.fft.rfftfreq(4096, 1 / 16000); S = np.abs(np.fft.rfft(X * np.hanning(4096), axis=1)) ** 2
edges = np.concatenate([np.arange(0, 1000, 100), np.arange(1000, 2000, 250), np.arange(2000, 4001, 500)]).astype(float)
tot = S[:, (fr >= 100) & (fr < 4000)].sum(1)
print(f'matched taps {len(y)}, fruit {len(set(g))}, firm taps {hard.sum()} (fruit {len(set(g[hard]))}), soft {(~hard).sum()} (fruit {len(set(g[~hard]))})\n')
print('band Hz        share of energy: firm  soft | AUC(firm higher) per-tap  per-fruit')
rows = []
for lo, hi in zip(edges[:-1], edges[1:]):
    m = (fr >= max(lo, 100)) & (fr < hi)
    if not m.any(): continue
    r = S[:, m].sum(1) / tot                                      # fraction of energy in band: level-invariant
    gs = np.unique(g); fa = np.array([r[g == a].mean() for a in gs]); fh = np.array([hard[g == a][0] for a in gs])
    rows.append((lo, hi, r[hard].mean(), r[~hard].mean(), roc_auc_score(hard, r), roc_auc_score(fh, fa)))
for lo, hi, a, b, t, f in rows: print(f'{lo:5.0f}-{hi:4.0f}   {a:19.3f} {b:5.3f} | {t:20.2f} {f:9.2f}   {"<-- firm has MORE" if t>.6 else "<-- soft has MORE" if t<.4 else ""}')

lo_ = S[:, (fr >= 200) & (fr < 400)].sum(1); hi_ = S[:, (fr >= 600) & (fr < 4000)].sum(1); q = np.log10(hi_ / lo_)
gs = np.unique(g); fa = np.array([q[g == a].mean() for a in gs]); fh = np.array([hard[g == a][0] for a in gs])
print(f'\nlog10(energy 600-4000 Hz / energy 200-400 Hz): firm median {np.median(q[hard]):.2f}, soft median {np.median(q[~hard]):.2f}')
print(f'AUC firm-vs-soft: per-tap {roc_auc_score(hard, q):.2f}, per-fruit {roc_auc_score(fh, fa):.2f}')
t = np.median([np.median(q[hard]), np.median(q[~hard])]); p = q > t
print(f'threshold {t:.2f}: per-tap firm recall {p[hard].mean():.2f}, soft recall {(~p[~hard]).mean():.2f}')
