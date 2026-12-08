# Auditoría + corrección (solo lectura) — Etapas 4, 5 y 6 del piloto CreceTrader

> Pegá **todo** este archivo en DeepSeek. Modo: **read-only y propuesta**. No modificar nada.
> Regla de Francisco: **NO CREER. PROBAR.** No aprobar mi propio trabajo.
> Fecha: 2026-12-07. Repo: `~/YouTubeTradingAgent` (rama `crecetrader-limpio`, HEAD `e1e128ba`).

**Cómo usarlo:** Parte A es el detalle de lo que se hizo (contexto y evidencia). Parte B es el
prompt de auditoría. Parte C es el prompt de corrección (solo lectura: propón parches, no los apliques).

---

## Ancla y snapshot

- **HEAD**: `e1e128ba8828858dd50c9898c3c5a28d28271941` (rama `HEAD`, detached).
- Los cambios de Etapas 4/5/6 están en el **working tree** (parte commiteada, parte staged/uncommited).
  Revisá el working tree, no solo `HEAD`.
- **Store canónico**: `/Users/franciscootamendi/store-local/store.db` (el `store.db` dentro del repo es 0 bytes, no es el real).
- `sellado_integridad.py` ESCRIBE y `build_read_model.py` (sin `--verify`) / `generar_dashboard_v6.py` /
  `generar_auditoria_velas.py` / `auditar_todo.sh` / `run_all.py --integracion` / `video_diario.py` también
  escriben. **Nada de eso corre sobre el repo vivo.** Cualquier cosa que escriba → solo en copia (ver Parte B).

| Archivo | sha256 (16) |
|---|---|
| `daily_pilot/auditar_todo.sh` | `fdaa37cba5286ac4` |
| `daily_pilot/scripts/tracker_bos.py` | `ced83f54e5d154ee` |
| `daily_pilot/scripts/tracker_paper.py` | `c075676eba78c18f` |
| `daily_pilot/scripts/tracker_scalein.py` | `6a6588fb875feb9e` |
| `daily_pilot/scripts/ledger.py` | `124a29fd65ab00b5` |
| `daily_pilot/scripts/panel_tracker.py` | `964333b862466516` |
| `daily_pilot/scripts/analisis_dia.py` | `bbb726b8bb2cb153` |
| `daily_pilot/scripts/build_read_model.py` | `479e08274fbe3a4e` |
| `daily_pilot/scripts/video_diario.py` | `a3cc6bf92f4e1134` |
| `daily_pilot/tests/test_analisis_dia.py` | `8860b1997ffc3e19` |
| `daily_pilot/tests/test_auditoria_velas.py` | `8c5824b9739e4425` |
| `daily_pilot/tests/test_dashboard_v5.py` | `140738cdfec8af7f` |
| `daily_pilot/tests/test_c01_correccion.py` | `053d0074f421e40f` |
| `daily_pilot/registro/schema_registro.json` | `aa779f4962f41deb` |
| `daily_pilot/scripts/validar_registro.py` | `edc06481d65ab5e7` |
| `daily_pilot/dashboard/index.html` | `7fafe360407f6251` |
| `daily_pilot/dashboard/auditoria_velas.html` | `7fd57a029f4d8ea3` |
| `daily_pilot/datos/tracker_bos.json` | `2fd4029ce746fdb7` |
| `daily_pilot/datos/tracker_paper.json` | `2c4ec445f2063450` |
| `daily_pilot/datos/tracker_scalein.json` | `778a072ba2d6e7db` |
| `daily_pilot/datos/dashboard_read_model.json` | `5dc33b1f643e3b30` |
| `/Users/franciscootamendi/store-local/store.db` | `5626a4d78950785a` |

---

# Parte A — Detalle de lo que se hizo

## Objetivo
Completar las Etapas 4, 5 y 6 del `daily_pilot` y dejar una auditoría única verde. La Etapa 3
(dashboard/HTML) ya estaba hecha por Francisco antes de esta tanda.

## Etapa 4 — Trackers (BOS, paper, scale-in) + ledger/panel
Correcciones y verificaciones en: `scripts/tracker_bos.py`, `tracker_paper.py`, `tracker_scalein.py`,
`ledger.py`, `panel_tracker.py`, `tests/test_c01_correccion.py`.

