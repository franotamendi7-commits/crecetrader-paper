#!/usr/bin/env python3
"""DOGEUSDT — búsqueda + validación honesta con el universo del PRE_REGISTRO_doge.md.
NO amplía el universo; si el max-null no da, cierra SIN EDGE.

Uso:  python research_doge.py real     # solo E real por config (rápido)
      python research_doge.py timing   # mide 1 sim de null
      python research_doge.py null 500 300   # max-null clean(B1) + full(B2)
      python research_doge.py wf       # WF anidado + independencia del mejor
"""
from __future__ import annotations
import json, sys, time
import numpy as np
import research_btc as R
import research_btc_v2 as V2

VELAS = R.VELAS
import sys as _sys
TICKER = _sys.argv[1] if len(_sys.argv)>1 else 'AVAXUSDT'
TFS = ['1h', '4h', '6h']
BLOCK = {'15m': 2880, '1h': 720, '4h': 180, '6h': 120, '1d': 30, '1w': 4}
GEOMS_FULL = [(0.015, 0.03), (0.02, 0.04), (0.02, 0.06)]
GEOM_CLEAN = (0.02, 0.04)
MAX_BARS = 30
COST = 0.003          # 0.10%/lado + 0.05%/lado slippage
MIN_TRADES = 30

CURATED_V1 = ['ema10/50', 'ema50/200', 'macd12/26/9', 'mom20>0.05', 'slope50>0.0003', 'emaslope100',
              'rsi14@30/70', 'rsi2@10/90', 'zscore20>2.0', 'boll20x2.0', 'dma20x2.0',
              'donchian20', 'donchian55', 'atr20x2.0', 'volbreak20', 'er20>0.5', 'rev3',
              'dow1', 'hour12-18', 'mtf_ema10/50_4h', 'mtf_donchian20_4h']
CURATED_V2 = ['hurst_mom20>0.03_w300', 'hurst_rev_rsi14', 'adx_trend_ema10/50_a25.0', 'adx_mr_rsi14_a20.0',
              'reg_mom20>0.03', 'reg_mr_rsi14', 'vwap_rev240x2.0', 'linreg_rev240x2.5', 'atrz_rev240x2.0',
              'volosc240x0.6', 'volbreak_atr120', 'supertrend10x3.0', 'macro_mom50>0.08', 'macro_rev_rsi14',
              'donchian_macro55']
MULTI_TF = {'mtf_ema10/50_4h', 'mtf_donchian20_4h'}

DATA = {}
HF1H = None


def load_v(tf):
    v = json.load(open(VELAS / f'{TICKER}_{tf}.json', encoding='utf-8'))
    bars = v['velas'] if isinstance(v, dict) else v
    o = np.array([x['open'] for x in bars], float); h = np.array([x['high'] for x in bars], float)
    l = np.array([x['low'] for x in bars], float); c = np.array([x['close'] for x in bars], float)
    vol = np.array([x.get('volumen', x.get('volume', 0.0)) for x in bars], float)
    ts = np.array([x['ts'] for x in bars], np.int64)
    return o, h, l, c, vol, ts


