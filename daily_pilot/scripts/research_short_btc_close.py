# research_short_btc_close.py — WF + null oficial 300/120 (bloque) para short BTC (4h).
# Rule: short when close < EMA(ema); exit reversal (close>EMA) / horizon / stop / target.
# WF: rolling train(3000)/test(500)/step(500); optimiza config en train, testea OOS.
# Null oficial: block-permutation de las entradas por config; best over grid por null;
#   CLEAN_2/4 B=300 + FULL_geoms B=120. SIN EDGE si best_real < null med o P>0.05.
import json, os, sys, time
import numpy as np

ROOT = os.path.expanduser("~/YouTubeTradingAgent/daily_pilot")
VELAS = os.path.join(ROOT, "datos", "velas")
SYM, TF = "BTCUSDT", "4h"


def load(tf=TF, sym=SYM):
    d = json.load(open(os.path.join(VELAS, f"{sym}_{tf}.json")))["velas"]
    ts = np.array([c["ts"] for c in d], dtype=np.int64)
    o = np.array([c["open"] for c in d], float)
    h = np.array([c["high"] for c in d], float)
    l = np.array([c["low"] for c in d], float)
    c = np.array([c["close"] for c in d], float)
    v = np.array([c["volumen"] for c in d], float)
    return o, h, l, c, v, ts


def ema_arr(c, n):
    k = 2.0 / (n + 1)
    e = np.empty_like(c)
    e[0] = c[0]
    for i in range(1, len(c)):
        e[i] = e[i - 1] + k * (c[i] - e[i - 1])
    return e


def simulate(c, h, l, ema, entries, horizon, stop, target):
    trades = []
    i, n = 0, len(c)
    while i < n:
        if entries[i]:
            entry = c[i]
            sp = entry * (1 + stop / 100.0)
            tp = entry * (1 - target / 100.0)
            exit_p, j = None, 0
            maxj = min(horizon, n - 1 - i)
            for jj in range(1, maxj + 1):
                if h[i + jj] >= sp:
                    exit_p, j = sp, jj
                    break
                if l[i + jj] <= tp:
                    exit_p, j = tp, jj
                    break
                if c[i + jj] > ema[i + jj]:
                    exit_p, j = c[i + jj], jj
                    break
            if exit_p is None:
                exit_p, j = c[i + maxj], maxj
            pnl = (entry - exit_p) / entry
            trades.append(pnl / (stop / 100.0))
            i = i + j + 1
        else:
            i += 1
    return np.array(trades) if trades else np.array([])


def block_permute(entries, block, rng):
    n = len(entries)
    nb = n // block
    blocks = [entries[i * block:(i + 1) * block] for i in range(nb)]
    perm = rng.permutation(nb)
    out = np.concatenate([blocks[i] for i in perm]) if nb else entries[:0]
    if n % block:
        out = np.concatenate([out, entries[nb * block:]])
    return out


def main():
    B_clean = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    B_full = int(sys.argv[2]) if len(sys.argv) > 2 else 120
    o, h, l, c, v, ts = load()
    emas = [100, 200, 400]
    horizons = [16, 32]
    stops = [2, 3]
    targets = [4, 6]
    grid = [(e, hs, st, ta) for e in emas for hs in horizons for st in stops for ta in targets]
    ema_cache = {e: ema_arr(c, e) for e in emas}
    entries_cache = {e: (c < ema_cache[e]) for e in emas}

    def cfg_E(cfg, entries_override=None, a=0, b=None):
        e, hs, st, ta = cfg
        b = len(c) if b is None else b
        entries = entries_cache[e] if entries_override is None else entries_override
        R = simulate(c[a:b], h[a:b], l[a:b], ema_cache[e][a:b], entries[a:b], hs, st, ta)
        return (float(R.mean()), len(R)) if len(R) >= 5 else (-1e9, len(R))

    def best_over_grid(entries_override=None, a=0, b=None):
        best, bcfg, bn = -1e9, None, 0
        for cfg in grid:
            E, n = cfg_E(cfg, entries_override, a, b)
            if E > best:
                best, bcfg, bn = E, cfg, n
        return best, bcfg, bn

    best_real, best_cfg, best_n = best_over_grid()
    print(f"best_real E={best_real:.4f} cfg={best_cfg} n={best_n}", flush=True)

    # WF walk-forward
    train, test, step = 3000, 500, 500
    oos, folds = [], []
    start = train
    while start + test <= len(c):
        _, bcfg, _ = best_over_grid(a=0, b=start)
        R = simulate(c[start:start + test], h[start:start + test], l[start:start + test],
                     ema_cache[bcfg[0]][start:start + test], entries_cache[bcfg[0]][start:start + test],
                     bcfg[1], bcfg[2], bcfg[3])
        oos.extend(R.tolist())
        folds.append((bcfg, float(R.mean()) if len(R) else 0.0, int(len(R))))
        start += step
    oos = np.array(oos) if oos else np.array([])
    oos_E = float(oos.mean()) if len(oos) else 0.0
    pos_folds = sum(1 for f in folds if f[1] > 0)
    print(f"WF: folds={len(folds)} OOS_n={len(oos)} OOS_E={oos_E:.4f} folds_pos={pos_folds}/{len(folds)}", flush=True)

    def run_null(B, label):
        null_best = np.empty(B)
        rng = np.random.default_rng(7)
        t0 = time.time()
        for b in range(B):
            bn = -1e9
            for cfg in grid:
                e = cfg[0]
                pe = block_permute(entries_cache[e], 24, rng)
                E, _ = cfg_E(cfg, pe)
                if E > bn:
                    bn = E
            null_best[b] = bn
            if (b + 1) % 50 == 0:
                print(f"  {label} {b+1}/{B} ({time.time()-t0:.0f}s) med={np.median(null_best[:b+1]):.4f}", flush=True)
        med, p95, p99 = np.median(null_best), np.percentile(null_best, 95), np.percentile(null_best, 99)
        P = float((null_best >= best_real).mean())
        return med, p95, p99, P

    print("null CLEAN_2/4 B=300...", flush=True)
    c_med, c_p95, c_p99, c_P = run_null(B_clean, "CLEAN")
    print("null FULL_geoms B=120...", flush=True)
    f_med, f_p95, f_p99, f_P = run_null(B_full, "FULL")

    P_use = max(c_P, f_P)
    med_use = min(c_med, f_med)
    verdict = "EDGE" if (best_real > med_use and P_use <= 0.05) else "SIN EDGE"
    print(f"[RESULTADO] best_real={best_real:.4f} | CLEAN null med={c_med:.4f} P={c_P:.4f} | FULL null med={f_med:.4f} P={f_P:.4f} | WF OOS_E={oos_E:.4f} n={len(oos)} | {verdict}")

    out = {"sym": SYM, "tf": TF,
           "best_real": best_real, "best_cfg": str(best_cfg), "n_trades": best_n,
           "wf": {"folds": len(folds), "oos_n": int(len(oos)), "oos_E": oos_E, "folds_pos": pos_folds},
           "null_clean": {"B": B_clean, "med": float(c_med), "p95": float(c_p95), "p99": float(c_p99), "P": c_P},
           "null_full": {"B": B_full, "med": float(f_med), "p95": float(f_p95), "p99": float(f_p99), "P": f_P},
           "P_used": P_use, "verdict": verdict}
    open(os.path.join(ROOT, "datos", "resultados_short_btc_close.json"), "w").write(json.dumps(out, indent=1))
    print("GUARDADO datos/resultados_short_btc_close.json")


if __name__ == "__main__":
    main()