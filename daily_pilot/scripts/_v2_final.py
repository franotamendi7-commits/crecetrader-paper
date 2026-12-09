import numpy as np
import research_btc as R
import research_btc_v2 as V2

BLOCK = {'4h': 126, '6h': 84, '12h': 42}


def sim(o, h, l, c, entries, stop_pct, target_pct, cost_pct, max_bars=30):
    if not entries:
        return []
    ex = np.array([t + 1 for (t, d) in entries]); dirn = np.array([d for (t, d) in entries])
    valid = ex < len(c); ex = ex[valid]; dirn = dirn[valid]
    if len(ex) == 0:
        return []
    entry = o[ex]; risk = entry * stop_pct
    stop = entry - dirn * risk; target = entry + dirn * entry * target_pct
    js = np.arange(max_bars); raw = ex[:, None] + js[None, :]
    beyond = raw >= len(c); idx = np.clip(raw, 0, len(c) - 1)
    H = h[idx]; L = l[idx]; il = dirn[:, None] == 1
    sh = np.where(il, L <= stop[:, None], H >= stop[:, None]) & ~beyond
    th = np.where(il, H >= target[:, None], L <= target[:, None]) & ~beyond
    hs = sh.any(1); ht = th.any(1); ss = sh.argmax(1); ts_ = th.argmax(1)
    sw = hs & (~ht | (ss <= ts_)); tw = ht & ~sw
    last = np.minimum(ex + max_bars - 1, len(c) - 1); px = c[last]
    rt = dirn * (px - entry) / risk
    Rv = np.where(tw, target_pct / stop_pct, np.where(sw, -1.0, rt))
    return (Rv - cost_pct / stop_pct).tolist()


def volbreak_entries(o, h, l, c, v, look, vm=2.0, am=1.0):
    rh = R._roll(h, look, 'max'); rl = R._roll(l, look, 'min')
    av = V2._rollsum(v, look) / look
    atr = V2._atr(h, l, c, look)
    volsp = v > av * vm
    up = (c[1:] > rh[:-1] + atr[:-1] * am) & volsp[1:]
    dn = (c[1:] < rl[:-1] - atr[:-1] * am) & volsp[1:]
    return [(int(i) + 1, 1) for i in np.flatnonzero(up)] + [(int(i) + 1, -1) for i in np.flatnonzero(dn)]


def get_data(fr):
    if fr in ('1h', '4h', '1d', '1w'):
        return V2.load_v(fr)
    if fr in ('6h', '12h'):
        o, h, l, c, v, ts = V2.load_v('1h'); k = 6 if fr == '6h' else 12
        return V2.resample(o, h, l, c, v, ts, k)
    o, h, l, c, v, ts = V2.load_v('1d'); return V2.resample(o, h, l, c, v, ts, 2)


def blockperm(o, h, l, c, v, L, rng):
    n = len(o); nb = n // L
    blocks = np.arange(nb * L).reshape(nb, L); rng.shuffle(blocks)
    perm = np.concatenate([blocks.ravel(), np.arange(nb * L, n)])
    return o[perm], h[perm], l[perm], c[perm], v[perm]


def null_p_full(entf, d, real_E, sp, tp, rng, L, n_sims=1000):
    o, h, l, c, v, ts = d
    es = []
    for _ in range(n_sims):
        po, ph, pl, pc, pv = blockperm(o, h, l, c, v, L, rng)
        rs = sim(po, ph, pl, pc, entf((po, ph, pl, pc, pv)), sp, tp, 0.003)
        if len(rs) < 30:
            continue
        es.append(R.metrics(rs)[2])
    if not es:
        return 1.0, None, None
    es = np.array(es)
    p = (np.sum(es >= real_E) + 1) / (len(es) + 1)
    return p, float(np.percentile(es, 95)), float(np.percentile(es, 99))


rng = np.random.default_rng(11)
CANDS = [('4h', 'volbreak_atr120', lambda d: volbreak_entries(d[0], d[1], d[2], d[3], d[4], 120)),
         ('6h', 'volbreak_atr120', lambda d: volbreak_entries(d[0], d[1], d[2], d[3], d[4], 120)),
         ('4h', 'volbreak_atr55', lambda d: volbreak_entries(d[0], d[1], d[2], d[3], d[4], 55))]
GEOMS = [(0.02, 0.06), (0.03, 0.09)]

for (fr, name, entf) in CANDS:
    d = get_data(fr); o, h, l, c, v, ts = d
    L = BLOCK[fr]
    for (sp, tp) in GEOMS:
        rs = sim(o, h, l, c, entf(d), sp, tp, 0.003)
        n, w, E, dd = R.metrics(rs)
        p, p95, p99 = null_p_full(entf, d, E, sp, tp, rng, L, 1000)
        nf = 4; q = len(c) // nf; folds = []
        for k in range(nf):
            a, b = k * q, (k + 1) * q
            sub = (o[a:b], h[a:b], l[a:b], c[a:b], v[a:b])
            rr = sim(sub[0], sub[1], sub[2], sub[3], entf(sub), sp, tp, 0.003)
            folds.append(round(R.metrics(rr)[2], 1) if len(rr) >= 30 else f'n{len(rr)}')
        print(f'{fr} {name} {sp*100:.0f}/{tp*100:.0f}: n={n} win={w:.1f}% E={E:+.1f} per={E/n:+.3f} '
              f'DD={dd:.1f} | null p={p:.4f} p95={p95:.1f} p99={p99:.1f} | WF4={folds}', flush=True)
