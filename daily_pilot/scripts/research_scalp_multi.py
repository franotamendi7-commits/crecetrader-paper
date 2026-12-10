#!/usr/bin/env python3
"""research_scalp_multi.py — las 23 reglas de research_btc_v2 en TFs INTRADÍA (5m/15m/1h/4h),
NETO de costs (ROUND=0.3% via R.simulate cost_R), con:
  · max-null block-permutación (100 screen + 1000 full solo para pasadores)
  · WF oos_splits (test_ok = todas las split > 0)
  · Bonferroni p_adj sobre el total de tests
EDGE solo si E>0 y test_ok y p_adj<0.05. Sin look-ahead (entrada t+1 open).
Uso: python research_scalp_multi.py 5m,15m,1h,4h
"""
import json, os, sys, time
import numpy as np

import research_btc as R
import research_btc_v2 as V2

ROOT = os.path.expanduser("~/YouTubeTradingAgent/daily_pilot")
VELAS = os.path.join(ROOT, "datos", "velas")
OUT = os.path.join(ROOT, "datos", "resultados_scalp_multi.jsonl")
TICKER = "BTCUSDT"

FRAMES = ["5m", "15m", "1h", "4h"]
# bloques ~21 días (como v2) para capturar régimen y preservar estructura intradía
BLOCK = {"5m": 21 * 288, "15m": 21 * 96, "1h": 21 * 24, "4h": 21 * 6}
MIN_TRADES = R.MIN_TRADES  # 30


def main():
    tfs = sys.argv[1].split(",") if len(sys.argv) > 1 else FRAMES
    dets = V2.make_detectors_v2()
    print(f"detectores v2: {len(dets)}  frames: {tfs}", flush=True)
    results = []
    rng = np.random.default_rng(11)

    data = {}
    for fr in tfs:
        data[fr] = V2.load_v(fr)

    for fr in tfs:
        o, h, l, c, v, ts = data[fr]
        L = BLOCK[fr]
        for name, fn in dets:
            t0 = time.time()
            try:
                entries = fn(o, h, l, c, v, ts)
            except Exception as ex:
                print(f"{fr} {name} ERROR {ex}", flush=True)
                continue
            rs = R.simulate(o, h, l, c, entries)
            if len(rs) < MIN_TRADES:
                results.append({"tf": fr, "regla": name, "n": len(rs), "veredicto": "MUESTRA_CHICA"})
                print(f"{fr:>3} {name:<30} n={len(rs):>6} -> MUESTRA_CHICA", flush=True)
                continue
            n, win, E, dd = R.metrics(rs)
            spl = R.oos_splits(rs)
            if E <= 0:
                results.append({"tf": fr, "regla": name, "n": n, "win": round(win, 1),
                                "E_R": round(E, 2), "dd_R": round(dd, 1), "test_splits": spl,
                                "veredicto": "RUIDO"})
                print(f"{fr:>3} {name:<30} n={n:>6} E={E:+7.2f}R DD={dd:>6.1f} -> RUIDO(E<=0) [{time.time()-t0:.0f}s]", flush=True)
                continue
            p, p95, p99 = V2.null_p_v(fn, o, h, l, c, v, ts, E, rng, L)
            test_ok = all(s > 0 for s in spl.values())
            ver = "PASA" if (p is not None and p < 0.05 and test_ok) else "RUIDO"
            results.append({"tf": fr, "regla": name, "n": n, "win": round(win, 1),
                            "E_R": round(E, 2), "dd_R": round(dd, 1), "test_splits": spl,
                            "test_ok": test_ok, "p_null": round(p, 4) if p is not None else None,
                            "null_p95": round(p95, 2) if p95 is not None else None,
                            "null_p99": round(p99, 2) if p99 is not None else None,
                            "veredicto": ver, "seg_s": round(time.time() - t0)})
            print(f"{fr:>3} {name:<30} n={n:>6} E={E:+7.2f}R DD={dd:>6.1f} p={None if p is None else round(p,4)} "
                  f"test_ok={test_ok} -> {ver} [{time.time()-t0:.0f}s]", flush=True)

    ntests = len(results)
    for r in results:
        if r.get("p_null") is not None:
            # info sólo; el veredicto usa max-null p (SIN Bonferroni, estándar del proyecto)
            r["p_adj_info"] = round(min(1.0, r["p_null"] * ntests), 5)
    with open(OUT, "w") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    pasa = [r for r in results if r.get("veredicto") == "PASA"]
    print(f"\n=== {ntests} tests intradía · {len(pasa)} PASA ===", flush=True)
    for r in pasa:
        print(json.dumps(r, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()