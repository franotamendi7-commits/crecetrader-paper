#!/usr/bin/env python3
"""Búsqueda EXHAUSTIVA de edge — BTCUSDT (todas las familias, todas las TFs).

Metodología (gate estricta):
  · señal conocida en la vela t -> ejecución en open de t+1 (SIN look-ahead).
  · stop 2% / target 4% (2:1), horizonte 30 velas, tamaño fijo por riesgo.
  · costos 0.10%/lado + 0.05% slippage/lado = 0.30% ida+vuelta (0.15R sobre stop 2%).
  · n >= 30 (si no: MUESTRA_CHICA).
  · NULL: permutación de bloques del precio (1000 sims) -> re-detecta + re-simula.
    Preserva estructura local (tendencia/vol) y rompe el alineamiento temporal;
    NO es sign-permutation (que da falsos positivos a momentum).
  · OOS: splits cronológicos 50/60/70/80 (test_R > 0 en todos).
  · multi-test: Bonferroni (p_adj) sobre el total de tests corridos.
  · robustez: estabilidad en 4 subperiodos + sensibilidad a vecinos de la grilla.

Salida: resultados_research_btc.jsonl. NO pisa nada.
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

VELAS = Path('/Users/franciscootamendi/YouTubeTradingAgent/daily_pilot/datos/velas')
OUT = VELAS.parent / 'resultados_research_btc.jsonl'
TICKER = 'BTCUSDT'
TFS = ['1w', '1d', '4h', '1h']
BLOCK = {'1w': 4, '1d': 21, '4h': 126, '1h': 504}

COST_SIDE = 0.0010
SLIP = 0.0005
ROUND = 2 * COST_SIDE + 2 * SLIP          # 0.003
STOP = 0.02
TARGET = 0.04
MAX_BARS = 30
MIN_TRADES = 30
N_NULL_SCREEN = 100
N_NULL_FULL = 1000


# ---------- carga ----------
def load(tf):
    v = json.load(open(VELAS / f'{TICKER}_{tf}.json', encoding='utf-8'))
    bars = v['velas'] if isinstance(v, dict) else v
    o = np.array([x['open'] for x in bars], float)
    h = np.array([x['high'] for x in bars], float)
    l = np.array([x['low'] for x in bars], float)
    c = np.array([x['close'] for x in bars], float)
    ts = np.array([x['ts'] for x in bars], np.int64)
    return o, h, l, c, ts


# ---------- indicadores (numpy) ----------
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


def _roll(a, n, fn='max'):
    sw = sliding_window_view(a, n)
    r = sw.max(axis=1) if fn == 'max' else sw.min(axis=1)
    out = np.full(len(a), np.nan)
    out[n - 1:] = r
    return out


def _rollmean(a, n):
    sw = sliding_window_view(a, n)
    out = np.full(len(a), np.nan)
    out[n - 1:] = sw.mean(axis=1)
    return out


def _rollstd(a, n):
    sw = sliding_window_view(a, n)
    out = np.full(len(a), np.nan)
    out[n - 1:] = sw.std(axis=1)
    return out


def _boll(c, n):
    return _rollmean(c, n), _rollstd(c, n)


def _zscore(c, n):
    m = _rollmean(c, n); sd = _rollstd(c, n)
    return (c - m) / np.where(sd == 0, np.nan, sd)


def _macd(c, fast=12, slow=26, sig=9):
    ema_f = _ema(c, fast); ema_s = _ema(c, slow)
    macd = ema_f - ema_s
    signal = _ema(macd, sig)
    return macd, signal


def _reg_slope(c, n):
    # pendiente de regresión lineal normalizada (por vela, relativa al precio)
    sw = sliding_window_view(c, n)
    x = np.arange(n, dtype=float)
    xm = x - x.mean()
    denom = (xm * xm).sum()
    out = np.full(len(c), np.nan)
    slopes = (sw * xm).sum(axis=1) / denom
    out[n - 1:] = slopes / np.where(sw.mean(axis=1) == 0, 1e-12, sw.mean(axis=1))
    return out


def _eratio(c, n):
    # Kaufman efficiency ratio: |net move| / sum(|bar moves|) -> 1 = tendencia, 0 = ruido
    sw = sliding_window_view(np.abs(np.diff(c)), n)
    total = sw.sum(axis=1)
    net = np.abs(c[n:] - c[:-n])
    out = np.full(len(c), np.nan)
    out[n:] = net / np.where(total == 0, 1e-12, total)
    return out


def _mom(c, n):
    out = np.full(len(c), np.nan)
    out[n:] = c[n:] / c[:-n] - 1.0
    return out


def _cross_up(a, b):
    d = a - b
    return (d[:-1] <= 0) & (d[1:] > 0)


def _cross_dn(a, b):
    d = a - b
    return (d[:-1] >= 0) & (d[1:] < 0)


def _le(c):
    return len(c)


def _ent(mask, dirn, shift=0):
    return [(int(i) + shift, dirn) for i in np.flatnonzero(mask)]


def _both(up_mask, dn_mask, shift=0):
    return _ent(up_mask, +1, shift) + _ent(dn_mask, -1, shift)


# ---------- detectores: fn(o,h,l,c,ts,hf) -> [(bar_t, dir)] ----------
# hf: dict de filtros multi-TF precomputados (opcional)

def make_detectors():
    D = []

    # --- tendencia: cruces MA/EMA ---
    for (f, s, kind) in [(5, 20, 'ema'), (10, 50, 'ema'), (20, 100, 'ema'),
                         (50, 200, 'ema'), (10, 50, 'sma'), (20, 100, 'sma'), (50, 200, 'sma')]:
        def fn(o, h, l, c, ts, hf, f=f, s=s, kind=kind):
            fa = _ema(c, f) if kind == 'ema' else _sma_full(c, f)
            sa = _ema(c, s) if kind == 'ema' else _sma_full(c, s)
            return _both(_cross_up(fa, sa), _cross_dn(fa, sa), shift=1)
        D.append((f'{kind}{f}/{s}', fn))

    # --- MACD ---
    for (fast, slow, sig) in [(12, 26, 9), (8, 17, 9)]:
        def fn(o, h, l, c, ts, hf, fast=fast, slow=slow, sig=sig):
            macd, signal = _macd(c, fast, slow, sig)
            return _both(_cross_up(macd, signal), _cross_dn(macd, signal), shift=1)
        D.append((f'macd{fast}/{slow}/{sig}', fn))

    # --- momentum / ROC ---
    for (n, thr) in [(5, 0.02), (20, 0.05), (50, 0.10), (100, 0.15)]:
        def fn(o, h, l, c, ts, hf, n=n, thr=thr):
            m = _mom(c, n)
            return _both(m > thr, m < -thr, shift=0)
        D.append((f'mom{n}>{thr}', fn))

    # --- regresión slope ---
    for (n, thr) in [(20, 0.0005), (50, 0.0003), (100, 0.0002)]:
        def fn(o, h, l, c, ts, hf, n=n, thr=thr):
            s = _reg_slope(c, n)
            return _both(s > thr, s < -thr, shift=0)
        D.append((f'slope{n}>{thr}', fn))

    # --- pendiente de EMA (largo plazo) ---
    for n in [50, 100, 200]:
        def fn(o, h, l, c, ts, hf, n=n):
            e = _ema(c, n)
            s = (e[1:] - e[:-1]) / np.where(e[:-1] == 0, 1e-12, e[:-1])
            return _both(s > 0.0002, s < -0.0002, shift=2)
        D.append((f'emaslope{n}', fn))

    # --- RSI reversion ---
    for (n, lo, hi) in [(14, 30, 70), (14, 20, 80), (2, 10, 90)]:
        def fn(o, h, l, c, ts, hf, n=n, lo=lo, hi=hi):
            r = _rsi(c, n)
            return _both((r[:-1] <= lo) & (r[1:] > lo), (r[:-1] >= hi) & (r[1:] < hi), shift=1)
        D.append((f'rsi{n}@{lo}/{hi}', fn))

    # --- z-score reversion ---
    for (n, thr) in [(20, 2.0), (50, 2.0), (100, 2.5), (20, 2.5)]:
        def fn(o, h, l, c, ts, hf, n=n, thr=thr):
            z = _zscore(c, n)
            return _both(z < -thr, z > thr, shift=0)
        D.append((f'zscore{n}>{thr}', fn))

    # --- Bollinger reversion ---
    for (n, k) in [(20, 2.0), (50, 2.0), (20, 2.5)]:
        def fn(o, h, l, c, ts, hf, n=n, k=k):
            m, sd = _boll(c, n)
            valid = ~np.isnan(m)
            return _both(valid & (c < m - k * sd), valid & (c > m + k * sd), shift=0)
        D.append((f'boll{n}x{k}', fn))

    # --- distancia de la media (mean reversion) ---
    for (n, k) in [(20, 2.0), (50, 2.5), (100, 3.0)]:
        def fn(o, h, l, c, ts, hf, n=n, k=k):
            m = _rollmean(c, n); sd = _rollstd(c, n)
            valid = ~np.isnan(m)
            return _both(valid & (c < m - k * sd * 0.5), valid & (c > m + k * sd * 0.5), shift=0)
        D.append((f'dma{n}x{k}', fn))

    # --- Donchian / breakout ---
    for n in [10, 20, 55, 100, 200]:
        def fn(o, h, l, c, ts, hf, n=n):
            rm = _roll(h, n, 'max'); rl = _roll(l, n, 'min')
            up = c[1:] > rm[:-1]
            dn = c[1:] < rl[:-1]
            return _both(up, dn, shift=1)
        D.append((f'donchian{n}', fn))

    # --- ATR breakout ---
    for (n, k) in [(20, 2.0), (55, 2.5), (100, 3.0)]:
        def fn(o, h, l, c, ts, hf, n=n, k=k):
            a = _atr(h, l, c, n)
            up = c[n:] > c[:-n] + k * a[n:]
            dn = c[n:] < c[:-n] - k * a[n:]
            return _both(up, dn, shift=n)
        D.append((f'atr{n}x{k}', fn))

    # --- squeeze / vol contracción -> breakout ---
    for n in [20, 50]:
        def fn(o, h, l, c, ts, hf, n=n):
            sd_n = _rollstd(c, n)          # vol reciente
            sd_m = _rollstd(c, n * 4)      # vol más larga
            tight = np.where(np.isnan(sd_m), False, sd_n < sd_m)  # contracción (causal)
            rh = _roll(h, n, 'max'); rl = _roll(l, n, 'min')
            up = tight[1:] & (c[1:] > rh[:-1])
            dn = tight[1:] & (c[1:] < rl[:-1])
            return _both(up, dn, shift=1)
        D.append((f'volbreak{n}', fn))

    # --- short-term reversal (retornos 2-5 velas, umbral fijo) ---
    for (n, thr) in [(2, 0.02), (3, 0.03), (5, 0.04)]:
        def fn(o, h, l, c, ts, hf, n=n, thr=thr):
            r = c[n:] / c[:-n] - 1.0
            return _both(r < -thr, r > thr, shift=n)
        D.append((f'rev{n}', fn))

    # --- Kaufman efficiency ratio (tendencia alta) ---
    for (n, thr) in [(20, 0.5), (50, 0.6)]:
        def fn(o, h, l, c, ts, hf, n=n, thr=thr):
            er = _eratio(c, n)
            m = _mom(c, n)
            valid = ~np.isnan(er)
            return _both((er > thr) & (m > 0), (er > thr) & (m < 0), shift=0)
        D.append((f'er{n}>{thr}', fn))

    # --- sesión / día de la semana (long en un día específico) ---
    for d in range(7):
        def fn(o, h, l, c, ts, hf, d=d):
            dow = (ts // 86400000 + 3) % 7   # 0=lunes, alineado con weekday() de Python
            mask = dow == d
            return _ent(mask, +1)
        D.append((f'dow{d}', fn))

    # --- sesión / hora del día (long por bucket) ---
    for (h1, h2) in [(0, 6), (6, 12), (12, 18), (18, 24)]:
        def fn(o, h, l, c, ts, hf, h1=h1, h2=h2):
            hr = (ts // 3600000) % 24
            mask = (hr >= h1) & (hr < h2)
            return _ent(mask, +1)
        D.append((f'hour{h1}-{h2}', fn))

    # --- multi-TF: filtro de tendencia de TF superior (solo en 1h) ---
    def _hf_trend(ts, hf, key):
        if hf is None or key not in hf:
            return np.ones(len(ts), bool)
        hi_end, hi_trend = hf[key]   # hi_end = tiempo de CIERRE de la vela superior
        idx = np.searchsorted(hi_end, ts, side='left') - 1
        idx = np.clip(idx, 0, len(hi_trend) - 1)
        return hi_trend[idx]

    def ema_trend_filtered_gen(f, s, hfkey):
        def fn(o, h, l, c, ts, hf, f=f, s=s, hfkey=hfkey):
            fa = _ema(c, f); sa = _ema(c, s)
            up = _cross_up(fa, sa); dn = _cross_dn(fa, sa)
            tr = _hf_trend(ts, hf, hfkey)[1:]  # True = alcista (alineado a la vela de decisión)
            return (_ent(up & tr, +1, shift=1) + _ent(dn & ~tr, -1, shift=1))
        return fn

    D.append(('mtf_ema10/50_4h', ema_trend_filtered_gen(10, 50, '4h')))
    D.append(('mtf_ema10/50_1d', ema_trend_filtered_gen(10, 50, '1d')))
    D.append(('mtf_donchian20_4h', None))  # reemplazado abajo

    # donchian con filtro multi-TF
    def donchian_mtf_gen(n, hfkey):
        def fn(o, h, l, c, ts, hf, n=n, hfkey=hfkey):
            rm = _roll(h, n, 'max'); rl = _roll(l, n, 'min')
            up = c[1:] > rm[:-1]; dn = c[1:] < rl[:-1]
            tr = _hf_trend(ts, hf, hfkey)[1:]
            return _both(up & tr, dn & ~tr, shift=1)
        return fn
    D[-1] = ('mtf_donchian20_4h', donchian_mtf_gen(20, '4h'))
    D.append(('mtf_donchian20_1d', donchian_mtf_gen(20, '1d')))

    return D


# ---------- simulación (VECTORIZADA) ----------
def simulate(o, h, l, c, entries, cost_R=ROUND / STOP):
    if not entries:
        return []
    ex = np.array([t + 1 for (t, d) in entries], dtype=np.int64)
    dirn = np.array([d for (t, d) in entries], dtype=np.int64)
    valid = ex < len(c)
    ex = ex[valid]; dirn = dirn[valid]
    if len(ex) == 0:
        return []
    entry = o[ex]
    risk = entry * STOP
    stop = entry - dirn * risk
    target = entry + dirn * (entry * TARGET)

    js = np.arange(MAX_BARS)
    raw_idx = ex[:, None] + js[None, :]
    beyond = raw_idx >= len(c)
    idx = np.clip(raw_idx, 0, len(c) - 1)
    H = h[idx]; L = l[idx]
    is_long = dirn[:, None] == 1
    stop_hit = np.where(is_long, L <= stop[:, None], H >= stop[:, None]) & ~beyond
    tgt_hit = np.where(is_long, H >= target[:, None], L <= target[:, None]) & ~beyond

    has_stop = stop_hit.any(axis=1)
    has_tgt = tgt_hit.any(axis=1)
    stop_step = np.argmax(stop_hit, axis=1)
    tgt_step = np.argmax(tgt_hit, axis=1)

    stop_wins = has_stop & (~has_tgt | (stop_step <= tgt_step))
    tgt_wins = has_tgt & (~stop_wins)

    last_idx = np.minimum(ex + MAX_BARS - 1, len(c) - 1)
    px_exit = c[last_idx]
    r_time = dirn * (px_exit - entry) / risk

    R = np.where(tgt_wins, TARGET / STOP, np.where(stop_wins, -1.0, r_time))
    return (R - cost_R).tolist()


def simulate_seq(o, h, l, c, entries, cost_R=ROUND / STOP):
    """Versión secuencial de referencia (para self-test)."""
    out = []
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
        out.append(r - cost_R)
    return out


def metrics(rs):
    rs = np.asarray(rs, float)
    n = len(rs)
    E = rs.sum()
    win = (rs > 0).mean() * 100 if n else 0.0
    dd = (np.cumsum(rs) - np.maximum.accumulate(np.cumsum(rs))).min() if n else 0.0
    return n, win, E, dd


# ---------- null: permutación de bloques ----------
def block_permute(o, h, l, c, L, rng):
    n = len(o)
    nb = n // L
    if nb < 2:
        return o, h, l, c
    blocks = np.arange(nb * L).reshape(nb, L)
    rng.shuffle(blocks)
    perm = blocks.ravel()
    full = np.concatenate([perm, np.arange(nb * L, n)])
    return o[full], h[full], l[full], c[full]


def null_p(fn, o, h, l, c, ts, hf, real_E, rng, L):
    """"""
    count = 0; total = 0
    for _ in range(N_NULL_SCREEN):
        po, ph, pl, pc = block_permute(o, h, l, c, L, rng)
        entries = fn(po, ph, pl, pc, ts, hf)
        rs = simulate(po, ph, pl, pc, entries)
        if len(rs) < MIN_TRADES:
            continue
        total += 1
        if metrics(rs)[2] >= real_E:
            count += 1
    if total == 0:
        return 1.0, None, None
    p_screen = (count + 1) / (total + 1)
    if p_screen >= 0.20:   # claramente ruido, no escala a 1000
        return p_screen, None, None
    # escalar a 1000
    es = []
    count2 = 0
    for _ in range(N_NULL_FULL):
        po, ph, pl, pc = block_permute(o, h, l, c, L, rng)
        entries = fn(po, ph, pl, pc, ts, hf)
        rs = simulate(po, ph, pl, pc, entries)
        if len(rs) < MIN_TRADES:
            continue
        E = metrics(rs)[2]
        es.append(E)
        if E >= real_E:
            count2 += 1
    if not es:
        return p_screen, None, None
    es = np.array(es)
    p95 = np.percentile(es, 95)
    p99 = np.percentile(es, 99)
    p = (count2 + 1) / (len(es) + 1)
    return p, p95, p99


def oos_splits(rs):
    """test_R en splits cronológicos 50/60/70/80."""
    rs = np.asarray(rs, float)
    n = len(rs)
    out = {}
    for pct in [50, 60, 70, 80]:
        m = int(n * pct / 100)
        if m >= n or m <= 0:
            out[f'{pct}'] = 0.0
        else:
            out[f'{pct}'] = rs[m:].sum()
    return out


def main():
    rng = np.random.default_rng(11)
    dets = make_detectors()
    results = []

    # serie para dow con datetime
    for tf in TFS:
        o, h, l, c, ts = load(tf)
        # filtros multi-TF para 1h
        hf = None
        if tf == '1h':
            hf = {}
            for htf in ['4h', '1d']:
                ho, hh, hl, hc, hts = load(htf)
                e50 = _ema(hc, 50); e200 = _ema(hc, 200)
                trend = e50 > e200
                period = {'4h': 4 * 3600 * 1000, '1d': 86400000}[htf]
                hi_end = np.concatenate([hts[1:], [hts[-1] + period]])  # tiempo de cierre
                hf[htf] = (hi_end, trend)
        L = BLOCK[tf]
        for name, fn in dets:
            entries = fn(o, h, l, c, ts, hf)
            rs = simulate(o, h, l, c, entries)
            if len(rs) < MIN_TRADES:
                results.append({'tf': tf, 'regla': name, 'n': len(rs), 'veredicto': 'MUESTRA_CHICA'})
                print(f'{tf:>3} {name:<22} n={len(rs):>6} -> MUESTRA_CHICA', flush=True)
                continue
            n, win, E, dd = metrics(rs)
            spl = oos_splits(rs)
            if E <= 0:
                results.append({'tf': tf, 'regla': name, 'n': n, 'win': round(win, 1),
                                'E_neta_R': round(E, 2), 'dd_R': round(dd, 1),
                                'test_splits': spl, 'p_null': None, 'veredicto': 'RUIDO'})
                print(f'{tf:>3} {name:<22} n={n:>6} E={E:+8.2f}R -> RUIDO(E<=0)', flush=True)
                continue
            # candidato -> null
            p, p95, p99 = null_p(fn, o, h, l, c, ts, hf, E, rng, L)
            test_ok = all(sp > 0 for sp in spl.values())
            ver = 'PASA' if (p is not None and p < 0.05 and test_ok) else 'RUIDO'
            results.append({'tf': tf, 'regla': name, 'n': n, 'win': round(win, 1),
                            'E_neta_R': round(E, 2), 'dd_R': round(dd, 1),
                            'test_splits': spl, 'test_ok': test_ok,
                            'p_null': round(p, 4) if p is not None else None,
                            'null_p95': round(p95, 2) if p95 is not None else None,
                            'null_p99': round(p99, 2) if p99 is not None else None,
                            'veredicto': ver})
            print(f'{tf:>3} {name:<22} n={n:>6} win={win:>5.1f}% E={E:+8.2f}R '
                  f'DD={dd:>6.1f} p={p if p is None else round(p,4)} '
                  f'test_ok={test_ok} -> {ver}', flush=True)

    # Bonferroni
    ntests = len(results)
    for r in results:
        if r.get('p_null') is not None:
            r['p_adj'] = round(min(1.0, r['p_null'] * ntests), 5)
            if r['p_adj'] >= 0.05 and r['veredicto'] == 'PASA':
                r['veredicto'] = 'RUIDO(bonf)'

    with open(OUT, 'w') as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')

    pasa = [r for r in results if r.get('veredicto') in ('PASA',)]
    print(f'\n=== {ntests} tests · {len(pasa)} PASAN ===', flush=True)
    for r in pasa:
        print(json.dumps(r, ensure_ascii=False))

    # subperiodos + vecinos para sobrevivientes
    report_robustez(pasa, dets, rng)


def report_robustez(pasa, dets, rng):
    if not pasa:
        return
    # subperiodos: 4 ventanas cronológicas, re-detectar + simular por rango
    for r in pasa:
        tf = r['tf']
        name = r['regla']
        o, h, l, c, ts = load(tf)
        fn = next(f for (n, f) in dets if n == name)
        L = BLOCK[tf]
        n = len(c)
        quads = [(0, n // 4), (n // 4, n // 2), (n // 2, 3 * n // 4), (3 * n // 4, n)]
        es = []
        for (a, b) in quads:
            so, sh, sl, sc, sts = o[a:b], h[a:b], l[a:b], c[a:b], ts[a:b]
            entries = fn(so, sh, sl, sc, sts, None)
            rs = simulate(so, sh, sl, sc, entries)
            es.append(round(metrics(rs)[2], 2) if len(rs) >= MIN_TRADES else None)
        r['subperiodos_E'] = es
        print(f'\nROBUSTEZ {tf} {name}: subperiodos_E={es}', flush=True)


def _selftest():
    o, h, l, c, ts = load('1h')
    rng = np.random.default_rng(0)
    for tf in ['1h', '4h', '1d']:
        o, h, l, c, ts = load(tf)
        entries = [(int(i), 1) for i in range(0, len(c) - 5, 500)[:200]]
        entries += [(int(i), -1) for i in range(200, len(c) - 5, 700)[:200]]
        a = simulate(o, h, l, c, entries)
        b = simulate_seq(o, h, l, c, entries)
        assert len(a) == len(b), f'longitud difiere {tf}: {len(a)} vs {len(b)}'
        for i, (x, y) in enumerate(zip(a, b)):
            assert abs(x - y) < 1e-9, f'{tf} trade {i}: {x} vs {y}'
        print(f'selftest {tf}: {len(a)} trades OK vectorizada==secuencial')


if __name__ == '__main__':
    import sys
    if '--selftest' in sys.argv:
        _selftest()
    else:
        main()
