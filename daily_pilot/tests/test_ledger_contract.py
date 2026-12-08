"""Tests del contrato de ledger (Etapa 0). Read-only: no escriben trackers ni snapshot."""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ledger  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
DATOS = RAIZ / "daily_pilot" / "datos"
SNAP = DATOS / "audit_snapshot.json"


def _sha_disk(nombre):
    return hashlib.sha256((DATOS / nombre).read_bytes()).hexdigest()


def test_ledger_no_escribe_trackers():
    """Construir el ledger no toca los trackers: los sha en disco siguen igual."""
    antes = {n: _sha_disk(n) for n in ledger.tracker_hashes()}
    ledger.build_ledger()
    after = {n: _sha_disk(n) for n in antes}
    assert antes == after, "construir el ledger modificó los trackers"


def test_fixture_counts():
    """Conteos consistentes y derivados (no pinneados a un estado)."""
    led = ledger.build_ledger()
    c = led["counts"]
    assert c["forward"] == c["activas"] + c["cerradas"], c
    assert c["cerradas"] == c["validas"] + c["cuarentena"], c
    assert c["forward"] == (len(led["validas"]) + len(led["activas"]) + len(led["cuarentena"])), c


def test_fixture_motivos_cuarentena():
    """La cuarentena suma por motivos y todos son motivos validos (no pinneado)."""
    led = ledger.build_ledger()
    cc = Counter(r["motivo_cuarentena"] for r in led["cuarentena"])
    assert sum(cc.values()) == len(led["cuarentena"]), cc
    assert set(cc) <= {"entrada_fuera_de_vela", "duplicada_0R", "solapada", "sin_cierre"}, cc


def test_fixture_metrics():
    """Metricas derivadas de las validas (recalculadas, no hardcodeadas)."""
    led = ledger.build_ledger()
    m, vs = led["metrics"], led["validas"]
    total = round(sum((r["resultado_R"] or 0) for r in vs), 4)
    wins = sum(1 for r in vs if (r["resultado_R"] or 0) > 0)
    losses = sum(1 for r in vs if (r["resultado_R"] or 0) < 0)
    be = sum(1 for r in vs if (r["resultado_R"] or 0) == 0)
    assert m["n"] == len(vs), (m["n"], len(vs))
    assert (m["wins"], m["losses"], m["be"]) == (wins, losses, be), (m, vs)
    assert abs(m["total_r"] - total) < 1e-9, (m["total_r"], total)
    usd = round(sum(r["resultado_usd"] for r in vs if r["resultado_usd"] is not None), 4)
    if usd:
        assert abs(m["usd_parcial"] - usd) < 1e-9, (m["usd_parcial"], usd)


def test_cuarentena_ids_unicos_y_que_suman():
    """Cuarentena: ids unicos y la cuenta cuadra con counts (no pinneado)."""
    led = ledger.build_ledger()
    ids = [r["id"] for r in led["cuarentena"]]
    assert len(ids) == len(set(ids)), "cuarentena con ids duplicados"
    assert len(ids) == led["counts"]["cuarentena"], (len(ids), led["counts"]["cuarentena"])


def test_usdbrl_activa_stops_y_calc():
    led = ledger.build_ledger()
    usd = [r for r in led["activas"] if r["par"] == "USDBRL"]
    assert len(usd) == 1
    r = usd[0]
    # entrada 5.5947, plan stop 5.4762, stop_actual trailed a la entrada (BE)
    assert r["entrada"] == 5.5947
    assert r["stop_inicial"] == 5.4762 and r["stop_para_riesgo"] == 5.4762
    assert r["stop_actual"] == 5.5947  # trailing a la entrada (BE)
    assert r["stop_actual"] >= r["entrada"]
    riesgo = ledger.SALDO_PAPER_REF * ledger.RIEGO_PCT_REF
    qty = round(riesgo / (r["entrada"] - r["stop_para_riesgo"]), 2)
    assert qty == 25.32, qty


def test_duplicada_misma_senal():
    """La misma señal emitida dos veces se cuarentena como duplicada_0R (SOLUSDT)."""
    led = ledger.build_ledger()
    dup = [r for r in led["cuarentena"] if r["motivo_cuarentena"] == "duplicada_0R"]
    assert len(dup) == 1
    assert dup[0]["par"] == "USDBRL"


def test_determinismo():
    """build_ledger() es determinista: dos veces, mismo objeto."""
    assert ledger.build_ledger() == ledger.build_ledger()


def test_snapshot_es_prefijo_intacto():
    """El snapshot es una REFERENCIA (prefijo intacto), no un pin exacto: sus trades
    cerrados siguen intactos y las activas siguen igual o se cerraron (avance legítimo)."""
    import validar_ledger as vl
    snap = json.loads(SNAP.read_text(encoding="utf-8"))
    fresh = ledger.build_ledger()
    ok, problemas = vl._prefijo_intacto(fresh, snap)
    assert ok, problemas


