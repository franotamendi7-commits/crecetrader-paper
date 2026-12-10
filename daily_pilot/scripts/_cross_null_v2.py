import json, glob, os
import numpy as np
from datetime import datetime, timezone

VELAS = os.path.expanduser('~/YouTubeTradingAgent/daily_pilot/datos/velas')
COST_RT = 0.003          # 0.30% round-trip
TOP_K = 10
LOOKBACK = 12


def load(path):
    d = json.load(open(path)); v = d['velas'] if isinstance(d, dict) else d
    ts = np.array([x['ts'] for x in v], np.int64); c = np.array([x['close'] for x in v], float)
    o = np.argsort(ts)
    return ts[o], c[o]


# --- matriz de closes mensuales ---
files = sorted(glob.glob(f'{VELAS}/*USDT_1d.json'))
names, month_close = [], {}
for f in files:
    par = os.path.basename(f).replace('_1d.json', '')
    if par == 'SUSDT':
        continue
    ts, c = load(f); names.append(par)
    for t, cc in zip(ts, c):
        d = datetime.fromtimestamp(t / 1000, tz=timezone.utc)
        month_close.setdefault((d.year, d.month), {})[par] = cc
months = sorted(month_close.keys())
M = len(months)
idx = {p: i for i, p in enumerate(names)}
A = len(names)
C = np.full((A, M), np.nan)
for mi, (y, m) in enumerate(months):
    for par, cc in month_close[(y, m)].items():
        C[idx[par], mi] = cc

print(f'activos={A} (excl SUSDT/SUSD-stub) · meses={M} ({months[0]} -> {months[-1]})')


def momentum_alpha(C_, top_k=TOP_K, lookback=LOOKBACK, cost=COST_RT, shuffle_mom=False, rng=None):
    """Alpha top_k vs EW, neto de costos de turnover. shuffle_mom=True => null por permutacion de etiquetas."""
    AA, MM = C_.shape
    prev_top = None
    alphas, usable = [], 0
    for m in range(lookback + 1, MM):
        if m - 1 - lookback < 0:
            continue
        mom = C_[:, m - 1] / C_[:, m - 1 - lookback] - 1.0   # 12-1 (excluye el mes m)
        valid = ~np.isnan(mom) & ~np.isnan(C_[:, m - 1]) & ~np.isnan(C_[:, m])
        nav = int(valid.sum())
        if nav < max(top_k + 1, 10):
            continue
        usable += 1
        momv = mom[valid].copy()
        if shuffle_mom and rng is not None:
            rng.shuffle(momv)                       # rompe el vinculo momentum->activo
        order = np.argsort(-momv)                    # indices relativos a "valid"
        top = np.flatnonzero(valid)[order[:top_k]]
        rets = C_[top, m] / C_[top, m - 1] - 1.0
        port = np.nanmean(rets)
        ew = np.nanmean(C_[valid, m] / C_[valid, m - 1] - 1.0)
        top_set = set(top.tolist())
        turnover = (len(top_set ^ prev_top) / (2 * top_k)) if prev_top is not None else 1.0
        prev_top = top_set
        alphas.append(port - ew - cost * turnover)
    return np.array(alphas), usable


real, n_use = momentum_alpha(C)
real_mean = np.mean(real)
print(f'\n[REAL] alpha top10 vs EW (12-1): n_rebalanceos={n_use} · media={real_mean*100:+.3f}%/mes '
      f'mediana={np.median(real)*100:+.3f}% · EW mes promedio={np.nanmean(C)/1e9:.2f} (ignorar)')


# ============ NULL 1 (PRIMARIA): permutación de etiquetas ============
def null_label(B, rng):
    out = [np.mean(momentum_alpha(C, shuffle_mom=True, rng=rng)[0]) for _ in range(B)]
    return np.array(out)

rng = np.random.default_rng(12345)
B = 1000
nl = null_label(B, rng)
import time; t0 = time.time()
p1 = (np.sum(nl >= real_mean) + 1) / (B + 1)
print(f'\n[NULL LABEL-PERMUTACIÓN] B={B}')
print(f'  real={real_mean*100:+.3f}%/mes')
print(f'  null: med={np.median(nl)*100:+.3f}%  p5={np.percentile(nl,5)*100:+.3f}%  p95={np.percentile(nl,95)*100:+.3f}%')
print(f'  P(null>=real)={p1:.4f}')
print(f'  >> CHECK (a) centrado ~−costo: med={np.median(nl)*100:+.3f}%/mes (objetivo 0 a -0.1%)')


