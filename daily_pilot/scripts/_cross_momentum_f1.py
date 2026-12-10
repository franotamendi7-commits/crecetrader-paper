import json, glob, os
import numpy as np
from datetime import datetime, timezone

VELAS = os.path.expanduser('~/YouTubeTradingAgent/daily_pilot/datos/velas')
COST_RT = 0.003          # 0.30% round-trip (0.10%/lado comisión + 0.05%/lado slippage)
TOP_K = 10


def load(path):
    d = json.load(open(path)); v = d['velas'] if isinstance(d, dict) else d
    ts = np.array([x['ts'] for x in v], np.int64); c = np.array([x['close'] for x in v], float)
    o = np.argsort(ts)
    return ts[o], c[o]


# ---- construir matriz de closes mensuales alineada ----
files = sorted(glob.glob(f'{VELAS}/*USDT_1d.json'))
names = []
month_close = {}   # (y,m) -> {par: close}
for f in files:
    par = os.path.basename(f).replace('_1d.json', '')
    if par == 'SUSDT':
        continue
    ts, c = load(f)
    names.append(par)
    for t, cc in zip(ts, c):
        d = datetime.fromtimestamp(t / 1000, tz=timezone.utc)
        month_close.setdefault((d.year, d.month), {})[par] = cc

# ordenar meses
months = sorted(month_close.keys())
M = len(months)
print(f'activos: {len(names)} · meses totales: {M} ({months[0]} -> {months[-1]})')

# matriz de closes C[asset, m] (NaN si falta)
idx = {p: i for i, p in enumerate(names)}
A = len(names)
C = np.full((A, M), np.nan)
for mi, (y, m) in enumerate(months):
    for par, cc in month_close[(y, m)].items():
        C[idx[par], mi] = cc


def momentum_alpha(C, months, names, top_k=TOP_K, lookback=12, cost=COST_RT, rng=None):
    """Retorna lista de alpha mensual (top_k EW vs EW bench, neto de cost) + stats."""
    A, M = C.shape
    alphas = []
    for m in range(lookback + 1, M - 1):
        mom = C[:, m] / C[:, m - lookback - 1] - 1.0   # retorno [m-lookback-1, m] => 12-1 (excluye último mes)
        valid = ~np.isnan(mom) & ~np.isnan(C[:, m + 1]) & ~np.isnan(C[:, m])
        if valid.sum() < max(top_k + 1, 10):
            continue
        rank = np.argsort(-np.where(valid, mom, -np.inf))
        top = rank[:top_k]
        rets = C[top, m + 1] / C[top, m] - 1.0
        port_ret = np.nanmean(rets)
        ew = np.nanmean(C[valid, m + 1] / C[valid, m] - 1.0)
        # turnover: cuántos del top actual no estaban en el top del mes anterior (aprox: costo fijo por rebalanceo)
        alphas.append(port_ret - ew - cost * 0.6)   # apox. costo de turnover (fracción renovada)
    return np.array(alphas)


def circular_shift_matrices(C, rng):
    """Circular-shift independiente por activo de la secuencia de retornos (preserva NaN mask)."""
    A, M = C.shape
    R = np.full((A, M), np.nan)
    for a in range(A):
        valid = ~np.isnan(C[a])
        seq = C[a][valid]
        if len(seq) < 2:
            R[a] = C[a]; continue
        k = rng.integers(0, len(seq))
        shifted = np.roll(seq, k)
        R[a][valid] = shifted
    # reconstruir niveles de precios acumulando retornos sobre el cierre base de cada activo
    # (mejor: shift de PRECIOS directamente para preservar niveles)
    return R


def circular_shift_prices(C, rng):
    """Shift circular de la serie de PRECIOS (close) de cada activo, preservando máscara NaN."""
    A, M = C.shape
    Cs = np.full((A, M), np.nan)
    for a in range(A):
        valid = ~np.isnan(C[a])
        seq = C[a][valid]
        if len(seq) < 2:
            Cs[a] = C[a]; continue
        k = rng.integers(0, len(seq))
        Cs[a][valid] = np.roll(seq, k)
    return Cs


rng = np.random.default_rng(12345)