def _row(**kw):
    """Fila canonica sintetica: XRPUSDT 0.7214 en la vela 4h de 1796414400000 (vela real)."""
    base = {
        "id": "TEST", "par": "XRPUSDT", "display": "XRP", "estrategia": "paper",
        "modo": "forward", "direccion": "LONG", "entrada": 0.7214,
        "stop_inicial": 0.70, "stop_actual": 0.70, "stop_para_riesgo": 0.70,
        "stop_actual_invalido": False, "target": None, "cantidad": 1.0,
        "riesgo_usd": 1.0, "riesgo_fuente": "tracker", "estado": "CERRADA_TARGET",
        "estado_original": "CERRADA_TARGET", "abierta_en": None,
        "cerrada_en": None, "cerrada_en_ms": 1796428800000, "salida": None,
        "resultado_R": 1.0, "resultado_usd": 1.0, "usd_fuente": "calc",
        "valida": True, "motivo_cuarentena": None, "legacy_bos_sin_ciclo": False,
        "fuente": "tracker_paper.json", "actualizado": None, "senal_ts": 1796414400000,
        "_raw": {},
    }
    base.update(kw)
    return base


def test_duplicado_misma_senal_cuarentena():
    """Regla 3: misma (par, senal_ts) -> el resto va a `duplicada` (no al forward)."""
    a = _row(id="DUP-A")
    b = _row(id="DUP-B")
    q = ledger.cuarentena([a, b])
    assert len(q["validas"]) == 1 and len(q["cuarentena"]) == 1, (q["validas"], q["cuarentena"])
    assert q["cuarentena"][0]["motivo_cuarentena"] == "duplicada"


def test_stop_invalido_lado_equivocado():
    """Regla 4: stop del lado equivocado -> cuarentena stop_invalido (LONG y SHORT)."""
    lon = _row(id="BAD-LONG", stop_inicial=0.73)  # LONG con stop >= entrada
    q = ledger.cuarentena([lon])
    assert q["cuarentena"][0]["motivo_cuarentena"] == "stop_invalido"
    shr = _row(id="BAD-SHORT", direccion="SHORT", stop_inicial=0.70)  # SHORT con stop <= entrada
    q2 = ledger.cuarentena([shr])
    assert q2["cuarentena"][0]["motivo_cuarentena"] == "stop_invalido"


def test_sin_cierre():
    """Regla 7: fila cerrada sin resultado_R -> sin_cierre (no entra a metricas)."""
    r = _row(id="SIN-CIERRE", estado="CERRADA_STOP", resultado_R=None)
    q = ledger.cuarentena([r])
    assert q["cuarentena"][0]["motivo_cuarentena"] == "sin_cierre"
    assert q["validas"] == []


def test_cerrada_bos_no_al_detectar_levanta():
    """Contrato: CERRADA_BOS no al detectar (cerrada != senal) -> ContractError."""
    r = _row(id="BOS-BAD", estrategia="bos_long", estado="CERRADA_BOS",
             cerrada_en_ms=1796428800000)  # != senal_ts 1796414400000
    try:
        ledger.cuarentena([r])
    except ledger.ContractError as e:
        assert "CERRADA_BOS" in str(e)
    else:
        raise AssertionError("se esperaba ContractError por CERRADA_BOS no al detectar")


def test_xrp_cerrado_clasificado_en_validas():
    """Tracker avanzó: XRPUSDT-1796414400000 pasó a CERRADA_TARGET en validas (R 0.7768),
    no en activas ni cuarentena (antes: activa con stop_actual peor)."""
    led = ledger.build_ledger()
    x = next((r for r in led["validas"] if r["id"] == "XRPUSDT-1796414400000"), None)
    assert x is not None, "XRPUSDT-1796414400000 no está en validas"
    assert x["estado"] == "CERRADA_TARGET"
    assert abs(x["resultado_R"] - 0.7768) < 1e-9
    assert x["id"] not in {r["id"] for r in led["activas"]}
    assert x["id"] not in {r["id"] for r in led["cuarentena"]}


def test_tf_plan_activas_spec():
    """Acceptance 855-856: campos TF/plan de la activa actual (solo USDBRL; XRP cerrado)."""
    led = ledger.build_ledger()
    # XRP ya no es activa: está cerrada en validas
    assert not any(r["par"] == "XRPUSDT" and r["id"] == "XRPUSDT-1796414400000" for r in led["activas"])
    assert any(r["id"] == "XRPUSDT-1796414400000" for r in led["validas"])
    # USDBRL (única activa): BE, tf 4h/1h/4h, plan snapshot_previo no híbrido
    usd = next(r for r in led["activas"] if r["par"] == "USDBRL")
    assert usd["tf_senal"] == "4h" and usd["tf_confirmacion"] == "1h" and usd["tf_stop"] == "4h"
    assert usd["stop_actual_tf"] == "4h"
    assert usd["plan_origen"] == "snapshot_previo" and usd["plan_hibrido"] is False
    assert usd["plan_reproducible"] is None
    assert usd["stop_para_riesgo"] == 5.4762
    assert usd["stop_actual"] == 5.5947 and usd["stop_actual_invalido"] is False


if __name__ == "__main__":
    fallos = 0
    total = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            total += 1
            try:
                fn()
                print(f"ok   {name}")
            except Exception as e:  # noqa: BLE001
                fallos += 1
                print(f"FALL {name}: {e}")
    print(f"\n{'FALLÓ' if fallos else 'OK'} — {total} tests, {fallos} fallos")
    sys.exit(1 if fallos else 0)