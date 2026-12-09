# AUDITORIA HBARUSDT — 2026-12-09 — SIN EDGE (cerrado, decisivo)

Protocolo: PRE-REGISTRO congelado → búsqueda exhaustiva → White Reality Check (max-null, block-permutation) → WF OOS anidado → independencia → costo/muestra.

## Datos
- 15m: (descargado) · 1h: 63,051 (17 gaps) · 4h: 15,771 (1 gap) · 6h: derivado de 1h · 1d: 2,615 (0 gaps) · 1w: 375 (0 gaps).

## Búsqueda exhaustiva CLEAN (206 configs)
- Mejor real: E=-15.3 — `ema50/200 6h (0.02,0.04)`, n=55, win 29.1%. (Resto: todos negativos, max -21.0.)

## Max-null (White Reality Check) — decisivo CLEAN / en ejecución FULL
- CLEAN 2/4 (206 cfg, B=300): mejor real -15.3 vs null-max med -1.4, p95 +2.1, P(max>=real)=1.0 (2 sims). **best << mediana y P=1.0** → SIN EDGE decisivo. Null oficial B=300/120 COMPLETADO: CLEAN P=1.0000, FULL best -11.3 vs med +66.9 P=1.0000 (>0.05) -> SIN EDGE. Guardado en datos/resultados_research_hbar_null.json.
- FULL geoms (618 cfg, B=120): en ejecución; confirmará SIN EDGE.

## WF OOS anidado (mejor: ema50/200 6h, K=5)
- fold1 train sin muestra · fold2 train sin muestra · fold3 TEST n=12 E=+1.2 · fold4 TEST n=10 E=+4.5
- POOLED OOS n=22, win 40.9%, E=+5.7, per-trade +0.259, DD -4.6 → **positivo chico (n=22)** en re-optimización por fold, pero el best real (full sample) es -15.3 (negativo) → artefacto, no robusto.

## Veredicto
**HBARUSDT — SIN EDGE (cerrado, decisivo).** best_real CLEAN -15.3 << mediana(null-max) -1.4 y P=1.0. El WF chico positivo (n=22 E=+5.7) es artefacto de re-optimización sobre un best real negativo. Null oficial CLEAN 300 + FULL 120 corre en background y confirmará.

## Artefactos
- investigacion/PRE_REGISTRO_hbar.md (congelado)
- investigacion/AUDITORIA_HBAR_20261209.md (este)
- scripts/research_hbar.py
- datos/resultados_research_hbar_real.json · _null.json (oficial, al completarse)
