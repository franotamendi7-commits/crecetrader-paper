#!/usr/bin/env python3
"""Descarga 11 ETF (4h, 730d) con reintentos y guarda en datos/velas.

PARA USAR
  python3 scripts/download_etfs.py
"""
from __future__ import annotations
import sys, time
from pathlib import Path

BASE = Path("/Users/franciscootamendi/YouTubeTradingAgent/daily_pilot")
sys.path.insert(0, str(BASE / "daily_pilot" / "scripts"))
sys.path.insert(0, str(BASE / "daily_pilot" / "core"))

from backtest_etfs3 import descargar, guardar_velas, cargar_velas, VELAS_DIR  # type: ignore

PARES = ["METV","NLR","OIH","PALL","QQQ","ROBO","SCHD","SHY","SIL","SMH","SPY"]

def main():
    VELAS_DIR.mkdir(parents=True, exist_ok=True)
    missing = 0
    for par in PARES:
        vel = cargar_velas(par, "4h")
        if vel:
            print(f"OK   {par}: {len(vel)} velas")
        else:
            print(f"DOWN {par}: descargando...")
            v = descargar(par, 730, max_retries=3)
            if v:
                guardar_velas(par, "4h", v)
                print(f"OK   {par}: {len(v)} velas")
            else:
                print(f"FAIL {par}: no se pudo descargar tras 3 intentos")
                missing += 1
        time.sleep(3)
    print(f"\nResumen: {len(PARES)-missing}/{len(PARES)} OK")

def guardar_velas_carga(par, tf):
    """Intentar leer la velas guardada primero (si existen)."""
    import json as _j
    p = VELAS_DIR / f"{par}_{tf}.json"
    if p.exists():
        return _j.loads(p.read_text()).get("velas", [])
    return []

if __name__ == "__main__":
    main()