# REAL
real_alphas = momentum_alpha(C, months, names)
print(f'\n[REAL] alpha mensual top10 vs EW (12-1): n_months={len(real_alphas)}')
print(f'  media alpha = {np.mean(real_alphas)*100:+.3f}%/mes   mediana={np.median(real_alphas)*100:+.3f}%')
print(f'  EW promedio = {np.mean([np.nanmean(C[~np.isnan(C[:,m]),m+1]/C[~np.isnan(C[:,m]),m]-1) for m in range(13,M-1)])*100:+.3f}%/mes (ref)')

# NULL: circular shift de precios por activo (B sims)
B = 500
null_alpha = []
for b in range(B):
    Cs = circular_shift_prices(C, rng)
    null_alpha.append(np.mean(momentum_alpha(Cs, months, names, rng=rng)))
null_alpha = np.array(null_alpha)
real_mean = np.mean(real_alphas)
p = (np.sum(null_alpha >= real_mean) + 1) / (B + 1)
print(f'\n[NULL circular-shift precios] B={B}')
print(f'  real_alpha={real_mean*100:+.3f}%/mes')
print(f'  null: med={np.median(null_alpha)*100:+.3f}%  p5={np.percentile(null_alpha,5)*100:+.3f}%  p95={np.percentile(null_alpha,95)*100:+.3f}%')
print(f'  P(null >= real) = {p:.4f}')
print(f'  >> ¿null centrado en ~0 (o ~-costo)? med={np.median(null_alpha)*100:+.3f}%/mes')

# CONTROLES
# (a) i.i.d.: cada activo -> random walk lognormal iid (log-retornos)
def make_iid(C, rng):
    A, M = C.shape
    valids = [~np.isnan(C[a]) for a in range(A)]
    Ci = np.full((A, M), np.nan)
    for a in range(A):
        valid = valids[a]
        nv = int(valid.sum())
        logr = rng.normal(0, 0.15, M)          # vol mensual ~15%
        closes = np.exp(np.cumsum(logr))
        closes = closes * (np.nanmean(C[a][valid]) / np.mean(closes))  # reescalar nivel
        Ci[a][valid] = closes[valid]
    return Ci

p_iid = []
for rep in range(30):
    Ci = make_iid(C, rng)
    ra = np.mean(momentum_alpha(Ci, months, names))
    null_i = [np.mean(momentum_alpha(circular_shift_prices(Ci, rng), months, names)) for _ in range(200)]
    null_i = np.array(null_i)
    p_iid.append((np.sum(null_i >= ra) + 1) / 201)
p_iid = np.array(p_iid)
print(f'\n[CONTROL i.i.d.] p real vs null en 30 repeticiones: med={np.median(p_iid):.3f} p5={np.percentile(p_iid,5):.3f} p95={np.percentile(p_iid,95):.3f}')
print(f'  (un null bien calibrado debería dar p ~ Uniform(0,1), mediana ~0.5; hoy es {np.median(p_iid):.3f})')

# (b) momentum inyectado: retorno siguiente ligado al retorno 12m pasado
def make_mom(C, rng, strength=0.4):
    A, M = C.shape
    valids = [~np.isnan(C[a]) for a in range(A)]
    Ci = np.full((A, M), np.nan)
    for a in range(A):
        valid = valids[a]
        logr = rng.normal(0, 0.15, M)
        for m in range(13, M):
            past = np.prod(1 + logr[m - 13:m]) - 1.0      # retorno 12m pasado
            logr[m] = logr[m] + strength * past            # inyecta continuacion de momentum
        closes = np.exp(np.cumsum(logr))
        closes = closes * (np.nanmean(C[a][valid]) / np.mean(closes))
        Ci[a][valid] = closes[valid]
    return Ci

Ci = make_mom(C, rng)
ra_mom = np.mean(momentum_alpha(Ci, months, names))
null_mom = [np.mean(momentum_alpha(circular_shift_prices(Ci, rng), months, names)) for _ in range(200)]
null_mom = np.array(null_mom)
p_mom = (np.sum(null_mom >= ra_mom) + 1) / 201
print(f'\n[CONTROL momentum inyectado] real_alpha={ra_mom*100:+.3f}%/mes, null med={np.median(null_mom)*100:+.3f}%, P={p_mom:.4f}')
print(f'  (un null correcto DEBERÍA dar P bajo, detectar el momentum inyectado)')