import numpy as np, csv, re, collections
from sklearn.metrics import roc_auc_score
d = np.load('data/taps.npz'); X, y, g, f, T = d['X'], d['y'], d['g'], d['f'], d['T']
ch = {}
for x in csv.DictReader(open('data/zenodo/durian_characteristics_cleaned.csv')):
    m = re.search(r'_(\d+)$', x['Code'])
    if m and x['Firmness_AVE']: ch[int(m.group(1))] = (float(x['Firmness_AVE']), x['Ripeness'].lower())
# triplet index within each file
tri = np.zeros(len(f), int); ntri = np.zeros(len(f), int)
for n in np.unique(f):
    i = np.where(f == n)[0]; o = i[np.argsort(T[i])]; t = T[o]
    gid = np.concatenate([[0], np.cumsum(np.diff(t) > 1.2)]); tri[o] = gid; ntri[o] = gid.max() + 1
ok = np.array([gi in ch for gi in g]); match = np.array([gi in ch and ['unripe','ripe','overripe'][a] == ch[gi][1] for a, gi in zip(y, g)])
k = ok & match; fm = np.array([ch[gi][0] if gi in ch else 0 for gi in g]); hard = fm > 2
Xn = X / (np.abs(X).max(1, keepdims=True) + 1e-9)
fr = np.fft.rfftfreq(4096, 1 / 16000); S = np.abs(np.fft.rfft(Xn * np.hanning(4096), axis=1)) ** 2
q = np.log10(S[:, (fr >= 600) & (fr < 4000)].sum(1) / S[:, (fr >= 200) & (fr < 400)].sum(1))
rms = np.sqrt((X ** 2).mean(1))
print('files by #triplets:', sorted(collections.Counter(ntri[k][np.unique(f[k], return_index=True)[1]]).items()))
for nt in (9, 10):
    s = k & (ntri == nt); print(f'\nfiles with {nt} triplets: {len(set(f[s]))} files, {len(set(g[s]))} fruit')
    print(' idx | taps | mean energy-ratio firm / soft | AUC firm-vs-soft | median rms')
    for j in range(nt):
        m = s & (tri == j)
        if hard[m].sum() > 20 and (~hard[m]).sum() > 20: print(f'  {j+1:2d} | {m.sum():4d} | {q[m & hard].mean():6.2f} / {q[m & ~hard].mean():5.2f}           | {roc_auc_score(hard[m], q[m]):.2f}             | {np.median(rms[m]):.3f}')
