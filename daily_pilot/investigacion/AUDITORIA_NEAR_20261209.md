# AUDITORIA NEARUSDT — 2026-12-09 — SIN EDGE (cerrado, oficial)

Protocolo: PRE-REGISTRO congelado → búsqueda exhaustiva → White Reality Check (max-null, block-permutation) → WF OOS anidado → independencia → costo/muestra.

## Datos
- 15m: 215,668 · 1h: 53,921 · 4h: 13,486 · 6h: derivado de 1h · 1d: 2,248 (0 gaps, re-descargado) · 1w: 320.

## Búsqueda exhaustiva CLEAN (206 configs)
- Mejor real: E=+23.4 — `reg_mom20>0.03 1h (0.02,0.04)`, n=313, win 42.2% (~24 trades/año).

## Max-null (White Reality Check) — OFICIAL 300/120 (COMPLETADO)
- CLEAN 2/4 (206 cfg, B=300): mejor real +23.4 vs null-max med +6.1, p95 +71.5, p99 +90.8, **P(max>=real)=0.2724** → SIN EDGE (P>0.05, no significativo). (Timing 2 sims daba P=0.33/med ~2.1; el oficial 300/120 da med 6.1, P=0.2724 — ambos SIN EDGE.)
- FULL geoms (618 cfg, B=120): mejor real +69.2 vs null-max med +59.5, p95 +169.6, p99 +221.2, **P(max>=real)=0.4545** → SIN EDGE (P>0.05).
- Ambos universos P>0.05 → SIN EDGE (oficial). Null oficial guardado en datos/resultados_research_near_null.json.

## WF OOS anidado (mejor: reg_mom20>0.03 1h, K=5)
- fold1 train sin muestra · fold2 TEST 0 trades · fold3 TEST n=61 E=+29.9 · fold4 TEST n=78 E=-9.7
- POOLED OOS n=139, win 32.4%, E=+20.1 → **positivo chico/mixto** (fold2 0 trades) → no robusto.

## Veredicto
**NEARUSDT — SIN EDGE (cerrado, oficial).** P(CLEAN)=0.2724 y P(FULL)=0.4545 (ambos >0.05). WF chico/mixto (n=139 E=+20.1). Null oficial 300/120 COMPLETADO y guardado.

## Artefactos
- investigacion/PRE_REGISTRO_near.md (congelado)
- investigacion/AUDITORIA_NEAR_20261209.md (este; actualizado con el null oficial)
- scripts/research_near.py
- datos/resultados_research_near_real.json · _null.json (oficial, COMPLETADO)
