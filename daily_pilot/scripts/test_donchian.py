#!/usr/bin/env python3
"""NUEVA ESTRATEGIA — Donchian breakout (trend following) con trailing stop.

Distinta de las 4 actuales (scalein/BOS/pullback/reversion): NO usa target fijo,
deja correr ganadores con stop móvil de canal. Es el edge clásico de momentum/tendencia.

Regla:
  · Entrada long: cierre supera el máximo de los últimos 55 velas (4h).
  · Entrada short: cierre rompe el mínimo de los últimos 55 velas (4h).
  · Stop inicial: 2×ATR(14) desde la entrada.
  · Salida: cierre rompe el mínimo (long) / máximo (short) de las últimas 20 velas
    (trailing de canal) o toca el stop recalculado (máx(stop_inicial, canal)).

Estándar idéntico al resto: 20 seeds sign-permutación, p<0.05, WF 70/30 test>0.
Resultado en R (riesgo 1×ATR). Escribe a resultados_donchian.jsonl.
"""
from __future__ import annotations
import json, math, random, statistics, sys
from pathlib import Path

BASE = Path('/Users/franciscootamendi/YouTubeTradingAgent')
sys.path.insert(0, str(BASE / 'daily_pilot' / 'scripts'))
import estrategias_validadas as E   # solo para cargar() y sint común

VELAS = E.VELAS
OUT = BASE / 'daily_pilot' / 'datos' / 'resultados_donchian.jsonl'
SEEDS = 20
N_ENTRY = 55   # canal de entrada
N_EXIT = 20    # canal de salida (trailing)
ATR_N = 14
ATR_MULT = 2.0


def atr(v, n=ATR_N):
    """Average True Range (simple)."""
    out = [None] * len(v)
    trs = []
    for i in range(len(v)):
        if i == 0:
            tr = v[i]['high'] - v[i]['low']
        else:
            pc = v[i - 1]['close']
            tr = max(v[i]['high'] - v[i]['low'],
                     abs(v[i]['high'] - pc), abs(v[i]['low'] - pc))
        trs.append(tr)
    # rolling mean
    s = 0.0
    for i in range(len(trs)):
        s += trs[i]
        if i >= n:
            s -= trs[i - n]
        out[i] = s / min(i + 1, n)
    return out


def detectar(v):
    """Devuelve operaciones cerradas con su R realizado (long+short, no overlap)."""
    closes = [x['close'] for x in v]
    highs = [x['high'] for x in v]
    lows = [x['low'] for x in v]
    a = atr(v)
    res = []
    pos = None
    i = N_ENTRY
    while i < len(v):
        if a[i] is None or a[i] <= 0:
            i += 1
            continue
        if pos is None:
            if closes[i] > max(highs[i - N_ENTRY:i]):
                entry = closes[i]
                stop = entry - ATR_MULT * a[i]
                if stop <= 0:
                    i += 1
                    continue
                pos = {'side': 'long', 'entry': entry, 'stop': stop, 'i': i}
            elif closes[i] < min(lows[i - N_ENTRY:i]):
                entry = closes[i]
                stop = entry + ATR_MULT * a[i]
                pos = {'side': 'short', 'entry': entry, 'stop': stop, 'i': i}
            i += 1
            continue
        # gestionar posicion abierta
        side = pos['side']
        if side == 'long':
            trail = min(lows[i - N_EXIT:i]) if i - pos['i'] > N_EXIT else pos['stop']
            stop = max(pos['stop'], trail)
            exit_now = closes[i] < min(lows[i - N_EXIT:i]) or lows[i] <= stop
            if exit_now:
                exit_p = min(closes[i], stop)  # se asume salida al tocar stop/canal
                R = (exit_p - pos['entry']) / (pos['entry'] - pos['stop'])
                res.append({'i': pos['i'], 'side': 'long', 'R': R,
                            'bars': i - pos['i']})
                pos = None
        else:
            trail = max(highs[i - N_EXIT:i]) if i - pos['i'] > N_EXIT else pos['stop']
            stop = min(pos['stop'], trail)
            exit_now = closes[i] > max(highs[i - N_EXIT:i]) or highs[i] >= stop
            if exit_now:
                exit_p = max(closes[i], stop)
                R = (pos['entry'] - exit_p) / (pos['stop'] - pos['entry'])
                res.append({'i': pos['i'], 'side': 'short', 'R': R,
                            'bars': i - pos['i']})
                pos = None
        i += 1
    return res


def sint(v, seed):
    c = [x['close'] for x in v]
    rets = [math.log(max(c[i], 1e-9) / max(c[i - 1], 1e-9)) for i in range(1, len(c))]
    sg = [1 if r >= 0 else -1 for r in rets]
    mg = [abs(r) for r in rets]
    rh = [x['high'] / max(x['close'], 1e-9) for x in v]
    rl = [x['low'] / max(x['close'], 1e-9) for x in v]
    rng = random.Random(seed)
    s2 = sg[:]; rng.shuffle(s2)
    cl = [c[0]]
    for s, m in zip(s2, mg):
        cl.append(cl[-1] * math.exp(s * m))
    return [{'ts': x['ts'], 'open': cl[i], 'high': cl[i] * rh[i],
             'low': cl[i] * rl[i], 'close': cl[i], 'volumen': 0}
            for i, x in enumerate(v)]


def probar(par):
    v = E.cargar(par, '4h')
    if len(v) < 1500:
        return None
    ops = detectar(v)
    if len(ops) < 8:
        return None
    Rs = [o['R'] for o in ops]
    real = sum(Rs)
    eq = peak = dd = 0.0
    for x in Rs:
        eq += x; peak = max(peak, eq); dd = min(dd, eq - peak)
    sims = []
    for sd in range(SEEDS):
        sv = sint(v, 12000 + sd)
        so = detectar(sv)
        sims.append(sum(o['R'] for o in so))
    p = (sum(1 for s in sims if s >= real) + 1) / (SEEDS + 1)
    k = int(len(Rs) * 0.7)
    tr, te = sum(Rs[:k]), sum(Rs[k:])
    win = 100 * sum(1 for x in Rs if x > 0) / len(Rs)
    return {'par': par, 'estrategia': 'donchian', 'n': len(ops), 'win': round(win, 1),
            'real_R': round(real, 2), 'dd_R': round(dd, 2),
            'null_media_R': round(statistics.mean(sims), 2),
            'null_max_R': round(max(sims), 2), 'p': round(p, 4),
            'train_R': round(tr, 2), 'test_R': round(te, 2), 'seeds': SEEDS,
            'veredicto': 'VALIDAR' if (p < 0.05 and te > 0) else 'DESCARTAR'}


def main():
    pares = sys.argv[1:] if len(sys.argv) > 1 else sorted(
        p.name.replace('_4h.json', '') for p in VELAS.glob('*_4h.json')
        if p.name.endswith('USDT_4h.json'))
    OUT.write_text('')
    for par in pares:
        r = probar(par)
        if not r:
            continue
        with OUT.open('a') as f:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
        print(f"{par:<10} n={r['n']:>4} win={r['win']:>5}% E={r['real_R']:+8.2f}R "
              f"DD={r['dd_R']:>7.1f}R p={r['p']:.3f} test={r['test_R']:+.2f}R "
              f"-> {r['veredicto']}", flush=True)


if __name__ == '__main__':
    main()
