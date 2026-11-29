#!/usr/bin/env python3
import os, json, sys
import numpy as np
repo = os.path.expanduser("~/YouTubeTradingAgent")
sys.path.insert(0, repo + "/daily_pilot/scripts")
import estrategias_validadas as EV

r_all = []
detail = {}
for par in list(EV.PULLBACK) + list(EV.REVERSION):
    s, o, t = EV.senales_par(par)
    r_all.extend(o)
    detail[par] = {"n": len(s), "E": round(float(np.mean(o)) if o else 0, 4),
                   "std": round(float(np.std(o, ddof=1)) if o else 0, 4),
                   "total": round(float(np.sum(o)), 3),
                   "win%": round(100 * (np.array(o) > 0).mean(), 1) if o else 0}
json.dump({"par_detail": detail, "pooled_r": r_all},
          open(repo + "/daily_pilot/datos/paper_adjuntado.json", "w"), indent=2)

rng = np.random.default_rng(20261129)
n = len(r_all); n_iter = 30000
idx = rng.integers(0, n, size=(n_iter, n))
eq = 1.0 + np.array(r_all)[idx].cumsum(axis=1)
final = eq[:, -1]
dd = (eq - np.maximum.accumulate(eq, axis=1)) / np.maximum.accumulate(eq, axis=1)
dd = np.where(eq > 1e-9, dd, -1.0)
print("PAPER AJUSTADO -> total op:", n, "| E total:", round(np.sum(r_all), 3),
      "| E/trade:", round(np.mean(r_all), 4), "| std:", round(np.std(r_all, ddof=1), 3), file=sys.stderr)
print("MC: final mean", round(float(final.mean()), 3), "| p10", round(float(np.percentile(final, 10)), 3),
      "| prob_ruina", round(float((final <= 0).mean()) * 100, 2), "%",
      "| maxDD median", round(float(np.median(dd.min(axis=1) * 100)), 1),
      "| p5", round(float(np.percentile(dd.min(axis=1) * 100, 5)), 1))
