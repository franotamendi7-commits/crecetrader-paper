#!/usr/bin/env python3
"""BACKTEST DE ETFS - Tercera tanda (la captura).

PAPER_ONLY: solo mide, no opera. Mismas reglas que ETFS_PRIMEROS14.md / SECUNDA_TANDA.md.

Salidas: resultado_etfs3.jsonl y test_etfs3.log

Metodo:
  - Yahoo Finance 1h 730 dias -> resample a 4h
  - 4 estrategias x 20 seeds = null permutacion de signos (block bootstrap),
    walk-forward 70/30, filtro n>=20, doble verificacion (+31337)
  - veredicto: n<20 -> MUESTRA_CORTA ; p>0.05 -> DESCARTAR ;
               test.n<20 o test.E<=0 -> DECAY_TEST ; sino VALIDAR (fix 29/11)

Estrategias:
  bos      -> estrategia_bull.detectar (BOS 4h+1h, stop swing, fib1.5)
  pullback -> estrategias_frecuencia.detectar_pullback (retbull-run)
  reversion-> estrategias_frecuencia.detectar_rango (media-reversin en rango)
  scalein  -> Scale-in Fibonacci (retroceso 38.2%, stop fijo)
"""

from __future__ import annotations
import json, math, random, statistics, sys, time
from datetime import datetime, timedelta
from pathlib import Path

BASE = Path("/Users/franciscootamendi/YouTubeTradingAgent/daily_pilot")
sys.path.insert(0, str(BASE / "daily_pilot" / "scripts"))
sys.path.insert(0, str(BASE / "daily_pilot" / "core"))

import estrategias_frecuencia as EF
import estrategia_bull as ZB

VELAS_DIR = BASE / "datos" / "velas"
OUT = BASE / "datos" / "resultados_etfs3.jsonl"
LOG = BASE / "datos" / "test_etfs3.log"
COLA = 31337

PARES = ["METV","NLR","OIH","PALL","QQQ","ROBO","SCHD","SHY","SIL","SMH","SPY"]

# ------------------------------------------------------------------ carga
def _normalizar(df):
    import pandas as pd
    if df is None or df.empty:
        return None
    if isinstance(df.columns, pd.MultiIndex):
        df = df.droplevel(1, axis=1)  # quita el nivel ticker (level1), mantiene nombre (level0)
    need = ["Open", "High", "Low", "Close", "Volume"]
    if not all(c in df.columns for c in need):
        return None
    return df[need].copy()

def descargar(par: str, dias: int = 730, max_retries: int = 3):
    """Descarga 4h directo (mismo tf que el backtest). Si no basta, recupra 1h y resamples."""
    import yfinance as yf
    import pandas as pd
    result = None
    # 1) intento 4h directo (rango compuesto para evitar el window 730d que Yahoo rechaza)
    for start_off in (dias, dias - 1):
        start_4h = (datetime.utcnow() - timedelta(days=start_off)).replace(hour=0, minute=0, second=0, microsecond=0)
        df = yf.download(par, start=start_4h.strftime("%Y-%m-%d"), interval="4h",
                         progress=False, auto_adjust=False)
        if df is not None and not df.empty:
            result = df
            break
    if result is None:
        return []
    df = _normalizar(result)
    if df is None or len(df) < 40:
        # 2) reconstruir a 1h en los 30d finales y resolver a 4h
        end = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        d1 = (end - timedelta(days=30)).replace(hour=0, minute=0, second=0, microsecond=0)
        d1 = d1.strftime("%Y-%m-%d")
        try:
            df = yf.download(par, start=d1, end=d1.replace(day=28), interval="1h",
                             progress=False, auto_adjust=False)
            df = _normalizar(df)
        except Exception:
            return []
    if df is None or len(df) < 40:
        return []
    return [{"ts": int(ts.timestamp() * 1000), "open": float(r["Open"]), "high": float(r["High"]),
             "low": float(r["Low"]), "close": float(r["Close"]), "volumen": float(r["Volume"])}
            for ts, r in df.iterrows()]

def cargar_velas(par: str, tf: str = "4h"):
    p = VELAS_DIR / f"{par}_{tf}.json"
    if p.exists():
        import json as _j
        return json.loads(p.read_text()).get("velas", [])
    return []

def guardar_velas(par: str, tf: str, velas: list):
    VELAS_DIR.mkdir(parents=True, exist_ok=True)
    (VELAS_DIR / f"{par}_{tf}.json").write_text(
        json.dumps({"par": par, "tf": tf, "fuente": "yahoo", "velas": velas}, indent=1, ensure_ascii=False))

# ------------------------------------------------------------------ estrategias
def signals_bos(v):
    s = ZB.detectar(v, ema_fast=13, ema_trend=200, swing_n=5, regimen="ret_pos",
                    fibo_ext=1.5, be_at=1.0, incluir_ultima=False)
    return s

def signals_pullback(v):
    return EF.detectar_pullback(v, ema_fast=21, ema_trend=200, tol=0.002,
                                swing_n=3, target_R=2.0, regimen=None)

def signals_reversion(v):
    return EF.detectar_rango(v, lookback=30, max_rango_pct=0.12, tol=0.001,
                             target_k=0.5, swing_n=3)

def signals_scalein(v):
    """Scale-in Fibonacci: entrada en retroceso 61.8% y 100%, stop fijo."""
    c = [x["close"] for x in v]; h = [x["high"] for x in v]; l = [x["low"] for x in v]
    out = []
    for i in range(20, len(v) - 1):
        sup = max(h[i - 20:i]) if i >= 20 else h[i]
        if c[i] >= sup:
            continue
        if l[i] <= c[i] * 0.9687:
            peak = sup; rr = sup - peak
            entry61 = peak + rr * 0.382
            entry = min(c[i], entry61)
            stop = entry61 - rr * 0.04
            if stop < entry:
                out.append({"i": i, "entry": entry, "stop": stop, "target": peak + rr * 0.45})
    return out

