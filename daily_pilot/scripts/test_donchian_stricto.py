#!/usr/bin/env python3
"""NULL MÁS ESTRICTO para Donchian: desplazamiento circular de la serie.

El null de sign-permutación destruye las TENDENCIAS, que es justo lo que explota
el trend-following -> lo hace trivial (p siempre 0.048). Un throne honesto para
momentum es el desplazamiento circular de todo el OHLC: conserva la estructura
local (autocorrelación/tendencias) pero rompe el alineamiento temporal con las
entradas del backtest.

Salida: por par, real_R vs null circular (20 turnos), p y veredicto.
"""
from __future__ import annotations
import json, random, sys
from pathlib import Path
sys.path.insert(0, '/Users/franciscootamendi/YouTubeTradingAgent/daily_pilot/scripts')
import test_donchian as TD
from estrategias_validadas import cargar

N = 20


def shift(v, k):
    n = len(v)
    k = k % n
    return v[k:] + v[:k]


def probar(par):
    v = cargar(par, '4h')
    if len(v) < 1500:
        return None
    ops = TD.detectar(v)
    if len(ops) < 8:
        return None
    real = sum(o['R'] for o in ops)
    rng = random.Random(hash(par) & 0xffff)
    sims = []
    for _ in range(N):
        k = rng.randint(0, len(v) - 1)
        sv = shift(v, k)
        sims.append(sum(o['R'] for o in TD.detectar(sv)))
    p = (sum(1 for s in sims if s >= real) + 1) / (N + 1)
    return round(real, 2), round(p, 4), len(ops)


PAres = ['ADAUSDT','BCHUSDT','ETHUSDT','NEARUSDT','RUNEUSDT','SOLUSDT','STXUSDT','XRPUSDT',
         'BTCUSDT','DOGEUSDT']  # los 8 VALIDAR + 2 que pasaron null pero fallaron test
print(f"{'par':<10} {'real_R':>9} {'p_circular':>10} {'n':>5}  veredicto")
for par in PAres:
    r = probar(par)
    if not r:
        print(f"{par:<10}  sin señales"); continue
    real, p, n = r
    print(f"{par:<10} {real:>9.2f} {p:>10.4f} {n:>5}  {'VALIDAR' if p < 0.05 else 'RUIDO'}")
