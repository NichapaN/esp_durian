"""Fruit-grouped 5-fold CV: centroid band, log-spectrum+logreg, tiny CNN. Reports per-tap recall (3-class and ripe-vs-not)."""
import numpy as np, os, sys
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import confusion_matrix
d = np.load('data/taps.npz'); X, y, g = d['X'], d['y'], d['g']
X = X / (np.abs(X).max(1, keepdims=True) + 1e-9)                   # level-invariant: mic gain/tap force differ
fr = np.fft.rfftfreq(4096, 1 / 16000); band = (fr >= 100) & (fr < 4000)
S = np.abs(np.fft.rfft(X * np.hanning(4096), axis=1))
cen = (S[:, band] * fr[band]).sum(1) / S[:, band].sum(1)
edges = np.geomspace(100, 4000, 49); idx = np.digitize(fr, edges)
LS = np.log1p(np.stack([S[:, idx == i].sum(1) for i in range(1, 49)], 1))          # 48 log bands
def stft(x):                                                         # 16 frames x 64 bins (<4 kHz), log
    f = x.reshape(len(x), 16, 256) * np.hanning(256)
    return np.log1p(np.abs(np.fft.rfft(f, axis=2))[:, :, 1:65] * 10)[..., None].astype(np.float32)
ST = stft(X)

def cnn():
    import tensorflow as tf
    L = tf.keras.layers
    m = tf.keras.Sequential([L.Input((16, 64, 1)), L.Conv2D(8, 3, activation='relu', padding='same'), L.MaxPool2D(2),
        L.Conv2D(16, 3, activation='relu', padding='same'), L.MaxPool2D(2), L.Conv2D(16, 3, activation='relu', padding='same'),
        L.GlobalAveragePooling2D(), L.Dropout(0.3), L.Dense(3, activation='softmax')])
    m.compile('adam', 'sparse_categorical_crossentropy', metrics=['acc']); return m

def report(name, yt, yp):
    cm = confusion_matrix(yt, yp, labels=[0, 1, 2]); rec = cm.diagonal() / cm.sum(1)
    rip = (yt == 1); pr = (yp == 1)                                  # pass = predicted ripe
    print(f'{name:22s} acc {np.mean(yt == yp):.3f} | recall unripe {rec[0]:.2f} ripe {rec[1]:.2f} overripe {rec[2]:.2f} | '
          f'PASS precision {(rip & pr).sum() / max(pr.sum(), 1):.2f} recall {(rip & pr).sum() / rip.sum():.2f}', flush=True)
    return cm

P = {k: np.zeros(len(y), int) for k in ('majority', 'centroid band', 'logreg 48 bands', 'tiny CNN')}
oof = np.zeros((len(y), 3))
for k, (tr, te) in enumerate(StratifiedGroupKFold(5, shuffle=True, random_state=0).split(X, y, g)):
    P['majority'][te] = np.bincount(y[tr]).argmax()
    # centroid band: best [lo,hi] interval for 'ripe' on train (grid), else not ripe
    best = (0, 0, 0)
    for lo in range(600, 1500, 50):
        for hi in range(lo + 100, 2000, 50):
            p = (cen[tr] >= lo) & (cen[tr] <= hi); tp = ((y[tr] == 1) & p).sum(); sc = tp / max(p.sum(), 1) * tp / (y[tr] == 1).sum()
            if sc > best[0]: best = (sc, lo, hi)
    P['centroid band'][te] = np.where((cen[te] >= best[1]) & (cen[te] <= best[2]), 1, 0)
    sc = StandardScaler().fit(LS[tr]); lr = LogisticRegression(max_iter=2000, class_weight='balanced').fit(sc.transform(LS[tr]), y[tr])
    P['logreg 48 bands'][te] = lr.predict(sc.transform(LS[te]))
    import tensorflow as tf; tf.keras.utils.set_random_seed(k)
    m = cnn(); w = len(y[tr]) / (3 * np.bincount(y[tr]))
    m.fit(ST[tr], y[tr], epochs=25, batch_size=64, verbose=0, class_weight=dict(enumerate(w)))
    oof[te] = m.predict(ST[te], verbose=0); P['tiny CNN'][te] = oof[te].argmax(1)
    print('fold', k, 'done', flush=True)
print()
for n, p in P.items(): report(n, y, p)
np.save('data/cnn_oof.npy', oof)
