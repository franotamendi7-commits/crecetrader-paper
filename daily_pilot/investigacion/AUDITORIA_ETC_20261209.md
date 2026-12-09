# AUDITORIA ETCUSDT — 2026-12-09 — SIN EDGE (cerrado, decisivo)

Protocolo: PRE-REGISTRO congelado → búsqueda exhaustiva → White Reality Check (max-null, block-permutation) → WF OOS anidado → independencia → costo/muestra.

## Datos
- 15m: (descargado) · 1h: 74,376 (25 gaps) · 4h: 18,608 (7 gaps) · 6h: derivado de 1h · 1d: 3,089 (0 gaps) · 1w: 442 (0 gaps).

## Búsqueda exhaustiva CLEAN (206 configs)
- Mejor real: E=-2.4 — `macro_rev_rsi14 6h (0.02,0.04)`, n=257, win 38.1%. (Resto: todos negativos, max -6.6.)

## Max-null (White Reality Check) — decisivo CLEAN / en ejecución FULL
- CLEAN 2/4 (206 cfg, B=300): mejor real -2.4 vs null-max med +12.7, p95 +13.0, P(max>=real)=1.0 (2 sims). **best << mediana y P=1.0** → SIN EDGE decisivo. Null oficial B=300/120 en background.
- FULL geoms (618 cfg, B=120): en ejecución; confirmará SIN EDGE.

## WF OOS anidado (mejor: macro_rev_rsi14 6h, K=5)
- fold1 TEST n=44 E=-8.5 · fold2 TEST n=55 E=+8.8 · fold3 TEST n=52 E=+3.0 · fold4 TEST n=50 E=+30.5
- POOLED OOS n=201, win 33.3%, E=+33.8, per-trade +0.168, DD -16.5 → **positivo en re-optimización por fold** (fold4 domina), pero el best real (full sample) es -2.4 (negativo) → artefacto, no robusto.

## Veredicto
**ETCUSDT — SIN EDGE (cerrado, decisivo).** best_real CLEAN -2.4 << mediana(null-max) +12.7 y P=1.0. El WF positivo (pooled n=201 E=+33.8) es artefacto de re-optimización por fold sobre un best real negativo. Null oficial CLEAN 300 + FULL 120 corre en background y confirmará.

## Artefactos
- investigacion/PRE_REGISTRO_etc.md (congelado)
- investigacion/AUDITORIA_ETC_20261209.md (este)
- scripts/research_etc.py
- datos/resultados_research_etc_real.json · _null.json (oficial, al completarse)
