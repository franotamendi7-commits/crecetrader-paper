import json, glob, os
import numpy as np
from datetime import datetime, timezone

VELAS = os.path.expanduser('~/YouTubeTradingAgent/daily_pilot/datos/velas')
COST_RT = 0.003       # 0.30% round-trip
TOP_K = 10
LOOKBACK = 12         # 12-1: 12 meses terminando el mes anterior


def load(path):
    d = json.load(open(path)); v = d['velas'] if isinstance(d, dict) else d
    ts = np.array([x['ts'] for x in v], np.int64); c = np.array([x['close'] for x in v], float)
    o = np.argsort(ts)
    return ts[o], c[o]


def build_C():
    files = sorted(glob.glob(f'{VELAS}/*USDT_1d.json'))
    names = []
    mc = {}
    for f in files:
        par = os.path.basename(f).replace('_1d.json', '')
        if par == 'SUSDT':
            continue
        ts, c = load(f)
        names.append(par)
        for t, cc in zip(ts, c):
            dt = datetime.fromtimestamp(t / 1000, tz=timezone.utc)
            mc.setdefault((dt.year, dt.month), {})[par] = cc
    months = sorted(mc.keys())
    idx = {p: i for i, p in enumerate(names)}
    A = len(names); M = len(months)
    C = np.full((A, M), np.nan)
    for mi, (y, m) in enumerate(months):
        for par, cc in mc[(y, m)].items():
            C[idx[par], mi] = cc
    return C, months, names


def alpha_from_picks(C, pick_fn, cost=COST_RT):
    """pick_fn(m, mom, valid) -> array de índices de activos (top-k). Devuelve lista de alpha."""
    A, M = C.shape
    out = []
    for m in range(LOOKBACK + 2, M - 1):
        mom = C[:, m - 1] / C[:, m - LOOKBACK - 1] - 1.0     # 12-1
        valid = ~np.isnan(mom) & ~np.isnan(C[:, m]) & ~np.isnan(C[:, m + 1])
        if valid.sum() < TOP_K + 1:
            continue
        top = pick_fn(m, mom, valid)
        rets = C[top, m + 1] / C[top, m] - 1.0
        ew = np.nanmean(C[valid, m + 1] / C[valid, m] - 1.0)
        out.append(np.nanmean(rets) - ew)
    return np.array(out)


def pick_by_rank(m, mom, valid):
    return np.argsort(-np.where(valid, mom, -np.inf))[:TOP_K]


def pick_random(m, mom, valid, rng):
    cand = np.flatnonzero(valid)
    return rng.choice(cand, size=TOP_K, replace=False)


def make_iid(C, rng):
    A, M = C.shape
    valids = [np.flatnonzero(~np.isnan(C[a])) for a in range(A)]
    Ci = np.full((A, M), np.nan)
    for a in range(A):
        logr = rng.normal(0, 0.15, M)
        closes = np.exp(np.cumsum(logr))
        closes = closes * (np.nanmean(C[a][valids[a]]) / np.mean(closes))
        Ci[a][valids[a]] = closes[valids[a]]
    return Ci


def make_mom(C, rng, strength=0.15):
    """Inyecta continuacion de momentum: retorno del mes m ligado al retorno 12m pasado (acotado)."""
    A, M = C.shape
    valids = [np.flatnonzero(~np.isnan(C[a])) for a in range(A)]
    Ci = np.full((A, M), np.nan)
    for a in range(A):
        logr = rng.normal(0, 0.15, M)
        logr2 = logr.copy()
        for m in range(LOOKBACK + 2, M):
            # retorno simple 12m pasado (acotado, sin feedback divergente)
            past = np.exp(np.sum(logr2[m - LOOKBACK - 1:m])) - 1.0
            past = np.clip(past, -0.5, 0.5)
            logr2[m] = logr2[m] + strength * past
        closes = np.exp(np.cumsum(logr2))
        closes = closes * (np.nanmean(C[a][valids[a]]) / np.mean(closes))
        Ci[a][valids[a]] = closes[valids[a]]
    return Ci


