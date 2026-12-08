#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Etapa 3 — Tests de la página de auditoría de velas (auditoria_velas.html).

Cubre:
- read model OHLC 4h (XRPUSDT): 80 velas cerradas, verification.all_match/all_closed, source_sha256.
- build_read_model --verify sobre las velas reales (exit 0) y con una vela TAMPERADA (exit != 0).
- No se puede "marcar" all_match=true a mano: --verify recalcula desde las velas.
- La auditoría: canvas + READ_MODEL.chart embebido + verificación + plan-vs-motor +
  tabla por estrategia + fallback "Sin velas"/"sin datos".
- Read-only: generar la auditoría no muta trackers_*.json ni datos/velas/*.
- No inventa velas: un par sin 4h no aparece en ohlcv_all_keys para 4h.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parent.parent
READ_MODEL = BASE / "datos" / "dashboard_read_model.json"
VELAS = BASE / "datos" / "velas"
BUILD = BASE / "scripts" / "build_read_model.py"
GEN = BASE / "scripts" / "generar_auditoria_velas.py"
AUDIT = BASE / "dashboard" / "auditoria_velas.html"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _snapshot_trackers_velas() -> dict:
    h = {}
    for p in sorted(BASE.glob("datos/tracker_*.json")):
        h[f"tracker:{p.name}"] = _sha(p)
    for p in sorted(VELAS.rglob("*")):
        if p.is_file():
            h[f"vela:{p.relative_to(BASE)}"] = _sha(p)
    return h


# ---------------------------------------------------------------- read model
def test_read_model_ohlcv_4h_ok():
    rm = json.loads(READ_MODEL.read_text())
    xrp = rm["chart"]["pairs"]["XRPUSDT"]["timeframes"]["4h"]
    ver = xrp["verification"]
    assert len(xrp["candles"]) == 80
    assert ver["n_candles"] == 80
    assert ver["all_match"] is True
    assert ver["all_closed"] is True
    assert ver["source_file"] == "XRPUSDT_4h.json"
    assert ver["source_sha256"]
    # últimas 20 filas: todas match y cerradas
    rows = ver["rows"]
    assert len(rows) == 20
    assert all(r["match"] and r["closed"] for r in rows)
    # última vela == last_ts / last_close
    assert xrp["candles"][-1][0] == xrp["last_ts"]
    assert abs(xrp["candles"][-1][4] - xrp["last_close"]) < 1e-12
    # 80 velas 4h ≈ 13.3 días
    span_h = (xrp["candles"][-1][0] - xrp["candles"][0][0]) / 3_600_000
    assert 300 < span_h < 340


def test_verify_real_ok():
    r = subprocess.run(
        [sys.executable, str(BUILD), "--verify"],
        cwd=BASE, capture_output=True, text=True,
    )
    assert r.returncode == 0, f"--verify real falló:\n{r.stdout}\n{r.stderr}"
    assert "OK" in (r.stdout + r.stderr)


# ---------------------------------------------------------------- tamper
def _tamper_vela_fixture(tmp: Path) -> Path:
    """Crea un velas tmp con todo symlink + XRPUSDT_4h.json manipulada (una vela alterada)."""
    # idempotente: el fixture puede reaparecer de una corrida anterior (/tmp o tmp_path)
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True, exist_ok=True)
    for f in VELAS.iterdir():
        if f.is_file():
            os.symlink(f.resolve(), tmp / f.name)
    # reemplazar XRPUSDT_4h.json por una copia manipulada
    target = tmp / "XRPUSDT_4h.json"
    if target.is_symlink() or target.exists():
        target.unlink()
    data = json.loads((VELAS / "XRPUSDT_4h.json").read_text())
    # Alteramos una vela CERRADA del snapshot (la que --verify realmente garantiza),
    # NO la vela en formación: esa cambia legitimamente en cada tick del tracker y el
    # verify por contenido no la firma (firmarla falsearía en cada tick).
    rm = json.loads(READ_MODEL.read_text())
    target_ts = rm["chart"]["pairs"]["XRPUSDT"]["timeframes"]["4h"]["last_ts"]
    velas = data["velas"]
    idx = next((i for i in range(len(velas) - 1, -1, -1)
                if (velas[i]["ts"] if isinstance(velas[i], dict) else velas[i][0]) == target_ts), None)
    if idx is None:
        idx = next((i for i in range(len(velas) - 1, -1, -1)
                    if (velas[i]["ts"] if isinstance(velas[i], dict) else velas[i][0]) <= target_ts), None)
    assert idx is not None, "no se encontró la vela del snapshot para tamperar"
    if isinstance(velas[idx], dict):
        velas[idx]["close"] = float(velas[idx].get("close", 0)) + 0.01
    else:
        velas[idx][4] = velas[idx][4] + 0.01
    target.write_text(json.dumps(data))
    return tmp


def test_tamper_vela_falla_verify(tmp_path):
    tmp = _tamper_vela_fixture(tmp_path / "velas_tamper")
    r = subprocess.run(
        [sys.executable, str(BUILD), "--verify", "--velas", str(tmp)],
        cwd=BASE, capture_output=True, text=True,
    )
    assert r.returncode != 0, "se esperaba que --verify detecte la vela manipulada"
    out = (r.stdout + r.stderr).lower()
    assert "fail" in out or "mismatch" in out or "sha" in out or "error" in out


def test_cannot_fake_allmatch(tmp_path):
    """Marcar all_match=true a mano no sirve: --verify recalcula desde las velas."""
    tmp = _tamper_vela_fixture(tmp_path / "velas_tamper2")
    # el read model sigue diciendo all_match=true (no se toca)
    rm = json.loads(READ_MODEL.read_text())
    assert rm["chart"]["pairs"]["XRPUSDT"]["timeframes"]["4h"]["verification"]["all_match"] is True
    r = subprocess.run(
        [sys.executable, str(BUILD), "--verify", "--velas", str(tmp)],
        cwd=BASE, capture_output=True, text=True,
    )
    assert r.returncode != 0, "aun con all_match=true, la vela manipulada debe hacer fallar --verify"


def test_append_post_snapshot_no_falsea_verify(tmp_path):
    """Un tick del tracker que agrega velas NUEVAS (post-snapshot) no debe falsear
    --verify: el read model es un snapshot y se verifica por contenido, no por bytes."""
    tmp = tmp_path / "velas_append"
    tmp.mkdir()
    for f in VELAS.iterdir():
        if f.is_file():
            os.symlink(f.resolve(), tmp / f.name)
    target = tmp / "XRPUSDT_4h.json"
    if target.is_symlink() or target.exists():
        target.unlink()
    data = json.loads((VELAS / "XRPUSDT_4h.json").read_text())
    rm = json.loads(READ_MODEL.read_text())
    tf4 = rm["chart"]["pairs"]["XRPUSDT"]["timeframes"]["4h"]
    last_c = tf4["candles"][-1]
    # vela nueva posterior al snapshot (lo que hace el fetcher en cada tick)
    nuevo_ts = max(v["ts"] for v in data["velas"]) + 4 * 3600_000
    data["velas"].append({"ts": nuevo_ts, "open": last_c[1], "high": last_c[2],
                         "low": last_c[3], "close": round(last_c[4] * 1.002, 8), "volumen": 0})
    target.write_text(json.dumps(data))
    r = subprocess.run([sys.executable, str(BUILD), "--verify", "--velas", str(tmp)],
                       cwd=BASE, capture_output=True, text=True)
    assert r.returncode == 0, f"un append post-snapshot no debe falsear --verify:\n{r.stdout}\n{r.stderr}"


def test_read_model_no_mutado_por_tamper():
    before = _sha(READ_MODEL)
    _tamper_vela_fixture(Path("/tmp/velas_tamper_check"))
    after = _sha(READ_MODEL)
    assert before == after


# ---------------------------------------------------------------- auditoría
def _regenerate_audit(out: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(GEN), "--out", str(out)],
        cwd=BASE, capture_output=True, text=True,
    )


def test_auditoria_html_ok():
    r = _regenerate_audit(AUDIT)
    assert r.returncode == 0, r.stderr
    html = AUDIT.read_text(encoding="utf-8")
    # canvas + read model (chart) embebido
    assert '<canvas id="chartCanvas"' in html
    assert 'id="READ_MODEL"' in html
    assert '"chart"' in html and "XRPUSDT" in html
    # 80 velas + verificación
    assert "all_match" in html and "source_sha256" in html and "data_hash" in html
    assert "all_closed" in html
    # plan vs motor + tabla por estrategia
    assert "Plan vs motor" in html and "Tabla por estrategia" in html
    assert "plan congelado" in html.lower()
    # fallback TF / sin velas + deshabilitado con razón
    assert "Sin velas para" in html and "sin datos" in html
    assert "syncTf" in html
    # el dash NO tiene canvas
    dash = (BASE / "dashboard" / "index.html").read_text(encoding="utf-8")
    assert "<canvas" not in dash.lower()


def test_auditoria_read_only():
    before = _snapshot_trackers_velas()
    r = _regenerate_audit(AUDIT)
    assert r.returncode == 0, r.stderr
    after = _snapshot_trackers_velas()
    assert before == after, "generar la auditoría mutó trackers/velas"


# ---------------------------------------------------------------- fallback / no invención
def test_no_inventa_velas_fallback(tmp_path):
    """Si un par pierde sus 4h, la auditoría no las inventa."""
    rm = json.loads(READ_MODEL.read_text())
    # quitar el 4h de ARBUSDT (deja 1h/1D si los tenía)
    tf = rm["chart"]["pairs"]["ARBUSDT"]["timeframes"]
    tf.pop("4h", None)
    tmp_rm = tmp_path / "rm_sin_arb4h.json"
    tmp_rm.write_text(json.dumps(rm))
    out = tmp_path / "aud_sin_arb4h.html"
    r = subprocess.run(
        [sys.executable, str(GEN), "--read-model", str(tmp_rm), "--out", str(out)],
        cwd=BASE, capture_output=True, text=True,
    )
    assert r.returncode == 0, r.stderr
    html = out.read_text(encoding="utf-8")
    # ARBUSDT|4h NO debe estar en el mapa ohlcv (no inventado)
    assert "ARBUSDT|4h" not in html
    # y sigue habiendo otros pares con 4h (XRPUSDT)
    assert "XRPUSDT|4h" in html
