"""Tests del motor de velas (Etapa 1). Read-only: no escriben trackers ni velas reales.

build_setups es caro (~20s por pasada): se cachea el pasada real en _REAL y se
reutiliza; determinismo e inyección solo necesitan una pasada extra cada una.
"""
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import motor_velas as M  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
VELAS = RAIZ / "daily_pilot" / "datos" / "velas"
SNAP = M.SNAPSHOT_TS
TS_XRP = 1796414400000          # 2026-12-04 20:00
TS_USDBRL = 1796179200000       # 2026-12-02 00:00

_REAL = M.build_setups(SNAP)    # única pasada del motor (cacheada)


def _sig(res):
    return {p: sorted((s["id"], s["estado"], s.get("nivel"), s.get("data_hash", ""))
                      for s in (d.get("setups") or [])) for p, d in res.items()}


def test_determinismo_mismo_snapshot():
    b = M.build_setups(SNAP)
    assert _sig(_REAL) == _sig(b), "build_setups no es determinista para el mismo snapshot_ts"


def test_cerradas_excluye_vela_abierta():
    """cerradas() descarta cualquier vela con ts + tf > snapshot_ts."""
    vela_abierta = {"ts": SNAP + 60_000, "open": 1, "high": 1, "low": 1, "close": 1}
    raw = [{"ts": 1000, "open": 1, "high": 2, "low": 0.5, "close": 1.5}]
    cerradas = M.cerradas(raw + [vela_abierta], "1h", SNAP)
    assert all(c["ts"] + 3600_000 <= SNAP for c in cerradas)
    assert vela_abierta not in cerradas


def test_injeccion_vela_abierta_no_cambia_output():
    """Inyectar una vela abierta (formando) no cambia el output del motor."""
    tmp = Path(tempfile.mkdtemp())
    try:
        for f in VELAS.glob("*.json"):
            shutil.copy(f, tmp / f.name)
        fp = tmp / "XRPUSDT_4h.json"
        datos = json.loads(fp.read_text())
        velas = datos.get("velas", datos if isinstance(datos, list) else [])
        cerradas = [v for v in velas if v["ts"] + 4 * 3600_000 <= SNAP]
        ultimo = max(cerradas, key=lambda v: v["ts"])
        velas.append({"ts": ultimo["ts"] + 4 * 3600_000, "open": ultimo["close"],
                      "high": ultimo["close"], "low": ultimo["close"], "close": ultimo["close"]})
        fp.write_text(json.dumps(datos if isinstance(datos, dict) else {"velas": datos}))
        original = M.VELAS
        M.VELAS = tmp
        try:
            inyectado = M.build_setups(SNAP)
        finally:
            M.VELAS = original
        assert _sig(_REAL) == _sig(inyectado), "la vela abierta inyectada cambió el output del motor"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_velas_cerradas_cumplen_snapshot():
    """Toda vela que el motor puede usar cumple ts + tf <= snapshot_ts."""
    for par in ("XRP", "USDBRL"):
        for tf, ms in (("4h", 4 * 3600_000), ("1h", 3600_000)):
            cerradas = M.cerradas(M.load_raw(par, tf), tf, SNAP)
            assert cerradas, f"sin velas cerradas {par} {tf}"
            assert all(c["ts"] + ms <= SNAP for c in cerradas)


def test_xrp_setup_04dic20():
    """XRP reversion 04Dic20: CONFIRMADO, ref 0.8901; plan congelado no reproducible (hibrido)."""
    import build_read_model as B
    v4 = M.cerradas(M.load_raw("XRP", "4h"), "4h", SNAP)
    v1 = M.cerradas(M.load_raw("XRP", "1h"), "1h", SNAP)
    s, _ = M.evaluar_reversion(v4, {"caida": 0.12, "rebote": 0.45},
                              snapshot_ts=SNAP, at_ts=TS_XRP)
    assert s is not None and s["estado"] == "CONFIRMADO"
    assert abs(s["ref"] - 0.8901) < 1e-6
    assert B.plan_reproducible("XRPUSDT", "reversion", TS_XRP, True,
                              0.7214, 0.6979, 0.79871, v4, v1) == (False, "plan_hibrido_sin_regla")


def test_usdbrl_no_setup_02dic00_nearest_03dic12():
    """USDBRL: sin BOS en 02Dic00; más cercano 03Dic12 5.6039/5.4762/5.7954; pr=false."""
    import build_read_model as B
    v4 = M.cerradas(M.load_raw("USDBRL", "4h"), "4h", SNAP)
    v1 = M.cerradas(M.load_raw("USDBRL", "1h"), "1h", SNAP)
    rup = M.bos_rupturas(v4, v1, "long")
    assert not any(r["ts"] == TS_USDBRL for r in rup), "no debería haber BOS en 02Dic00"
    near = min(rup, key=lambda r: abs(r["ts"] - TS_USDBRL))
    assert M.dt(near["ts"]) == "2026-12-03 12:00"
    assert abs(near["entry"] - 5.6039) < 1e-3
    assert abs(near["stop"] - 5.4762) < 1e-3
    assert abs(near["target"] - 5.7954) < 1e-3
    assert B.plan_reproducible("USDBRL", "bos_long", TS_USDBRL, False,
                              5.5947, 5.4762, 5.7724, v4, v1) == (False, "sin_setup_en_senal_ts")
