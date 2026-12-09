#!/usr/bin/env python3
"""Focal ER (Kaufman efficiency ratio) — BTCUSDT. ¿Plateau robusto o pico de suerte?

Grilla ancha de (n, thr) en 1h/4h/1d + estabilidad en 4 subperiodos cronológicos.
Reusa load/indicadores/simulate de research_btc (2% stop / 4% target / 30 velas / costos 0.30%).
"""
from __future__ import annotations
import numpy as np
import research_btc as R

TFS = ['1d', '4h', '1h']
NS = [5, 10, 15, 20, 30, 50, 75, 100]
THRS = [0.3, 0.4, 0.5, 0.6, 0.7]


def er_entries(c, n, thr, dirn):
    er = R._eratio(c, n)
    m = R._mom(c, n)
    valid = ~np.isnan(er)
    cond = (er > thr) & (m > 0) if dirn == 1 else (er > thr) & (m < 0)
    return [(int(i), dirn) for i in np.flatnonzero(valid & cond)]


def both(c, n, thr):
    return er_entries(c, n, thr, +1) + er_entries(c, n, thr, -1)


def main():
    rng = np.random.default_rng(11)
    for tf in TFS:
        o, h, l, c, ts = R.load(tf)
        print(f'\n===== {tf} (n={len(c)}) — E neta R por (n, thr) | filas=thr, columnas=n =====', flush=True)
        header = 'thr\\n  ' + ''.join(f'{n:>7}' for n in NS)
        print(header, flush=True)
        grid = {}
        for thr in THRS:
            row = []
            for n in NS:
                if n >= len(c):
                    row.append(None)
                    print(f'{thr:<6} skip', flush=True)
                    continue
                entries = both(c, n, thr)
                rs = R.simulate(o, h, l, c, entries)
                if len(rs) < R.MIN_TRADES:
                    E = None
                else:
                    E = R.metrics(rs)[2]
                grid[(n, thr)] = (len(rs), E)
                row.append(E)
            line = f'{thr:<5} ' + ''.join(('   n/a ' if E is None else f'{E:>7.1f}') for E in row)
            print(line, flush=True)

        # subperiodos (4 cuadrantes) sobre 4h/1h — solo configs con n>=30 y E>0
        print(f'--- {tf}: n_trades y E por subperiodo (solo E>0) ---', flush=True)
        for (n, thr), (nt, E) in grid.items():
            if E is None or E <= 0:
                continue
            q = len(c) // 4
            subs = []
            for k in range(4):
                a, b = k * q, (k + 1) * q
                so, sh, sl, sc = o[a:b], h[a:b], l[a:b], c[a:b]
                e = both(sc, n, thr)
                rs = R.simulate(so, sh, sl, sc, e)
                subs.append((len(rs), round(R.metrics(rs)[2], 1) if len(rs) >= R.MIN_TRADES else None))
            print(f'  n={n:>3} thr={thr}: n={nt} E={E:+.1f}  sub=[{subs[0][0]}:{subs[0][1]}, {subs[1][0]}:{subs[1][1]}, {subs[2][0]}:{subs[2][1]}, {subs[3][0]}:{subs[3][1]}]', flush=True)


if __name__ == '__main__':
    main()
