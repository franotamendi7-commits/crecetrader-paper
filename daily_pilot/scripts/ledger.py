#!/usr/bin/env python3
"""
LEDGER CANONICO — derivacion READ-ONLY del forward desde los 3 trackers.

NO escribe en los trackers. No los modifica, no los reordena, no "normaliza"
escribiendo: solo lee y produce filas canonicas + cuarentena + metricas.

Fuentes (solo lectura):
  daily_pilot/datos/tracker_paper.json
  daily_pilot/datos/tracker_bos.json
  daily_pilot/datos/tracker_scalein.json

Contrato: daily_pilot/docs/ledger_contract.md

Liga:
  - forward  -> entra a cuarentena y metricas (el unico push de la Etapa 0)
  - replay   -> otra liga (tracker_scalein siempre replay; replay historico)
  - backtest -> otra liga (historico, nunca se mezcla con forward)

Regla de oro del spec 2.1: nada se reescribe; lo legacy se lee, se clasifica,
se muestra. La prohibicion de CERRADA_BOS aplica a filas NUEVAS (Etapa 2), no
a las legacy que ya existen y se marcan legacy_bos_sin_ciclo.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]          # .../YouTubeTradingAgent
DATOS = BASE / "daily_pilot" / "datos"
VELAS = DATOS / "velas"

TF_MS = {"1h": 3_600_000, "4h": 4 * 3_600_000, "1d": 86_400_000}

# (archivo, estrategia que implica tf de trigger, es_scalein)
TRACKERS = (
    ("tracker_paper.json", False, False),
    ("tracker_bos.json", True, False),
    ("tracker_scalein.json", False, True),
)

# Saldo paper de referencia para la convencion de sizing del read model (Etapa 1).
# El ledger NO inventa sizing: solo lo deja null (BOS). El calc. lo hace el read model.
SALDO_PAPER_REF = 300.0
RIEGO_PCT_REF = 0.01


class ContractError(Exception):
    """Error de contrato: una fila nueva viola una regla que no debe pasar (p. ej. CERRADA_BOS)."""


# TF/plan por estrategia (derivado de las tablas de estrategia del spec 709-711, no hardcodeado por fila).
# Solo estrategias presentes en los datos forward (reversion, bos_long); otras -> null + desconocido (regla 286).
_STRATEGY_TF = {
    "reversion": {"tf_senal": "4h", "tf_confirmacion": "4h", "tf_stop": "1h",
                  "label": "Reversión 12% · 4h · stop 1h"},
    "bos_long":  {"tf_senal": "4h", "tf_confirmacion": "1h", "tf_stop": "4h",
                  "label": "BOS 4h+1h"},
}


def _plan_fields(estrategia, direccion, stop_actual, stop_inicial, stop_actual_invalido):
    """Campos TF/plan del ledger (Etapa 0).

    plan_reproducible=None en Etapa 0 (lo calcula la Etapa 1; no se adivina, regla 289).
    plan_origen='snapshot_previo': el plan es el congelado del snapshot (predece al snapshot).
    stop_actual_tf = tf_senal (el stop mostrado vive en la TF de señal salvo trailing 1h).
    """
    m = _STRATEGY_TF.get(estrategia)
    if not m:
        return {"estrategia_label": None, "tf_senal": None, "tf_confirmacion": None,
                "tf_stop": None, "stop_actual_tf": None, "plan_origen": "desconocido",
                "plan_hibrido": False, "plan_reproducible": None, "plan_nota": None,
                "stop_actual_nota": None}
    tf_senal, tf_conf, tf_stop = m["tf_senal"], m["tf_confirmacion"], m["tf_stop"]
    hibrido = tf_stop != tf_senal
    nota = None
    if stop_actual_invalido:
        nota = (f"stop_actual {stop_actual} es el mínimo de la vela {tf_senal} y está por debajo del "
                f"stop_inicial {stop_inicial}; no es un trailing válido para {direccion}; se usa stop_inicial para R")
    plan_nota = (f"Plan congelado del snapshot (señal {tf_senal} / stop {tf_stop}, híbrido); "
                 f"no reproducible por un detector de TF única; se conserva para R/USD; "
                 f"la Etapa 1 calcula plan_reproducible.") if hibrido else None
    return {"estrategia_label": m["label"], "tf_senal": tf_senal, "tf_confirmacion": tf_conf,
            "tf_stop": tf_stop, "stop_actual_tf": tf_senal, "plan_origen": "snapshot_previo",
            "plan_hibrido": hibrido, "plan_reproducible": None, "plan_nota": plan_nota,
            "stop_actual_nota": nota}


# --------------------------------------------------------------------------- #
# Lectura
# --------------------------------------------------------------------------- #
def _load_json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"operaciones": []}


def _sha256(p: Path) -> str:
    import hashlib
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


def tracker_hashes() -> dict:
    """SHA-256 de los 3 trackers. Solo lectura. El validador lo antes/despues."""
    out = {}
    for nombre, _, _ in TRACKERS:
        p = DATOS / nombre
        out[nombre] = {"sha256": _sha256(p), "bytes": p.stat().st_size if p.exists() else 0}
    return out


# --------------------------------------------------------------------------- #
# Utilidades de tiempo / vela
# --------------------------------------------------------------------------- #
def _ms_de_cierre(raw: dict):
    """cerrada_en (ms) desde cierre_ts (paper) o cierre_fecha (bos/scalein)."""
    if raw.get("cierre_ts"):
        return int(raw["cierre_ts"])
    s = (raw.get("cierre_fecha") or "").strip()
    if s:
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
            try:
                return int(_dt.datetime.strptime(s, fmt)
                           .replace(tzinfo=_dt.timezone.utc).timestamp() * 1000)
            except ValueError:
                continue
    return None


def _iso_ms(ms):
    if ms is None:
        return None
    return _dt.datetime.fromtimestamp(ms / 1000, _dt.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")


_VELA_CACHE = {}


def _vela(par: str, tf: str, ts: int):
    """Vela cerrada con ts exacto. None si no existe o no esta cerrada al snapshot."""
    key = (par, tf)
    if key not in _VELA_CACHE:
        p = VELAS / f"{par}_{tf}.json"
        doc = None
        if p.exists():
            try:
                doc = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                doc = None
        _VELA_CACHE[key] = doc
    doc = _VELA_CACHE[key]
    if not doc:
        return None
    for v in doc.get("velas", []):
        if v["ts"] == ts:
            return v
    return None


def _vela_4h_degenerada(par: str, ts: int) -> bool:
    """True si la vela 4h en ts es identica a la 1h (4h parcial / agregado roto).

    Un 4h con exactamente el mismo OHLC que una 1h es imposible en mercado real:
    indica que el archivo 4h agrego una sola vela. En ese caso NO se puede
    concluir que la entrada este fuera de la vela 4h (la vela no es confiable).
    """
    v4 = _vela(par, "4h", ts)
    v1 = _vela(par, "1h", ts)
    if not (v4 and v1):
        return False
    return all(abs(a - b) < 1e-12 for a, b in (
        (v1["open"], v4["open"]), (v1["high"], v4["high"]),
        (v1["low"], v4["low"]), (v1["close"], v4["close"])))


# --------------------------------------------------------------------------- #
# Regla 2: entrada fuera de vela
# --------------------------------------------------------------------------- #
def entrada_fuera_de_vela(par: str, entrada: float, senal_ts: int, raw: dict):
    """-> (flag, motivo, nota).

    Compara `entrada` contra la vela 4h en senal_ts (senal_ts es apertura de vela
    4h tanto en BOS como en paper/scalein). Tolerancia de rango: la entrada debe
    caer dentro de [low, high] de esa vela.

    Dos salvaguardas de honestidad (no fuerzan numeros):
      1) Si el tracker YA dejo una auditoria explicita de entrada no coincidente
         (valida=false + motivo), se respeta: es la evaluacion hecha con la vela
         fresc en el momento (caso DOGE 27/11, hallazgo 28/11).
      2) Si la vela 4h esta degenerada (identica a la 1h, archivo parcial), la
         comprobacion es inconclusa: NO se cuarentena por entrada y se deja una
         nota (evita falso positivo por drift de vela, no por entrada mala).
    """
    v4 = _vela(par, "4h", senal_ts)
    if v4 is None:
        # Sin vela 4h en senal_ts: no se puede verificar -> fuera de vela.
        return True, "entrada_fuera_de_vela", "sin_vela_4h"

    tmot = (raw.get("motivo") or "")
    if raw.get("valida") is False and "entrada" in tmot.lower():
        return True, "entrada_fuera_de_vela", "auditoria_tracker"

    tol = max(1e-4 * abs(entrada), 1e-8)
    if not (v4["low"] - tol <= entrada <= v4["high"] + tol):
        if _vela_4h_degenerada(par, senal_ts):
            return False, None, "velas_4h_parciales"
        return True, "entrada_fuera_de_vela", "fuera_de_rango_4h"

    return False, None, None


# --------------------------------------------------------------------------- #
# Canonicalizacion (4.1)
# --------------------------------------------------------------------------- #
def _normalizar(raw: dict, fuente: str, es_bos: bool) -> dict:
    entrada = float(raw["entrada"])
    stop_inicial = float(raw.get("stop_inicial", raw.get("stop")))
    stop_actual_raw = raw.get("stop_actual")
    stop_actual = float(stop_actual_raw) if stop_actual_raw is not None else stop_inicial
    target = raw.get("target")
    target = float(target) if target is not None else None

    # direccion: stop_inicial < entrada -> LONG; > entrada -> SHORT
    if stop_inicial < entrada:
        direccion = "LONG"
    elif stop_inicial > entrada:
        direccion = "SHORT"
    else:
        direccion = None  # invalido: stop == entrada (lo captura stop_invalido)

    # stop_actual_invalido: empeora el riesgo (LONG: stop_act < stop_init; SHORT: >)
    stop_actual_invalido = False
    if stop_actual is not None and stop_inicial is not None:
        if direccion == "LONG" and stop_actual < stop_inicial:
            stop_actual_invalido = True
        elif direccion == "SHORT" and stop_actual > stop_inicial:
            stop_actual_invalido = True

    # stop_para_riesgo: stop_inicial si invalido; si BE (stop_act==entrada) el
    # riesgo original (evita /0); si no, stop_actual valido.
    if stop_actual_invalido or stop_actual is None:
        stop_para_riesgo = stop_inicial
    elif stop_actual == entrada:
        stop_para_riesgo = stop_inicial  # BE: riesgo original
    else:
        stop_para_riesgo = stop_actual

    # cantidad / riesgo
    if es_bos:
        cantidad = None
        riesgo_usd = None
        riesgo_fuente = None
    else:
        cantidad = raw.get("unidades")
        if cantidad is not None:
            cantidad = float(cantidad)
        riesgo_usd = raw.get("riesgo_usd")
        if riesgo_usd is not None:
            riesgo_usd = float(riesgo_usd)
        riesgo_fuente = "tracker" if riesgo_usd is not None else None

    # estado normalizado (paper parcial+R0 -> PARCIAL_BE)
    estado = raw.get("estado")
    estado_original = estado
    if (not es_bos) and raw.get("parcial") and raw.get("resultado_R") == 0 \
            and estado == "CERRADA_STOP":
        estado = "PARCIAL_BE"

    # legacy_bos_sin_ciclo: solo las 2 BOS legacy con R numeric no-cero
    legacy_bos_sin_ciclo = bool(es_bos and estado == "CERRADA_BOS"
                               and raw.get("resultado_R") is not None
                               and float(raw["resultado_R"]) != 0)

    # salida (best-effort; solo filas cerradas; no criterio de aceptacion Etapa 0)
    cerrada_en = _ms_de_cierre(raw)
    salida = None
    r = raw.get("resultado_R")
    if cerrada_en is not None:
        if estado == "CERRADA_TARGET" and target is not None:
            salida = target
        elif estado in ("CERRADA_STOP", "CERRADA_BOS") and stop_inicial is not None:
            salida = stop_inicial
        elif estado in ("PARCIAL_BE", "BE", "CERRADA_BE", "CERRADA_TIEMPO"):
            salida = stop_inicial if stop_inicial is not None else entrada
        elif r is not None and target is not None and stop_inicial is not None:
            salida = target if float(r) > 0 else (stop_inicial if float(r) < 0 else entrada)

    # resultado_usd = R * riesgo_usd (solo si ambos). BOS -> null (no se infiere).
    resultado_R = raw.get("resultado_R")
    if resultado_R is not None:
        resultado_R = float(resultado_R)
    if resultado_R is not None and riesgo_usd is not None:
        resultado_usd = round(resultado_R * riesgo_usd, 4)
        usd_fuente = "calc"
    else:
        resultado_usd = None
        usd_fuente = None

    actualizado = raw.get("actualizado") or raw.get("emitida")

    _pf = _plan_fields(raw.get("estrategia"), direccion, stop_actual, stop_inicial, stop_actual_invalido)
    _out = {
        "id": raw.get("id"),
        "par": raw.get("par"),
        "display": (raw.get("par") or "").replace("USDT", ""),
        "estrategia": raw.get("estrategia"),
        "modo": "forward" if raw.get("origen") == "forward" else "replay",
        "direccion": direccion,
        "entrada": entrada,
        "stop_inicial": stop_inicial,
        "stop_actual": stop_actual,
        "stop_para_riesgo": stop_para_riesgo,
        "stop_actual_invalido": stop_actual_invalido,
        "target": target,
        "cantidad": cantidad,
        "riesgo_usd": riesgo_usd,
        "riesgo_fuente": riesgo_fuente,
        "estado": estado,
        "estado_original": estado_original,
        "abierta_en": _iso_ms(int(raw["senal_ts"]) + TF_MS["4h"]),  # cierre vela 4h senal
        "cerrada_en": _iso_ms(cerrada_en),
        "cerrada_en_ms": cerrada_en,
        "salida": salida,
        "resultado_R": resultado_R,
        "resultado_usd": resultado_usd,
        "usd_fuente": usd_fuente,
        "valida": None,          # se deriva en cuarentena()
        "motivo_cuarentena": None,
        "legacy_bos_sin_ciclo": legacy_bos_sin_ciclo,
        "fuente": fuente,
        "actualizado": actualizado,
        "senal_ts": int(raw["senal_ts"]),
    }
    _out.update(_pf)
    return _out


# --------------------------------------------------------------------------- #
# Cuarentena (4.2) — precedencia estricta
# --------------------------------------------------------------------------- #
def _evidencia(r: dict) -> int:
    """Cantidad de campos no-null usados para romper empates en duplicados."""
    return sum(1 for k in ("resultado_R", "cerrada_en_ms", "target", "stop_actual",
                          "stop_para_riesgo", "cantidad", "riesgo_usd")
               if r.get(k) is not None)


def _duplicadas(rows: list) -> None:
    """Regla 3: mismo id o mismo (par, senal_ts) -> conservar la primera con mas
    evidencia y mandar el resto a `duplicada`. Las ya-cuarentenas por regla 2
    (entrada) conservan ese motivo (precedencia 2 antes que 3)."""
    grupos = {}
    for r in rows:
        if r["_cuarentena"]:
            continue
        for key in (("id", r["id"]), ("par_senal", r["par"], r["senal_ts"])):
            grupos.setdefault(key, []).append(r)
    for grp in grupos.values():
        if len(grp) <= 1:
            continue
        grp = sorted(grp, key=lambda r: (-_evidencia(r), r["senal_ts"], r["id"]))
        for r in grp[1:]:
            r["_cuarentena"] = True
            r["motivo_cuarentena"] = "duplicada"
            r["valida"] = False


def _solapada(rows: list):
    """Regla 6: ordenar por senal_ts, por par mantener block_until.

    block_until = inf si activa (cerrada_en null), si no cerrada_en.
    senal_ts < block_until -> solapada (< estricto: mismo instante del cierre se permite).
    """
    block_until = {}
    for r in sorted(rows, key=lambda x: (x["senal_ts"], x["id"])):
        prev = block_until.get(r["par"])
        if prev is not None and r["senal_ts"] < prev:
            r["_cuarentena"] = True
            r["motivo_cuarentena"] = "solapada"
            continue
        # acepta y actualiza
        block_until[r["par"]] = 10**30 if r["cerrada_en_ms"] is None else r["cerrada_en_ms"]


def cuarentena(rows: list) -> dict:
    """rows: filas canonicas modo=forward. Devuelve validas/cuarentena/activas.

    Precedencia (spec 4.2): 2 entrada -> 3 duplicada -> 4 stop invalido ->
    5 0R BOS -> 6 solapada -> 7 cierre sin evidencia. La primera que aplica gana.
    Regla 1 (fuera de forward) y regla 8 (legacy BOS valido) no cuarentena:
    build_ledger ya deja solo forward y _normalizar marca legacy_bos_sin_ciclo.
    """
    # reset
    for r in rows:
        r["valida"] = True
        r["motivo_cuarentena"] = None
        r["_cuarentena"] = False

    # Guardia de contrato: CERRADA_BOS solo es valido "al detectar" (cerrada == senal).
    # Un BOS cerrado en otro instante es el bug prohibido (fila nueva o corrupcion).
    for r in rows:
        if r["estado"] == "CERRADA_BOS" and r["cerrada_en_ms"] != r["senal_ts"]:
            raise ContractError(
                f"CERRADA_BOS no al detectar (contrato): {r['id']} "
                f"cerrada={r['cerrada_en_ms']} senal={r['senal_ts']}")

    # 2) entrada fuera de vela
    for r in rows:
        flag, motivo, _n = entrada_fuera_de_vela(
            r["par"], r["entrada"], r["senal_ts"], r["_raw"])
        if flag:
            r["_cuarentena"] = True
            r["motivo_cuarentena"] = motivo
            r["valida"] = False
    # 3) duplicada (mismo id o mismo par+senal_ts)
    _duplicadas(rows)
    # 4) stop inicial del lado equivocado -> stop_invalido
    #    (stop_actual peor NO cuarentena: se marca stop_actual_invalido y se usa stop_inicial)
    for r in rows:
        if r["_cuarentena"]:
            continue
        si = r["stop_inicial"]
        d = r.get("direccion")
        invalido = (si is None
                    or (d == "LONG" and si >= r["entrada"])
                    or (d == "SHORT" and si <= r["entrada"]))
        if invalido:
            r["_cuarentena"] = True
            r["motivo_cuarentena"] = "stop_invalido"
            r["valida"] = False
    # 5) 0R BOS sin evidencia -> duplicada_0R (va antes que solapada, motivo estable)
    for r in rows:
        if r["_cuarentena"]:
            continue
        if (r["estrategia"] == "bos_long" and r["estado"] == "CERRADA_BOS"
                and r["resultado_R"] == 0 and r["cerrada_en_ms"] == r["senal_ts"]):
            r["_cuarentena"] = True
            r["motivo_cuarentena"] = "duplicada_0R"
            r["valida"] = False
    # 6) solapada (entre las no-aun-cuarentenas, en orden de senal_ts)
    _solapada([r for r in rows if not r["_cuarentena"]])
    # 7) cierre sin evidencia (fila cerrada sin R o sin cerrada_en)
    for r in rows:
        if r["_cuarentena"]:
            continue
        if r["estado"] != "ABIERTA" and (r["cerrada_en_ms"] is None or r["resultado_R"] is None):
            r["_cuarentena"] = True
            r["motivo_cuarentena"] = "sin_cierre"
            r["valida"] = False

    for r in rows:
        if r["_cuarentena"]:
            r["valida"] = False

    validas = [r for r in rows if r["valida"] and r["cerrada_en_ms"] is not None]
    activas = [r for r in rows if r["valida"] and r["cerrada_en_ms"] is None]
    cuarentena = [r for r in rows if not r["valida"]]
    # orden deterministico
    validas.sort(key=lambda x: (x["cerrada_en_ms"] or 0, x["id"]))
    cuarentena.sort(key=lambda x: (x["senal_ts"], x["id"]))
    activas.sort(key=lambda x: (x["senal_ts"], x["id"]))
    return {"validas": validas, "activas": activas, "cuarentena": cuarentena}


# --------------------------------------------------------------------------- #
# Metricas (2.3 / 3.1)
# --------------------------------------------------------------------------- #
def compute_metrics(validas: list) -> dict:
    vs = sorted(validas, key=lambda x: (x["cerrada_en_ms"] or 0, x["id"]))
    n = len(vs)
    wins = [r for r in vs if (r["resultado_R"] or 0) > 0]
    losses = [r for r in vs if (r["resultado_R"] or 0) < 0]
    bes = [r for r in vs if (r["resultado_R"] or 0) == 0]
    total_r = round(sum((r["resultado_R"] or 0) for r in vs), 4)
    # drawdown cronologico (por cierre), peak-trough
    peak = 0.0
    eq = 0.0
    dd = 0.0
    for r in vs:
        eq += (r["resultado_R"] or 0)
        peak = max(peak, eq)
        dd = min(dd, eq - peak)
    # USD parcial: solo filas con riesgo_usd (paper). BOS -> null (no se infiere).
    usds = [r["resultado_usd"] for r in vs if r["resultado_usd"] is not None]
    gan = sum(r["resultado_R"] for r in wins)
    per = abs(sum(r["resultado_R"] for r in losses))
    pf = round(gan / per, 4) if per else None
    return {
        "n": n,
        "wins": len(wins),
        "losses": len(losses),
        "be": len(bes),
        "win_rate": round(len(wins) / n, 4) if n else None,
        "total_r": total_r,
        "expectancy_r": round(total_r / n, 4) if n else None,
        "profit_factor": pf,
        "max_drawdown_r": round(dd, 4),
        "usd_parcial": round(sum(usds), 4) if usds else None,
        "usd_filas": len(usds),
        "usd_faltantes": n - len(usds),
    }


# --------------------------------------------------------------------------- #
# Orquestador
# --------------------------------------------------------------------------- #
def build_ledger(include_otra_liga=True) -> dict:
    """Lee los 3 trackers (solo lectura), canonicaliza, cuarentena forward, metricas."""
    todas = []
    hashes = tracker_hashes()
    for nombre, es_bos, es_scalein in TRACKERS:
        p = DATOS / nombre
        doc = _load_json(p)
        for raw in doc.get("operaciones", []):
            if raw.get("origen") != "forward":
                continue
            if es_scalein:
                # scale-in es replay/backtest siempre: nunca entra al forward
                continue
            todas.append(_normalizar(raw, nombre, es_bos))

    # modos: las filas forward de los 3 trackers; scalein nunca es forward (replay).
    forward = [r for r in todas if r["modo"] == "forward"]
    total_ops = 0
    for nombre, _es_bos, _ in TRACKERS:
        total_ops += len(_load_json(DATOS / nombre).get("operaciones", []))
    otra_liga_n = total_ops - len(forward)

    # la regla 2 necesita el raw del tracker (valida/motivo) para la auditoria
    _raws = {}
    for nombre, es_bos, _ in TRACKERS:
        for raw in _load_json(DATOS / nombre).get("operaciones", []):
            if raw.get("origen") == "forward":
                _raws[raw.get("id")] = raw
    for r in forward:
        r["_raw"] = _raws.get(r["id"], {})

    q = cuarentena(forward)
    metrics = compute_metrics(q["validas"])

    # saca claves internas del payload publico
    def _pub(r):
        return {k: v for k, v in r.items() if not k.startswith("_")}

    return {
        "meta": {
            "generado_en": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "snapshot_ts": 1796565900000,
            "paper_only": True,
            "fuentes": ["tracker_paper.json", "tracker_bos.json", "tracker_scalein.json"],
            "tracks_sha256": hashes,
            "otra_liga": {
                "ops_excluidas": otra_liga_n,
                "nota": "replay/backtest: otra liga, no forward (regla 1). No entran a metricas.",
            },
        },
        "counts": {
            "forward": len(forward),
            "activas": len(q["activas"]),
            "cerradas": len(q["validas"]) + len(q["cuarentena"]),
            "validas": len(q["validas"]),
            "cuarentena": len(q["cuarentena"]),
        },
        "validas": [_pub(r) for r in q["validas"]],
        "activas": [_pub(r) for r in q["activas"]],
        "cuarentena": [_pub(r) for r in q["cuarentena"]],
        "metrics": metrics,
    }


if __name__ == "__main__":
    import sys
    led = build_ledger()
    print("counts:", led["counts"])
    print("metrics:", json.dumps(led["metrics"], ensure_ascii=False, indent=1))
    print("cuarentena:")
    for r in led["cuarentena"]:
        print("  ", r["id"], r["motivo_cuarentena"])
    sys.exit(0)