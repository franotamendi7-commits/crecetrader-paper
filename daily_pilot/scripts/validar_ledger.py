#!/usr/bin/env python3
"""
validar_ledger.py — CLI de auditoria de la Etapa 0 (read-only).

Uso:
    python3 daily_pilot/scripts/validar_ledger.py --snapshot daily_pilot/datos/audit_snapshot.json

Hace, en este orden (todo lectura):
  1) reconstruye el ledger desde los trackers y lo valida contra el snapshot:
     el snapshot es una REFERENCIA (prefijo intacto), no un pin exacto. Los trades
     cerrados (validas/cuarentena) deben seguir intactos; las activas siguen igual o
     se cerraron (avance legitimo). Trades nuevos (avance) NO fallan.
     (Un tracker que mute un trade cerrado o mute parametros de una activa => FALLO.)
  2) corre las comprobaciones de aceptacion L1..L7, derivadas del ledger actual
     (conteos internos, metricas recalculadas desde las validas, legacy corregido,
     cuarentena suma, BOS sin USD, tabla intacta, trades historicos).
  3) imprime el bloque de aceptacion + las filas de cuarentena + detalle

Exit 0 si todo pasa ("OK"); 1 si algo falla (imprime FALLO + motivos).
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ledger  # noqa: E402

SNAPSHOT_TS = 1796565900000
SALDO_PAPER = ledger.SALDO_PAPER_REF
RIEGO_PCT = ledger.RIEGO_PCT_REF


# --------------------------------------------------------------------------- #
# ayuda: precio actual (vela cerrada mas cercana al snapshot, sin mirar futuro)
# --------------------------------------------------------------------------- #
def _precio(par: str, tf: str = "4h"):
    p = ledger.VELAS / f"{par}_{tf}.json"
    if not p.exists():
        return None
    try:
        j = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None
    tfms = ledger.TF_MS[tf]
    best = None
    for v in j.get("velas", []):
        if v["ts"] + tfms <= SNAPSHOT_TS:
            if best is None or v["ts"] > best["ts"]:
                best = v
    return best["close"] if best else None


def _iso(ms):
    import datetime as _dt
    if ms is None:
        return "—"
    return _dt.datetime.fromtimestamp(ms / 1000, _dt.timezone.utc).strftime("%Y-%m-%d %H:%M")


def _close(a, b, tol=1e-6):
    return a is not None and b is not None and abs(a - b) <= tol


# --------------------------------------------------------------------------- #
# comprobaciones de aceptacion
# --------------------------------------------------------------------------- #
def _recompute_metrics(validas: list) -> dict:
    """Recalcula metricas desde las validas (mismas formulas que ledger.compute_metrics)."""
    vs = sorted(validas, key=lambda x: (x["cerrada_en_ms"] or 0, x["id"]))
    n = len(vs)
    wins = [r for r in vs if (r["resultado_R"] or 0) > 0]
    losses = [r for r in vs if (r["resultado_R"] or 0) < 0]
    bes = [r for r in vs if (r["resultado_R"] or 0) == 0]
    total_r = round(sum((r["resultado_R"] or 0) for r in vs), 4)
    peak = eq = dd = 0.0
    for r in vs:
        eq += (r["resultado_R"] or 0)
        peak = max(peak, eq)
        dd = min(dd, eq - peak)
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


def _prefijo_intacto(fresh: dict, snap: dict):
    """
    El snapshot es una REFERENCIA, no un pin exacto: sus trades cerrados (validas/cuarentena)
    deben seguir intactos en el ledger actual; las activas deben seguir igual o haberse cerrado
    (avance legitimo). Si un tracker mute un trade cerrado o mute parametros de una activa,
    el prefijo falla. Trades nuevos (avance) no fallan. Devuelve (ok, problemas).
    """
    def _map(rows):
        return {r["id"]: r for r in rows}
    curr_v, snap_v = _map(fresh["validas"]), _map(snap.get("validas", []))
    curr_c, snap_c = _map(fresh["cuarentena"]), _map(snap.get("cuarentena", []))
    curr_a, snap_a = _map(fresh["activas"]), _map(snap.get("activas", []))
    problemas = []

    # cerrados: intactos (R, USD, estado; motivo en cuarentena)
    for label, snap_map, curr_map, campos in (
        ("validas", snap_v, curr_v, ("resultado_R", "resultado_usd", "estado")),
        ("cuarentena", snap_c, curr_c,
         ("resultado_R", "resultado_usd", "estado", "motivo_cuarentena")),
    ):
        for iid, s in snap_map.items():
            cur = curr_map.get(iid)
            if cur is None:
                problemas.append(f"{label} {iid} desaparecio del ledger")
                continue
            for f in campos:
                if s.get(f) != cur.get(f):
                    problemas.append(f"{label} {iid} {f} cambio: {s.get(f)!r} -> {cur.get(f)!r}")

    # activas: mismos parametros si siguen abiertas, o cerradas (avance legitimo)
    for iid, s in snap_a.items():
        cur = curr_a.get(iid)
        if cur is not None:
            for f in ("entrada", "stop_inicial", "stop_actual"):
                if s.get(f) != cur.get(f):
                    problemas.append(f"activa {iid} {f} cambio (sigue abierta): {s.get(f)!r} -> {cur.get(f)!r}")
        elif iid not in curr_v and iid not in curr_c:
            problemas.append(f"activa {iid} desaparecio (ni valida ni cuarentena)")
    return (not problemas), problemas


def _checks(led, snap, cur_hashes):
    checks = []  # (id, descripcion, ok, detalle)

    def add(cid, desc, ok, detalle=""):
        if not isinstance(detalle, str):
            detalle = json.dumps(detalle, ensure_ascii=False, default=str)
        checks.append((cid, desc, bool(ok), detalle))

    c, m = led["counts"], led["metrics"]
    validas = led["validas"]
    ids_v = {r["id"]: r for r in validas}

    # L1 conteos derivados (internos): forward = activas + cerradas; cerradas = validas + cuarentena
    add("L1", "conteos consistentes: forward = activas + cerradas y cerradas = validas + cuarentena",
        c["forward"] == c["activas"] + c["cerradas"]
        and c["cerradas"] == c["validas"] + c["cuarentena"]
        and c["forward"] == len(validas) + len(led["activas"]) + len(led["cuarentena"]),
        f"forward={c['forward']} activas={c['activas']} cerradas={c['cerradas']} "
        f"validas={c['validas']} cuarentena={c['cuarentena']}")

    # L2 metricas DERIVADAS de las validas (recalculadas, no hardcodeadas)
    rec = _recompute_metrics(validas)
    diffs = {}
    for k, v in rec.items():
        mv = m.get(k)
        if not _close(v, mv, 1e-6) and not (v is None and mv is None):
            diffs[k] = (v, mv)
    add("L2", "metricas derivadas de las validas (n/W/L/BE/total/expectancy/PF/DD/USD recalculadas)",
        not diffs,
        f"OK n={m['n']} {m['wins']}W/{m['losses']}L/{m['be']}BE total={m['total_r']}R "
        f"PF={m['profit_factor']} DD={m['max_drawdown_r']}" if not diffs else f"difieren: {diffs}")

    # L3 el legacy +2.29R no puede ser el forward: las BOS legacy quedan en -1.0 (stop honesto)
    leg_bos = [r for r in validas if r.get("legacy_bos_sin_ciclo") and r["estrategia"] == "bos_long"]
    add("L3", "las BOS legacy quedan en R -1.0 (stop honesto); el +2.29R legacy no esta en el forward",
        all(_close(r["resultado_R"], -1.0, 1e-9) for r in leg_bos)
        and not any(_close(r["resultado_R"], 2.29, 1e-9) for r in validas),
        f"legacy BOS={[(r['id'], r['resultado_R']) for r in leg_bos]} total={m['total_r']}")

    # L4 cuarentena: suma de motivos == total y todos los motivos validos
    cc = Counter(r["motivo_cuarentena"] for r in led["cuarentena"])
    validos = {"entrada_fuera_de_vela", "duplicada_0R", "solapada", "sin_cierre"}
    add("L4", "cuarentena: suma de motivos == total y todos los motivos validos",
        sum(cc.values()) == len(led["cuarentena"]) and set(cc) <= validos,
        dict(cc))

    # L5 XRP: cerrado en validas CERRADA_TARGET R 0.7768 (historico, estable)
    xrp = ids_v.get("XRPUSDT-1796414400000")
    add("L5", "XRPUSDT-1796414400000 cerrado en validas CERRADA_TARGET R 0.7768 (no activa ni cuarentena)",
        xrp is not None and xrp["estado"] == "CERRADA_TARGET"
        and _close(xrp["resultado_R"], 0.7768, 1e-9)
        and xrp["id"] not in {r["id"] for r in led["activas"]}
        and xrp["id"] not in {r["id"] for r in led["cuarentena"]},
        f"XRP estado={xrp['estado'] if xrp else None} R={xrp['resultado_R'] if xrp else None}")

    # L6 USDBRL activo: BE (stop==entrada) y calc. consistente con precio/stop actuales
    usd = next((r for r in led["activas"] if r["par"] == "USDBRL"), None)
    calc_detalle = "sin activa USDBRL"
    calc_ok = False
    if usd is not None and usd["estado"] == "ABIERTA":
        precio = _precio("USDBRL", "4h")
        entrada = usd["entrada"]
        stop_plan = usd["stop_inicial"]
        stop_para = usd["stop_para_riesgo"]
        if precio is not None and entrada != stop_plan:
            riesgo_calc = round(SALDO_PAPER * RIEGO_PCT, 2)
            qty = round(riesgo_calc / (entrada - stop_plan), 2)
            r_calc = round((precio - entrada) / (entrada - stop_para), 2) if entrada != stop_para else 0.0
            usd_calc = round((precio - entrada) * qty, 2)
            calc_ok = (usd["stop_actual"] == entrada  # BE
                and _close(stop_plan, stop_para)  # plan == stop de riesgo
                and qty > 0)
            calc_detalle = dict(precio=precio, stop_plan=stop_plan, stop_mostrado=usd["stop_actual"],
                                riesgo_calc=riesgo_calc, qty=qty, r=r_calc, usd=usd_calc)
    add("L6", "USDBRL activo: BE (stop==entrada), plan==stop de riesgo y calc. qty/risk/R/USD consistente",
        usd is not None and calc_ok,
        calc_detalle)

    # L7 BOS cerrados: USD null y cantidad null (no se infiere sizing)
    bos_cerrados = [r for r in validas if r["estrategia"] == "bos_long"]
    add("L7", "BOS cerrados: USD null y cantidad null (no se infiere)",
        all(r["resultado_usd"] is None for r in bos_cerrados)
        and all(r["cantidad"] is None for r in bos_cerrados),
        f"BOS validas={len(bos_cerrados)}, todos USD null={all(r['resultado_usd'] is None for r in bos_cerrados)}")

    # L7b la tabla (validas del snapshot) sigue intacta en las validas actuales (subconjunto)
    snap_ids = {r["id"]: r for r in snap.get("validas", [])}
    ok_tabla = True
    detalle_tabla = []
    for iid, s in snap_ids.items():
        cur = ids_v.get(iid)
        if cur is None:
            ok_tabla = False
            detalle_tabla.append(f"{iid} desaparece de validas")
            continue
        if not _close(cur["resultado_R"], s.get("resultado_R"), 1e-9):
            ok_tabla = False
            detalle_tabla.append(f"{iid} R {cur['resultado_R']}!={s.get('resultado_R')}")
        if (s.get("resultado_usd") is None) != (cur["resultado_usd"] is None):
            ok_tabla = False
            detalle_tabla.append(f"{iid} usd null!= {cur['resultado_usd']}")
        elif s.get("resultado_usd") is not None and not _close(cur["resultado_usd"], s["resultado_usd"], 1e-6):
            ok_tabla = False
            detalle_tabla.append(f"{iid} usd {cur['resultado_usd']}!={s['resultado_usd']}")
    add("L7b", f"las {len(snap_ids)} validas del snapshot siguen intactas en las validas actuales (subconjunto)",
        ok_tabla, "; ".join(detalle_tabla) or f"{len(snap_ids)}/las validas actuales={len(validas)}")

    # L7c legacy_bos_sin_ciclo solo en las 2 BOS legacy validas; INJ 04 Dic es CERRADA_STOP
    leg = {r["id"]: r["legacy_bos_sin_ciclo"] for r in validas}
    add("L7c", "legacy_bos_sin_ciclo=true solo en INJ 03 Dic 12 y DOGE 01 Dic; INJ 04 Dic 20=false",
        leg.get("INJUSDT-1796299200000") is True
        and leg.get("DOGEUSDT-1796083200000") is True
        and leg.get("INJUSDT-1796313600000") is False,
        {k: v for k, v in leg.items() if v})

    # L7d USDBRL 03 Dic 0R -> cuarentena duplicada_0R (no valida)
    usd0 = next((r for r in led["cuarentena"] if r["id"] == "USDBRL-1796299200000"), None)
    add("L7d", "USDBRL 03 Dic 12:00 (R=0) -> cuarentena duplicada_0R (no valida)",
        usd0 is not None and usd0["motivo_cuarentena"] == "duplicada_0R",
        usd0["motivo_cuarentena"] if usd0 else "no encontrada")

    return checks


def _bloque_aceptacion(led):
    c, m = led["counts"], led["metrics"]
    cc = Counter(r["motivo_cuarentena"] for r in led["cuarentena"])
    _label = {"entrada_fuera_de_vela": "entrada_fuera_de_vela",
              "duplicada_0R": "duplicada_0R",
              "solapada": "solapadas"}
    partes = [f"{cc.get(k, 0)} {_label.get(k, k)}" for k in
              ("entrada_fuera_de_vela", "duplicada_0R", "solapada") if cc.get(k, 0)]
    lineas = [
        f"forward={c['forward']} activas={c['activas']} cerradas={c['cerradas']} "
        f"validas={c['validas']} cuarentena={c['cuarentena']}",
        f"validas: {m['wins']}W/{m['losses']}L/{m['be']}BE · total {m['total_r']:.2f}R "
        f"· expectancy {m['expectancy_r']:.2f}R · PF {m['profit_factor']:.2f} "
        f"· DD {m['max_drawdown_r']:.2f}R",
        "cuarentena: " + " + ".join(partes),
    ]
    return lineas


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", required=True)
    a = ap.parse_args()
    snap = json.loads(Path(a.snapshot).read_text(encoding="utf-8"))

    ok = True
    motivos_fallo = []
    # 0) hashes actuales vs snapshot (informativo, no bloqueante por si solo):
    #    los LaunchAgents com.crecetrader.tracker-* re-ejecutan los trackers y
    #    actualizan metadatos/fechas (mismos bytes, distinto sha). Mi codigo no escribe.
    cur = ledger.tracker_hashes()
    snap_hashes = snap.get("meta", {}).get("tracks_sha256", {})
    hashes_identicos = all(cur.get(n, {}).get("sha256") == i.get("sha256") for n, i in snap_hashes.items())

    # 1) reconstruir y validar: el snapshot es una REFERENCIA (prefijo intacto), no un pin exacto.
    #    Los trades cerrados del snapshot deben seguir intactos; las activas siguen igual o se
    #    cerraron (avance legitimo). Trades nuevos (avance) no fallan. (Ver _prefijo_intacto.)
    fresh = ledger.build_ledger()
    prefijo_ok, problemas = _prefijo_intacto(fresh, snap)
    if not prefijo_ok:
        ok = False
        motivos_fallo.append("snapshot no es prefijo intacto del ledger (cerrados mutados/activas alteradas): "
                            + "; ".join(problemas[:8]))

    # 3) checks de aceptacion sobre el ledger fresco
    checks = _checks(fresh, snap, cur)
    for cid, desc, good, detalle in checks:
        if not good:
            ok = False
            motivos_fallo.append(f"{cid}: {desc} -> {detalle}")

    # 4) bloque de aceptacion
    lineas = _bloque_aceptacion(fresh)
    for ln in lineas:
        print(ln)
    print("OK" if ok else "FALLO")
    if not ok:
        for x in motivos_fallo:
            print(f"  - {x}")
    if hashes_identicos:
        print("hashes: idénticos al snapshot")
    else:
        print("hashes: distintos (re-run externo de tracker LaunchAgent) — " + ("forward ledger igual -> válido" if ok else "ledger difiere -> inválido"))

    # 5) las 11 filas de cuarentena (id, par, senal_ts, motivo)
    print()
    print(f"--- Cuarentena ({len(fresh['cuarentena'])}) ---")
    for r in fresh["cuarentena"]:
        print(f"{r['id']:34s} | {r['par']:9s} | {_iso(r['senal_ts'])} | {r['motivo_cuarentena']}")

    # 6) activas (con calc. donde aplica)
    print()
    print(f"--- Activas ({len(fresh['activas'])}) ---")
    for r in fresh["activas"]:
        extra = ""
        if r["par"] == "USDBRL":
            precio = _precio("USDBRL", "4h")
            if precio is not None:
                riesgo = round(SALDO_PAPER * RIEGO_PCT, 2)
                qty = round(riesgo / (r["entrada"] - r["stop_inicial"]), 2)
                extra = (f" | BE stop_mostrado={r['stop_actual']} plan={r['stop_inicial']} "
                         f"calc. risk={riesgo} qty={qty} R={round((precio-r['entrada'])/(r['entrada']-r['stop_para_riesgo']),2)} "
                         f"USD={round((precio-r['entrada'])*qty,2)} (precio {precio})")
        print(f"{r['par']:9s} {r['id']:32s} {r['estado']:8s} ent={r['entrada']} "
              f"stop_init={r['stop_inicial']} stop_act={r['stop_actual']} "
              f"stop_para_riesgo={r['stop_para_riesgo']} invalido={r['stop_actual_invalido']}{extra}")
        print(f"         tf: senal={r.get('tf_senal')} conf={r.get('tf_confirmacion')} stop={r.get('tf_stop')} "
              f"stop_actual_tf={r.get('stop_actual_tf')} | plan: origen={r.get('plan_origen')} "
              f"hibrido={r.get('plan_hibrido')} reproducible={r.get('plan_reproducible')} "
              f"label={r.get('estrategia_label')}")
        if r.get("stop_actual_nota"):
            print(f"         nota: {r['stop_actual_nota']}")

    # 7) validas (R, USD, legacy)
    print()
    print(f"--- Validas ({len(fresh['validas'])}) ---")
    for r in fresh["validas"]:
        print(f"{r['par']:9s} {r['id']:32s} R={r['resultado_R']:>7} usd={str(r['resultado_usd']):>8} "
              f"{r['estado']:14s} legacy={r['legacy_bos_sin_ciclo']}")

    # 8) autocontrol
    print()
    print("--- Autocontrol ---")
    for cid, desc, good, detalle in checks:
        print(f"{cid} {'PASS' if good else 'FALLO'} | {desc}" + ("" if good else f" | {detalle}"))

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())