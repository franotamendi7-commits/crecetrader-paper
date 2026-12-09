#!/usr/bin/env python3
"""Búsqueda sistemática de edge — XRPUSDT (un par, todos los TFs).

Metodología (prompt de auditoría par-por-par):
  · banco de reglas (MA/Donchian/RSI/momentum/ATR/Bollinger), long+short simétrico.
  · señal conocida en la vela t -> ejecución en open de t+1 (SIN look-ahead).
  · stop 2% / target 4% (2:1), horizonte máx 30 velas, tamaño fijo por riesgo.
  · costos: 0.10% comisión/lado + 0.05% slippage/lado = 0.30% ida+vuelta (0.15R sobre stop 2%).
  · mínimo 30 trades.
  · NULL: block-bootstrap de retornos (1000 sims, bloques de 30 velas) -> re-detecta + re-simula
    sobre el precio sintético (el edge real debe superar el p95 y p<0.05).
  · OOS: split cronológico 70/30 (test_R debe ser > 0).
  · multi-test: Bonferroni.

Salida: resultados_research_xrp.jsonl. NO pisa nada.
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

VELAS = Path('/Users/franciscootamendi/YouTubeTradingAgent/daily_pilot/datos/velas')
OUT = VELAS.parent / 'resultados_research_xrp.jsonl'

COST_SIDE = 0.0010
SLIP = 0.0005
ROUND = 2 * COST_SIDE + 2 * SLIP          # 0.003
STOP = 0.02
TARGET = 0.04
MAX_BARS = 30
MIN_TRADES = 30
N_NULL = 1000
BLOCK = 30
TFS = ['1w', '1d', '4h', '1h']


# ---------- carga e indicadores ----------
def load(tf):
    v = json.load(open(VELAS / f'XRPUSDT_{tf}.json', encoding='utf-8'))['velas']
    o = np.array([x['open'] for x in v], float)
    h = np.array([x['high'] for x in v], float)
    l = np.array([x['low'] for x in v], float)
    c = np.array([x['close'] for x in v], float)
    return o, h, l, c


def _ema(x, n):
    a = 2.0 / (n + 1)
    out = np.empty_like(x)
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = a * x[i] + (1 - a) * out[i - 1]
    return out


def _sma_full(x, n):
    out = np.full(len(x), np.nan)
    if n <= len(x):
        k = np.cumsum(np.insert(x, 0, 0.0))
        out[n - 1:] = (k[n:] - k[:-n]) / n
    return out


def _rsi(c, n):
    d = np.diff(c)
    up = np.where(d > 0, d, 0.0)
    dn = np.where(d < 0, -d, 0.0)
    au = _ema(up, n); ad = _ema(dn, n)
    rs = au / np.where(ad == 0, 1e-12, ad)
    return np.concatenate(([50.0], 100 - 100 / (1 + rs)))


def _atr(h, l, c, n):
    tr = np.maximum(h[1:] - l[1:], np.maximum(np.abs(h[1:] - c[:-1]), np.abs(l[1:] - c[:-1])))
    return _ema(np.concatenate(([h[0] - l[0]], tr)), n)


def _rollmax(a, n):
    if n <= 0 or n > len(a):
        return np.full(len(a), np.nan)
    sw = sliding_window_view(a, n).max(axis=1)
    out = np.full(len(a), np.nan)
    out[n - 1:] = sw
    return out


def _rollmin(a, n):
    if n <= 0 or n > len(a):
        return np.full(len(a), np.nan)
    sw = sliding_window_view(a, n).min(axis=1)
    out = np.full(len(a), np.nan)
    out[n - 1:] = sw
    return out


def _boll(c, n):
    m = np.full(len(c), np.nan); sd = np.full(len(c), np.nan)
    for i in range(n - 1, len(c)):
        w = c[i - n + 1:i + 1]
        m[i] = w.mean(); sd[i] = w.std()
    return m, sd


def _entries(mask, dirn):
    return [(int(i), dirn) for i in np.flatnonzero(mask)]


# ---------- detectores: fn(o,h,l,c) -> [(bar_t, dir)] (decisión en t, entrada en t+1) ----------
def _det(name, fn):
    return (name, fn)


def ma_cross_gen(f, s, kind):
    def fn(o, h, l, c):
        fa = _ema(c, f) if kind == 'ema' else _sma_full(c, f)
        sa = _ema(c, s) if kind == 'ema' else _sma_full(c, s)
        diff = fa - sa
        up = (diff[:-1] <= 0) & (diff[1:] > 0)     # cross en t=j+1 (confirmado en j+1)
        dn = (diff[:-1] >= 0) & (diff[1:] < 0)
        return ([(int(j) + 1, +1) for j in np.flatnonzero(up)]
                + [(int(j) + 1, -1) for j in np.flatnonzero(dn)])
    return fn


def donchian_gen(n):
    def fn(o, h, l, c):
        rm = _rollmax(h, n); rl = _rollmin(l, n)
        up = (c[1:] > rm[:-1]).astype(bool)        # c[t] > max(h[t-n..t-1])
        dn = (c[1:] < rl[:-1]).astype(bool)
        idx_u = np.flatnonzero(up) + 1
        idx_d = np.flatnonzero(dn) + 1
        return [(int(i), +1) for i in idx_u] + [(int(i), -1) for i in idx_d]
    return fn


def rsi_gen(n, lo, hi):
    def fn(o, h, l, c):
        r = _rsi(c, n)
        up = (r[:-1] <= lo) & (r[1:] > lo)
        dn = (r[:-1] >= hi) & (r[1:] < hi)
        return [(int(j) + 1, +1) for j in np.flatnonzero(up)] + \
               [(int(j) + 1, -1) for j in np.flatnonzero(dn)]
    return fn


def mom_gen(n, thr):
    def fn(o, h, l, c):
        ret = c[n:] / c[:-n] - 1.0                # ret[t-n] = c[t]/c[t-n]-1, decisión en t
        up = ret > thr
        dn = ret < -thr
        return [(int(j) + n, +1) for j in np.flatnonzero(up)] + \
               [(int(j) + n, -1) for j in np.flatnonzero(dn)]
    return fn


def atr_gen(n, k):
    def fn(o, h, l, c):
        a = _atr(h, l, c, n)
        up = c[n:] > c[:-n] + k * a[n:]
        dn = c[n:] < c[:-n] - k * a[n:]
        return [(int(j) + n, +1) for j in np.flatnonzero(up)] + \
               [(int(j) + n, -1) for j in np.flatnonzero(dn)]
    return fn


def boll_gen(n, k=2.0):
    def fn(o, h, l, c):
        m, sd = _boll(c, n)
        valid = ~np.isnan(m)
        up = valid & (c < m - k * sd)
        dn = valid & (c > m + k * sd)
        return _entries(up, +1) + _entries(dn, -1)
    return fn


def detectors():
    out = []
    for (f, s, kind) in [(5, 20, 'ema'), (10, 50, 'ema'), (20, 100, 'ema'),
                         (50, 200, 'ema'), (10, 50, 'sma'), (20, 100, 'sma')]:
        out.append(_det(f'{kind}{f}/{s}', ma_cross_gen(f, s, kind)))
    for n in [10, 20, 55, 100]:
        out.append(_det(f'donchian{n}', donchian_gen(n)))
    for (n, lo, hi) in [(14, 30, 70), (14, 20, 80), (2, 10, 90)]:
        out.append(_det(f'rsi{n}@{lo}/{hi}', rsi_gen(n, lo, hi)))
    for (n, thr) in [(5, 0.02), (20, 0.05), (50, 0.10)]:
        out.append(_det(f'mom{n}>{thr}', mom_gen(n, thr)))
    for (n, k) in [(20, 2.0), (55, 2.5), (100, 3.0)]:
        out.append(_det(f'atr{n}x{k}', atr_gen(n, k)))
    for n in [20, 50]:
        out.append(_det(f'boll{n}', boll_gen(n)))
    return out


# ---------- simulación ----------
def simulate(o, h, l, c, entries, cost_R=ROUND / STOP):
    trades = []
    for (t, dirn) in entries:
        ex = t + 1
        if ex >= len(c):
            continue
        entry = o[ex]
        risk = entry * STOP
        stop = entry - risk if dirn == 1 else entry + risk
        target = entry * (1 + TARGET) if dirn == 1 else entry * (1 - TARGET)
        r = None
        jmax = min(ex + MAX_BARS, len(c))
        for j in range(ex, jmax):
            if dirn == 1:
                if l[j] <= stop:
                    r = -1.0; break
                if h[j] >= target:
                    r = TARGET / STOP; break
            else:
                if h[j] >= stop:
                    r = -1.0; break
                if l[j] <= target:
                    r = TARGET / STOP; break
        if r is None:
            px = c[jmax - 1]
            r = (px - entry) / risk if dirn == 1 else (entry - px) / risk
        trades.append(r - cost_R)
    return trades


def metrics(rs):
    rs = np.asarray(rs, float)
    n = len(rs)
    E = rs.sum()
    win = (rs > 0).mean() * 100 if n else 0.0
    dd = (np.cumsum(rs) - np.maximum.accumulate(np.cumsum(rs))).min() if n else 0.0
    return n, win, E, dd


# ---------- null: block bootstrap de retornos ----------
def _bootstrap_close(c, rng):
    n = len(c)
    r = np.diff(np.log(c))
    r_len = len(r)
    if r_len < BLOCK:
        return c.copy()
    nblk = (n - 1) // BLOCK + 2
    starts = rng.integers(0, r_len - BLOCK + 1, size=nblk)
    r_b = np.concatenate([r[s:s + BLOCK] for s in starts])[:n - 1]
    p = np.exp(np.concatenate(([np.log(c[0])], np.cumsum(r_b))))
    return p[:n]


def synthetic_ohlc(c_real, rng):
    cs = _bootstrap_close(c_real, rng)
    n = len(cs)
    o = np.empty(n); o[0] = c_real[0]; o[1:] = cs[:-1]
    h = np.maximum(o, cs); l = np.minimum(o, cs)
    rng_ratio = np.abs(c_real[1:] - c_real[:-1]) / np.where(c_real[:-1] == 0, 1e-12, c_real[:-1])
    w = np.median(rng_ratio) * 0.5
    h = h * (1 + w); l = l * (1 - w)
    return o, h, l, cs


def null_p(fn, c_real, real_E, rng):
    """p = P(E_null >= E_real), re-detectando sobre el precio sintético."""
    count = 0; valid = 0
    for _ in range(N_NULL):
        so, sh, sl, sc = synthetic_ohlc(c_real, rng)
        entries = fn(so, sh, sl, sc)
        rs = simulate(so, sh, sl, sc, entries)
        if len(rs) < MIN_TRADES:
            continue
        valid += 1
        E_null = metrics(rs)[2]
        if E_null >= real_E:
            count += 1
    if valid == 0:
        return None
    return (count + 1) / (valid + 1)


def main():
    rng = np.random.default_rng(7)
    dets = detectors()
    results = []

    for tf in TFS:
        o, h, l, c = load(tf)
        for name, fn in dets:
            entries = fn(o, h, l, c)
            rs = simulate(o, h, l, c, entries)
            if len(rs) < MIN_TRADES:
                results.append({'tf': tf, 'regla': name, 'n': len(rs), 'veredicto': 'MUESTRA_CHICA'})
                print(f'{tf:>3} {name:<14} n={len(rs):>4} -> MUESTRA_CHICA', flush=True)
                continue
            n, win, E, dd = metrics(rs)
            m = int(len(rs) * 0.7)
            tr = metrics(rs[:m]); te = metrics(rs[m:])
            if E <= 0:
                results.append({'tf': tf, 'regla': name, 'n': n, 'win': round(win, 1),
                                'E_neta_R': round(E, 2), 'dd_R': round(dd, 1),
                                'train_R': round(tr[2], 2), 'test_R': round(te[2], 2),
                                'p_null': None, 'veredicto': 'RUIDO'})
                print(f'{tf:>3} {name:<14} n={n:>4} E={E:+7.2f}R -> RUIDO (E<=0)', flush=True)
                continue
            p = null_p(fn, c, E, rng)
            p = p if p is not None else 1.0
            row = {'tf': tf, 'regla': name, 'n': n, 'win': round(win, 1),
                   'E_neta_R': round(E, 2), 'dd_R': round(dd, 1),
                   'train_R': round(tr[2], 2), 'test_R': round(te[2], 2),
                   'p_null': round(p, 4),
                   'veredicto': 'PASA' if (p < 0.05 and te[2] > 0) else 'RUIDO'}
            results.append(row)
            print(f'{tf:>3} {name:<14} n={n:>4} win={win:>5.1f}% E={E:+7.2f}R DD={dd:>6.1f}R '
                  f'test={te[2]:+6.2f} p={p:.4f} -> {row["veredicto"]}', flush=True)

    ntests = len([r for r in results if r.get('p_null') is not None])
    for r in results:
        if r.get('p_null') is not None:
            r['p_adj'] = round(min(1.0, r['p_null'] * ntests), 4)
            if r['p_adj'] >= 0.05 and r['veredicto'] == 'PASA':
                r['veredicto'] = 'RUIDO(bonf)'

    with open(OUT, 'w') as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')

    pasa = [r for r in results if r.get('veredicto') == 'PASA']
    print(f'\n=== {len(results)} tests · {len(pasa)} PASAN (Bonferroni) ===')
    for r in pasa:
        print(json.dumps(r, ensure_ascii=False))


if __name__ == '__main__':
    main()
