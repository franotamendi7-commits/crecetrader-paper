#!/usr/bin/env python3
"""SCALE-IN Fibo CORREGIDO — filtro por R_entrada (riesgo-recompensa de entrada),
no por R realizado. Mismo null de sign-permutacion 20 seeds. NO look-ahead.

Corrige el bug de test_robusto.py:52 (filtraba o['R'] >= 0.04, es decir el
resultado de la operacion, descartando perdedores -> win 100% falso).
Escribe a resultados_scalein_corregido.jsonl (no pisa el original).
"""
from __future__ import annotations
import datetime, json, math, random, statistics, sys
from pathlib import Path

BASE = Path('/Users/franciscootamendi/YouTubeTradingAgent')
sys.path.insert(0, str(BASE / 'daily_pilot' / 'scripts'))
import scalein_fibo as S

V = S.V
OUT = BASE / 'daily_pilot' / 'datos' / 'resultados_scalein_corregido.jsonl'
S.RIESGO_TOTAL = 0.02
CFG = dict(look=24, max_rango=0.12, stop_pct=0.03, target=1.25, swing_n=5, max_bars=72)
SEEDS = 20
MIN_R = 0.04


def sint(v, seed):
    c = [x['close'] for x in v]
    rets = [math.log(c[i] / c[i - 1]) for i in range(1, len(c))]
    sg = [1 if r >= 0 else -1 for r in rets]
    mg = [abs(r) for r in rets]
    rh = [x['high'] / x['close'] for x in v]
    rl = [x['low'] / x['close'] for x in v]
    rng = random.Random(seed)
    s2 = sg[:]; rng.shuffle(s2)
    cl = [c[0]]
    for s, m in zip(s2, mg):
        cl.append(cl[-1] * math.exp(s * m))
    return [{'ts': x['ts'], 'open': cl[i], 'high': cl[i] * rh[i],
             'low': cl[i] * rl[i], 'close': cl[i], 'volumen': 0}
            for i, x in enumerate(v)]


def ops_reales(vel1, vel4):
    """Operaciones con el filtro CORRECTO: R_entrada >= MIN_R (pre-trade)."""
    return [o for o in S.detectar(vel1, vel4, CFG) if o.get('R_entrada', 0) >= MIN_R]


def probar(par):
    a, b = V / f'{par}_1h.json', V / f'{par}_4h.json'
    if not a.exists() or not b.exists():
        return None
    v1 = json.loads(a.read_text())['velas']
    v4 = json.loads(b.read_text())['velas']
    ops = ops_reales(v1, v4)
    if not ops:
        return {'par': par, 'n': 0, 'veredicto': 'SIN_SEÑALES'}
    real = sum(o['pnl'] for o in ops)
    eq = peak = dd = 0.0
    for o in ops:
        eq += o['pnl']; peak = max(peak, eq); dd = min(dd, eq - peak)
    sims = []
    for sd in range(SEEDS):
        s1, s4 = sint(v1, 7000 + sd), sint(v4, 7000 + sd)
        sims.append(sum(o['pnl'] for o in ops_reales(s1, s4)))
    p = (sum(1 for s in sims if s >= real) + 1) / (SEEDS + 1)
    k = int(len(ops) * 0.6)
    tr = sum(o['pnl'] for o in ops[:k])
    te = sum(o['pnl'] for o in ops[k:])
    ini = datetime.datetime.utcfromtimestamp(ops[0]['ts'] / 1000).strftime('%Y-%m')
    fin = datetime.datetime.utcfromtimestamp(ops[-1]['ts'] / 1000).strftime('%Y-%m')
    win = 100 * sum(1 for o in ops if o['pnl'] > 0) / len(ops)
    perdedoras = sum(1 for o in ops if o['pnl'] <= 0)
    ok = p < 0.05 and te > 0
    return {'par': par, 'n': len(ops), 'win': round(win, 1),
            'perdedoras': perdedoras,
            'real': round(real, 2), 'dd': round(dd, 2),
            'null_media': round(statistics.mean(sims), 2),
            'null_max': round(max(sims), 2), 'p': round(p, 4),
            'train': round(tr, 2), 'test': round(te, 2),
            'desde': ini, 'hasta': fin, 'seeds': SEEDS,
            'veredicto': 'VALIDAR' if ok else 'DESCARTAR'}


def main():
    pares = sys.argv[1:] if len(sys.argv) > 1 else sorted(
        p.stem.replace('_1h', '') for p in V.glob('*_1h.json')
        if (V / (p.stem.replace('_1h', '_4h') + '.json')).exists()
        and p.stem.replace('_1h', '').endswith('USDT'))
    OUT.write_text('')  # reset el archivo corregido
    for par in pares:
        r = probar(par)
        if not r:
            continue
        with OUT.open('a') as f:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
        print(f"{par:10} n={r.get('n',0):>3} win={r.get('win',0):>5}% "
              f"perd={r.get('perdedoras',0):>3} real=${r.get('real',0):>9} "
              f"DD=${r.get('dd',0):>8} p={r.get('p',1):.3f} "
              f"null_max=${r.get('null_max',0):>8} -> {r['veredicto']}", flush=True)


if __name__ == '__main__':
    main()
