exec(open('analysis/decay.py').read().split("bands = [")[0])
rng = np.random.default_rng(0)
for lo, hi in [(800, 1600), (100, 4000)]:
    s = np.array([decay(x, lo, hi) for x in X]); gs = np.unique(g)
    fa = np.array([s[g == a].mean() for a in gs]); fh = np.array([hard[g == a][0] for a in gs])
    a, b = fa[fh], fa[~fh]; diff = a.mean() - b.mean()
    sd = np.sqrt((a.var(ddof=1) + b.var(ddof=1)) / 2)
    boots = [rng.choice(a, len(a)).mean() - rng.choice(b, len(b)).mean() for _ in range(5000)]
    print(f'{lo}-{hi} Hz, per-fruit slopes (dB/s): firm mean {a.mean():.1f} sd {a.std():.1f} | soft mean {b.mean():.1f} sd {b.std():.1f}')
    print(f'   gap {diff:.1f} dB/s, 95% CI [{np.percentile(boots,2.5):.1f}, {np.percentile(boots,97.5):.1f}], Cohen d {diff/sd:.2f}; per-tap IQR firm {np.subtract(*np.percentile(s[hard],[75,25])):.0f}, soft {np.subtract(*np.percentile(s[~hard],[75,25])):.0f}')
