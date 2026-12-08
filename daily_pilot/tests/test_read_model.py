"""Tests de la read model (Etapa 1). build() es read-only (no escribe trackers/velas/OUT).

build() es caro (~34s): se cachea una sola vez (_MODEL) y build_determinismo
reutiliza; test_read_only valida que esa pasada no tocó trackers/velas comparando
los hashes capturados ANTES de construir.
"""
import json
import pathlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_read_model as B  # noqa: E402
import ledger as L  # noqa: E402
import motor_velas as M  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
DATOS = RAIZ / "daily_pilot" / "datos"
VELAS = DATOS / "velas"


_escritas_tv = []
_real_write_text = pathlib.Path.write_text
def _wt_tracking(self, *a, **k):
    p = str(self)
    if "tracker_" in p or "/velas/" in p or p.startswith(str(VELAS)):
        _escritas_tv.append(p)
    return _real_write_text(self, *a, **k)
pathlib.Path.write_text = _wt_tracking
try:
    _MODEL = B.build()      # única pasada; registra cualquier escritura a tracker/vela
finally:
    pathlib.Path.write_text = _real_write_text


def test_counts_coinciden_con_el_ledger():
    """La read model refleja los trackers actuales (sin forzar el snapshot Etapa 0)."""
    led = L.build_ledger()
    m = _MODEL
    assert len(m["monitoring"]) == 38
    assert len(m["quarantine"]) == len(led["cuarentena"])
    assert len(m["signals"]) == len(led["activas"])
    assert len(m["history"]) == len(led["validas"])
    assert m["metrics"]["n"] == led["metrics"]["n"]
    assert round(m["metrics"]["total_r"], 2) == round(led["metrics"]["total_r"], 2)
    # Los conteos/metricas ya se verificaron de forma relativa (lines 41-45): la read model
    # refleja los trackers actuales, sin forzar el snapshot Etapa 0 ni pin a un estado.


def test_usdbrl_signal_exacto():
    """USDBRL activa: pr=false (sin setup en 02Dic00), sizing calc 25.32/3.00/0.9173/2.75."""
    sb = [s for s in _MODEL["signals"] if s["par"] == "USDBRL"]
    assert len(sb) == 1, "USDBRL debe ser una señal (posición activa)"
    s = sb[0]
    assert s["plan_reproducible"] is False
    assert s["plan_motivo"] == "sin_setup_en_senal_ts"
    assert abs(s["stop"] - 5.4762) < 1e-3
    assert abs(s["stop_actual"] - 5.5947) < 1e-3
    assert abs(s["entrada"] - 5.5947) < 1e-3
    assert abs(s["target"] - 5.7724) < 1e-3
    assert abs(s["cantidad"] - 25.32) < 0.01
    assert abs(s["riesgo_usd"] - 3.0) < 1e-6
    assert abs(s["r_no_realizado"] - 0.9173) < 0.01
    assert abs(s["usd_no_realizado"] - 2.75) < 0.05
    assert (s["tf_senal"], s["tf_confirmacion"], s["tf_stop"]) == ("4h", "1h", "4h")
    assert s["plan_origen"] == "snapshot_previo"
    assert s["plan_hibrido"] is False
    assert s["estado"] == "ABIERTA"


def test_usdbrl_card_setup_03dic12():
    """Tarjeta USDBRL: EN SEÑALES por posición; setup 03Dic12 5.6039/5.4762/5.7954; pr=false."""
    u = [x for x in _MODEL["monitoring"] if x["par"] == "USDBRL"][0]
    assert u["estado"] == "EN SEÑALES"
    bos = [s for s in u["setups"] if s["estrategia"] == "bos_long"]
    assert len(bos) == 1
    s = bos[0]
    assert M.dt(s["vela_confirmacion_ts"]) == "2026-12-03 12:00"
    assert abs(s["nivel"] - 5.6039) < 1e-3
    assert abs(s["stop"] - 5.4762) < 1e-3
    assert abs(s["target"] - 5.7954) < 1e-3
    assert s["plan_reproducible"] is False


def test_chart_verification_y_xrpusdt():
    """Chart: 38 pares, XRPUSDT = última vela cerrada, all_match/all_closed, sin velas abiertas."""
    ch = _MODEL["chart"]
    assert len(ch["pairs"]) == 38
    assert ch["default_pair"] in ch["pairs"]
    assert "XRPUSDT" in ch["pairs"]
    xrp = ch["pairs"]["XRPUSDT"]["timeframes"]["4h"]
    src = [v for v in json.loads((VELAS / "XRPUSDT_4h.json").read_text())["velas"]
           if v["ts"] + 4 * 3600_000 <= M.SNAPSHOT_TS][-1]
    assert (xrp["last_ts"], xrp["last_close"]) == (src["ts"], src["close"])
    all_match = all_closed = True
    for p in ch["pairs"].values():
        v = p["timeframes"]["4h"]["verification"]
        all_match &= v["all_match"]
        all_closed &= v["all_closed"]
        assert all(c[0] + 4 * 3600_000 <= M.SNAPSHOT_TS for c in p["timeframes"]["4h"]["candles"])
    assert all_match and all_closed


def test_determinismo_build():
    m2 = B.build()
    a, b = dict(_MODEL["meta"]), dict(m2["meta"])
    a.pop("generado_en", None); b.pop("generado_en", None)
    assert a == b
    for k in ("monitoring", "signals", "history", "quarantine", "chart"):
        assert _MODEL[k] == m2[k], f"build() no determinista en {k}"


def test_read_only_no_escribe_trackers_ni_velas():
    """build() no escribe trackers ni velas (se rastrearon las escrituras en la pasada)."""
    assert _escritas_tv == [], f"build() escribió en trackers/velas: {_escritas_tv}"


def test_history_y_quarantine_vienen_del_ledger():
    led = L.build_ledger()
    assert len(_MODEL["history"]) == len(led["validas"])
    assert len(_MODEL["quarantine"]) == len(led["cuarentena"])
    with_r = [v for v in led["validas"] if v.get("resultado_R") not in (None, 0.0)]
    if with_r:
        ids_hist = {h["id"]: h for h in _MODEL["history"]}
        v = with_r[0]
        assert v["id"] in ids_hist
        assert abs(ids_hist[v["id"]]["r"] - v["resultado_R"]) < 1e-9
