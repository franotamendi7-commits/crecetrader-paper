# Prompt de auditoría — CreceTrader Etapa 0 (ledger + validador read-only)

Auditor: vos (o deepseek / humano). Fecha: 2026-12-07. Repo: `~/YouTubeTradingAgent`.
Spec de referencia: `crecetrader_preview/PROMPT_SOLAR.md` (v5, 1397 líneas) — §Etapa 0 (832-869),
§4 contrato (225-300), §8 loop de auditoría (1094-1124), §9 formato de entrega (1128-1170).

---

## 1. Qué se entregó (Etapa 0 — 6 archivos nuevos; no se tocó nada existente)
- `daily_pilot/docs/ledger_contract.md`
- `daily_pilot/scripts/ledger.py`
- `daily_pilot/scripts/validar_ledger.py`
- `daily_pilot/scripts/snapshot_ledger.py`
- `daily_pilot/tests/test_ledger_contract.py`
- `daily_pilot/datos/audit_snapshot.json`

El ledger es **read-only**: deriva forward de los 3 trackers, aplica cuarentena (reglas 1-8,
precedencia estricta) y métricas. No escribe trackers ni snapshot. El snapshot es una foto
regenerable desde los trackers (no hardcodeada).

## 2. Cómo verificarlo (comandos)
```
python3 daily_pilot/scripts/snapshot_ledger.py
python3 daily_pilot/scripts/validar_ledger.py --snapshot daily_pilot/datos/audit_snapshot.json
python3 daily_pilot/tests/test_ledger_contract.py
# integridad: hashes de tracker_*.json antes/después idénticos (el validador no escribe)
# el validador DEBE fallar (exit 1) si el snapshot se manipula (tamper test)
```

## 3. Criterios de aceptación a verificar (del spec)
- `forward=20 activas=2 cerradas=18 validas=7 cuarentena=11`; validas `1W/4L/2BE`, total
  `-2.16R`, expectancy `-0.31R`, PF `0.46`, DD `-4.00R`; cuarentena
  `1 entrada_fuera_de_vela + 1 duplicada_0R + 9 solapadas`; `OK`.
- Las 11 filas de cuarentena con id/par/senal_ts/motivo exactos (DOGE 27-11
  entrada_fuera_de_vela; USDBRL 03-12 duplicada_0R; 9 solapadas XRP/ARB 05-12).
- Las 7 válidas == tabla 3.1 (IDs, R, USD). `legacy_bos_sin_ciclo=true` SOLO en
  DOGE 01 Dic e INJ 03 Dic (CERRADA_BOS); INJ 04 Dic 20 = CERRADA_STOP real (false);
  USDBRL 03 Dic 0R → cuarentena (no válida).
- XRP activo: `stop_para_riesgo=0.6979`, `stop_actual=0.6461`, `stop_actual_tf=4h`,
  `stop_actual_invalido=true`, `tf_senal=4h`, `tf_stop=1h`, `plan_hibrido=true`,
  `plan_reproducible=null`; la nota explica que 0.6461 es el mínimo 4h y no trailing válido.
- USDBRL activo: `estado_original=ABIERTA`, BE derivado, `stop_plan=5.4762`,
  `qty=25.32 calc.`, `risk=3.00`, `R=0.92`, `USD=2.75`, `tf_senal=4h`,
  `tf_confirmacion=1h`, `plan_origen=snapshot_previo`, `plan_reproducible=null`.
- BOS cerrados: USD `null` (no se infiere sizing; no $3).
- Determinismo: `build_ledger()` dos veces → igual. Snapshot no manipulado (coincide con los trackers).
- El validador falla (exit 1) ante snapshot manipulado (verificado).

## 4. Flags conocidos / delimitaciones (verificá que estén CORRECTAMENTE delimitados;
# no los tomes como bloqueo oculto, ni los marques si están bien acotados)
1. **`CERRADA_BOS` "nueva al detectar" → error:** el ledger levanta `ContractError` si un BOS
   no cierra al detectar (`cerrada != senal`). Un BOS NUEVO que cierre AL detectar es
   datos-indistinguible de una legacy (ambos `cerrada==senal`, R≠0): no se puede separar sin
   hardcodear ids (prohibido). En Etapa 0 el `tracker_bos.json` es legacy (todas sus
   CERRADA_BOS son legacy y VÁLIDAS); la prohibición de "nueva al detectar" se cierra en la
   fuente (`tracker_bos.py`, Etapa 2). Verificá que las 2 legacy (DOGE 01 Dic, INJ 03 Dic)
   estén válidas y NO se cueren en falso.
2. **Spec dice "1h para BOS"** pero aplicado literalmente cuarentenaría las 2 BOS válidas
   (entrada fuera de la 1h, dentro de la 4h), rompiendo la propia acceptance. Se usa 4h para
   todas (documentado en `ledger_contract.md` §1). Verificá counts y que las 2 BOS legacy
   sigan válidas.
3. **`git diff` muestra modificaciones EXTERNAS** (los LaunchAgents
   `com.crecetrader.tracker-*` re-ran los trackers: timestamps `actualizado`, filas replay
   HBAR/THETA nuevas, cierres; y trabajo previo en `dashboard/index.html`, `registro.json`, etc.).
   NO son de Etapa 0. Verificá con los hashes antes/después idénticos y con `git status`
   (los 6 archivos de Etapa 0 son nuevos/untracked). No reportes los cambios de LaunchAgent
   ni el work previo como hallazgos de Etapa 0.
4. **`plan_reproducible=null` en Etapa 0 es CORRECTO** (spec 289: lo calcula la Etapa 1).
   No es un faltante.

## 5. Prohibido para el auditor (no aceptes)
Fixture hardcodeado, filas ocultas, snapshot modificado para que coincida, `valida=true` a mano,
`plan_reproducible`/`all_match` marcados sin calcular, datos sintéticos o vela abierta usada
para "confirmar". Compará contra los archivos y los hashes (spec 1124).

## 6. Formato de respuesta
Devolvé hallazgos numerados, uno por bloque:
```
A# — SEVERIDAD (BLOCKER/MAJOR/MINOR) — archivo:línea
Esperado: ...
Actual: ...
Repro: <comando/acción exacta>
Fix: ...
```
Al final indicá si quedan BLOCKER/MAJOR (no se avanza a Etapa 1 hasta que no queden).
Si corrigió algo (no es el caso de Solar), respondé `A# — CORREGIDO — evidencia: ...`.

## 7. Severidades (spec 1108-1112)
- BLOCKER: dato incorrecto, fake data, crash, aceptación incumplida, USD inventado, stop inválido
  mostrado, `+2.29R` forward, `CERRADA_BOS` en fila nueva, plan congelado presentado como
  reproducible sin coincidencia, etc.
- MAJOR: algo que impide entender/auditar (frescura ausente, estado sin estrategia/TF, etc.).
- MINOR: copy, formato, espaciado, accesibilidad.