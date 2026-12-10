#!/usr/bin/env python3
"""Barrido PRE-REGISTRADOR de momentum transversal (12-1/6-1/3-1 x k) con null label-permutation + WF OOS.
Regla congelada ANTES de ver resultados: EDGE solo si media>0 AND todas las folds WF>0 AND null P<=0.05.
No optimizar sobre resultados. Uso: python scripts/_cross_momentum_sweep.py [--maxstart 2020-12]"""
import json, os, glob, datetime, argparse
import numpy as np
VELAS = os.path.expanduser("~/YouTubeTradingAgent/daily_pilot/datos/velas")

def _me(f):
    d = json.load(open(f))["velas"]; ts = [c["ts"] for c in d]; c = [x["close"] for x in d]
    out = {}
    for t, cl in zip(ts, c):
        dt = datetime.datetime.fromtimestamp(t/1000, datetime.timezone.utc)
        out[(dt.year, dt.month)] = cl
    return out

def _months(start):
    out = []; y, m = start
    while (y, m) <= (2026, 12):
        out.append((y, m)); m += 1
        if m == 13:
            y += 1; m = 1
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--maxstart", default="2020-12")
    a = ap.parse_args()
    y, m = map(int, a.maxstart.split("-"))
    assets = {}
    for f in glob.glob(VELAS + "/*_1d.json"):
        if "SUSDT" in f:
            continue
        if len(json.load(open(f))["velas"]) < 20:
            continue
        assets[os.path.basename(f).replace("_1d.json", "")] = _me(f)
    panel = [n for n, s in assets.items() if min(s.keys()) <= (y, m)]
    start = max(min(assets[n].keys()) for n in panel)
    tg = _months(start)
    panel = [n for n in panel if all(k in assets[n] for k in tg)]
    P = np.array([[assets[n][k] for n in panel] for k in tg])
    M, A = P.shape; R = P[1:] / P[:-1] - 1
    rng = np.random.default_rng(0)

    def alpha(L, k, cost=0.003):
        return np.array([R[j, np.argsort(-(P[j-1]/P[j-L-1]-1))[:k]].mean()
                        - R[j].mean() - cost for j in range(L+1, len(P)-1)])
    def null(L, k, cost=0.003, B=400):
        return np.array([np.mean([R[j, rng.permutation(A)[:k]].mean()
                                - R[j].mean() - cost for j in range(L+1, len(P)-1)]) for _ in range(B)])

    print(f"PANEL {A}x{M} ({tg[0]}..{tg[-1]}) EW={R.mean()*100:+.2f}%/mes")
    print("PRE-REG: EDGE si media>0 AND todas las folds WF>0 AND null P<=0.05. SIN optimizar.")
    for L in [12, 6, 3]:
        for k in [5, 8, 10, 12]:
            if k > A:
                continue
            al = alpha(L, k); real = al.mean(); p = (null(L, k) >= real).mean()
            folds = np.array_split(al, 4); allpos = all(f.mean() > 0 for f in folds)
            v = "EDGE" if (real > 0 and allpos and p <= 0.05) else "SIN EDGE"
            print(f"  L={L} k={k} n={len(al)} alpha={real*100:+.3f}%/med={np.median(al)*100:+.2f}% "
                  f"P={p:.3f} WF>0={allpos} -> {v}")

if __name__ == "__main__":
    main()
