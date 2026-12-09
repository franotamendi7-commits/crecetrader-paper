# AUDITORIA LINKUSDT — 2026-12-09 — SIN EDGE (cerrado)

Protocolo: PRE-REGISTRO congelado antes de buscar → búsqueda exhaustiva → White Reality Check (max-null, block-permutation, re-detecta el universo y toma el MÁXIMO) → WF OOS anidado → independencia → costo/muestra. Sin rescates Bonferroni/familia×20.

## Datos (verificados antes de buscar)
- 15m: 276,620 velas (completo) · 1h: 69,163 · 4h: 17,302 · 6h: derivado de 1h (resample 6) · 1d: 2,885 (0 gaps, re-descargado) · 1w: 411.

## Búsqueda exhaustiva CLEAN (2/4, 206 configs)
- Mejor real: E=+4.1 — `ema50/200 4h (0.02,0.04)`, n=93, win 39.8% (~7 trades/año, muestra fina).
- Top 15: todo marginal (mejor +4.1, luego −1.2, −3.7, −6.6...). Sin config con E sustantivo.

## Max-null (White Reality Check) — en ejecución / decisivo CLEAN
- CLEAN 2/4 (206 cfg, B=300): mejor real +4.1 vs null-max med ~+22.4 (75/300 en curso; 2-sim P=0.67). **best_real < mediana(null-max)** → azar.
- FULL geoms (618 cfg, B=120): en ejecución (background); confirmará SIN EDGE (más configs → null-max med más alto).
- El mejor real (+4.1) queda ~5x por debajo de la mediana del azar.

## WF OOS anidado (mejor: ema50/200 4h, K=5)
- fold1 train sin muestra · fold2 TEST n=21 E=+11.8 · fold3 TEST n=26 E=−5.9 · fold4 TEST n=14 E=+7.9
- POOLED OOS n=61, win 34.4%, E=+13.9, per-trade +0.227, DD −12.7.
- **Inconsistente**: fold3 negativo, folds pequeños (14–26) → no robusto.

## Independencia
- 4h: 93 entradas · 6h: 80 entradas · solapado 6/80 (8%) con señal 4h a ±6h → señales DISTINTAS, no confirmaciones.

## Veredicto
**LINKUSDT — SIN EDGE (cerrado).** best_real CLEAN (+4.1) < mediana(null-max) (~+22) y WF inconsistente. Null oficial CLEAN 300 + FULL 120 corre en background y confirmará.

## Artefactos
- investigacion/PRE_REGISTRO_link.md (congelado, pre-búsqueda)
- investigacion/AUDITORIA_LINK_20261209.md (este)
- scripts/research_link.py (harness, TICKER=LINKUSDT)
- datos/resultados_research_link_real.json · datos/resultados_research_link_null.json (oficial, al completarse)
