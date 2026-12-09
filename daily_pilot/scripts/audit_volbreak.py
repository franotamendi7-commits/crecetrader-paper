#!/usr/bin/env python3
"""AUDITORÍA volbreak_atr — 4 pruebas honestas:
  (1) Null del MÁXIMO estadístico (White Reality Check) sobre el universo v2 buscado.
  (2) WF OOS anidado: spec (look+geometría) elegida SOLO en train, congelada, test held-out.
  (3) Independencia: overlap de entradas (120 vs 55; 6h vs 4h remuestreado).
  (4) Concentración: aporte de los top-trades al E.
"""
import numpy as np
import time
import research_btc as R
import research_btc_v2 as V2

BLOCK = {'4h': 126, '6h': 84, '12h': 42}
FRAMES = ['4h', '6h', '12h']
GEOMS = [(0.02, 0.04), (0.02, 0.06), (0.03, 0.09)]
DATA = {}


def sim(o, h, l, c, entries, stop_pct, target_pct, cost_pct, max_bars=30):
    if not entries:
        return np.array([])
    ex = np.array([t + 1 for (t, d) in entries]); dirn = np.array([d for (t, d) in entries])
    valid = ex < len(c); ex = ex[valid]; dirn = dirn[valid]
    if len(ex) == 0:
        return np.array([])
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
    return Rv - cost_pct / stop_pct


def volbreak_entries(o, h, l, c, v, look, vm=2.0, am=1.0):
    rh = R._roll(h, look, 'max'); rl = R._roll(l, look, 'min')
    av = V2._rollsum(v, look) / look
    atr = V2._atr(h, l, c, look)
    volsp = v > av * vm
    up = (c[1:] > rh[:-1] + atr[:-1] * am) & volsp[1:]
    dn = (c[1:] < rl[:-1] - atr[:-1] * am) & volsp[1:]
    return [(int(i) + 1, 1) for i in np.flatnonzero(up)] + [(int(i) + 1, -1) for i in np.flatnonzero(dn)]


def get_data(fr):
    if fr in DATA:
        return DATA[fr]
    if fr in ('1h', '4h', '1d', '1w'):
        d = V2.load_v(fr)
    elif fr in ('6h', '12h'):
        o, h, l, c, v, ts = V2.load_v('1h'); k = 6 if fr == '6h' else 12
        d = V2.resample(o, h, l, c, v, ts, k)
    else:
        o, h, l, c, v, ts = V2.load_v('1d'); d = V2.resample(o, h, l, c, v, ts, 2)
    DATA[fr] = d
    return d


def blockperm(o, h, l, c, v, ts, L, rng):
    n = len(o); nb = n // L
    blocks = np.arange(nb * L).reshape(nb, L); rng.shuffle(blocks)
    perm = np.concatenate([blocks.ravel(), np.arange(nb * L, n)])
    return o[perm], h[perm], l[perm], c[perm], v[perm], ts[perm]


# ================= (1) NULL DEL MÁXIMO =================
def test_maxstat(B=300, seed=7, geoms=None):
    geoms = geoms if geoms is not None else GEOMS
    rng = np.random.default_rng(seed)
    dets = V2.make_detectors_v2()
    print(f'[MAX-NULL] universo: {len(dets)} detectores x {len(FRAMES)} frames x {len(geoms)} geoms '
          f'= {len(dets)*len(FRAMES)*len(geoms)} configs; B={B} geoms={geoms}', flush=True)
    # E real por (det,frame,geom) — detect una vez por (det,frame)
    real = {}
    for fr in FRAMES:
        o, h, l, c, v, ts = get_data(fr)
        for name, fn in dets:
            e = fn(o, h, l, c, v, ts)
            for (sp, tp) in geoms:
                rs = sim(o, h, l, c, e, sp, tp, 0.003)
                real[(name, fr, sp, tp)] = float(R.metrics(rs)[2]) if len(rs) >= 30 else -1e9
    real_best = max(real.values())
    best_cfg = max(real, key=real.get)
    print(f'[MAX-NULL] mejor E real = {real_best:.1f}  cfg={best_cfg}', flush=True)

    t0 = time.time()
    maxes = []
    for b in range(B):
        perm = {fr: blockperm(*get_data(fr), BLOCK[fr], rng) for fr in FRAMES}
        m = -1e9
        for fr in FRAMES:
            po, ph, pl, pc, pv, pts = perm[fr]
            for name, fn in dets:
                e = fn(po, ph, pl, pc, pv, pts)
                for (sp, tp) in geoms:
                    rs = sim(po, ph, pl, pc, e, sp, tp, 0.003)
                    if len(rs) >= 30:
                        E = float(R.metrics(rs)[2])
                        if E > m:
                            m = E
        maxes.append(m)
        if (b + 1) % 20 == 0:
            print(f'  sim {b+1}/{B}  ({time.time()-t0:.0f}s)  max_null_medio={np.mean(maxes):.1f}', flush=True)
    maxes = np.array(maxes)
    p = (np.sum(maxes >= real_best) + 1) / (B + 1)
    print(f'\n[MAX-NULL geoms={geoms}] real_best={real_best:.1f} cfg={best_cfg}')
    print(f'[MAX-NULL] null-max: mean={maxes.mean():.1f} p50={np.percentile(maxes,50):.1f} '
          f'p95={np.percentile(maxes,95):.1f} p99={np.percentile(maxes,99):.1f} max={maxes.max():.1f}')
    print(f'[MAX-NULL] P(max_null >= real_best) = {p:.4f}  -> {"SIGNIFICATIVO" if p<0.05 else "NO SIGNIFICATIVO (best-of-N)"}')
    return real_best, p, maxes, best_cfg


