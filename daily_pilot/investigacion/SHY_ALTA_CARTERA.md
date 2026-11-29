# SHY reversion — alta a cartera (29/11/2026)

## Decisión

Francisco autorizó: **agregar SHY a cartera**. Autoría Hermes.

## Verificación crítica antes del alta

SHY se validó con `EF.detectar_rango(lookback=30, max_rango_pct=0.12,
tol=0.001, target_k=0.5, swing_n=3)` y salida **full** (todo a target o
todo a stop), **no** con la reversion `caida/rebote` de ARB/XRP ni con
la salida `half` del tracker paper.

Si se copiaba directo a `REVERSION` o se dejaba la salida `half`, el
forward no habría sido comparable al backtest. Se detectó y corrigió:

```
salida half → E journal 0.7062  (incorrecto)
salida full → E journal 1.2343  (igual al backtest, DIF 0.0)
```

## Cambios aplicados

```
estrategias_validadas.py : RANGO_SHY + RIESGO_SHY=0.02 + senales_rango()
tracker_paper.py         : despacho SHY, riesgo 2%, sizing, _replay(salida='full')
cartera_mixta.json       : SHY VALIDADA (n=194, E=1.234, 15/20 seeds, WF +0.838)
universo_profit.json     : SHY (23 pares)
tracker_paper.json       : 194ops SHY, todas replay, congelado=True, riesgo 2%
```

## Salidas reales

```
TRACKER PAPER · 481 operaciones · +194 nuevas / 469 actualizadas
SHY  n=194 cerradas=194 E=1.234 win=39.2 PF=3.03 DD=-28.0
idempotencia → +0 nuevas / 469 actualizadas
E journal 1.2343 == E backtest 1.2343  (DIF 0.0)
forward_n: paper 0 · bos 1 (DOGE inválida) · scalein 0
suite → 15 OK · 0 FALLO · FUENTES INTACTAS
```

## Condición de monitoreo

El split 80/20 del WF dio `test.E=+0.1453` (positivo pero débil).
Si el forward real se deteriora en ese rango, salir de la estrategia.

PAPER_ONLY intacto.
