# Auditoría final del día — C01 (gate corrección) + dashboard

Fecha: 2026-12-06 · Rama `crecetrader-limpio` · PAPER_ONLY · read-only (no push, no commit)

## Resumen ejecutivo

El gate D (b595df6a) está **correcto** y lo verifiqué con harness sobre el módulo real. El dashboard
(v6 + panel_pro) compila y muestra Tipo/badge sin romper nada. Los 67 derivados son seguros (velas solo
agregan, no borran). **Dos discrepancias** contra el prompt: (1) el journal vivo tiene **0 correcciones**
y ningún campo `tipo_operacion` (los 509 ops son `None`), no "17 correcciones"; (2) hay **5 commits** hoy,
no 3. El backtest (383/381/23.51R, SHY 194→60) **no es reproducible**: no hay script ni salida en el repo.

---

## 1 · Commit b595df6a (gate D) — OK

Verificado con harness importando `tracker_paper.actualizar` real sobre copias en `/tmp` (nunca el repo vivo).

| Caso | Resultado | Esperado |
|---|---|---|
| M: corrección + SHORT_VALIDADAS | `LONG@1.5%/correccion` + `SHORT@1.5%/correccion` | ✅ ambos, 1.5% |
| sin velas 1w (fallback) | `LONG@0.35%/long` + `SHORT@0.35%/short` | ✅ base, sin corrección |
| K: corrección fuerte (D bajista) | LONG corrección 1.5% | ✅ (test 10/10) |

- El cambio `RIESGO_USD` → `CAPITAL * _pct` en el loop SHORT es **no-op**: `RIESGO_USD = round(CAPITAL * EV.RIESGO_PCT, 2)` (línea 42), idéntico para shorts normales.
- El set `correccion` se keyea por `_par`/`par`, las mismas claves de `datos` (líneas 274 y 296). Sin desalineación.
- Edge SHY: teóricamente podría marcarse corrección (1.5% en vez de `RIESGO_SHY`) si su W fuera direccional y D corrigiera, pero SHY es estrategia de rango → W=rango → `no_operar` → `any`, nunca `correccion`. No es un riesgo real.

**Riesgo: bajo.**

## 2 · test_c01_correccion — OK con un hueco

Cubre K (corrección fuerte → LONG), B (long puro 0.35%), G (short puro 0.35%). 10/10.

Hueco (no es bug, es cobertura):
- **No cubre el caso M** (corrección **con** SHORT_VALIDADAS → long **y** short). Lo verifiqué yo a mano y funciona, pero el test no lo fija.
- `series()` solo genera `alcista`/`bajista`/rango (el `else` cae en rango). No puede producir un régimen `correccion`, así que el caso literal "W alcista + D correccion" (docstring `jerarquia.py:9`) **no se ejercita**; solo se prueba "D bajista" (corrección fuerte). Ambas rutas pasan por el mismo `determinar()['direccion']=='correccion'`, así que la lógica es idéntica — pero el test no lo demuestra.

**Riesgo: bajo.** Recomendación: agregar el caso M y un generador de serie `correccion` (zigzag con retroceso más profundo) en otra pasada.

## 3 · Dashboard (v6 + panel_pro) — OK

- `panel_pro.py`: columna `Tipo` en la tabla + `Tipo` en el detalle del modal. Compila limpio.
- `generar_dashboard_v6.py`: `Tipo` en el modal + badge `CORRECCIÓN 1.5%` en la tarjeta. Compila limpio.
- El `IndentationError` en `dash_refresh.err` es **residual** (estado viejo, antes de 2247a3e3). El archivo actual en la línea 212 está bien indentado y `py_compile` pasa.

**Riesgo: bajo.** Sin refactors innecesarios.

## 4 · 67 derivados — seguros

- Velas (62): solo **agregan** velas nuevas (ej. `ARBUSDT_4h.json` +2 velas, ts 1796558400000 y 1796572800000). No borran histórico.
- `tracker_bos.json` / `tracker_scalein.json`: solo cambia `generado`/`actualizado` (timestamp). Sin cambios de contenido.
- `tracker_paper.json`: 509 ops, **0 correcciones**, ningún campo `tipo_operacion` (los 509 son `None`).

**Riesgo: bajo.** Nada no intencionado.

## 5 · Backtest — NO REPRODUCIBLE

- Los números `383/17 corr/23.51R vs 381/0/0` y `SHY replay 194→60` **no están en ningún archivo del repo**. Busqué en `investigacion/` y scripts de backtest: no hay script ni salida que los produzca.
- El "17 correcciones" **no está en el journal vivo**: `tracker_paper.json` tiene 0 correcciones y ningún `tipo_operacion`. Es esperable — el gate D solo escribe `tipo_operacion` para operaciones **nuevas** (`o is None`), y las 509 existentes son anteriores al commit D. Las 17 correcciones estaban en una **copia de backtest**, no en el journal.
- No puedo confirmar ni refutar el "-126 (SHY 194→60) es base y no del punto D" sin el artefacto del backtest.

**Riesgo: medio** (no por un bug, sino porque la afirmación del prompt no se puede auditar: el artefacto no está en el repo).

## 6 · Commits — 5, no 3

`git log --since 2026-12-06`:

```
2247a3e3 C01 dashboard: mostrar tipo_operacion y badge CORRECCIÓN 1.5%
41e8d984 C01 test: correccion -> LONG con 1.5% y stop propio
b595df6a C01 gate: correccion = tipo de operacion propio (opcion D)
52448ba6 feat(video): estado diario del pipeline (datos + dashboard)
4e8a81bc C01 gate: correccion no se emite (opcion C)
```

El prompt dice "3 commits" refiriéndose al trabajo D, pero la rama está **ahead 5**, no 3. Los dos extra:
- `4e8a81bc` = opción C (la que después se reemplazó por D). Queda en el historial; no es un problema, pero conviene saber que C y D conviven en el log.
- `52448ba6` = pipeline de video, ajeno al C01.

Nada de esto requiere commitear de más. Los 67 derivados son exactamente eso (derivados) y no van al commit.

---

## Veredicto por punto

| # | Punto | Veredicto | Riesgo |
|---|---|---|---|
| 1 | b595df6a correcto | **OK** | bajo |
| 2 | test cubre K/B/G | **OK con hueco** (falta M y régimen `correccion`) | bajo |
| 3 | dashboard Tipo/badge | **OK** | bajo |
| 4 | 67 derivados seguros | **OK** | bajo |
| 5 | backtest correcto | **NO REPRODUCIBLE** (sin artefacto en repo) | medio |
| 6 | commits | **5, no 3** (ahead 5) | bajo |

## Recomendaciones

1. **No hay nada crítico que arreglar.** El gate D y el dashboard están bien.
2. **Backtest**: si querés que el número 383/17/23.51R sea auditable, guardá el script y la salida en `investigacion/`. Hoy no se puede verificar.
3. **Test**: en otra pasada, agregar el caso M (corrección + SHORT_VALIDADAS) y un generador de serie `correccion`.
4. **Journal**: el `tipo_operacion` solo aparece en ops nuevas. Si querés que las 509 existentes lo tengan, es un backfill aparte (no lo hagas sin decidirlo: toca el replay).

## Detenido

Nada requiere tu decisión urgente. Los dos puntos que quedan abiertos (backtest no auditable, hueco de test) son para otra pasada, no bloquean.
