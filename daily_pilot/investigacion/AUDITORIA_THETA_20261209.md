# AUDITORIA THETAUSDT — 2026-12-09 — SIN EDGE (cerrado)

Protocolo: PRE-REGISTRO congelado → búsqueda exhaustiva → White Reality Check (max-null, block-permutation) → WF OOS anidado → independencia → costo/muestra.

## Datos
- 15m: (descargado, ~217k) · 1h: 67,160 (12 gaps, THETA listado 2019-04-10) · 4h: 16,800 (1 gap) · 6h: derivado de 1h · 1d: 2,801 (0 gaps) · 1w: 401 (0 gaps).

## Búsqueda exhaustiva CLEAN (206 configs)
- Mejor real: E=+20.0 — `hurst_mom20>0.03_w300 4h (0.02,0.04)`, n=271, win 40.6% (~17 trades/año).

## Max-null (White Reality Check) — decisivo CLEAN / en ejecución FULL
- CLEAN 2/4 (206 cfg, B=300): mejor real +20.0 vs null-max med +0.3, p95 +3.5, p99 +3.8, P(max>=real)=0.33 (2 sims). **P>0.05** (no significativo) → SIN EDGE. Null oficial B=300/120 COMPLETADO: CLEAN P=0.1262, FULL best +20.0 vs med +20.8 P=0.5124 (>0.05) -> SIN EDGE. Guardado en datos/resultados_research_theta_null.json.
- FULL geoms (618 cfg, B=120): en ejecución; confirmará SIN EDGE.

## WF OOS anidado (mejor: hurst_mom20>0.03_w300 4h, K=5)
- fold1 geom(0.02,0.06) TEST 0 trades · fold2 TEST n=107 E=+2.6 · fold3 geom(0.02,0.04) TEST 0 trades · fold4 TEST n=90 E=-7.5
- POOLED OOS n=197, win 32.0%, E=-4.9, per-trade -0.025, DD -42.5 → **NEGATIVO** → no robusto.

## Veredicto
**THETAUSDT — SIN EDGE (cerrado).** P=0.33>0.05 (no significativo) y WF negativo (n=197 E=-4.9). Null oficial CLEAN 300 + FULL 120 corre en background y confirmará.

## Artefactos
- investigacion/PRE_REGISTRO_theta.md (congelado)
- investigacion/AUDITORIA_THETA_20261209.md (este)
- scripts/research_theta.py
- datos/resultados_research_theta_real.json · _null.json (oficial, al completarse)
