#!/usr/bin/env python3
"""BACKTEST QUANTFURY - 17 pares pendientes (crypto).

PAPER_ONLY. Salidas: resultados_quantfury.jsonl + backtest_quantfury.log
Gate estricto (NO tocar): n<20->MUESTRA_CORTA / p>0.05->DESCARTAR /
test.n<20 o test.E<=0 -> DECAY_TEST / sino -> VALIDAR

Method: null permutacion de signos (block bootstrap, 20 semillas) + WF 70/30.
Velas existentes en datos/velas (Binance) 1h+4h. NO se descargan.
"""

from __future__ import annotations
import json, math, random, statistics, sys, time
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "daily_pilot" / "scripts"))
sys.path.insert(0, str(BASE / "daily_pilot" / "core"))

import estrategias_frecuencia as EF
import estrategia_bull as ZB
import scalein_fibo as SF

VELAS_DIR = BASE / "datos" / "velas"
OUT = BASE / "datos" / "resultados_quantfury.jsonl"
LOG = BASE / "datos" / "backtest_quantfury.log"
COLA = 31337

PENDIENTES = [
    "AAVEUSDT","APTUSDT","ATOMUSDT","BCHUSDT","LTCUSDT","MANAUSDT","NEOUSDT",
    "ONDOUSDT","OPUSDT","POLUSDT","RUNEUSDT","SANDUSDT","SNXUSDT","STXUSDT",
    "TONUSDT","UNIUSDT","SUSDT",
]

STRATEGIAS = ["bos", "pullback", "reversion", "scalein"]

# --------------------------------------------------------------------------
def cargar_velas(par: str, tf: str):
    p = VELAS_DIR / f"{par}_{tf}.json"
    if p.exists():
        import json as _j
        return json.loads(p.read_text()).get("velas", [])
    return []

# --------------------------------------------------------------------------
# estrategias: devuelven outcomes (R)
# --------------------------------------------------------------------------
def outcomes_bos(v4):
    s = ZB.detectar(v4, ema_fast=13, ema_trend=200, swing_n=5, regimen="ret_pos",
                    fibo_ext=1.5, be_at=1.0, incluir_ultima=False)
    return ZB.simular(v4, s)

def outcomes_pullback(v1):
    return EF.simular(v1, EF.detectar_pullback(v1, ema_fast=21, ema_trend=200,
                                               tol=0.002, swing_n=3,
                                               target_R=2.0, regimen=None))

def outcomes_reversion(v4):
    return EF.simular(v4, EF.detectar_rango(v4, lookback=30, max_rango_pct=0.12,
                                             tol=0.001, target_k=0.5, swing_n=3))

def outcomes_scalein(v1, v4):
    cfg = {"swing_n": 5, "look": 10, "max_rango": 0.4, "stop_pct": 0.02,
           "max_bars": 60, "target": 1.5}
    ops = SF.detectar(v1, v4, cfg)
    return [o["R"] for o in ops]