- **BOS** (`tracker_bos.py`): al detectar la señal crea una posición **ABIERTA** (entrada, `stop_inicial`,
  `target`, `abierta_en = senal_ts + tf_ms`), **no** `CERRADA_BOS`. En cada corrida, por cada ABIERTA,
  mira solo velas **cerradas** con `ts >= abierta_en`: toca stop → `CERRADA_STOP`, target → `CERRADA_TARGET`,
  ambos → stop. Idempotente por (par, senal_ts); no reescribe cerradas.
  - Datos (`datos/tracker_bos.json`): 1272 ops; **1 ABIERTA** viva (forward, USDBRL); 1 `CERRADA_STOP` forward.
    Las `CERRADA_BOS` (1270) son **históricas del comportamiento anterior** y no se reescriben.
- **Paper** (`tracker_paper.py`): `PARCIAL_BE` con `resultado_R=0` y salida del parcial/BE (no
  `CERRADA_STOP` con 0R nuevos); una posición por par. Corrección emiten **LONG y SHORT** (no solo
  `not _is_corr` → ambos lados). Datos: 512 ops; **19 PARCIAL_BE** (15 replay + 4 forward);
  **0** `CERRADA_STOP` con 0R en forward (las 7 quedan replay preexistente); 14 forward.
- **Scale-in** (`tracker_scalein.py`): siempre `origen=replay` (285 ops, 0 forward, todas `CERRADA_SCALEIN`);
  excluido del forward. `ledger.py` lo salta (no suma al forward). `panel_tracker.py` lo refleja.
- **C01 (corrección)** `tests/test_c01_correccion.py`: 15/15 (antes 11/15).
- Backups + escritura atómica (tmp+replace).

**Verificado (terminal):** `validar_ledger --snapshot` → **L1–L7d PASS**; `test_c01_correccion.py` → **15/15**.
Ledger final: forward 20 = 1 activa + 19 cerradas; 19 = **8 validas + 11 cuarentena**; 2W/4L/2BE,
**-1.38R**, -0.17R, PF 0.65, DD -4.00R. XRPUSDT-1796414400000 cerrado en validas `CERRADA_TARGET` R 0.7768.
USDBRL activo BE 5.5947 / plan 5.4762 / qty 25.32 / risk 3.00 / R 0.92 / USD 2.75. Cuarentena 11 =
1 entrada_fuera_de_vela + 1 duplicada_0R + 9 solapadas. Legacy +2.29R no está en el forward.
L7c: legacy_bos_sin_ciclo=true solo en INJ 03 Dic 12 y DOGE 01 Dic; INJ 04 Dic 20 = false.
L7d: USDBRL 03 Dic 12:00 (R=0) → cuarentena duplicada_0R.

## Etapa 5 — Análisis del día
Nuevos/cambiados: `scripts/analisis_dia.py` (nuevo), `scripts/build_read_model.py` (delega
`build_analysis`), `scripts/video_diario.py` (usa el análisis), `tests/test_analisis_dia.py` (nuevo).

- `analisis_dia.py` genera el análisis del día con fallback **resumen → informe → sin video**.
  **Sin probabilidad ni lateral inventados** (descriptivo). Integra en el read model y en `video_diario`.
- Datos (`datos/dashboard_read_model.json`): **38 monitoring / 1 señal / 8 history / 11 cuarentena**.
  `history[7]` = XRPUSDT 0.7214/0.6979.

**Verificado:** `test_analisis_dia.py` → **10/10**; `build_read_model --verify` OK; fallback probado.

## Etapa 6 — Limpieza y CI
- Limpieza: duplicado `panel_pro_legacy.py` movido a `_backup/legacy_20261207/` (legacy fuera de `dashboard/`).
- `registro/schema_registro.json` (nuevo) + `scripts/validar_registro.py` (nuevo): `registro.json` válido + schema.
- Fixture de `tests/test_auditoria_velas.py` idempotente (`shutil.rmtree` antes de symlinks) → el flake
  `/tmp/velas_tamper_check` desaparece.
- `auditar_todo.sh` (nuevo): **comando único** de auditoría, 9 pasos, exit 0 solo si todo pasa.
- Agregué `tests/test_analisis_dia.py` al paso de pytest del audit (completitud).

**Verificado (terminal, `./auditar_todo.sh`):** **9 OK · 0 FAIL, exit 0** — limpieza, registro+schema,
pytest (5 archivos), `test_dashboard_v5` (20/20), `test_c01` (15/15), `validar_ledger --snapshot` (L1–L7d),
`build_read_model --verify`, `generar_dashboard_v6`, `generar_auditoria_velas`. pytest: **46 passed**.
Harnesses: `test_dashboard_v5` 20/20, `test_c01` 15/15.

