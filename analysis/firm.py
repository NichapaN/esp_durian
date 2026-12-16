"""Does tap audio predict measured firmness? Fruit-grouped CV, ridge on 48 log bands + tiny CNN regression."""
import numpy as np, csv, re, os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
from scipy.stats import spearmanr
from sklearn.model_selection import GroupKFold
from sklearn.linear_model import RidgeCV
from sklearn.preprocessing import StandardScaler
d = np.load('data/taps.npz'); X, y, g, f = d['X'], d['y'], d['g'], d['f']
ch = {}
for x in csv.DictReader(open('data/zenodo/durian_characteristics_cleaned.csv')):
    m = re.search(r'_(\d+)$', x['Code'])
    if m and x['Firmness_AVE']: ch[int(m.group(1))] = (np.log10(float(x['Firmness_AVE']) + 0.1), x['Ripeness'].lower())
keep = np.array([gi in ch for gi in g]); X, y, g, f = X[keep], y[keep], g[keep], f[keep]
t = np.array([ch[gi][0] for gi in g])
match = np.array([['unripe', 'ripe', 'overripe'][yi] == ch[gi][1] for yi, gi in zip(y, g)])   # recorded state == fruit's measured class
print('taps with firmness:', len(y), '| fruit:', len(set(g)), '| taps where state==class:', match.sum(), 'fruit:', len(set(g[match])))
X = X / (np.abs(X).max(1, keepdims=True) + 1e-9)
fr = np.fft.rfftfreq(4096, 1 / 16000); S = np.abs(np.fft.rfft(X * np.hanning(4096), axis=1))
idx = np.digitize(fr, np.geomspace(100, 4000, 49)); LS = np.log1p(np.stack([S[:, idx == i].sum(1) for i in range(1, 49)], 1))
cen = (S[:, (fr >= 100) & (fr < 4000)] * fr[(fr >= 100) & (fr < 4000)]).sum(1) / S[:, (fr >= 100) & (fr < 4000)].sum(1)
fm = X.reshape(len(X), 16, 256) * np.hanning(256); ST = np.log1p(np.abs(np.fft.rfft(fm, axis=2))[:, :, 1:65] * 10)[..., None].astype(np.float32)
def cnn():
    import tensorflow as tf; L = tf.keras.layers
    m = tf.keras.Sequential([L.Input((16, 64, 1)), L.Conv2D(8, 3, activation='relu', padding='same'), L.MaxPool2D(2),
        L.Conv2D(16, 3, activation='relu', padding='same'), L.MaxPool2D(2), L.Conv2D(16, 3, activation='relu', padding='same'),
        L.GlobalAveragePooling2D(), L.Dropout(0.3), L.Dense(1)]); m.compile('adam', 'mse'); return m
R = {k: np.zeros(len(y)) for k in ('centroid', 'ridge 48 bands', 'tiny CNN')}
R['centroid'] = -cen
for k, (tr, te) in enumerate(GroupKFold(5).split(X, t, g)):
    sc = StandardScaler().fit(LS[tr]); R['ridge 48 bands'][te] = RidgeCV(alphas=np.logspace(-1, 3, 9)).fit(sc.transform(LS[tr]), t[tr]).predict(sc.transform(LS[te]))
    import tensorflow as tf; tf.keras.utils.set_random_seed(k); m = cnn(); m.fit(ST[tr], t[tr], epochs=25, batch_size=64, verbose=0)
    R['tiny CNN'][te] = m.predict(ST[te], verbose=0).ravel(); print('fold', k, flush=True)
def fruit_mean(p, mask):
    gs = np.unique(g[mask]); return np.array([p[mask & (g == a)].mean() for a in gs]), np.array([t[mask & (g == a)][0] for a in gs])
print('\nSpearman rho vs measured firmness (1.0 perfect, 0 none)')
print(f'{"":16s} {"per-tap all":>12s} {"per-tap matched":>16s} {"per-fruit matched":>18s}')
for k, p in R.items():
    pa = spearmanr(p, t)[0]; pm = spearmanr(p[match], t[match])[0]; a, b = fruit_mean(p, match)
    print(f'{k:16s} {abs(pa):12.2f} {abs(pm):16.2f} {abs(spearmanr(a, b)[0]):18.2f}')
print('(centroid shown as |rho|; sign irrelevant)')

# --- follow-up: is it just firm-vs-soft? binary AUC, and rho inside the soft group
from sklearn.metrics import roc_auc_score
firmraw = 10 ** t - 0.1; hard = firmraw > 2
print('\nfirm(>2) taps:', hard.sum(), 'soft:', (~hard).sum(), '| fruit firm/soft:', len(set(g[hard])), '/', len(set(g[~hard])))
for k, p in R.items():
    a, b = fruit_mean(p, match); fh = (10 ** b - 0.1) > 2
    s = np.sign(spearmanr(p, t)[0]) or 1
    print(f'{k:16s} AUC firm-vs-soft: per-tap {roc_auc_score(hard, s*p):.2f}  per-tap matched {roc_auc_score(hard[match], s*p[match]):.2f}  per-fruit matched {roc_auc_score(fh, s*a):.2f}')
soft = (~hard) & match
for k, p in R.items():
    a, b = fruit_mean(p, soft); print(f'{k:16s} rho among SOFT fruit only (matched): per-tap {abs(spearmanr(p[soft], t[soft])[0]):.2f}  per-fruit {abs(spearmanr(a, b)[0]):.2f} (n={len(a)})')
