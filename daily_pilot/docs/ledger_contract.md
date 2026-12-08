# Contrato del ledger canónico (Etapa 0)

Derivación **read-only** del forward desde los 3 trackers. El ledger **no escribe** en los
trackers: solo lee, canonicaliza, aplica cuarentena y calcula métricas. Lo que se muestra es
lo que los trackers ya dicen; no se reescribe ni se "normaliza" ni se hardcodea nada.

Fuentes (solo lectura):
- `daily_pilot/datos/tracker_paper.json` (paper, tf de trigger 4h)
- `daily_pilot/datos/tracker_bos.json` (BOS, tf de trigger 4h en los datos reales)
- `daily_pilot/datos/tracker_scalein.json` (scalein, siempre replay/backtest, nunca forward)

> **Discrepancia spec/dato (regla 2):** el PROMPT_SOLAR §4.2 dice "1h para BOS, 4h para
> paper/scalein". Aplicado literalmente, cuarentenaría las 2 BOS legacy válidas (INJ 03 Dic
> 12:00 y DOGE 01 Dic 12:00) cuya entrada cae **fuera de la vela 1h pero dentro de la 4h**,
> contradiciendo la propia acceptance del spec (las marca `legacy_bos_sin_ciclo=true`/válidas).
> Se usa la vela **4h para todas las filas** (consistente con los datos reales y con la
> acceptance). Registrado para el auditor; no se forzaron números.

## 1. Esquema de fila canónica

Cada fila forward se normaliza a:

| campo | notas |
|---|---|
| `id`, `par`, `display` | id del tracker; display sin sufijo USDT |
| `estrategia`, `modo` | modo = `forward` (las filas forward) o `replay` |
| `direccion` | `LONG` si stop_inicial < entrada, `SHORT` si >, `None` si == (inválido) |
| `entrada`, `stop_inicial`, `stop_actual`, `target` | precios |
| `stop_para_riesgo` | stop_inicial si `stop_actual` inválido o BE (== entrada); si no, `stop_actual` |
| `stop_actual_invalido` | `stop_actual` empeoró el riesgo vs `stop_inicial` (no cuarentena la fila; se usa `stop_inicial` para R) |
| `cantidad`, `riesgo_usd`, `riesgo_fuente` | solo paper/scalein; BOS = `null` (no se infiere sizing) |
| `estado` | `ABIERTA`\|`BE`\|`PARCIAL_BE`\|`CERRADA_STOP`\|`CERRADA_TARGET`\|`CERRADA_BOS` (ver §2) |
| `cerrada_en_ms`, `cerrada_en`, `salida` | cierre (ms ISO) y precio de salida (best-effort, no criterio de aceptación) |
| `resultado_R`, `resultado_usd`, `usd_fuente` | R y USD = R × riesgo_usd (solo si ambos; BOS → USD `null`) |
| `valida`, `motivo_cuarentena` | **derivados**, nunca se escriben en el tracker |
| `legacy_bos_sin_ciclo` | `true` solo en las 2 BOS legacy válidas (INJ 03 Dic, DOGE 01 Dic) |
| `estrategia_label` | etiqueta legible (p. ej. "Reversión 12% · 4h · stop 1h" / "BOS 4h+1h") |
| `tf_senal`, `tf_confirmacion`, `tf_stop` | TF de señal/confirmación/stop (obligatorias; si desconocidas `null` + `plan_origen="desconocido"`, no inventar) |
| `stop_actual_tf`, `stop_actual_nota` | TF del stop mostrado y nota explicativa cuando `stop_actual_invalido` (p. ej. 0.6461 es el mínimo 4h y no es trailing válido) |
| `plan_origen`, `plan_hibrido`, `plan_reproducible`, `plan_nota` | procedencia del plan, si es híbrido (`tf_stop != tf_senal`), la reproducibilidad (`null` en Etapa 0; la calcula la Etapa 1) y una nota |
| `senal_ts`, `abierta_en`, `actualizado`, `fuente` | metadata |

`_raw` (con `valida`/`motivo` del tracker) se usa solo internamente para la auditoría de la
regla 2; no se publica.