def panel_block_bootstrap(C, rng, block=6):
    """Reordenamos los MESES por bloques (mismos índices para todos los activos) -> preserva correlación transversal."""
    A, M = C.shape
    nblocks = M // block
    order = np.arange(nblocks * block).reshape(nblocks, block)
    perm_blocks = rng.permutation(nblocks)
    new_order = order[perm_blocks].ravel()
    rest = np.arange(nblocks * block, M)
    full = np.concatenate([new_order, rng.permutation(rest) if len(rest) else np.array([], int)])
    return C[:, full]


rng = np.random.default_rng(20261210)
C, months, names = build_C()
A, M = C.shape
print(f'activos={A} · meses={M} ({months[0]} -> {months[-1]})')

# REAL
real = alpha_from_picks(C, pick_by_rank)
print(f'\n[REAL 12-1 top{TOP_K} vs EW] meses tradeables={len(real)}  alpha media={np.mean(real)*100:+.3f}%/mes  mediana={np.median(real)*100:+.3f}%')

# NULL PRIMARIO: permutación de etiquetas por mes
B = 1000
null = []
for b in range(B):
    def pick_r(m, mom, valid, rng=rng):
        return pick_random(m, mom, valid, rng)
    null.append(np.mean(alpha_from_picks(C, pick_r)))
null = np.array(null)
p = (np.sum(null >= np.mean(real)) + 1) / (B + 1)
print(f'\n[NULL label-perm] B={B}')
print(f'  real={np.mean(real)*100:+.3f}%/mes')
print(f'  null: med={np.median(null)*100:+.3f}%  p5={np.percentile(null,5)*100:+.3f}%  p95={np.percentile(null,95)*100:+.3f}%')
print(f'  P(null>=real)={p:.4f}')
print(f'  >> CHECK (a) centrado ~0/-costo: med={np.median(null)*100:+.3f}%/mes {"OK" if abs(np.median(null))<0.003 else "DESVIADO"}')

# NULL ROBUSTEZ: panel block bootstrap
null_bb = []
for b in range(150):
    Cb = panel_block_bootstrap(C, rng)
    null_bb.append(np.mean(alpha_from_picks(Cb, pick_by_rank)))
null_bb = np.array(null_bb)
print(f'\n[NULL panel block-bootstrap] B=150: med={np.median(null_bb)*100:+.3f}%  p95={np.percentile(null_bb,95)*100:+.3f}%')
print(f'  P(null>=real)={ (np.sum(null_bb>=np.mean(real))+1)/151 :.4f}')

# CHECK (c) i.i.d.
p_iid = []
for rep in range(40):
    Ci = make_iid(C, rng)
    ra = np.mean(alpha_from_picks(Ci, pick_by_rank))
    ni = []
    for b in range(200):
        def pick_r2(m, mom, valid, rng=rng):
            return pick_random(m, mom, valid, rng)
        ni.append(np.mean(alpha_from_picks(Ci, pick_r2)))
    ni = np.array(ni)
    p_iid.append((np.sum(ni >= ra) + 1) / 201)
p_iid = np.array(p_iid)
print(f'\n[CHECK (c) i.i.d.] p en 40 reps: med={np.median(p_iid):.3f} (esperado ~0.5)  p5={np.percentile(p_iid,5):.3f} p95={np.percentile(p_iid,95):.3f}')
print(f'  FP rate (p<0.05): {np.mean(p_iid<0.05)*100:.1f}% (esperado ~5%)')

# CHECK (b) momentum inyectado
Ci = make_mom(C, rng, strength=0.15)
ra_m = np.mean(alpha_from_picks(Ci, pick_by_rank))
ni = []
for b in range(500):
    def pick_r3(m, mom, valid, rng=rng):
        return pick_random(m, mom, valid, rng)
    ni.append(np.mean(alpha_from_picks(Ci, pick_r3)))
ni = np.array(ni)
p_m = (np.sum(ni >= ra_m) + 1) / 501
print(f'\n[CHECK (b) momentum inyectado] real={ra_m*100:+.3f}%/mes  null med={np.median(ni)*100:+.3f}%  P={p_m:.4f}')
print(f'  {"DETECTADO (P<0.05) OK" if p_m<0.05 else "NO detectado (revisar generador)"}')