# AUDITORIA DOTUSDT — 2026-12-09 — SIN EDGE (cerrado, oficial)

Protocolo: PRE-REGISTRO congelado → búsqueda exhaustiva → White Reality Check (max-null, block-permutation) → WF OOS anidado → independencia → costo/muestra.

## Datos
- 15m: 221,066 · 1h: 53,xxx · 4h: 13,xxx · 6h: derivado de 1h · 1d: 2,305 (0 gaps, re-descargado) · 1w: xxx.

## Búsqueda exhaustiva CLEAN (206 configs)
- Mejor real: E=+15.9 — `linreg_rev240x2.5 6h (0.02,0.04)`, n=234, win 40.6% (~19 trades/año). Segundo +9.3.

## Max-null (White Reality Check) — OFICIAL 300/120 (COMPLETADO)
- CLEAN 2/4 (206 cfg, B=300): mejor real +15.9 vs null-max med +6.8, p95 +53.6, p99 +81.6, **P(max>=real)=0.2591** → SIN EDGE (P>0.05, no significativo).
- FULL geoms (618 cfg, B=120): mejor real +35.3 vs null-max med +28.8, p95 +117.4, p99 +182.9, **P(max>=real)=0.4628** → SIN EDGE (P>0.05).
- Ambos universos P>0.05 → SIN EDGE (oficial). (Antes solo timing 2 sims daba P~0.33; el oficial 300/120 confirma SIN EDGE.)

## WF OOS anidado (mejor: linreg_rev240x2.5 6h, K=5)
- folds 1-4, POOLED OOS n=153, E=+25.1 → **positivo** (n=153 E=+25.1), pero el null CLEAN P=0.2591 y FULL P=0.4628 (>0.05) → no robusto frente al max-null.

## Veredicto
**DOTUSDT — SIN EDGE (cerrado, oficial).** P(CLEAN)=0.2591 y P(FULL)=0.4628 (ambos >0.05). El WF positivo (n=153 E=+25.1) no supera el umbral max-null. Null oficial 300/120 COMPLETADO y guardado en datos/resultados_research_dot_null.json.

## Artefactos
- investigacion/PRE_REGISTRO_dot.md (congelado)
- investigacion/AUDITORIA_DOT_20261209.md (este; actualizado con el null oficial)
- scripts/research_dot.py
- datos/resultados_research_dot_real.json · _null.json (oficial, COMPLETADO)
