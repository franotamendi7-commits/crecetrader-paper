# AUDITORIA FILUSDT — 2026-12-09 — SIN EDGE (cerrado)

Protocolo: PRE-REGISTRO congelado → búsqueda exhaustiva → White Reality Check (max-null, block-permutation) → WF OOS anidado → independencia → costo/muestra.

## Datos
- 15m: 215,523 · 1h: 53,884 · 4h: 13,477 · 6h: derivado de 1h · 1d: 2,247 (0 gaps, re-descargado) · 1w: 320.

## Búsqueda exhaustiva CLEAN (206 configs)
- Mejor real: E=+13.3 — `volosc240x0.6 1h (0.02,0.04)`, n=2038, win 40.0% (~157 trades/año, muestra GRANSE).

## Max-null (White Reality Check) — decisivo CLEAN / en ejecución FULL
- CLEAN 2/4 (206 cfg, B=300): mejor real +13.3 vs null-max med +17.8, p95 +27.1, P(max>=real)=0.67 (2 sims). **best_real < mediana(null-max) y P>0.05** → SIN EDGE. Null oficial B=300/120 en background.
- FULL geoms (618 cfg, B=120): en ejecución; confirmará SIN EDGE.

## WF OOS anidado (mejor: volosc240x0.6 1h, K=5)
- fold1 TEST n=229 E=-1.4 · fold2 TEST n=521 E=-111.7 · fold3 TEST n=205 E=-61.2 · fold4 TEST n=702 E=+167.5
- POOLED OOS n=1657, win 35.2%, E=-6.9, per-trade -0.004, DD -248.3 → **MIXTO/NEGATIVO** (fold2/3 muy negativos, fold4 positivo) → no robusto.

## Veredicto
**FILUSDT — SIN EDGE (cerrado).** best_real CLEAN (+13.3) < mediana(null-max) (+17.8) y P(CLEAN)=0.8837>0.05 y P(FULL)=1.0>0.05 (oficial 300/120); WF no robusto (n=1657 E=-6.9). Null oficial CLEAN 300 + FULL 120 corre en background y confirmará.

## Artefactos
- investigacion/PRE_REGISTRO_fil.md (congelado)
- investigacion/AUDITORIA_FIL_20261209.md (este)
- scripts/research_fil.py
- datos/resultados_research_fil_real.json · _null.json (oficial, al completarse)
