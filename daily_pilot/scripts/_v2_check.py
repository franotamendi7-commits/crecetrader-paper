import numpy as np
import research_btc as R
import research_btc_v2 as V2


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


def donchian_macro_entries(o, h, l, c, v, n):
    e200 = R._ema(c, 200)
    rh = R._roll(h, n, 'max'); rl = R._roll(l, n, 'min')
    bull = c > e200; bear = c < e200
    up = (c[1:] > rh[:-1]) & bull[1:]
    dn = (c[1:] < rl[:-1]) & bear[1:]
    return [(int(i) + 1, 1) for i in np.flatnonzero(up)] + [(int(i) + 1, -1) for i in np.flatnonzero(dn)]


def get_data(fr):
    if fr in ('1h', '4h', '1d', '1w'):
        return V2.load_v(fr)
    if fr in ('6h', '12h'):
        o, h, l, c, v, ts = V2.load_v('1h'); k = 6 if fr == '6h' else 12
        return V2.resample(o, h, l, c, v, ts, k)
    if fr == '2d':
        o, h, l, c, v, ts = V2.load_v('1d'); return V2.resample(o, h, l, c, v, ts, 2)


GEOMS = [(0.01, 0.02), (0.015, 0.03), (0.02, 0.04), (0.02, 0.06), (0.03, 0.09)]
RULES = [('volbreak_atr120', lambda d: volbreak_entries(d[0], d[1], d[2], d[3], d[4], 120)),
         ('volbreak_atr55', lambda d: volbreak_entries(d[0], d[1], d[2], d[3], d[4], 55)),
         ('donchian_macro55', lambda d: donchian_macro_entries(d[0], d[1], d[2], d[3], d[4], 55)),
         ('donchian_macro20', lambda d: donchian_macro_entries(d[0], d[1], d[2], d[3], d[4], 20))]

for fr in ['4h', '6h', '12h']:
    d = get_data(fr)
    o, h, l, c, v, ts = d
    print(f'\n================ {fr} ================')
    for rname, entf in RULES:
        e = entf(d)
        base = sim(o, h, l, c, e, 0.02, 0.04, 0.003)
        if len(base) < 30:
            print(f'{rname}: n={len(base)} MUESTRA_CHICA'); continue
        n0, w0, E0, dd0 = R.metrics(base)
        print(f'\n{rname}: n={n0} win={w0:.1f}% E(2/4,1x)={E0:+.1f}R  per_trade={E0/n0:+.3f}R')
        # costo-sensibilidad (geometría base 2/4)
        for mult in [1, 1.5, 2, 3]:
            rs = sim(o, h, l, c, e, 0.02, 0.04, 0.003 * mult)
            print(f'   cost x{mult}: E={R.metrics(rs)[2]:+.1f}R per_trade={R.metrics(rs)[2]/len(rs):+.3f}R')
        # barrido de geometría % (a costo 1x)
        print('   geometría (stop/target -> E, per_trade, win):')
        for (sp, tp) in GEOMS:
            rs = sim(o, h, l, c, e, sp, tp, 0.003)
            if len(rs) < 30:
                print(f'     {sp*100:.1f}/{tp*100:.1f}: n={len(rs)} MUESTRA_CHICA'); continue
            n, w, E, dd = R.metrics(rs)
            print(f'     {sp*100:.1f}/{tp*100:.1f}: E={E:+.1f} per={E/n:+.3f} win={w:.1f}% DD={dd:.1f}')
        # rolling WF 8 folds
        nf = 8; q = len(c) // nf
        foldE = []
        for k in range(nf):
            a, b = k * q, (k + 1) * q
            sub = (o[a:b], h[a:b], l[a:b], c[a:b], v[a:b])
            e2 = entf(sub)
            rs = sim(sub[0], sub[1], sub[2], sub[3], e2, 0.02, 0.04, 0.003)
            foldE.append(round(R.metrics(rs)[2], 1) if len(rs) >= 30 else None)
        print(f'   WF 8 folds E: {foldE}')
