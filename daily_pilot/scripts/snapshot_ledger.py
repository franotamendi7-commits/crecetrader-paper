#!/usr/bin/env python3
"""
snapshot_ledger.py — genera daily_pilot/datos/audit_snapshot.json.

Captura (solo lectura de los trackers):
  - los hashes SHA-256 de los 3 trackers (para probar que NO se reescriben)
  - el ledger canonico derivado (validas / activas / cuarentena)
  - los conteos y las metricas

Se corre A MANO y se revisa. No se ejecuta en cada dashboard (no es runtime).
NO escribe en los trackers: solo lee y escribe el snapshot.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ledger  # noqa: E402

SNAPSHOT = Path(__file__).resolve().parents[1] / "datos" / "audit_snapshot.json"


def main() -> int:
    hashes = ledger.tracker_hashes()
    # los hashes se calculan antes y despues de construir (el build no escribe)
    led = ledger.build_ledger()
    hashes_after = ledger.tracker_hashes()
    if hashes != hashes_after:
        print("ERROR: los trackers cambiaron durante el build (no deberia pasar)")
        return 2

    snap = {
        "meta": led["meta"],
        "counts": led["counts"],
        "metrics": led["metrics"],
        "validas": led["validas"],
        "activas": led["activas"],
        "cuarentena": led["cuarentena"],
        "hashes": hashes,
    }
    SNAPSHOT.write_text(
        json.dumps(snap, indent=2, ensure_ascii=False, default=str) + "\n",
        encoding="utf-8")
    print(f"snapshot -> {SNAPSHOT}")
    print("counts:", json.dumps(led["counts"], ensure_ascii=False))
    print("metrics:", json.dumps(led["metrics"], ensure_ascii=False))
    print("hashes:")
    for f, info in hashes.items():
        print(f"  {f:24s} {info['sha256']}  ({info['bytes']} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())