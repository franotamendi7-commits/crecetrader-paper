# research_short_btc.py — short BTC (4h) rule backtest + max-null.
# Rule: short when close < EMA(ema); exit when close > EMA (reversal) or after horizon bars
#       or stop -stop% / target +target% (1:R). E = mean R per trade (R = pnl / stop%).
# Max-null: entries randomized (independent of price) vs EMA signal; compare best E over grid.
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


def main():
    B = int(sys.argv[1]) if len(sys.argv) > 1 else 120
    o, h, l, c, v, ts = load()
    emas = [100, 200, 400]
    horizons = [16, 32]
    stops = [2, 3]
    targets = [4, 6]
    grid = [(e, hs, st, ta) for e in emas for hs in horizons for st in stops for ta in targets]
    ema_cache = {e: ema_arr(c, e) for e in emas}

    def cfg_E(ema_n, horizon, stop, target, entries_override=None):
        entries = (c < ema_cache[ema_n]) if entries_override is None else entries_override
        R = simulate(c, h, l, ema_cache[ema_n], entries, horizon, stop, target)
        return (float(R.mean()), len(R)) if len(R) >= 5 else (-1e9, len(R))

    best_real, best_cfg, best_n = -1e9, None, 0
    for (e, hs, st, ta) in grid:
        E, n = cfg_E(e, hs, st, ta)
        if E > best_real:
            best_real, best_cfg, best_n = E, (e, hs, st, ta), n
    print(f"best_real E={best_real:.4f} cfg={best_cfg} n={best_n}", flush=True)

    real_entries = (c < ema_cache[best_cfg[0]])
    n_rand = int(real_entries.sum())
    rng = np.random.default_rng(42)
    null_best = np.empty(B)
    t0 = time.time()
    for b in range(B):
        idx = rng.choice(len(c), size=n_rand, replace=False)
        rand_entries = np.zeros(len(c), bool)
        rand_entries[idx] = True
        bn = -1e9
        for (e, hs, st, ta) in grid:
            E, _ = cfg_E(e, hs, st, ta, entries_override=rand_entries)
            if E > bn:
                bn = E
        null_best[b] = bn
        if (b + 1) % 25 == 0:
            print(f"  null {b+1}/{B} ({time.time()-t0:.0f}s) null_max_med={np.median(null_best[:b+1]):.3f}", flush=True)
    med, p95, p99 = np.median(null_best), np.percentile(null_best, 95), np.percentile(null_best, 99)
    P = float((null_best >= best_real).mean())
    verdict = "EDGE" if (best_real > med and P <= 0.05) else "SIN EDGE"
    print(f"[RESULTADO] best_real={best_real:.4f} | null_max med={med:.4f} p95={p95:.4f} p99={p99:.4f} | P(max>=real)={P:.4f} | {verdict}")
    out = {"sym": SYM, "tf": TF, "rule": "short when close<EMA; exit reversal/horizon/stop/target",
           "best_real": best_real, "best_cfg": str(best_cfg), "n_trades": best_n,
           "null_med": float(med), "null_p95": float(p95), "null_p99": float(p99), "P": P,
           "B": B, "verdict": verdict}
    open(os.path.join(ROOT, "datos", "resultados_short_btc.json"), "w").write(json.dumps(out, indent=1))
    print("GUARDADO datos/resultados_short_btc.json")


if __name__ == "__main__":
    main()