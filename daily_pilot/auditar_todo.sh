#!/usr/bin/env bash
# =============================================================================
# auditar_todo.sh — Etapa 6 (Limpieza y CI): una sola auditoría del piloto.
#
# Uso:
#   ./auditar_todo.sh
#   PYTHON=/usr/bin/python3 ./auditar_todo.sh
#
# Corre, en orden:
#   1. registro/registro.json: JSON válido + schema (registro/schema_registro.json)
#   2. pytest: test_ledger_contract, test_read_model, test_motor_velas,
#             test_auditoria_velas, test_analisis_dia
#   3. tests/test_dashboard_v5.py          (harness standalone, 20/20)
#   4. tests/test_c01_correccion.py         (trackers Etapa 4, standalone)
#   5. validar_ledger --snapshot datos/audit_snapshot.json
#   6. build_read_model --verify
#   7. generar_dashboard_v6                (escribe dashboard/index.html, v6)
#   8. generar_auditoria_velas             (escribe dashboard/auditoria_velas.html)
#   9. limpieza: el legacy no queda bajo dashboard/ (fuera del serve)
#
# Nota: test_dashboard_v5.py y test_c01_correccion.py son harnesses
# autocontenidos (imprimen N/M pruebas y llaman sys.exit), no tienen tests
# recogibles por pytest; se ejecutan como programas. El resto es pytest.
#
# Exit 0 solo si TODO pasa; 1 si cualquier test o paso falla.
# =============================================================================
set -uo pipefail

BASE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$BASE"

PY="${PYTHON:-/usr/bin/python3}"
command -v "$PY" >/dev/null 2>&1 || PY="python3"

PASS_STEPS=0
FAIL_STEPS=0
DETALLES=()

section() { printf '\n===== %s =====\n' "$*"; }

# check <nombre> <cmd...>
check() {
  local name="$1"; shift
  local out rc last
  out="$("$@" 2>&1)"; rc=$?
  printf '%s\n' "$out"
  last="$(printf '%s\n' "$out" | tail -1)"
  if [ "$rc" -eq 0 ]; then
    PASS_STEPS=$((PASS_STEPS + 1))
    DETALLES+=("PASS | $name")
    printf 'PASS | %s\n' "$name"
    [ -n "$last" ] && printf '       ↳ %s\n' "$last"
  else
    FAIL_STEPS=$((FAIL_STEPS + 1))
    DETALLES+=("FAIL | $name (exit $rc)")
    printf 'FAIL | %s (exit %s)\n' "$name" "$rc"
    [ -n "$last" ] && printf '       ↳ %s\n' "$last"
  fi
}

printf 'YouTubeTradingAgent/daily_pilot — auditoría Etapa 6 (%s)\n' "$(date -u '+%Y-%m-%dT%H:%M:%SZ')"
printf 'Python: %s\n' "$("$PY" --version 2>&1)"

section "0) limpieza: legacy de dashboard fuera del serve"
if [ ! -e dashboard/_backup_legacy_20261207 ] \
   && [ -f _backup/legacy_20261207/index_legacy.html ] \
   && [ -f _backup/legacy_20261207/generar_dashboard_v6_legacy.py ] \
   && [ -f _backup/legacy_20261207/panel_pro_legacy.py ]; then
  PASS_STEPS=$((PASS_STEPS + 1))
  DETALLES+=("PASS | limpieza legacy fuera de dashboard/")
  printf 'PASS | limpieza legacy fuera de dashboard/ (movido a _backup/legacy_20261207/)\n'
else
  FAIL_STEPS=$((FAIL_STEPS + 1))
  DETALLES+=("FAIL | limpieza legacy")
  printf 'FAIL | limpieza legacy: falta dashboard/_backup_legacy_20261207 o el destino _backup/legacy_20261207/\n'
fi

section "1) registro/registro.json — JSON válido + schema"
check "registro JSON + schema" "$PY" scripts/validar_registro.py

section "2) pytest: contrato ledger · read model · motor · auditoría de velas"
check "pytest ledger/read_model/motor/auditoria" \
  "$PY" -m pytest -q \
  tests/test_ledger_contract.py \
  tests/test_read_model.py \
  tests/test_motor_velas.py \
  tests/test_auditoria_velas.py \
  tests/test_analisis_dia.py

section "3) dashboard v5 (HTML, standalone)"
check "test_dashboard_v5.py" "$PY" tests/test_dashboard_v5.py

section "4) trackers Etapa 4 — corrección C01 (standalone)"
check "test_c01_correccion.py" "$PY" tests/test_c01_correccion.py

section "5) validar_ledger --snapshot (L1..L7d)"
check "validar_ledger --snapshot" \
  "$PY" scripts/validar_ledger.py --snapshot datos/audit_snapshot.json

section "6) build_read_model --verify (anti-tamper / hashes)"
check "build_read_model --verify" "$PY" scripts/build_read_model.py --verify

section "7) generar_dashboard_v6 (dashboard/index.html v6)"
check "generar_dashboard_v6" "$PY" scripts/generar_dashboard_v6.py

section "8) generar_auditoria_velas (dashboard/auditoria_velas.html)"
check "generar_auditoria_velas" "$PY" scripts/generar_auditoria_velas.py

section "RESUMEN"
for d in "${DETALLES[@]}"; do printf '  %s\n' "$d"; done
printf '\nRESULTADO: %d OK · %d FAIL\n' "$PASS_STEPS" "$FAIL_STEPS"
if [ "$FAIL_STEPS" -ne 0 ]; then
  printf 'AUDITORÍA: FALLO — hay tests/pasos rojos. Revisar las líneas FAIL anteriores.\n' >&2
  exit 1
fi
printf 'AUDITORÍA: OK — todos los tests y pasos PASS.\n'
exit 0