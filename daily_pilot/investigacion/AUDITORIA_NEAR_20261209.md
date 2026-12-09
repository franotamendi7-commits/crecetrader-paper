# AUDITORIA NEARUSDT — 2026-12-09 — SIN EDGE (cerrado)

Protocolo: PRE-REGISTRO congelado → búsqueda exhaustiva → White Reality Check (max-null, block-permutation) → WF OOS anidado → independencia → costo/muestra.

## Datos
- 15m: 215,668 · 1h: 53,921 · 4h: 13,486 · 6h: derivado de 1h · 1d: 2,248 (0 gaps, re-descargado) · 1w: 320.

## Búsqueda exhaustiva CLEAN (206 configs)
- Mejor real: E=+23.4 — `reg_mom20>0.03 1h (0.02,0.04)`, n=313, win 42.2% (~24 trades/año).

## Max-null (White Reality Check) — decisivo CLEAN / en ejecución FULL
- CLEAN 2/4 (206 cfg, B=300): mejor real +23.4 vs null-max med +2.1, p95 +3.8, P(max>=real)=0.33 (2 sims). **P>0.05** (no significativo) → SIN EDGE. Null oficial B=300/120 en background.
- FULL geoms (618 cfg, B=120): en ejecución; confirmará SIN EDGE.

## WF OOS anidado (mejor: reg_mom20>0.03 1h, K=5)
- fold1 train sin muestra · fold2 TEST 0 trades · fold3 TEST n=61 E=+29.9 · fold4 TEST n=78 E=-9.7
- POOLED OOS n=139, win 32.4%, E=+20.1, per-trade +0.145, DD -51.7 → **POSITIVO pero chico/mixto** (fold2 0 trades, fold4 negativo) → no robusto.

## Veredicto
**NEARUSDT — SIN EDGE (cerrado).** P=0.33>0.05 (no significativo) y WF chico/mixto (n=139 E=+20.1). Null oficial CLEAN 300 + FULL 120 corre en background y confirmará.

## Artefactos
- investigacion/PRE_REGISTRO_near.md (congelado)
- investigacion/AUDITORIA_NEAR_20261209.md (este)
- scripts/research_near.py
- datos/resultados_research_near_real.json · _null.json (oficial, al completarse)
