#!/usr/bin/env python3
"""RE-BASELINE con NULL CIRCULAR — re-checkea cada (par, estrategia) de la cartera
validada contra el null honesto que preserva tendencia (desplaza todo el OHLC).

Estrategias cubiertas:
  · pullback   -> estrategias_validadas.senales_pullback + simular('half')
  · reversion  -> estrategias_validadas.senales_reversion + simular('half')
  · bos        -> test_bos.detectar/simular (long)
  · scalein    -> NO se corre el null (ya muerto por look-ahead); se reporta aparte.

Salida: tabla + resultados_rebaseline_circular.jsonl (no pisa nada).
"""
from __future__ import annotations
import json, random, sys
from pathlib import Path

BASE = Path('/Users/franciscootamendi/YouTubeTradingAgent/daily_pilot/scripts')
sys.path.insert(0, str(BASE))
import estrategias_validadas as E
import test_bos as TB

OUT = BASE.parent / 'datos' / 'resultados_rebaseline_circular.jsonl'
N = 20  # turnos del null circular


def shift(v, k):
    n = len(v)
    k = k % n
    return v[k:] + v[:k]


def circular_p(sen, real_R, detector_sim_closure, seedbase):
    """Corre el detector+simulador sobre N turnos circulares; devuelve p."""
    rng = random.Random(seedbase)
    sims = []
    for _ in range(N):
        k = rng.randint(0, 100000)
        so = detector_sim_closure(k)
        sims.append(so)
    return (sum(1 for s in sims if s >= real_R) + 1) / (N + 1), sims


# ---- pullback / reversion (4h) ----
def check_pullback(par):
    v = E.cargar(par, '4h')
    if len(v) < 1500:
        return None
    cfg = E.PULLBACK[par]
    sen = E.senales_pullback(v, cfg)
    out = E.simular(v, sen, 'half')
    if len(out) < 8:
        return None
    real = sum(out)

    def closure(k):
        sv = shift(v, k)
        so = E.senales_pullback(sv, cfg)
        return sum(E.simular(sv, so, 'half'))
    p, sims = circular_p(sen, real, closure, hash((par, 'pullback')) & 0xffff)
    win = 100 * sum(1 for x in out if x > 0) / len(out)
    return {'par': par, 'estrategia': 'pullback', 'n': len(out),
            'real_R': round(real, 2), 'win': round(win, 1),
            'null_media_R': round(sum(sims) / len(sims), 2), 'p_circular': round(p, 4)}


def check_reversion(par):
    v = E.cargar(par, '4h')
    if len(v) < 1500:
        return None
    cfg = E.REVERSION[par]
    sen = E.senales_reversion(v, cfg)
    out = E.simular(v, sen, 'half')
    if len(out) < 8:
        return None
    real = sum(out)

    def closure(k):
        sv = shift(v, k)
        so = E.senales_reversion(sv, cfg)
        return sum(E.simular(sv, so, 'half'))
    p, sims = circular_p(sen, real, closure, hash((par, 'reversion')) & 0xffff)
    win = 100 * sum(1 for x in out if x > 0) / len(out)
    return {'par': par, 'estrategia': 'reversion', 'n': len(out),
            'real_R': round(real, 2), 'win': round(win, 1),
            'null_media_R': round(sum(sims) / len(sims), 2), 'p_circular': round(p, 4)}


# ---- BOS (4h + 1h) ----
def check_bos(par):
    v4 = E.cargar(par, '4h')
    v1 = E.cargar(par, '1h')
    if len(v4) < 1000 or len(v1) < 5000:
        return None
    sen = TB.detectar(v4, v1, 'long')
    if len(sen) < 8:
        return None
    out = TB.simular(v4, sen)
    real = sum(out)

    def closure(k):
        s4 = shift(v4, k)
        ss = TB.detectar(s4, v1, 'long')
        return sum(TB.simular(s4, ss)) if ss else 0.0
    p, sims = circular_p(sen, real, closure, hash((par, 'bos')) & 0xffff)
    win = 100 * sum(1 for x in out if x > 0) / len(out)
    return {'par': par, 'estrategia': 'bos', 'n': len(out),
            'real_R': round(real, 2), 'win': round(win, 1),
            'null_media_R': round(sum(sims) / len(sims), 2), 'p_circular': round(p, 4)}


def main():
    pares_pullback = ['BTCUSDT', 'THETAUSDT', 'HBARUSDT', 'ETCUSDT']
    pares_reversion = ['ARBUSDT', 'XRPUSDT']
    pares_bos = ['INJUSDT', 'DOGEUSDT', 'DOTUSDT', 'USDBRL', 'BOVA11', 'COPX',
                 'DIA', 'ECH', 'EWY', 'GDX', 'GLD', 'SLV']

    OUT.write_text('')
    rows = []
    for par in pares_pullback:
        r = check_pullback(par)
        if r:
            rows.append(r)
            print(f"{par:<10} pullback  n={r['n']:>4} E={r['real_R']:+7.2f}R "
                  f"null={r['null_media_R']:+7.2f}R p_circ={r['p_circular']:.3f} "
                  f"-> {'OK' if r['p_circular']<0.05 else 'RUIDO'}", flush=True)
    for par in pares_reversion:
        r = check_reversion(par)
        if r:
            rows.append(r)
            print(f"{par:<10} reversion n={r['n']:>4} E={r['real_R']:+7.2f}R "
                  f"null={r['null_media_R']:+7.2f}R p_circ={r['p_circular']:.3f} "
                  f"-> {'OK' if r['p_circular']<0.05 else 'RUIDO'}", flush=True)
    for par in pares_bos:
        r = check_bos(par)
        if r:
            rows.append(r)
            print(f"{par:<10} bos      n={r['n']:>4} E={r['real_R']:+7.2f}R "
                  f"null={r['null_media_R']:+7.2f}R p_circ={r['p_circular']:.3f} "
                  f"-> {'OK' if r['p_circular']<0.05 else 'RUIDO'}", flush=True)
    for r in rows:
        r['veredicto'] = 'OK' if r['p_circular'] < 0.05 else 'RUIDO'
        with OUT.open('a') as f:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    ok = [r for r in rows if r['veredicto'] == 'OK']
    print(f"\n=== {len(rows)} chequeados · {len(ok)} sobreviven al null circular ===")


if __name__ == '__main__':
    main()