# ============ NULL 2 (ROBUSTEZ): panel block bootstrap ============
def panel_block_bootstrap(C_, block, rng):
    """Resamplea columnas (meses) en bloques, MISMOS indices para todos los activos."""
    AA, MM = C_.shape
    nb = max(1, MM // block)
    # sample nb blocks with replacement, concatenate to length ~ MM
    starts = rng.integers(0, max(1, MM - block + 1), size=MM // block + 2)
    cols = []
    for s in starts:
        cols.extend(range(s, min(s + block, MM)))
        if len(cols) >= MM:
            break
    cols = np.array(cols[:MM])
    return C_[:, cols]

rng2 = np.random.default_rng(99)
B2 = 500
nb_res = [np.mean(momentum_alpha(panel_block_bootstrap(C, 6, rng2))[0]) for _ in range(B2)]
nb_res = np.array(nb_res)
p2 = (np.sum(nb_res >= real_mean) + 1) / (B2 + 1)
print(f'\n[NULL PANEL BLOCK-BOOTSTRAP] B={B2}')
print(f'  null: med={np.median(nb_res)*100:+.3f}%  p5={np.percentile(nb_res,5)*100:+.3f}%  p95={np.percentile(nb_res,95)*100:+.3f}%')
print(f'  P(null>=real)={p2:.4f}')


# ============ CHECK (c): i.i.d. => p uniforme ============
def make_iid(C_, rng):
    AA, MM = C_.shape
    Ci = np.full((AA, MM), np.nan)
    for a in range(AA):
        valid = ~np.isnan(C_[a])
        logr = rng.normal(0, 0.15, MM)
        closes = np.exp(np.cumsum(logr))
        Ci[a][valid] = closes[valid] * (np.nanmean(C_[a][valid]) / np.nanmean(closes[valid]))
    return Ci

rng3 = np.random.default_rng(7)
p_iid = []
for rep in range(40):
    Ci = make_iid(C, rng3)
    ra = np.mean(momentum_alpha(Ci)[0])
    nl_i = [np.mean(momentum_alpha(Ci, shuffle_mom=True, rng=rng3)[0]) for _ in range(100)]
    nl_i = np.array(nl_i)
    p_iid.append((np.sum(nl_i >= ra) + 1) / 101)
p_iid = np.array(p_iid)
print(f'\n[CHECK (c) i.i.d.] 40 reps, p bajo null-label: med={np.median(p_iid):.3f} '
      f'p5={np.percentile(p_iid,5):.3f} p95={np.percentile(p_iid,95):.3f}')
print(f'  FP rate (p<0.05): {(p_iid<0.05).mean()*100:.1f}%   (objetivo med~0.5, FP~5%)')


# ============ CHECK (b): momentum inyectado => detectado ============
def make_mom(C_, rng, strength=0.25):
    AA, MM = C_.shape
    Ci = np.full((AA, MM), np.nan)
    for a in range(AA):
        valid = ~np.isnan(C_[a])
        logr = rng.normal(0, 0.15, MM)
        for m in range(13, MM):
            past = np.exp(np.sum(logr[m - 13:m - 1])) - 1.0     # retorno 12m pasado (bounded-ish)
            logr[m] = logr[m] + strength * np.clip(past, -1.0, 1.0)
        closes = np.exp(np.cumsum(logr))
        Ci[a][valid] = closes[valid] * (np.nanmean(C_[a][valid]) / np.nanmean(closes[valid]))
    return Ci

rng4 = np.random.default_rng(42)
Ci = make_mom(C, rng4)
ra_mom = np.mean(momentum_alpha(Ci)[0])
nl_mom = [np.mean(momentum_alpha(Ci, shuffle_mom=True, rng=rng4)[0]) for _ in range(200)]
nl_mom = np.array(nl_mom)
p_mom = (np.sum(nl_mom >= ra_mom) + 1) / 201
print(f'\n[CHECK (b) momentum inyectado] real={ra_mom*100:+.3f}%/mes vs null med={np.median(nl_mom)*100:+.3f}% '
      f'-> P={p_mom:.4f}  (objetivo P<0.05 = detectado)')