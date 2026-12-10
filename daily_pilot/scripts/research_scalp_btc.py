# research_scalp_btc.py — buscador de scalping BTC en TFs [5m,15m,1h,4h].
# Regla: cruce de EMA fast/slow (long up / short down). Salidas: reversion a media lenta,
#   horizonte, stop/target. E = mean R por trade (R = pnl/risk).
# Costs: fee+slippage round trip (COST %). Net E = gross E - COST/stop (en R).
# Max-null (block-permutation de entradas por config) -> P. WF rolling -> OOS net E.
# EDGE solo si: net E > 0 AND WF OOS net E > 0 AND max-null P <= 0.05.
import json, os, sys, time
import numpy as np

ROOT = os.path.expanduser("~/YouTubeTradingAgent/daily_pilot")
VELAS = os.path.join(ROOT, "datos", "velas")
SYM = "BTCUSDT"
COST = 0.10  # % round trip (fees+slippage)


def load(tf):
    d = json.load(open(os.path.join(VELAS, f"{SYM}_{tf}.json")))["velas"]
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


def simulate(c, h, l, ema_f, ema_s, entries, horizon, stop, target):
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
                if c[i + jj] > ema_s[i + jj]:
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


def run_tf(tf, B=200, costs=COST):
    o, h, l, c, v, ts = load(tf)
    n = len(c)
    if n < 2000:
        return None
    emas = [(5, 50), (9, 21), (21, 200), (50, 200)]
    horizons = [8, 16, 32]
    stops = [1.0, 2.0]
    targets = [2.0, 4.0]
    grid = [(f, s, hs, st, ta) for (f, s) in emas for hs in horizons for st in stops for ta in targets]
    ema_cache = {(f, s): (ema_arr(c, f), ema_arr(c, s)) for (f, s) in emas}
    entries_long = {k: (ema_cache[k][0] > ema_cache[k][1]) for k in emas}
    entries_short = {k: (ema_cache[k][0] < ema_cache[k][1]) for k in emas}

    def cfg_R(cfg, side, entries_override=None, a=0, b=None):
        f, s, hs, st, ta = cfg
        b = n if b is None else b
        ema_f, ema_s = ema_cache[(f, s)]
        ent = (entries_long[(f, s)] if side == 1 else entries_short[(f, s)])
        if entries_override is not None:
            ent = entries_override
        return simulate(c[a:b], h[a:b], l[a:b], ema_f[a:b], ema_s[a:b], ent[a:b], hs, st, ta)

    def net_of(R, cfg):
        if len(R) < 5:
            return -1e9
        return float(R.mean()) - costs / cfg[3]

    def best_net(a=0, b=None):
        best, bestcfg = -1e9, None
        for side in (1, -1):
            for cfg in grid:
                R = cfg_R(cfg, side, a=a, b=b)
                net = net_of(R, cfg)
                if net > best:
                    best, bestcfg = net, (side, cfg)
        return best, bestcfg

    best_net_real, bestcfg_real = best_net()
    # WF
    train, test, step = max(2000, n // 4), max(500, n // 20), max(500, n // 20)
    oos = []
    start = train
    while start + test <= n:
        _, bcfg = best_net(a=0, b=start)
        side, cfg = bcfg
        R = cfg_R(cfg, side, a=start, b=start + test)
        oos.extend(R.tolist())
        start += step
    oos = np.array(oos) if oos else np.array([])
    oos_net = float(oos.mean() - costs / bestcfg_real[1][3]) if len(oos) else 0.0
    # max-null block
    side, cfg = bestcfg_real
    rng = np.random.default_rng(7)
    null_best = np.empty(B)
    t0 = time.time()
    for b in range(B):
        bn = -1e9
        for side2 in (1, -1):
            for cfg2 in grid:
                ent2 = (entries_long[(cfg2[0], cfg2[1])] if side2 == 1 else entries_short[(cfg2[0], cfg2[1])])
                pe = block_permute(ent2, 24, rng)
                R = cfg_R(cfg2, side2, pe)
                net = net_of(R, cfg2)
                if net > bn:
                    bn = net
        null_best[b] = bn
        if (b + 1) % 100 == 0:
            print(f"  {tf} null {b+1}/{B} ({time.time()-t0:.0f}s) med={np.median(null_best[:b+1]):.4f}", flush=True)
    med = np.median(null_best)
    P = float((null_best >= best_net_real).mean())
    verdict = "EDGE" if (best_net_real > 0 and oos_net > 0 and P <= 0.05) else "SIN EDGE"
    return {"tf": tf, "n": n, "best_net": best_net_real, "best_cfg": str(bestcfg_real),
            "null_med": float(med), "P": P, "oos_net": oos_net, "oos_n": int(len(oos)),
            "verdict": verdict}


def main():
    tfs = sys.argv[1].split(",") if len(sys.argv) > 1 else ["5m", "15m", "1h", "4h"]
    B = int(sys.argv[2]) if len(sys.argv) > 2 else 200
    results = []
    for tf in tfs:
        print(f"=== {tf} ===", flush=True)
        r = run_tf(tf, B=B)
        if r:
            results.append(r)
            print(f"  {json.dumps(r)}", flush=True)
    open(os.path.join(ROOT, "datos", "resultados_scalp_btc.json"), "w").write(json.dumps(results, indent=1))
    print("GUARDADO datos/resultados_scalp_btc.json")


if __name__ == "__main__":
    main()