### TF/plan (Etapa 0)

Derivados por estrategia (tablas del spec 709-711), no por fila:

| estrategia | tf_senal | tf_confirmacion | tf_stop | plan_hibrido | label |
|---|---|---|---|---|---|
| reversion | 4h | 4h | 1h | true | Reversión 12% · 4h · stop 1h |
| bos_long | 4h | 1h | 4h | false | BOS 4h+1h |

- `plan_hibrido=true` si `tf_stop != tf_senal` (XRP). Un híbrido no es reproducible por un
  detector de una TF sin regla híbrida validada (hoy XRP no la tiene).
- `plan_origen`: `snapshot_previo` en Etapa 0 (el plan es el congelado del snapshot, predece
  a él; la procedencia frente al detector actual es Etapa 1). Estrategia no mapeada → TF
  `null` y `plan_origen="desconocido"` (no se inventa).
- `plan_reproducible`: `null` en Etapa 0 (lo calcula la Etapa 1; `true` solo si senal_ts,
  tf_senal, entrada, stop_inicial y target coinciden con un setup del motor dentro de
  tolerancia; si no `false` con `plan_nota`). No se adivina.
- `stop_actual_nota` explica por qué `stop_actual` no se usa para R cuando
  `stop_actual_invalido` (caso XRP 0.6461 = mínimo 4h, no trailing válido).

## 2. Estados

- `ABIERTA`: posición viva (sin `cerrada_en`).
- `BE` / `PARCIAL_BE`: cerrada a break-even (parcial+R0 del paper → `PARCIAL_BE`).
- `CERRADA_STOP` / `CERRADA_TARGET` / `CERRADA_BOS`: cerrada por stop / target / BOS.
- `CUARENTENA` **no es un estado que se escriba**: es `valida=false` derivado (§4).

> `CERRADA_BOS` solo se acepta en filas **legacy** (cerradas al detectar). En filas nuevas
> es error de contrato. El validador levanta `ContractError` si encuentra un `CERRADA_BOS`
> con `cerrada_en_ms != senal_ts` (cierre no al detectar). La prohibición de "CERRADA_BOS en
> fila nueva al detectar" se garantiza en la fuente (`tracker_bos.py`, Etapa 2): en Etapa 0
> todos los BOS forward son legacy y se distinguen por `legacy_bos_sin_ciclo`, no por un
> flag (no se hardcodean ids).

## 3. R y USD

- `resultado_R` viene del tracker (numérico). Si es `null`, la fila no es cuarentenada por R
  (regla 7 solo si está cerrada y falta R o falta `cerrada_en` → `sin_cierre`).
- `resultado_usd = round(resultado_R * riesgo_usd, 4)` solo si ambos existen y la fila NO es
  BOS (BOS: `null`, **no se infiere sizing** — L7).
- `metrics.usd_parcial` = suma de `resultado_usd` de las válidas que lo tienen; el resto
  cuenta en `usd_faltantes` (BOS y legacy sin sizing).
- Sizing/calc del read model (Etapa 1) usa `SALDO_PAPER_REF * RIEGO_PCT_REF` (300 × 1% = 3.00)
  y `(entrada - stop_para_riesgo)`; el ledger solo deja los inputs, no inventa el calc.

## 4. Algoritmo de cuarentena (precedencia estricta)

La primera regla que aplica gana. Solo filas `forward`; `modo != forward` es otra liga (no cuarentena).

1. **Fuera de forward:** no entra (otra liga). No es cuarentena.
2. **Entrada fuera de vela:** `entrada` vs vela 4h en `senal_ts`, tolerancia `max(1e-4·|entrada|, 1e-8)`.
   Sin vela o fuera → `entrada_fuera_de_vela`. Salvaguardas: si el tracker dejó auditoría
   explícita (`valida=false` + motivo con "entrada") se respeta; si la vela 4h está degenerada
   (idéntica a la 1h, archivo parcial) la comprobación es inconclusa → **no** se cuarentena (nota).
3. **Duplicada:** mismo `id` o mismo `(par, senal_ts)` → conservar la de más evidencia, el resto
   → `duplicada`.
