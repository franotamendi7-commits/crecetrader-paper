# AUDITORIA AVAXUSDT — 2026-12-09 — SIN EDGE (cerrado, oficial)

Protocolo: PRE-REGISTRO congelado → búsqueda exhaustiva → White Reality Check (max-null, block-permutation) → WF OOS anidado → independencia → costo/muestra.

## Datos
- 15m: 217,773 · 1h: 54,448 · 4h: 13,618 · 6h: derivado de 1h · 1d: 2,270 (0 gaps, re-descargado) · 1w: 323.

## Búsqueda exhaustiva CLEAN (206 configs)
- Mejor real: E=+42.3 — `volosc240x0.6 1h (0.02,0.04)`, n=1312, win 40.5% (~100 trades/año). Segundo +37.7 (mtf_ema10/50 4h 1h).

## Max-null (White Reality Check) — OFICIAL 300/120 (COMPLETADO)
- CLEAN 2/4 (206 cfg, B=300): mejor real +42.3 vs null-max med +41.7, p95 +161.7, p99 +207.5, **P(max>=real)=0.4917** → SIN EDGE (P>0.05, no significativo). (Timing 2 sims daba P=1.0/med ~89; el oficial 300/120 da med 41.7, P=0.4917 — ambos SIN EDGE.)
- FULL geoms (618 cfg, B=120): mejor real +111.3 vs null-max med +106.5, p95 +281.8, p99 +315.7, **P(max>=real)=0.4711** → SIN EDGE (P>0.05).
- Ambos universos P>0.05 → SIN EDGE (oficial). Null oficial guardado en datos/resultados_research_avax_null.json.

## WF OOS anidado (mejor: volosc240x0.6 1h, K=5)
- fold1 train sin muestra · fold2 TEST n=266 E=+92.8 · fold3 TEST n=303 E=-39.8 · fold4 TEST n=180 E=-86.2
- POOLED OOS n=749, win 32.7%, E=-33.2 → **NEGATIVO** (fold3/4 dominan) → no robusto.

## Veredicto
**AVAXUSDT — SIN EDGE (cerrado, oficial).** P(CLEAN)=0.4917 y P(FULL)=0.4711 (ambos >0.05). WF negativo (n=749 E=-33.2). Null oficial 300/120 COMPLETADO y guardado.

## Artefactos
- investigacion/PRE_REGISTRO_avax.md (congelado)
- investigacion/AUDITORIA_AVAX_20261209.md (este; actualizado con el null oficial)
- scripts/research_avax.py
- datos/resultados_research_avax_real.json · _null.json (oficial, COMPLETADO)