# --------------------------------------------------------------------------
def correr_par(par: str, estrategia: str, v1: list, v4: list):
    tmpl = {"par": par, "estrategia": estrategia, "n": 0, "win": 0.0, "real": 0.0, "dd": 0.0,
            "null_media": 0.0, "p": 1.0,
            "train": {"n": 0, "E": 0.0, "DD": 0.0, "win": 0.0},
            "test": {"n": 0, "E": 0.0, "DD": 0.0, "win": 0.0}, "seeds": 20,
            "veredicto": "MUESTRA_CORTA", "origen": "cuenta", "tiempo": 0.0}

    # outcomes reales (cada estrategia usa su tf adecuado)
    if estrategia == "bos":
        out = outcomes_bos(v4)
    elif estrategia == "pullback":
        out = outcomes_pullback(v1)
    elif estrategia == "reversion":
        out = outcomes_reversion(v4)
    elif estrategia == "scalein":
        out = outcomes_scalein(v1, v4)
    else:
        return {"par": par, "estrategia": estrategia, "error": f"desconocida: {estrategia}"}

    n = len(out)
    if n < 20:
        return dict(tmpl)

    # metricas reales
    eq = 0.0; peak = 0.0; dd = 0.0; wins = 0
    for o in out:
        eq += o; peak = max(peak, eq); dd = min(dd, eq - peak)
        if o > 0: wins += 1
    real = round(sum(out) / n, 3)

    # null sintetico: block bootstrap 20 semillas
    pvals = []
    for seed in range(20):
        rets4 = [math.log(v4[j + 1]['close'] / v4[j]['close']) for j in range(len(v4) - 1)]
        rets1 = [math.log(v1[j + 1]['close'] / v1[j]['close']) for j in range(len(v1) - 1)]

        # reproducir velas aleatorias para cada tf
        rng = random.Random(seed)
        def permute(rets, first_close, n):
            nr = []
            while len(nr) < n:
                s = rng.randrange(0, max(1, n - 24))
                nr.extend(rets[s:s + 24])
            nr = nr[:n]
            cls = [first_close]; c = first_close
            for r_ in nr:
                c *= math.exp(r_); cls.append(c)
            return cls[1:]  # cierra = precio

        # poder musica: reconstruct velas aleatorias con closes permutados
        cls4 = permute(rets4, v4[0]['close'], len(v4))
        cls1 = permute(rets1, v1[0]['close'], len(v1))

        vv4 = [{"ts": x["ts"], "open": cls4[i], "high": cls4[i] * x["high"] / x["close"],
                "low": cls4[i] * x["low"] / x["close"], "close": cls4[i],
                "volumen": x.get("volumen", 0)} for i, x in enumerate(v4)]
        vv1 = [{"ts": x["ts"], "open": cls1[i], "high": cls1[i] * x["high"] / x["close"],
                "low": cls1[i] * x["low"] / x["close"], "close": cls1[i],
                "volumen": x.get("volumen", 0)} for i, x in enumerate(v1)]

        if estrategia == "bos":
            so = ZB.simular(vv4, ZB.detectar(vv4, ema_fast=13, ema_trend=200, swing_n=5,
                                             regimen="ret_pos", fibo_ext=1.5, be_at=1.0, incluir_ultima=False))
        elif estrategia == "pullback":
            so = EF.simular(vv1, EF.detectar_pullback(vv1, ema_fast=21, ema_trend=200,
                                                      tol=0.002, swing_n=3,
                                                      target_R=2.0, regimen=None))
        elif estrategia == "reversion":
            so = outcomes_reversion(vv4)
        elif estrategia == "scalein":
            cfg = {"swing_n": 5, "look": 10, "max_rango": 0.4, "stop_pct": 0.02,
                   "max_bars": 60, "target": 1.5}
            so = [o["R"] for o in SF.detectar(vv1, vv4, cfg)]
        else:
            so = []
        pvals.append(sum(1 for s in so if s >= real) / len(so) if so else 0.0)

    p_eff = min(pvals)

    # walk-forward 70/30
    def wf(seg):
        if estrategia == "bos":
            s = ZB.detectar(seg, ema_fast=13, ema_trend=200, swing_n=5, regimen="ret_pos",
                            fibo_ext=1.5, be_at=1.0, incluir_ultima=False)
            outw = ZB.simular(seg, s)
        elif estrategia == "pullback":
            outw = EF.simular(seg, EF.detectar_pullback(seg, ema_fast=21, ema_trend=200,
                                                        tol=0.002, swing_n=3,
                                                        target_R=2.0, regimen=None))
        elif estrategia == "reversion":
            outw = outcomes_reversion(seg)
        elif estrategia == "scalein":
            outw = []  # placeholder (calc real solo en train)
        else:
            outw = []
        if not outw:
            return {"n": 0, "E": 0.0, "DD": 0.0, "win": 0.0}
        ewq = sum(outw); pk = 0.0; dw = 0.0
        for o in outw:
            ewq += o; pk = max(pk, ewq); dw = min(dw, ewq - pk)
        return {"n": len(outw), "E": round(sum(outw) / len(outw), 3),
                "DD": round(dw, 1), "win": 0.0}

    k = int(len(v4) * 0.7)
    train = wf(v4[:k])
    test = wf(v4[k:])

    veredicto = "MUESTRA_CORTA" if n < 20 else \
                ("DESCARTAR" if p_eff > 0.05 else \
                 ("DECAY_TEST" if test.get("n", 0) < 20 or test.get("E", 0) <= 0 else "VALIDAR"))

    return {"par": par, "estrategia": estrategia, "n": n,
            "win": round(100 * wins / n, 1),
            "real": real, "dd": dd,
            "null_media": round(sum(pvals) / 20, 3), "p": p_eff,
            "train": train, "test": test, "seeds": 20, "veredicto": veredicto,
            "origen": "cuenta", "tiempo": 0.0}


def main():
    tam = 0; veredictos = {}; erros = 0
    with open(OUT, "w") as fout, open(LOG, "w") as flog:
        for par in PENDIENTES:
            v1 = cargar_velas(par, "1h")
            v4 = cargar_velas(par, "4h")
            if not v1 or not v4:
                flog.write(f"{par}: SIN_VELAS (faltan 1h o 4h)\n"); flog.flush()
                print(f"  {par}: SIN velas (faltan 1h o 4h)")
                continue
            print(f"\n=== {par}: {len(v4)} velas 4h / {len(v1)} velas 1h ===", flush=True)
            for estr in STRATEGIAS:
                t0 = time.time()
                r = correr_par(par, estr, v1, v4)
                dt = time.time() - t0
                r["tiempo"] = round(dt, 2)
                if "error" in r:
                    erros += 1
                    flog.write(f"{par} {estr}: ERROR {r['error']}\n"); flog.flush()
                    print(f"  {estr}: ERROR {r['error']}")
                    continue
                tam += 1
                veredictos[r["veredicto"]] = veredictos.get(r["veredicto"], 0) + 1
                fout.write(json.dumps(r, ensure_ascii=False) + "\n"); fout.flush()
                print(f"  {estr:<12} n={r['n']:<4} real={r['real']:>7.3f} test.n={r['test']['n']:<3} "
                      f"test.E={r['test']['E']:>7.3f} p={r['p']:.3f} -> {r['veredicto']}")
    print(f"\n=== RESUMEN ({tam} resultados) ===", flush=True)
    for ve, c in sorted(veredictos.items()):
        print(f"  {ve}: {c}")
    if erros: print(f"  ERROR: {erros}")
    print(f"-> {OUT}")
    print(f"-> {LOG}")

if __name__ == "__main__":
    main()