4. **Stop inválido:** stop inicial del lado equivocado (LONG: `stop_inicial >= entrada`;
   SHORT: `stop_inicial <= entrada`) → `stop_invalido`. Si `stop_actual` empeora el riesgo,
   **no** se cuarentena: se marca `stop_actual_invalido=true` y se usa `stop_inicial` para R (caso XRP).
5. **0R BOS sin evidencia:** BOS `CERRADA_BOS` con `resultado_R=0` y cierre == `senal_ts`
   → `duplicada_0R` (va antes que solapada para motivo estable; caso USDBRL 03 Dic 12:00).
6. **Solapada:** por par, ordenar por `senal_ts`; `block_until = ∞` si activa, si no `cerrada_en`.
   Si `senal_ts < block_until` (estricto) → `solapada`. Mismo instante de cierre se permite.
7. **Cierre sin evidencia:** cerrada sin `resultado_R` o sin `cerrada_en` → `sin_cierre`.
8. **Legacy BOS válido:** `CERRADA_BOS` con R numérico, entrada/stop válidos y sin duplicado/
   solapamiento → **válida** con `legacy_bos_sin_ciclo=true` (no se manda a cuarentena por el
   bug de cierre; esa prohibición es para filas nuevas).

Resultado: `validas` (cerradas válidas), `activas` (válidas abiertas), `cuarentena` (invalidas).
`forward = activas + cerradas`; `cerradas = validas + cuarentena`.

## 5. Frescura y snapshot

- `snapshot_ledger.py` **se corre a mano** y genera `datos/audit_snapshot.json` con el ledger
  normalizado + `meta.tracks_sha256` (SHA-256 y bytes de los 3 trackers). No se ejecuta en el
  dashboard.
- `validar_ledger.py` (read-only) reconstruye el ledger actual y verifica:
  - el ledger fresco == snapshot (counts, metrics, ids de validas/activas/cuarentena) → frescura
    y determinismo (gate real);
  - los hashes de los trackers vs el snapshot (informativo: si difieren, se informa; un re-run
    externo de los LaunchAgents `com.crecetrader.tracker-*` actualiza metadatos/contenido de
    replay pero el forward ledger debe seguir igual → si el ledger difiere, es drift real → FALLO);
  - los checks de aceptación L1–L7d.
  - `exit 0` si todo pasa, `exit 1` si no. **No escribe** trackers ni snapshot.
- El snapshot es una **foto para comparar**, no una constante de producción. Si los trackers
  avanzan y los números cambian, no se fuerza: se reporta el diff y se espera auditoría.

## 6. Aceptación Etapa 0 (formato)

```
forward=20 activas=2 cerradas=18 validas=7 cuarentena=11
validas: 1W/4L/2BE · total -2.16R · expectancy -0.31R · PF 0.46 · DD -4.00R
cuarentena: 1 entrada_fuera_de_vela + 1 duplicada_0R + 9 solapadas
OK
```

Checklist: 7 válidas == tabla 3.1 (IDs, R, USD); XRP activo `stop_para_riesgo=0.6979`,
`stop_actual_invalido=true` (no 0.6461); USDBRL activo BE (`stop_plan=5.4762`, `qty=25.32`,
`risk=3.00`, `R=0.92`, `USD=2.75`); BOS cerrados USD `null`; `legacy_bos_sin_ciclo=true` solo
en INJ 03 Dic y DOGE 01 Dic (INJ 04 Dic 20 es `CERRADA_STOP` real); USDBRL 03 Dic 0R → cuarentena.

## 7. Tests

`tests/test_ledger_contract.py` (14 casos): fixture (counts/metrics/motivos/ids), determinismo,
el ledger no escribe trackers, snapshot == actual, USDBRL calc, duplicada_0R, y adversariales:
duplicado exacto (regla 3), stop_invalido LONG+SHORT (regla 4), sin_cierre (regla 7),
CERRADA_BOS no al detectar → `ContractError`, y `stop_actual` peor sin cuarentena (XRP, regla 4b).