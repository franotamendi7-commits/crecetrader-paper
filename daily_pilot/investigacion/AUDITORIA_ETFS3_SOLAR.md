# AUDITORÍA — Backtest ETFs tanda 3 (Solar, 29/11/2026)

**Artefactos auditados:** `resultados_etfs3.jsonl` (44 filas) + `test_etfs3.log` + 11 velas `_4h.json`.
**Veredicto:** NO CONFIABLE para agregar pares a cartera. Tiene un bug P0 en el criterio de aceptación.

## Hallazgo P0 — "VALIDAR" sin operaciones en test

El log marca `-> VALIDAR` cuando `p=0.000` y `test=0.000`, pero **`test.n=0`** en 13 de los 21 VALIDAR. El `0.000` es un valor por defecto del dict, **no un resultado del walk-forward**. Un par con cero operaciones en el set de validación no puede validarse.

```
VALIDAR totales         : 21
  con test.n > 0        : 8   (reales)
  con test.n = 0 (FALSO): 13  ← bug
DESCARTAR               : 3  (OIH bos/pullback, SIL bos — p=1.0, correcto)
MUESTRA_CORTA (n=0)     : 20 (reversion/scalein en 4h no disparan — correcto)
```

## Los 8 con test real

| Par | Estrategia | real | test.E | test.n | p | Dictamen |
|---|---|---:|---:|---:|---:|---|
| SHY | reversion | +1.234 | **+0.838** | 72 | 0.0 | ✅ PASA |
| SPY | reversion | +3.221 | **+0.371** | 8 | 0.0 | ⚠️ PASA pero n=8 (frágil) |
| METV | pullback | +0.013 | −0.769 | 13 | 0.0 | ❌ DECAY |
| QQQ | pullback | −0.036 | −0.625 | 8 | 0.0 | ❌ DECAY |
| ROBO | pullback | +0.154 | −1.000 | 2 | 0.0 | ❌ DECAY + n=2 |
| SCHD | pullback | +0.396 | −0.750 | 4 | 0.0 | ❌ DECAY |
| SIL | pullback | +0.588 | −1.000 | 1 | 0.0 | ❌ DECAY + n=1 |
| SPY | pullback | −0.263 | −1.000 | 18 | 0.0 | ❌ DECAY |

**Solo SHY reversion (test.n=72, E=+0.838) y SPY reversion (test.n=8, E=+0.371) tienen test positivo real.** El resto confirma exactamente lo que vos sospechabas: decay en muestra fuera de muestra.

## Criterio que faltaba (confirmado)

Agregar al gate de aceptación:
```
test.n >= 20  AND  test.E > 0  AND  p < 0.05
```
Con ese filtro: **SHY reversion PASA**, SPY reversion queda en reserva (n=8 < 20), los 6 pullbacks se descartan. Coincide con tu regla propuesta ("solo admitir pullback si test ≥ 0") pero más estricta.

## Notas menores

- `reversion`/`scalein` con `n=0` en 4h no es "nada": esos detectores están calibrados a 1h. Parámetro pendiente, no descuento de estrategia.
- Solo 4h por rate-limit de Yahoo a 730d en 1h → el multi-tiempo de la cartera mixta no se puede replicar acá. Documentar, no ocultar.
- SLV NO fue descargada en esta tanda (estaba en el listado original del 26/11, donde sí se probó: `SLV bos` VALIDAR en la tanda 2). No hace falta rociarla; ya tiene veredicto previo.

## Consecuencia

No agregar ningún ETF de esta tanda a la cartera todavía. Corregir el gate y re-evaluar SHY reversion con doble verificación (semillas distintas + 1h si se puede bajar) antes de incorporar.