def resample(o, h, l, c, v, ts, k):
    n = len(c); m = (n // k) * k
    return (o[:m].reshape(-1, k)[:, 0], h[:m].reshape(-1, k).max(1), l[:m].reshape(-1, k).min(1),
            c[:m].reshape(-1, k)[:, -1], v[:m].reshape(-1, k).sum(1), ts[:m].reshape(-1, k)[:, 0])


def get_data(tf):
    if tf in DATA:
        return DATA[tf]
    if tf in ('15m', '1h', '4h', '1d', '1w'):
        d = load_v(tf)
    elif tf == '6h':
        o, h, l, c, v, ts = load_v('1h'); d = resample(o, h, l, c, v, ts, 6)
    DATA[tf] = d
    return d


def build_hf():
    global HF1H
    hf = {}
    for htf in ['4h']:
        o, h, l, c, v, ts = load_v(htf)
        trend = R._ema(c, 50) > R._ema(c, 200)
        period = {'4h': 4 * 3600 * 1000, '1d': 86400000}[htf]
        hi_end = np.concatenate([ts[1:], [ts[-1] + period]])
        hf[htf] = (hi_end, trend)
    HF1H = hf
    return hf


def build_detectors():
    v1 = dict(R.make_detectors()); v2 = dict(V2.make_detectors_v2())
    d = {}
    for n in CURATED_V1:
        d[n] = ('v1', v1[n])
    for n in CURATED_V2:
        d[n] = ('v2', v2[n])
    return d


def call(kind, fn, o, h, l, c, v, ts):
    if kind == 'v2':
        return fn(o, h, l, c, v, ts)
    return fn(o, h, l, c, ts, HF1H if len(ts) == len(get_data('1h')[5]) else None)


def sim(o, h, l, c, entries, stop_pct, target_pct, cost=COST):
    if not entries:
        return np.array([])
    ex = np.array([t + 1 for (t, d) in entries]); dirn = np.array([d for (t, d) in entries])
    valid = ex < len(c); ex = ex[valid]; dirn = dirn[valid]
    if len(ex) == 0:
        return np.array([])
    entry = o[ex]; risk = entry * stop_pct
    stop = entry - dirn * risk; target = entry + dirn * entry * target_pct
    js = np.arange(MAX_BARS); raw = ex[:, None] + js[None, :]
    beyond = raw >= len(c); idx = np.clip(raw, 0, len(c) - 1)
    H = h[idx]; L = l[idx]; il = dirn[:, None] == 1
    sh = np.where(il, L <= stop[:, None], H >= stop[:, None]) & ~beyond
    th = np.where(il, H >= target[:, None], L <= target[:, None]) & ~beyond
    hs = sh.any(1); ht = th.any(1); ss = sh.argmax(1); ts_ = th.argmax(1)
    sw = hs & (~ht | (ss <= ts_)); tw = ht & ~sw
    last = np.minimum(ex + MAX_BARS - 1, len(c) - 1); px = c[last]
    rt = dirn * (px - entry) / risk
    Rv = np.where(tw, target_pct / stop_pct, np.where(sw, -1.0, rt))
    return Rv - cost / stop_pct


def blockperm(d, L, rng):
    o, h, l, c, v, ts = d; n = len(o); nb = n // L
    blocks = np.arange(nb * L).reshape(nb, L); rng.shuffle(blocks)
    perm = np.concatenate([blocks.ravel(), np.arange(nb * L, n)])
    return o[perm], h[perm], l[perm], c[perm], v[perm], ts[perm]


def dets_for(tf):
    return [(n, k, f) for n, (k, f) in DETS.items() if not (n in MULTI_TF and tf != '1h')]


DETS = None


def real_search(geoms):
    real = {}
    for tf in TFS:
        o, h, l, c, v, ts = get_data(tf)
        for name, kind, fn in dets_for(tf):
            e = call(kind, fn, o, h, l, c, v, ts)
            for g in geoms:
                rs = sim(o, h, l, c, e, g[0], g[1])
                real[(name, tf, g)] = (len(rs), float(R.metrics(rs)[2]) if len(rs) >= MIN_TRADES else -1e18,
                                       float(R.metrics(rs)[1]) if len(rs) >= MIN_TRADES else 0.0)
    return real


def best_of(real):
    valid = {k: v for k, v in real.items() if v[0] >= MIN_TRADES}
    if not valid:
        return None, -1e18
    k = max(valid, key=lambda x: valid[x][1])
    return k, valid[k][1]


def max_null(geoms, B, label):
    rng = np.random.default_rng(12345)
    real = real_search(geoms)
    bk, be = best_of(real)
    print(f'[{label}] {len(real)} configs · mejor real E={be:.1f} cfg={bk}', flush=True)
    t0 = time.time(); maxes = []
    for b in range(B):
        perms = {tf: blockperm(get_data(tf), BLOCK[tf], rng) for tf in TFS}
        m = -1e18
        for tf in TFS:
            po, ph, pl, pc, pv, pts = perms[tf]
            for name, kind, fn in dets_for(tf):
                e = call(kind, fn, po, ph, pl, pc, pv, pts)
                for g in geoms:
                    rs = sim(po, ph, pl, pc, e, g[0], g[1])
                    if len(rs) >= MIN_TRADES:
                        E = float(R.metrics(rs)[2])
                        if E > m:
                            m = E
        maxes.append(m)
        if (b + 1) % 25 == 0:
            print(f'  {label} sim {b+1}/{B} ({time.time()-t0:.0f}s) max_null_medio={np.mean(maxes):.1f}', flush=True)
    maxes = np.array(maxes)
    p = (np.sum(maxes >= be) + 1) / (B + 1)
    med = float(np.percentile(maxes, 50)); p95 = float(np.percentile(maxes, 95)); p99 = float(np.percentile(maxes, 99))
    verdict = 'SIN EDGE' if (be < med or p > 0.05) else ('EDGE?' if be > p95 and p < 0.05 else 'DUDA')
    print(f'[{label}] RESULTADO: best_real={be:.1f} | null-max med={med:.1f} p95={p95:.1f} p99={p99:.1f} '
          f'| P(max>=real)={p:.4f} | {verdict}', flush=True)
    return {'label': label, 'B': B, 'geoms': geoms, 'n_configs': len(real), 'best_cfg': str(bk),
            'best_real': be, 'null_med': med, 'null_p95': p95, 'null_p99': p99, 'p': p,
            'maxes_mean': float(maxes.mean()), 'verdict': verdict}


def nested_wf(name, tf='4h', K=5):
    kind, fn = DETS[name]
    o, h, l, c, v, ts = get_data(tf); n = len(c)
    print(f'[WF-NESTED] {name} {tf} K={K}', flush=True)
    pooled = []
    for k in range(1, K):
        tr = (0, k * n // K); te = (k * n // K, (k + 1) * n // K)
        st = tuple(x[tr[0]:tr[1]] for x in (o, h, l, c, v, ts))
        best = None; bE = -1e18
        for g in GEOMS_FULL:
            rs = sim(st[0], st[1], st[2], st[3], call(kind, fn, *st), g[0], g[1])
            if len(rs) >= MIN_TRADES:
                E = float(R.metrics(rs)[2])
                if E > bE:
                    bE = E; best = g
        if best is None:
            print(f'  fold{k}: train sin muestra'); continue
        sut = tuple(x[te[0]:te[1]] for x in (o, h, l, c, v, ts))
        rs = sim(sut[0], sut[1], sut[2], sut[3], call(kind, fn, *sut), best[0], best[1])
        if len(rs):
            pooled.extend(rs.tolist())
            print(f'  fold{k}: geom={best} TEST n={len(rs)} E={R.metrics(rs)[2]:+.1f} win={R.metrics(rs)[1]:.1f}%', flush=True)
        else:
            print(f'  fold{k}: geom={best} TEST 0 trades', flush=True)
    if pooled:
        p = np.array(pooled); n_, w_, E_, dd_ = R.metrics(p)
        print(f'  POOLED OOS n={n_} win={w_:.1f}% E={E_:+.1f} per_trade={E_/n_:+.3f} DD={dd_:.1f}', flush=True)


def independence(name):
    print(f'[INDEP] {name}', flush=True)
    for tf in ['4h', '6h']:
        o, h, l, c, v, ts = get_data(tf)
        kind, fn = DETS[name]
        ents = call(kind, fn, o, h, l, c, v, ts)
        bars = set(t for (t, d) in ents)
        print(f'  {tf}: |entries|={len(bars)}')
    # 6h vs 4h overlap por tiempo
    o4, h4, l4, c4, v4, ts4 = get_data('4h'); o6, h6, l6, c6, v6, ts6 = get_data('6h')
    kind, fn = DETS[name]
    t4 = [ts4[min(t + 1, len(ts4) - 1)] for (t, d) in call(kind, fn, o4, h4, l4, c4, v4, ts4)]
    t6 = [ts6[min(t + 1, len(ts6) - 1)] for (t, d) in call(kind, fn, o6, h6, l6, c6, v6, ts6)]
    if t6:
        close = sum(1 for x in t6 if t4 and min(abs(np.array(t4) - x)) <= 6 * 3600 * 1000)
        print(f'  6h vs 4h: {close}/{len(t6)} ({100*close/len(t6):.0f}%) con señal 4h a ±6h')


if __name__ == '__main__':
    DETS = build_detectors()
    build_hf()
    print(f'detectores: {len(DETS)} · TFs: {TFS}', flush=True)
    mode = sys.argv[2] if len(sys.argv) > 2 else 'real'
    if mode == 'real':
        real = real_search([GEOM_CLEAN])
        bk, be = best_of(real)
        print(f'REAL (2/4): mejor E={be:.1f} cfg={bk}')
        top = sorted([(v[1], k, v[0], v[2]) for k, v in real.items() if v[0] >= MIN_TRADES], reverse=True)[:15]
        for E, k, n, w in top:
            print(f'  E={E:+8.1f} n={n:>5} win={w:>4.1f}% {k}')
        res = {'mode': 'real', 'best_cfg': str(bk), 'best_real': be}
        open(VELAS.parent / f'resultados_screen_real_{TICKER}.json', 'w').write(json.dumps(res))
    elif mode == 'timing':
        t0 = time.time(); max_null([GEOM_CLEAN], 2, 'TIMING'); print('2 sims clean:', round(time.time() - t0, 1), 's')
    elif mode == 'null':
        B1 = int(sys.argv[3]) if len(sys.argv) > 3 else 500
        B2 = int(sys.argv[4]) if len(sys.argv) > 4 else 300
        out = []
        out.append(max_null([GEOM_CLEAN], B1, 'CLEAN_2/4'))
        out.append(max_null(GEOMS_FULL, B2, 'FULL_geoms'))
        open(VELAS.parent / f'resultados_screen_null_{TICKER}.json', 'w').write(json.dumps(out, indent=1))
        print(f'GUARDADO resultados_screen_null_{TICKER}.json')
    elif mode == 'wf':
        real = real_search([GEOM_CLEAN]); bk, be = best_of(real)
        name = bk[0]; tf = bk[1]
        print(f'mejor real: {name} {tf} E={be:.1f}; corriendo WF en su TF')
        nested_wf(name, tf if tf in ('1h', '4h', '1d', '6h', '15m') else '4h')
        if tf in ('4h', '6h'):
            independence(name)
