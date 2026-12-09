import numpy as np
import research_btc as R
from research_btc import _eratio, _mom


def entries(c, n, thr):
    er = _eratio(c, n); m = _mom(c, n)
    v = ~np.isnan(er)
    up = v & (er > thr) & (m > 0); dn = v & (er > thr) & (m < 0)
    return [(int(i), +1) for i in np.flatnonzero(up)] + [(int(i), -1) for i in np.flatnonzero(dn)]


o, h, l, c, ts = R.load('4h')
for (n, thr) in [(20, 0.5), (50, 0.4), (15, 0.6)]:
    e = entries(c, n, thr)
    print(f'\n4h er{n}>{thr}:')
    for mult in [1, 2, 3, 4]:
        cost = R.ROUND / R.STOP * mult
        rs = R.simulate(o, h, l, c, e, cost_R=cost)
        nn, win, E, dd = R.metrics(rs)
        print(f'  cost x{mult} ({cost:.2f}R/trade): E={E:+.1f}R per_trade={E/nn:+.3f}R win={win:.1f}%')
    print('  rolling WF (8 folds, E por fold):')
    nf = 8; q = len(c) // nf
    for k in range(nf):
        a, b = k * q, (k + 1) * q
        e2 = entries(c[a:b], n, thr)
        rs = R.simulate(o[a:b], h[a:b], l[a:b], c[a:b], e2)
        print(f'    fold{k}: n={len(rs)} E={R.metrics(rs)[2]:+.1f}')
