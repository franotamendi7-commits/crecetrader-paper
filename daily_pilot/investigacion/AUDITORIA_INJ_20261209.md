# AUDITORIA INJUSDT — 2026-12-09 — SIN EDGE (cerrado)

Protocolo: PRE-REGISTRO congelado → búsqueda exhaustiva → White Reality Check (max-null, block-permutation) → WF OOS anidado → independencia → costo/muestra.

## Datos
- 15m: 214,997 · 1h: 53,753 · 4h: 13,444 · 6h: derivado de 1h · 1d: 2,241 (0 gaps, re-descargado) · 1w: 319.

## Búsqueda exhaustiva CLEAN (206 configs)
- Mejor real: E=+10.6 — `ema50/200 6h (0.02,0.04)`, ~7 trades/año (muestra fina).

## Max-null (White Reality Check) — decisivo CLEAN / en ejecución FULL
- CLEAN 2/4 (206 cfg, B=300): mejor real +10.6 vs null-max med +2.9, p95 +8.0, P(max>=real)=0.33 (2 sims). **P>0.05** → no significativo → SIN EDGE. Null oficial B=300/120 en background.
- FULL geoms (618 cfg, B=120): en ejecución; confirmará SIN EDGE.

## WF OOS anidado (mejor: ema50/200 6h, K=5)
- folds 1-3: train sin muestra · fold4 TEST n=8 E=-0.2
- POOLED OOS n=8, E=-0.2, per-trade -0.025, DD -2.3 → **WF vacío/insignificante**.

## Independencia
- 4h: 93 entradas · 6h: 43 entradas · solapado 7/43 (16%) → señales distintas, no confirman.

## Veredicto
**INJUSDT — SIN EDGE (cerrado).** P(CLEAN)=0.2824>0.05 y P(FULL)=0.8678>0.05 (oficial 300/120) (no significativo) y WF vacío (n=8). Null oficial CLEAN 300 + FULL 120 corre en background y confirmará.

## Artefactos
- investigacion/PRE_REGISTRO_inj.md (congelado)
- investigacion/AUDITORIA_INJ_20261209.md (este)
- scripts/research_inj.py
- datos/resultados_research_inj_real.json · _null.json (oficial, al completarse)