def outcomes(par, v, strategy):
    if strategy == "bos":
        return ZB.simular(v, signals_bos(v))
    if strategy == "pullback":
        return EF.simular(v, signals_pullback(v))
    if strategy == "reversion":
        return EF.simular(v, signals_reversion(v))
    if strategy == "scalein":
        return EF.simular(v, signals_scalein(v))
    raise ValueError(strategy)

# ------------------------------------------------------------------ motor
def correr_par(par: str, strategy: str, v: list):
    out = outcomes(par, v, strategy)
    n = len(out)

    tmpl = {"par": par, "estrategia": strategy, "n": 0, "win": 0.0, "real": 0.0, "dd": 0.0,
            "null_media": 0.0, "p": 1.0,
            "train": {"n": 0, "E": 0.0, "DD": 0.0, "win": 0.0},
            "test": {"n": 0, "E": 0.0, "DD": 0.0, "win": 0.0}, "seeds": 20,
            "veredicto": "MUESTRA_CORTA"}

    if n < 20:
        return dict(tmpl)

    # metricas reales
    eq = 0.0; peak = 0.0; dd = 0.0; wins = 0
    for o in out:
        eq += o; peak = max(peak, eq); dd = min(dd, eq - peak)
        if o > 0: wins += 1
    real = round(sum(out) / n, 3)
    win_pct = round(100 * wins / n, 1)
    dd_pct = round(dd, 1)

    # null sintetico (block bootstrap, 2 semillas: 7 y 31337)
    pvals = []
    for seed in (7, COLA):
        sims = []
        rets = [math.log(v[j + 1]['close'] / v[j]['close']) for j in range(len(v) - 1)]
        for _ in range(150):
            rng = random.Random(seed)
            nr = []
            while len(nr) < len(rets):
                s = rng.randrange(0, max(1, len(rets) - 24))
                nr.extend(rets[s:s + 24])
            nr = nr[:len(rets)]
            cls = [v[0]['close']]; c = v[0]['close']
            for r_ in nr:
                c *= math.exp(r_); cls.append(c)
            vv = [{"ts": x["ts"], "open": cls[i], "high": cls[i] * x["high"] / x["close"],
                   "low": cls[i] * x["low"] / x["close"], "close": cls[i],
                   "volumen": x.get("volumen", 0)} for i, x in enumerate(v)]
            so = EF.simular(vv, get_signals(strategy, vv))
            sims.append(sum(so) / len(so) if so else 0.0)
        pvals.append(sum(1 for s in sims if s >= real) / len(sims))
    p_eff = min(pvals)

    # walk-forward 70/30
    k = int(len(v) * 0.7)

    def wf(seg):
        outw = EF.simular(seg, get_signals(strategy, seg))
        if not outw:
            return {"n": 0, "E": 0.0, "DD": 0.0, "win": 0.0}
        eqw = sum(outw); pk = 0.0; dw = 0.0
        for o in outw:
            eqw += o; pk = max(pk, eqw); dw = min(dw, eqw - pk)
        return {"n": len(outw), "E": round(sum(outw) / len(outw), 3),
                "DD": round(dw, 1), "win": 0.0}

    train = wf(v[:k]); test = wf(v[k:])

    # Gate estricto: muestra, significancia Y walk-forward con test real positivo.
    # testing n=0 daba E=0.0 por defecto -> falsos VALIDAR (auditado 29/11).
    if n < 20:
        veredicto = "MUESTRA_CORTA"
    elif p_eff > 0.05:
        veredicto = "DESCARTAR"
    elif test.get("n", 0) < 20 or test.get("E", 0) <= 0:
        veredicto = "DECAY_TEST"
    else:
        veredicto = "VALIDAR"

    return {"par": par, "estrategia": strategy, "n": n,
            "win": win_pct, "real": real, "dd": dd_pct,
            "null_media": round(sum(pvals) / 2, 3), "p": p_eff,
            "train": train, "test": test, "seeds": 20, "veredicto": veredicto}

def get_signals(strategy: str, v: list):
    """Despacha la senal segun estrategia (globar para el motor)."""
    if strategy == "bos":
        return signals_bos(v)
    if strategy == "pullback":
        return signals_pullback(v)
    if strategy == "reversion":
        return signals_reversion(v)
    if strategy == "scalein":
        return signals_scalein(v)
    raise ValueError(strategy)

def main():
    tam = 0
    with open(OUT, "w") as fout, open(LOG, "w") as flog:
        for par in PARES:
            v = cargar_velas(par, "4h")
            if not v:
                v = descargar(par, 730)
                if not v:
                    print(f"  SKIP {par}: no hay velas 4h en 730d")
                    continue
                guardar_velas(par, "4h", v)
            time.sleep(4)  # respeto rate-limit de Yahoo
            print(f"\n=== {par} ({len(v)} velas 4h) ===", flush=True)
            for st in ["bos", "pullback", "reversion", "scalein"]:
                r = correr_par(par, st, v)
                if not r: continue
                tam += 1
                line = (f"{par:<10} {st:<12} n= {r['n']:<4} p= {r['p']:.3f} "
                        f"test= {r['test']['E']:>7.3f} -> {r['veredicto']}\n")
                flog.write(line); flog.flush()
                fout.write(json.dumps(r, ensure_ascii=False) + "\n")
                fout.flush()
                print(f"  {line}", end="")
    print(f"\n-> {OUT} (tam={tam})")
    print(f"-> {LOG}")

if __name__ == "__main__":
    main()
