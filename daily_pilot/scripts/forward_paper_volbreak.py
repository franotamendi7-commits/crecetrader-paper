#!/usr/bin/env python3
"""forward_paper_volbreak.py — paper-forward de los candidatos 4h (volbreak_atr120/55, reg_mom20)
en ventana futura 2025-01-01 → hoy, PARÁMETROS FIJOS (sin re-optimizar en la ventana),
neto de costs (0.3% round trip via R.simulate cost_R), sin look-ahead (señal en barra t → entrada open t+1).
Cuidado: los params/rule se eligieron con datos hasta hoy (leve sesgo de selección);
esto es una comprobación forward, no una validación limpia para operar."""
import os, json, datetime
import numpy as np

import research_btc as R
import research_btc_v2 as V2

ROOT = os.path.expanduser("~/YouTubeTradingAgent/daily_pilot")
VELAS = os.path.join(ROOT, "datos", "velas")
TICKER = "BTCUSDT"
FW_START = "2025-01-01"


def load(tf):
    d = json.load(open(os.path.join(VELAS, f"{TICKER}_{tf}.json")))["velas"]
    o = np.array([c["open"] for c in d], float)
    h = np.array([c["high"] for c in d], float)
    l = np.array([c["low"] for c in d], float)
    c = np.array([c["close"] for c in d], float)
    v = np.array([c.get("volumen", c.get("volume", 0.0)) for c in d], float)
    ts = np.array([c["ts"] for c in d], np.int64)
    return o, h, l, c, v, ts


def main():
    o, h, l, c, v, ts = load("4h")
    fw_ts = int(datetime.datetime.strptime(FW_START, "%Y-%m-%d")
                .replace(tzinfo=datetime.timezone.utc).timestamp() * 1000)
    fw_idx = int(np.searchsorted(ts, fw_ts))
    print(f"4h n={len(c)}  forward desde {FW_START} (idx {fw_idx}/{len(ts)})", flush=True)
    dets = dict(V2.make_detectors_v2())
    candidates = [n for n in dets if n.startswith("volbreak_atr") or n == "reg_mom20>0.03"]
    for name in candidates:
        fn = dets[name]
        entries = fn(o, h, l, c, v, ts)
        fw_entries = [(t, d) for (t, d) in entries if (t + 1) >= fw_idx and (t + 1) < len(c)]
        print(f"\n=== {name} ===", flush=True)
        print(f"  n_fw={len(fw_entries)}", flush=True)
        if len(fw_entries) < R.MIN_TRADES:
            print("  -> MUESTRA_CHICA (<30 trades forward)", flush=True)
            continue
        rs = np.array(R.simulate(o, h, l, c, fw_entries), float)
        n, win, E, dd = R.metrics(rs)
        cum = np.cumsum(rs)
        print(f"  win={win:.1f}%  E_net={E:+.2f}R  DD={dd:.1f}R  final_cum={cum[-1]:+.2f}R", flush=True)
        print("  trades R:", " ".join(f"{x:+.1f}" for x in rs), flush=True)


if __name__ == "__main__":
    main()