# ================= (2) WF OOS ANIDADO =================
def test_nested_oos(fr='4h', K=5):
    o, h, l, c, v, ts = get_data(fr)
    n = len(c)
    print(f'\n[NESTED-OOS] {fr} K={K} folds (spec elegida en train, congelada, test held-out)', flush=True)
    pooled = []
    for k in range(1, K):
        tr = (0, k * n // K); te = (k * n // K, (k + 1) * n // K)
        best = None; bestE = -1e9
        for look in [55, 120]:
            for (sp, tp) in GEOMS:
                st = (o[tr[0]:tr[1]], h[tr[0]:tr[1]], l[tr[0]:tr[1]], c[tr[0]:tr[1]], v[tr[0]:tr[1]])
                e = volbreak_entries(*st, look)
                rs = sim(st[0], st[1], st[2], st[3], e, sp, tp, 0.003)
                if len(rs) >= 30:
                    E = float(R.metrics(rs)[2])
                    if E > bestE:
                        bestE = E; best = (look, sp, tp)
        if best is None:
            print(f'  fold{k}: train sin muestra suficiente'); continue
        look, sp, tp = best
        sut = (o[te[0]:te[1]], h[te[0]:te[1]], l[te[0]:te[1]], c[te[0]:te[1]], v[te[0]:te[1]])
        e = volbreak_entries(*sut, look)
        rs = sim(sut[0], sut[1], sut[2], sut[3], e, sp, tp, 0.003)
        if len(rs) > 0:
            pooled.extend(rs.tolist())
            print(f'  fold{k}: TEST spec={best} -> n={len(rs)} E_test={R.metrics(rs)[2]:+.1f}R '
                  f'win={R.metrics(rs)[1]:.1f}%', flush=True)
        else:
            print(f'  fold{k}: TEST spec={best} -> 0 trades', flush=True)
    if pooled:
        pooled = np.array(pooled)
        n_, w_, E_, dd_ = R.metrics(pooled)
        print(f'  POOLED OOS: n={n_} win={w_:.1f}% E={E_:+.1f}R DD={dd_:.1f} per_trade={E_/n_:+.3f}')
    return pooled


# ================= (3) INDEPENDENCIA =================
def test_independence():
    print('\n[INDEPENDENCIA]', flush=True)
    for fr in ['4h', '6h']:
        o, h, l, c, v, ts = get_data(fr)
        e120 = set(t for (t, d) in volbreak_entries(o, h, l, c, v, 120))
        e55 = set(t for (t, d) in volbreak_entries(o, h, l, c, v, 55))
        inter = len(e120 & e55); uni = len(e120 | e55)
        jac = inter / uni if uni else 0
        print(f'  {fr}: 120 vs 55  |120|={len(e120)} |55|={len(e55)} overlap={inter} Jaccard={jac:.2f} '
              f'({100*inter/len(e55):.0f}% de las 55 caen en 120)')
    # 6h vs 4h
    o4, h4, l4, c4, v4, ts4 = get_data('4h')
    o6, h6, l6, c6, v6, ts6 = get_data('6h')
    t4 = np.array([t for (t, d) in volbreak_entries(o4, h4, l4, c4, v4, 120)])
    t6 = np.array([t for (t, d) in volbreak_entries(o6, h6, l6, c6, v6, 120)])
    ts4_open = ts4[np.clip(t4 + 2, 0, len(ts4) - 1)]
    ts6_open = ts6[np.clip(t6 + 2, 0, len(ts6) - 1)]
    # para cada entrada 6h, ¿hay una 4h dentro de ±6h?
    close = 0
    for x in ts6_open:
        if np.min(np.abs(ts4_open - x)) <= 6 * 3600 * 1000:
            close += 1
    print(f'  6h vs 4h: |6h|={len(t6)} con señal 4h a ±6h: {close} ({100*close/max(len(t6),1):.0f}%) '
          f'-> 6h y 4h son ALTAMENTE solapados (no independientes)')


# ================= (4) CONCENTRACIÓN =================
def test_concentration(fr='4h', sp=0.02, tp=0.06):
    o, h, l, c, v, ts = get_data(fr)
    rs = np.sort(sim(o, h, l, c, volbreak_entries(o, h, l, c, v, 120), sp, tp, 0.003))
    n = len(rs); E = rs.sum()
    top5 = rs[-5:].sum()
    ex5 = rs[:-5].sum()
    print(f'\n[CONCENTRACIÓN] {fr} volbreak120 {sp*100:.0f}/{tp*100:.0f}: n={n} E={E:+.1f}')
    print(f'  top-5 trades suman {top5:+.1f}R = {100*top5/E:.0f}% del E total')
    print(f'  E SIN los 5 mejores = {ex5:+.1f}R (per_trade={(ex5/(n-5)):+.3f})')
    print(f'  mejor={rs[-1]:+.1f} peor={rs[0]:+.1f} mediana={np.median(rs):+.2f}')


if __name__ == '__main__':
    import sys
    which = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if which in ('all', 'fast'):
        test_concentration()
        test_independence()
        test_nested_oos('4h')
    if which in ('all', 'null'):
        test_maxstat(B=300)
