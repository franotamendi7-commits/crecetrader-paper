#!/usr/bin/env python3
"""Harness v2 — BTCUSDT. Amplía la búsqueda con ideas de repos GitHub:
  · Régimen (ADX + EfficiencyRatio + Hurst por voto mayoritario)  [FloofyJin/MarketStrategies]
  · Hurst exponent (variance-scaling) como gate
  · ADX como gate de fuerza de tendencia
  · VWAP deviation reversion (rolling, crypto 24/7)
  · Canal LinReg (residual OLS) — mejor que z-score de media en tendencia
  · Oscilador de volumen direccional
  · ATR-normalized z-score
  · Supertrend (ATR)
  · Filtro macro EMA200 (long sólo arriba, short sólo abajo)
  · Frames NUEVOS: 6h, 12h (resample de 1h) y 2d (resample de 1d)

Mismas puertas que v1: n>=30, E>0, null block-perm 1000 sims (re-detecta),
OOS 50/60/70/80, Bonferroni sobre el total. Sin look-ahead (señal t -> open t+1).
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
import research_btc as R

VELAS = R.VELAS
OUT = VELAS.parent / 'resultados_research_btc_v2.jsonl'
TICKER = 'BTCUSDT'
FRAMES = ['1w', '2d', '1d', '12h', '6h', '4h', '1h']
BLOCK = {'1w': 4, '2d': 10, '1d': 21, '12h': 42, '6h': 84, '4h': 126, '1h': 504}
MIN_TRADES = R.MIN_TRADES
N_SCREEN = 100
N_FULL = 1000


# ---------- carga con volumen ----------
def load_v(tf):
    v = json.load(open(VELAS / f'{TICKER}_{tf}.json', encoding='utf-8'))
    bars = v['velas'] if isinstance(v, dict) else v
    o = np.array([x['open'] for x in bars], float)
    h = np.array([x['high'] for x in bars], float)
    l = np.array([x['low'] for x in bars], float)
    c = np.array([x['close'] for x in bars], float)
    vol = np.array([x.get('volumen', x.get('volume', 0.0)) for x in bars], float)
    ts = np.array([x['ts'] for x in bars], np.int64)
    return o, h, l, c, vol, ts


def resample(o, h, l, c, v, ts, k):
    n = len(c); m = (n // k) * k
    O = o[:m].reshape(-1, k)[:, 0]
    H = h[:m].reshape(-1, k).max(axis=1)
    L = l[:m].reshape(-1, k).min(axis=1)
    C = c[:m].reshape(-1, k)[:, -1]
    V = v[:m].reshape(-1, k).sum(axis=1)
    T = ts[:m].reshape(-1, k)[:, 0]
    return O, H, L, C, V, T


# ---------- indicadores nuevos ----------
def _wild(x, n):
    a = 1.0 / n
    out = np.empty_like(x); out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = a * x[i] + (1 - a) * out[i - 1]
    return out


def _rollsum(a, n):
    out = np.full(len(a), np.nan)
    if n <= len(a):
        out[n - 1:] = sliding_window_view(a, n).sum(axis=1)
    return out


def _adx(h, l, c, period=14):
    pc = np.roll(c, 1); pc[0] = c[0]
    ph = np.roll(h, 1); ph[0] = h[0]
    pl = np.roll(l, 1); pl[0] = l[0]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    up = h - ph; dn = pl - l
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    atr = _wild(tr, period)
    pdi = 100 * _wild(pdm, period) / np.where(atr == 0, 1e-12, atr)
    mdi = 100 * _wild(mdm, period) / np.where(atr == 0, 1e-12, atr)
    dx = 100 * np.abs(pdi - mdi) / np.where((pdi + mdi) == 0, 1e-12, pdi + mdi)
    return _wild(dx, period)


def _hurst(c, window=300, stride=None):
    lp = np.log(np.maximum(c, 1e-9)); n = len(lp)
    if stride is None:
        stride = max(1, window // 5)
    lags = [x for x in [2, 4, 8, 16, 32, 64] if x < max(window // 4, 4)]
    raw = np.full(n, np.nan)
    for i in range(window, n, stride):
        s = lp[i - window:i]
        xs = []; ys = []
        for lag in lags:
            d = s[lag:] - s[:-lag]
            sd = np.std(d)
            if sd > 0:
                xs.append(np.log(lag)); ys.append(np.log(sd))
        if len(xs) >= 3:
            hh = np.polyfit(xs, ys, 1)[0]
            raw[i] = min(max(hh, 0.0), 1.0)
    out = np.full(n, 0.5); last = 0.5
    for i in range(n):
        if not np.isnan(raw[i]):
            last = raw[i]
        out[i] = last
    return out


def _eratio(c, n):
    sw = sliding_window_view(np.abs(np.diff(c)), n)
    total = sw.sum(axis=1)
    net = np.abs(c[n:] - c[:-n])
    out = np.full(len(c), np.nan)
    out[n:] = net / np.where(total == 0, 1e-12, total)
    return out


def _regime(h, l, c, adx_p=50, adx_th=22.0, er_p=60, er_th=0.30, hurst_w=300,
            hurst_trend=0.55, hurst_range=0.48):
    """TREND/RANGE por voto mayoritario (>=2 de 3).  +1 trend, -1 range, 0 neutral."""
    adx = _adx(h, l, c, adx_p)
    er = np.nan_to_num(_eratio(c, er_p), nan=0.0)
    hu = _hurst(c, hurst_w)
    adx_v = np.where(adx > adx_th, 1, -1)
    er_v = np.where(er > er_th, 1, -1)
    hu_v = np.where(hu > hurst_trend, 1, np.where(hu < hurst_range, -1, 0))
    s = adx_v + er_v + hu_v
    return np.where(s >= 2, 1, np.where(s <= -2, -1, 0))


def _vwap_z(o, h, l, c, v, window):
    tp = (h + l + c) / 3.0
    vv = np.where(v <= 0, 0.0, v)
    num = _rollsum(tp * vv, window); den = _rollsum(vv, window)
    vwap = num / np.where(den == 0, np.nan, den)
    sd = np.full(len(c), np.nan)
    if window <= len(c):
        sd[window - 1:] = sliding_window_view(tp, window).std(axis=1)
    return (tp - vwap) / np.where(sd == 0, np.nan, sd)


def _linreg_z(c, W):
    n = len(c)
    st = W * (W - 1) / 2.0
    st2 = W * (W - 1) * (2 * W - 1) / 6.0
    denom = W * st2 - st * st
    ry = _rollsum(c, W)
    j = np.arange(n, dtype=float)
    rjy = _rollsum(j * c, W)
    first = j - (W - 1)
    sty = rjy - first * ry
    beta = (W * sty - st * ry) / denom
    alpha = (ry - beta * st) / W
    fitted = alpha + beta * (W - 1)
    resid = c - fitted
    sd = np.full(n, np.nan)
    if W <= n:
        sd[W - 1:] = sliding_window_view(c, W).std(axis=1)
    return resid / np.where(sd == 0, np.nan, sd)


def _volosc(o, c, v, window):
    up = (c >= o).astype(float)
    up_sum = _rollsum(v * up, window); tot = _rollsum(v, window)
    return up_sum / np.where(tot == 0, np.nan, tot)


def _atr(h, l, c, n):
    tr = np.maximum(h - l, np.maximum(np.abs(h - np.roll(c, 1)), np.abs(l - np.roll(c, 1))))
    tr[0] = h[0] - l[0]
    return R._ema(tr, n)


def _atr_z(c, h, l, lookback, atr_period=20):
    m = np.full(len(c), np.nan)
    if lookback <= len(c):
        m[lookback - 1:] = sliding_window_view(c, lookback).mean(axis=1)
    sd = np.full(len(c), np.nan)
    if lookback <= len(c):
        sd[lookback - 1:] = sliding_window_view(c, lookback).std(axis=1)
    atr = _atr(h, l, c, atr_period)
    matr = np.full(len(c), np.nan)
    if lookback <= len(c):
        matr[lookback - 1:] = sliding_window_view(atr, lookback).mean(axis=1)
    ratio = np.where(np.isnan(matr), 1.0, np.clip(atr / np.where(matr == 0, np.nan, matr), 0.5, 3.0))
    return (c - m) / np.where(sd * ratio == 0, np.nan, sd * ratio)


def _supertrend(h, l, c, period=10, mult=3.0):
    atr = _atr(h, l, c, period)
    hl2 = (h + l) / 2.0
    upper = hl2 + mult * atr
    lower = hl2 - mult * atr
    n = len(c)
    fub = upper.copy(); flb = lower.copy()
    trend = np.ones(n, dtype=int)
    for i in range(1, n):
        fub[i] = upper[i] if (upper[i] < fub[i - 1] or c[i - 1] > fub[i - 1]) else fub[i - 1]
        flb[i] = lower[i] if (lower[i] > flb[i - 1] or c[i - 1] < flb[i - 1]) else flb[i - 1]
        if c[i] > fub[i - 1]:
            trend[i] = 1
        elif c[i] < flb[i - 1]:
            trend[i] = -1
        else:
            trend[i] = trend[i - 1]
    return trend


def _ent(mask, dirn, shift=1):
    return [(int(i) + shift, dirn) for i in np.flatnonzero(mask)]


def _both(up, dn, shift=1):
    return _ent(up, +1, shift) + _ent(dn, -1, shift)


# ---------- detectores v2 ----------
def make_detectors_v2():
    D = []

    # Hurst-gated momentum (trend sólo si H>0.55)
    for (n, thr, hw) in [(20, 0.03, 300), (50, 0.08, 300), (20, 0.03, 500)]:
        def fn(o, h, l, c, v, ts, n=n, thr=thr, hw=hw):
            hu = _hurst(c, hw); m = np.full(len(c), np.nan)
            m[n:] = c[n:] / c[:-n] - 1.0
            return _both((hu > 0.55) & (m > thr), (hu > 0.55) & (m < -thr), 0)
        D.append((f'hurst_mom{n}>{thr}_w{hw}', fn))

    # Hurst-gated reversion (MR sólo si H<0.5)
    for (n, lo, hi) in [(14, 30, 70), (2, 10, 90)]:
        def fn(o, h, l, c, v, ts, n=n, lo=lo, hi=hi):
            hu = _hurst(c, 300); r = R._rsi(c, n)
            mr = (hu < 0.50)[1:]
            return _both(mr & (r[:-1] <= lo) & (r[1:] > lo), mr & (r[:-1] >= hi) & (r[1:] < hi), 1)
        D.append((f'hurst_rev_rsi{n}', fn))

    # ADX-gated trend (EMA cross + ADX>thr)
    for (f, s, adx_th) in [(10, 50, 25.0), (20, 100, 25.0), (10, 50, 30.0)]:
        def fn(o, h, l, c, v, ts, f=f, s=s, adx_th=adx_th):
            adx = _adx(h, l, c, 14)
            fa = R._ema(c, f); sa = R._ema(c, s)
            up = R._cross_up(fa, sa) & (adx[1:] > adx_th)
            dn = R._cross_dn(fa, sa) & (adx[1:] > adx_th)
            return _both(up, dn, 1)
        D.append((f'adx_trend_ema{f}/{s}_a{adx_th}', fn))

    # ADX-gated reversion (RSI extreme + ADX<thr)
    for (adx_th, n, lo, hi) in [(20.0, 14, 30, 70), (20.0, 2, 10, 90)]:
        def fn(o, h, l, c, v, ts, adx_th=adx_th, n=n, lo=lo, hi=hi):
            adx = _adx(h, l, c, 14); r = R._rsi(c, n)
            calm = (adx < adx_th)[1:]
            return _both(calm & (r[:-1] <= lo) & (r[1:] > lo), calm & (r[:-1] >= hi) & (r[1:] < hi), 1)
        D.append((f'adx_mr_rsi{n}_a{adx_th}', fn))

    # Régimen-votado: momentum en TREND, reversion en RANGE
    for (n, thr) in [(20, 0.03), (50, 0.08)]:
        def fn(o, h, l, c, v, ts, n=n, thr=thr):
            reg = _regime(h, l, c)
            m = np.full(len(c), np.nan); m[n:] = c[n:] / c[:-n] - 1.0
            return _both((reg == 1) & (m > thr), (reg == 1) & (m < -thr), 0)
        D.append((f'reg_mom{n}>{thr}', fn))
    for (n, lo, hi) in [(14, 30, 70), (2, 10, 90)]:
        def fn(o, h, l, c, v, ts, n=n, lo=lo, hi=hi):
            reg = _regime(h, l, c); r = R._rsi(c, n)
            rng = (reg == -1)[1:]
            return _both(rng & (r[:-1] <= lo) & (r[1:] > lo), rng & (r[:-1] >= hi) & (r[1:] < hi), 1)
        D.append((f'reg_mr_rsi{n}', fn))

    # VWAP deviation reversion
    for (w, k) in [(96, 2.0), (240, 2.0), (240, 2.5)]:
        def fn(o, h, l, c, v, ts, w=w, k=k):
            z = _vwap_z(o, h, l, c, v, w)
            return _both(z < -k, z > k, 0)
        D.append((f'vwap_rev{w}x{k}', fn))

    # LinReg channel reversion
    for (w, k) in [(96, 2.0), (240, 2.5), (120, 2.0)]:
        def fn(o, h, l, c, v, ts, w=w, k=k):
            z = _linreg_z(c, w)
            return _both(z < -k, z > k, 0)
        D.append((f'linreg_rev{w}x{k}', fn))

    # ATR-normalized z-score reversion
    for (lb, k) in [(96, 2.0), (240, 2.0), (240, 2.5)]:
        def fn(o, h, l, c, v, ts, lb=lb, k=k):
            z = _atr_z(c, h, l, lb)
            return _both(z < -k, z > k, 0)
        D.append((f'atrz_rev{lb}x{k}', fn))

    # Oscilador de volumen
    for (w, th) in [(120, 0.62), (240, 0.60)]:
        def fn(o, h, l, c, v, ts, w=w, th=th):
            u = _volosc(o, c, v, w)
            return _both(u >= th, u <= (1 - th), 0)
        D.append((f'volosc{w}x{th}', fn))

    # Breakout con volumen + ATR
    for (look, vm, am) in [(120, 2.0, 1.0), (55, 1.5, 1.0)]:
        def fn(o, h, l, c, v, ts, look=look, vm=vm, am=am):
            rh = R._roll(h, look, 'max'); rl = R._roll(l, look, 'min')
            av = _rollsum(v, look) / look
            atr = _atr(h, l, c, look)
            volsp = v > av * vm
            up = (c[1:] > rh[:-1] + atr[:-1] * am) & volsp[1:]
            dn = (c[1:] < rl[:-1] - atr[:-1] * am) & volsp[1:]
            return _both(up, dn, 1)
        D.append((f'volbreak_atr{look}', fn))

    # Supertrend (flip entries)
    for (p, mult) in [(10, 3.0), (7, 2.0)]:
        def fn(o, h, l, c, v, ts, p=p, mult=mult):
            tr = _supertrend(h, l, c, p, mult)
            flip_up = np.zeros(len(c), bool); flip_dn = np.zeros(len(c), bool)
            flip_up[1:] = (tr[1:] == 1) & (tr[:-1] == -1)
            flip_dn[1:] = (tr[1:] == -1) & (tr[:-1] == 1)
            return _both(flip_up, flip_dn, 0)
        D.append((f'supertrend{p}x{mult}', fn))

    # Macro EMA200 filter + momentum
    for (n, thr) in [(20, 0.03), (50, 0.08)]:
        def fn(o, h, l, c, v, ts, n=n, thr=thr):
            e200 = R._ema(c, 200)
            m = np.full(len(c), np.nan); m[n:] = c[n:] / c[:-n] - 1.0
            bull = c > e200; bear = c < e200
            return _both(bull & (m > thr), bear & (m < -thr), 0)
        D.append((f'macro_mom{n}>{thr}', fn))

    # Macro EMA200 filter + reversion (comprar dips en tendencia alcista)
    for (n, lo, hi) in [(14, 30, 70), (2, 10, 90)]:
        def fn(o, h, l, c, v, ts, n=n, lo=lo, hi=hi):
            e200 = R._ema(c, 200); r = R._rsi(c, n)
            bull = (c > e200)[1:]; bear = (c < e200)[1:]
            return _both(bull & (r[:-1] <= lo) & (r[1:] > lo),
                         bear & (r[:-1] >= hi) & (r[1:] < hi), 1)
        D.append((f'macro_rev_rsi{n}', fn))

    # Donchian breakout filtrado por macro
    for n in [20, 55]:
        def fn(o, h, l, c, v, ts, n=n):
            e200 = R._ema(c, 200)
            rh = R._roll(h, n, 'max'); rl = R._roll(l, n, 'min')
            bull = c > e200; bear = c < e200
            up = (c[1:] > rh[:-1]) & bull[1:]; dn = (c[1:] < rl[:-1]) & bear[1:]
            return _both(up, dn, 1)
        D.append((f'donchian_macro{n}', fn))

    return D


# ---------- null con volumen ----------
def block_permute_v(o, h, l, c, v, L, rng):
    n = len(o); nb = n // L
    if nb < 2:
        return o, h, l, c, v
    blocks = np.arange(nb * L).reshape(nb, L)
    rng.shuffle(blocks)
    perm = np.concatenate([blocks.ravel(), np.arange(nb * L, n)])
    return o[perm], h[perm], l[perm], c[perm], v[perm]


def null_p_v(fn, o, h, l, c, v, ts, real_E, rng, L):
    count = 0; total = 0
    for _ in range(N_SCREEN):
        po, ph, pl, pc, pv = block_permute_v(o, h, l, c, v, L, rng)
        rs = R.simulate(po, ph, pl, pc, fn(po, ph, pl, pc, pv, ts))
        if len(rs) < MIN_TRADES:
            continue
        total += 1
        if R.metrics(rs)[2] >= real_E:
            count += 1
    if total == 0:
        return 1.0, None, None
    p_screen = (count + 1) / (total + 1)
    if p_screen >= 0.20:
        return p_screen, None, None
    es = []; c2 = 0
    for _ in range(N_FULL):
        po, ph, pl, pc, pv = block_permute_v(o, h, l, c, v, L, rng)
        rs = R.simulate(po, ph, pl, pc, fn(po, ph, pl, pc, pv, ts))
        if len(rs) < MIN_TRADES:
            continue
        E = R.metrics(rs)[2]; es.append(E)
        if E >= real_E:
            c2 += 1
    if not es:
        return p_screen, None, None
    es = np.array(es)
    return (c2 + 1) / (len(es) + 1), float(np.percentile(es, 95)), float(np.percentile(es, 99))


def main():
    rng = np.random.default_rng(11)
    dets = make_detectors_v2()
    print(f'detectores v2: {len(dets)}  frames: {FRAMES}', flush=True)
    results = []

    data = {}
    for fr in FRAMES:
        if fr in ('1h', '4h', '1d', '1w'):
            data[fr] = load_v(fr)
        elif fr in ('6h', '12h'):
            o, h, l, c, v, ts = load_v('1h'); k = 6 if fr == '6h' else 12
            data[fr] = resample(o, h, l, c, v, ts, k)
        elif fr == '2d':
            o, h, l, c, v, ts = load_v('1d')
            data[fr] = resample(o, h, l, c, v, ts, 2)

    for fr in FRAMES:
        o, h, l, c, v, ts = data[fr]
        L = BLOCK[fr]
        for name, fn in dets:
            try:
                entries = fn(o, h, l, c, v, ts)
            except Exception as ex:
                print(f'{fr} {name} ERROR {ex}', flush=True); continue
            rs = R.simulate(o, h, l, c, entries)
            if len(rs) < MIN_TRADES:
                results.append({'tf': fr, 'regla': name, 'n': len(rs), 'veredicto': 'MUESTRA_CHICA'})
                print(f'{fr:>3} {name:<28} n={len(rs):>6} -> MUESTRA_CHICA', flush=True)
                continue
            n, win, E, dd = R.metrics(rs)
            spl = R.oos_splits(rs)
            if E <= 0:
                results.append({'tf': fr, 'regla': name, 'n': n, 'win': round(win, 1),
                                'E_neta_R': round(E, 2), 'dd_R': round(dd, 1), 'test_splits': spl,
                                'p_null': None, 'veredicto': 'RUIDO'})
                print(f'{fr:>3} {name:<28} n={n:>6} E={E:+8.2f}R -> RUIDO(E<=0)', flush=True)
                continue
            p, p95, p99 = null_p_v(fn, o, h, l, c, v, ts, E, rng, L)
            test_ok = all(s > 0 for s in spl.values())
            ver = 'PASA' if (p is not None and p < 0.05 and test_ok) else 'RUIDO'
            results.append({'tf': fr, 'regla': name, 'n': n, 'win': round(win, 1),
                            'E_neta_R': round(E, 2), 'dd_R': round(dd, 1), 'test_splits': spl,
                            'test_ok': test_ok, 'p_null': round(p, 4) if p is not None else None,
                            'null_p95': round(p95, 2) if p95 is not None else None,
                            'null_p99': round(p99, 2) if p99 is not None else None, 'veredicto': ver})
            print(f'{fr:>3} {name:<28} n={n:>6} win={win:>5.1f}% E={E:+8.2f}R DD={dd:>6.1f} '
                  f'p={None if p is None else round(p,4)} test_ok={test_ok} -> {ver}', flush=True)

    ntests = len(results)
    for r in results:
        if r.get('p_null') is not None:
            r['p_adj'] = round(min(1.0, r['p_null'] * ntests), 5)
            if r['p_adj'] >= 0.05 and r['veredicto'] == 'PASA':
                r['veredicto'] = 'RUIDO(bonf)'
    with open(OUT, 'w') as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')

    pasa = [r for r in results if r.get('veredicto') == 'PASA']
    print(f'\n=== {ntests} tests v2 · {len(pasa)} PASAN ===', flush=True)
    for r in pasa:
        print(json.dumps(r, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
