# PRE-REGISTRO — INJUSDT (congelado ANTES de ver resultados)
Fecha: 2026-12-09. PAPER_ONLY. Este universo NO se cambia después de ver resultados.

Universo pre-registrado: 36 detectores curados (tendencia/reversión/breakout/estadístico/sesión/multi-TF + v2: Hurst/ADX/régimen/VWAP/LinReg/ATR-z/vol-osc/volbreak_atr/Supertrend/macro-EMA200) × 6 TFs (15m/1h/4h/6h/1d/1w) × geometría {1.5/3, 2/4, 2/6}.

White Reality Check (max-null, block-permutation, re-detecta el universo y toma el MÁXIMO):
- CLEAN 2/4 (decisional) y FULL geometrías. Reportá best_real, mediana(null-max), p95, P(max_null ≥ best_real) en ambos.
- Regla de cierre: si best_real < mediana(null-max) o P(max_null ≥ best_real) > 0.05 → **SIN EDGE** (cerrar y reportar). Sin Bonferroni simple ni familia×20.
- WF OOS anidado del mejor + independencia (por completitud). Costo 0.30% ida-vuelta. Muestra: si es fina (<20 trades/año), decilo.

Datos (verificar ANTES de buscar): 15m completo (tope 200k → re-descargar), 1d sin gaps (re-descargar si roto), 6h (deriva de 1h), 1h, 4h, 1w.

Artefactos: investigacion/AUDITORIA_INJ_20261209.md (después), scripts/research_inj.py, datos/resultados_research_inj_{real,null}.json.

Estado: pre-registro congelado (búsqueda pendiente). Se actualiza con el veredicto tras el max-null.
