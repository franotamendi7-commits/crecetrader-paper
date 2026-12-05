#!/usr/bin/env python3
"""Paper-forward del short de caída (breakdown, 2R) sobre la VENTANA RECIENTE.

Test OUT-OF-SAMPLE: los parámetros son fijos (no se ajustan); solo se entran
señales en la ventana forward (último 25% de las velas) y se resuelven con
velas posteriores. Es un proxy honesto de "forward en la bajada actual":
no mira el futuro al entrar. NO es validación para operar (acumula con el
corte diario vía run_diario.sh). Resultado -> datos/forward_short.jsonl.
"""
from __future__ import annotations
import json, sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE / 'daily_pilot' / 'scripts'))
import estrategias_validadas as E

PARES = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'INJUSDT', 'DOGEUSDT', 'DOTUSDT', 'XRPUSDT']
COST_BPS = 10
RR = 2.0
SWING = 5
COOLDOWN = 8
FORWARD_FRAC = 0.25

def senales(v, i0):
    out, last = [], -10**9
    for i in range(max(i0, SWING + 2), len(v)):
        swl = min(x['low'] for x in v[i - SWING:i])
        if v[i]['close'] < swl and v[i]['close'] < v[i - 1]['close'] and (i - last) > COOLDOWN:
            st = max(x['high'] for x in v[max(0, i - SWING):i + 1])
            e = v[i]['close']; risk = st - e
            if risk > 0:
                out.append((i, e, st, e - RR * risk)); last = i
    return out

def sim(v, i, e, st, tg):
    risk = st - e
    if risk <= 0: return None
    R = (e - tg) / risk
    cost = (COST_BPS / 10000) / (risk / e)
    for j in range(i + 1, len(v)):
        if v[j]['high'] >= st: return -1.0 - cost
        if v[j]['low'] <= tg: return R - cost
    return None  # abierta al final

def main() -> int:
    log = BASE / 'daily_pilot' / 'datos' / 'forward_short.jsonl'
    log.parent.mkdir(parents=True, exist_ok=True)
    resumen = []
    for par in PARES:
        v = E.cargar(par, '4h')
        if len(v) < 300: continue
        i0 = int(len(v) * (1 - FORWARD_FRAC))
        trades = []
        for (i, e, st, tg) in senales(v, i0):
            r = sim(v, i, e, st, tg)
            if r is None: r = 0.0  # abierta al corte -> cuenta 0 (conservador)
            trades.append((i, e, st, tg, r))
        if not trades: continue
        n = len(trades); win = sum(1 for t in trades if t[4] > 0) / n
        E_net = sum(t[4] for t in trades) / n
        # tendencia reciente (¿bajada?) para contextualizar
        rec = v[-40:]
        tend = 'bajista' if rec[-1]['close'] < rec[0]['close'] else 'alcista/lateral'
        resumen.append((par, n, win, E_net, tend))
        with log.open('a', encoding='utf-8') as f:
            for (i, e, st, tg, r) in trades:
                f.write(json.dumps({'par': par, 'bar': i, 'entry': round(e, 2), 'stop': round(st, 2),
                    'target': round(tg, 2), 'R': round(r, 4), 'resultado': 'abierta/paper' if r == 0 else ('win' if r > 0 else 'loss'),
                    'fecha_vela': v[i].get('ts'), 'nota': 'FORWARD out-of-sample (ventana reciente)'}) + '\n')
    print('=== PAPER-FORWARD short de caída (ventana reciente 25%, out-of-sample, costs 10bps) ===')
    print(f"{'par':12}{'n':>5}{'win%':>8}{'E_net':>9}  tendencia_reciente")
    tot_n = tot_E = 0; 
    for par, n, win, E_net, tend in resumen:
        print(f'{par:12}{n:>5}{win*100:>7.1f}%{E_net:>+9.4f}  {tend}')
        tot_n += n; tot_E += E_net * n
    if tot_n:
        print(f'{"TOTAL":12}{tot_n:>5}{"":>8}{tot_E/tot_n:>+9.4f}')
    print('\nNOTA: out-of-sample sobre la ventana reciente. NO es validación para operar;')
    print('el paper-forward real acumula con cada ejecución diaria (forward_short.jsonl).')
    return 0

if __name__ == '__main__':
    sys.exit(main())
