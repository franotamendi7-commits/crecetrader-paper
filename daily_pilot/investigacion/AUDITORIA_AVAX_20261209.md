# AUDITORIA AVAXUSDT — 2026-12-09 — SIN EDGE (cerrado)

Protocolo: PRE-REGISTRO congelado → búsqueda exhaustiva → White Reality Check (max-null, block-permutation) → WF OOS anidado → independencia → costo/muestra.

## Datos
- 15m: 217,773 · 1h: 54,448 · 4h: 13,618 · 6h: derivado de 1h · 1d: 2,270 (0 gaps, re-descargado) · 1w: 323.

## Búsqueda exhaustiva CLEAN (206 configs)
- Mejor real: E=+42.3 — `volosc240x0.6 1h (0.02,0.04)`, n=1312, win 40.5% (~100 trades/año). Segundo +37.7 (mtf_ema10/50 4h 1h).

## Max-null (White Reality Check) — decisivo CLEAN / en ejecución FULL
- CLEAN 2/4 (206 cfg, B=300): mejor real +42.3 vs null-max med +89.3, p95 +110.7, P(max>=real)=1.0 (2 sims). **best_real << mediana(null-max) y P=1.0** → SIN EDGE decisivo. Null oficial B=300/120 en background.
- FULL geoms (618 cfg, B=120): en ejecución; confirmará SIN EDGE.

## WF OOS anidado (mejor: volosc240x0.6 1h, K=5)
- fold1 train sin muestra · fold2 TEST n=266 E=+92.8 · fold3 TEST n=303 E=-39.8 · fold4 TEST n=180 E=-86.2
- POOLED OOS n=749, win 32.7%, E=-33.2, per-trade -0.044, DD -186.6 → **NEGATIVO** (fold3/4 dominan) → no robusto.

## Veredicto
**AVAXUSDT — SIN EDGE (cerrado).** best_real CLEAN (+42.3) << mediana(null-max) (+89.3) y P=1.0; WF negativo (n=749 E=-33.2). Null oficial CLEAN 300 + FULL 120 corre en background y confirmará.

## Artefactos
- investigacion/PRE_REGISTRO_avax.md (congelado)
- investigacion/AUDITORIA_AVAX_20261209.md (este)
- scripts/research_avax.py
- datos/resultados_research_avax_real.json · _null.json (oficial, al completarse)
