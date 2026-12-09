# PRE-REGISTRO — DOGEUSDT (congelado ANTES de ver resultados)

> Fecha: 2026-12-09. PAPER_ONLY. Este universo NO se cambia después de ver resultados.
> **ESTADO: CERRADO — SIN EDGE.** Ver `investigacion/AUDITORIA_DOGE_20261209.md`.
> `best_real` (clean +5.1 / full +50.8) < `mediana(null-max)` (+8.8 / +77.4) en ambos universos.
> Regla de cierre: si `best_real < mediana(null-max)` o `P(max_null ≥ best_real) > 0.05`
> → **SIN EDGE**, se cierra y se reporta. Sin rescates tipo Bonferroni/familia×20.

## Datos (verificados antes de buscar)
| TF | velas | rango | nota |
|---|---|---|---|
| 15m | 260.296 | 2019-07-05 → 2026-12-09 | 18 gaps de iliquidez real DOGE 2019 (incluido, documentado) |
| 1h | 65.081 | 2019-07-05 → 2026-12-09 | ok |
| 4h | 16.280 | 2019-07-05 → 2026-12-09 | ok |
| 6h | resample de 1h (6 velas) | idem | determinista |
| 1d | 2.715 | 2019-07-05 → 2026-12-09 | re-descargado, sin gaps |
| 1w | 387 | 2019-07-01 → 2026-11-23 | ok |

## Universo de configs (CONGELADO)
Selección **curada** de 36 detectores que cubre todas las familias (pre-elegidos ANTES de ver
resultados, no cherry-pick post-hoc). Fuente: `research_btc.make_detectors()` (v1) y
`research_btc_v2.make_detectors_v2()` (v2).

- **Tendencia (6):** ema10/50 · ema50/200 · macd12/26/9 · mom20>0.05 · slope50>0.0003 · emaslope100
- **Reversión (5):** rsi14@30/70 · rsi2@10/90 · zscore20>2.0 · boll20x2.0 · dma20x2.0
- **Breakout (4):** donchian20 · donchian55 · atr20x2.0 · volbreak20
- **Estadístico (2):** er20>0.5 · rev3
- **Sesión (2):** dow1 · hour12-18
- **Multi-TF (2):** mtf_ema10/50_4h · mtf_donchian20_4h  *(sólo se corren en 1h, el TF inferior)*
- **v2 avanzados (15):** hurst_mom20>0.03_w300 · hurst_rev_rsi14 · adx_trend_ema10/50_a25.0 ·
  adx_mr_rsi14_a20.0 · reg_mom20>0.03 · reg_mr_rsi14 · vwap_rev240x2.0 · linreg_rev240x2.5 ·
  atrz_rev240x2.0 · volosc240x0.6 · volbreak_atr120 · supertrend10x3.0 · macro_mom50>0.08 ·
  macro_rev_rsi14 · donchian_macro55

**TFs:** 15m · 1h · 4h · 6h · 1d · 1w (6). **Geometría stop/target:** (1.5%/3%), (2%/4%), (2%/6%).

- **Universo FULL** = 36 × 6 TF × 3 geom = **648 configs** (2 multi-TF sólo en 1h → 632).
- **Subconjunto LIMPIO** = geometría **(2%/4%) sólo** = 36 × 6 TF = **216 configs** (2 multi-TF en 1h → 212).
  *La decisión usa el subconjunto limpio (2/4) para evitar la trampa de varianza que el 3:1
  probó en BTC; el FULL se reporta como sensibilidad.*

## Protocolo de ejecución (fijo)
- Señal conocida en vela t → entrada en **open de t+1**. Stop/target/horizonte 30 velas.
  Si una vela toca stop y target: stop primero (pesimista). Sin look-ahead.
- Costos: **0.10%/lado + 0.05%/lado slippage = 0.30% ida-vuelta** (en R = 0.30%/stop).
- Tamaño fijo por riesgo (1R = stop). Dirección long+short.
- n ≥ 30 por config; si no → MUESTRA_CHICA (no se declara).

## Validación HONESTA (obligatoria, todas)
1. **White Reality Check / max-null:** permutación de bloques (L ≈ 1 mes; 15m=2880, 1h=720,
   4h=180, 6h=120, 1d=30, 1w=4), **re-detectando+re-simulando** el universo completo en cada
   simulación, y tomando el **MÁXIMO E entre todas las configs** por simulación. B ≥ 500 (limpio),
   B ≥ 300 (FULL). Se reporta `best_real`, `mediana(null-max)`, `p95(null-max)`,
   `P(max_null ≥ best_real)`. **NO** Bonferroni, **NO** familia×20.
2. **WF OOS anidado:** 5 folds cronológicos; en cada fold la spec (lookback + geometría) se elige
   SÓLO en el train, se CONGELA y se aplica al test held-out. Fuga = inválido.
3. **Independencia:** reportar solapamiento (Jaccard de entradas) entre 6h y 4h, y entre lookbacks
   parientes. Si los "confirmatorios" son el mismo test → se declara.
4. **Costo + muestra:** E neto con 0.30% ida-vuelta, repetido a 2× costo; trades/año.

## Criterio de veredicto
- **EDGE:** `best_real > p95(null-max)` **y** `P<0.05` **y** WF anidado con todos los folds ≥0
  **y** independencia confirmada **y** sobrevive 2× costo. → congelar spec, proponer forward PAPER_ONLY.
- **SIN EDGE:** `best_real < mediana(null-max)` **o** `P>0.05` **o** fuga en WF **o** no independiente
  **o** muere a 2× costo. → cerrar y reportar el número.