## Regresión: mi auditoría de velas intacta
`generar_auditoria_velas.py` conserva mis fixes (W con `getBoundingClientRect().width`, `esc()`,
filas cerradas con mínimo 4h + híbrido 4h/1h, `nivel_ts="—"` sin `undefined`). Verificado en navegador:
velas dibujan (3971/7008), plan-vs-motor XRP cerrado (0.7214/0.6979 vs 0.7356/0.6461), `nivel_ts` = —,
sin errores JS. Dashboard v6 **0-canvas**. Capturas re-actualizadas en `dashboard/capturas_estados/`.

> Nota: los harnesses (`test_dashboard_v5.py`, `test_c01_correccion.py` y los older con `sys.exit` a nivel
> de módulo) son **autocontenidos, no recogibles por pytest**; se ejecutan como programas desde
> `auditar_todo.sh`, no con `pytest` suelto.

---

# Parte B — Prompt de AUDITORÍA (read-only)

Pegá esto en DeepSeek (ya incluye el contexto de la Parte A).

## Rol
Sos auditor **read-only** del piloto CreceTrader (`daily_pilot`). Revisá el trabajo de las Etapas 4/5/6
(y la no-regresión de la auditoría de velas). **No modifiques nada.** No commitees, no hagas push, no
instalés, no reinicies nada, no toques `store-local/store.db`.

## Lo que se dice que está hecho (verificá, no lo crées)
- Etapa 4: BOS crea ABIERTA y cierra por velas cerradas (stop/target/ambos→stop), idempotente; paper
  `PARCIAL_BE` R=0 y sin `CERRADA_STOP` 0R nuevos; scalein solo replay y fuera del forward; ledger/panel
  saltan scale-in; c01 15/15.
- Etapa 5: `analisis_dia.py` corre con fallback, sin probabilidad/lateral inventados; integra en read model.
- Etapa 6: limpieza, registro+schema+validador, fixtures idempotentes, `auditar_todo.sh` 9/0 exit 0.
- No-regresión: auditoría de velas con W/esc/cerradas/mínimo 4h/híbrido y `nivel_ts`="—"; dashboard 0-canvas.

## Snapshot (confirmá primero)
```
cd /Users/franciscootamendi/YouTubeTradingAgent
git rev-parse HEAD                       # esperado e1e128ba8828858dd50c9898c3c5a28d28271941
sha256sum daily_pilot/auditar_todo.sh daily_pilot/scripts/tracker_bos.py daily_pilot/scripts/tracker_paper.py \
  daily_pilot/scripts/tracker_scalein.py daily_pilot/scripts/analisis_dia.py daily_pilot/dashboard/index.html \
  daily_pilot/dashboard/auditoria_velas.html
shasum -a 256 /Users/franciscootamendi/store-local/store.db   # 5626a4d78950785a…
```
Si algo difiere del snapshot, pará y avisá: la auditoría es sobre ese estado.

## Qué revisar (por etapa)
1. **Contratos** (`docs/ledger_contract.md`): ¿los trackers respetan los estados y las transiciones
   (ABIERTA→STOP/TARGET/BE, PARCIAL_BE, CERRADA_SCALEIN)? ¿Scale-in queda fuera del forward?
2. **BOS**: ¿crea ABIERTA (no CERRADA_BOS) en la detección? ¿cierra solo sobre velas cerradas con
   `ts >= abierta_en`? ¿ambos stop+y target → stop? ¿idempotente (par, senal_ts) y no reescribe cerradas?
3. **Paper**: ¿`PARCIAL_BE` con R=0 y salida del parcial/BE? ¿ningún `CERRADA_STOP` 0R nuevo? ¿una posición por par?
   ¿la corrección emite LONG y SHORT?
4. **Scale-in**: ¿`origen=replay` forzado? ¿0 filas forward? ¿`ledger.py` lo excluye?
5. **Etapa 5**: ¿`analisis_dia.py` usa el fallback (resumen→informe→sin video)? ¿inventa probabilidad/lateral?
   ¿`build_read_model` delega `build_analysis` y `video_diario` lo consume?
6. **Etapa 6**: ¿`validar_registro.py` + schema validan? ¿el fixture es idempotente (no falla en repetición)?
   ¿`auditar_todo.sh` es realmente de un solo comando y exit 0 solo si todo pasa?
