#!/usr/bin/env python3
"""BOS contra null circular (preserva tendencias) — chequeo de robustez del edge.
Importa el detector/simulador de test_bos.py y aplica desplazamiento circular."""
from __future__ import annotations
import json, random, sys
from pathlib import Path
sys.path.insert(0, '/Users/franciscootamendi/YouTubeTradingAgent/daily_pilot/scripts')
import test_bos as TB

N = 20


def shift(v, k):
    n = len(v)
    k = k % n
    return v[k:] + v[:k]


def probar(par, side):
    v4 = json.loads((TB.E.VELAS / f'{par}_4h.json').read_text())['velas']
    v1 = json.loads((TB.E.VELAS / f'{par}_1h.json').read_text())['velas']
    sen = TB.detectar(v4, v1, side)
    if len(sen) < 8:
        return None
    real = sum(TB.simular(v4, sen))
    rng = random.Random(hash(par) & 0xffff)
    sims = []
    for _ in range(N):
        k = rng.randint(0, len(v4) - 1)
        s4 = shift(v4, k)
        ss = TB.detectar(s4, v1, side)
        sims.append(sum(TB.simular(s4, ss)) if ss else 0.0)
    p = (sum(1 for s in sims if s >= real) + 1) / (N + 1)
    return round(real, 2), round(p, 4), len(sen)


print(f"{'par':<10} {'side':<6} {'real_R':>8} {'p_circular':>10} {'n':>5}  veredicto")
for par in ['INJUSDT', 'DOGEUSDT', 'DOTUSDT']:
    for side in ('long', 'short'):
        r = probar(par, side)
        if not r:
            continue
        real, p, n = r
        print(f"{par:<10} {side:<6} {real:>8.2f} {p:>10.4f} {n:>5}  {'VALIDAR' if p < 0.05 else 'RUIDO'}")