7. **No-regresión**: ¿la auditoría de velas sigue con W/esc/cerradas/mínimo 4h/híbrido y `nivel_ts`="—"?
   ¿el dashboard sigue 0-canvas?

## Cómo verificar (respetá read-only / copia)
- **Read-only (podés correrlo directo sobre el repo):**
  ```
  /usr/bin/python3 -m pytest -q daily_pilot/tests/test_ledger_contract.py daily_pilot/tests/test_read_model.py \
    daily_pilot/tests/test_motor_velas.py daily_pilot/tests/test_auditoria_velas.py daily_pilot/tests/test_analisis_dia.py
  /usr/bin/python3 daily_pilot/tests/test_dashboard_v5.py          # 20/20, imprime y sale
  /usr/bin/python3 daily_pilot/tests/test_c01_correccion.py          # 15/15
  /usr/bin/python3 daily_pilot/scripts/validar_ledger.py --snapshot daily_pilot/datos/audit_snapshot.json
  /usr/bin/python3 daily_pilot/scripts/build_read_model.py --verify
  ```
- **Copia OBLIGATORIA para lo que escribe** (nunca sobre el repo vivo):
  ```
  TMP=$(mktemp -d)
  rsync -a --exclude=.git --exclude=.venv --exclude=__pycache__ /Users/franciscootamendi/YouTubeTradingAgent/ "$TMP"/
  cd "$TMP"
  # acá sí: ./auditar_todo.sh  (debe dar 9 OK/0 FAIL), o los generadores, o run_all --integracion
  ```
  Correr `auditar_todo.sh`, los generadores, `sellado_integridad.py`, `build_read_model.py` sin `--verify`
  o `run_all.py --integracion` sobre el repo vivo **es un fallo del auditor**.

## Formato de salida
Un hallazgo por línea/fila: **`archivo:línea · evidencia · reproducción · severidad (P0/P1/P2)`**.
Si el código está bien y el test pasa, **decilo**. Si un test miente, también. No inventes hallazgos.
Cerrá con: ¿se sostiene lo de la Parte A (sí/no por ítem) y ¿queda `auditar_todo.sh` en 9/0?

---

# Parte C — Prompt de CORRECCIÓN (solo lectura)

Pegá esto **después** de la auditoría, solo si hay hallazgos. Modo: **solo lectura y propuesta. No corregir nada todavía.**

## Qué quiero
Un plan de corrección **archivo por archivo, línea por línea**, ejecutable sin interpretar. Para cada
corrección:
1. **Archivo:línea** exacto.
2. **Diff o snippet** del código nuevo (Python real, no pseudocódigo).
3. **Por qué** resuelve el hallazgo.
4. **Qué test de regresión** lo deja cubierto.

## Reglas
- **No apliques nada.** Tú proponés; Francisco aplica y verifica.
- Cualquier prueba que escriba → **solo en copia** (`TMP=$(mktemp -d); rsync -a --exclude=.git ... `), nunca sobre el repo vivo.
- No toques `store-local/store.db`, `registro/registro.json` a mano, ni firmas/métodos aprobados
  (`metodo/playbook_v0.1.md`, `FIRMA_C01_C12.md`) salvo que el hallazgo lo exija y lo justifiques.
- Si una corrección rompe algo que hoy está verde (9/0, 46 passed, 20/20, 15/15, L1–L7d), decilo antes de proponerla.

## Verificación después de aplicar (lo hace Francisco, no vos)
En el repo (o en copia) debe seguir en verde:
```
./auditar_todo.sh                       # 9 OK · 0 FAIL, exit 0
pytest -q tests/test_ledger_contract.py tests/test_read_model.py tests/test_motor_velas.py \
       tests/test_auditoria_velas.py tests/test_analisis_dia.py   # 46 passed
python3 tests/test_dashboard_v5.py      # 20/20
python3 tests/test_c01_correccion.py    # 15/15
python3 scripts/validar_ledger.py --snapshot datos/audit_snapshot.json   # L1–L7d PASS
python3 scripts/build_read_model.py --verify
```

---

## Estado de referencia (para detectar regresiones)
- `auditar_todo.sh` → **9 OK · 0 FAIL, exit 0**
- pytest (5 archivos) → **46 passed**
- harnesses → **20/20** y **15/15**
- `validar_ledger --snapshot` → **L1–L7d PASS**
- `build_read_model --verify` → OK; generadores → OK
- Ledger: 20 forward (1 activa + 19 cerradas = 8 validas + 11 cuarentena), **-1.38R**
