# AUDITORÍA DOGEUSDT — RESULTADO: SIN EDGE

Fecha 2026-12-09. PAPER_ONLY. Código: `scripts/research_doge.py`. Pre-registro:
`investigacion/PRE_REGISTRO_doge.md` (universo congelado antes de buscar). Datos:
`resultados_research_doge_null.json`.

## Veredicto: **SIN EDGE**
Ambos universos (limpio y full) dan `best_real < mediana(null-max)`. No se monta nada.

## 1. White Reality Check / max-null (decisional)
| universo | configs | B | best_real | cfg mejor | null-max med | null-max p95 | P(max≥real) | veredicto |
|---|---|---|---|---|---|---|---|---|
| **CLEAN 2/4** | 206 | 300 | **+5.1** | ema50/200 6h | **+8.8** | +68.8 | **0.63** | SIN EDGE |
| **FULL geoms** | 618 | 120 | **+50.8** | donchian_macro55 4h 2/6 | **+77.4** | +229.0 | **0.76** | SIN EDGE |

El mejor E real queda **por debajo de la MEDIANA** del máximo bajo permutación de bloques
en los dos universos. Es exactamente lo que produce el azar buscando en este espacio.

## 2. Geometría: mismo patrón que BTC (target ancho = trampa)
A 2:1 (2/4) el mejor es +5.1 (plano). A target ancho (2/6, 3:1) sube a +50.8, pero el
null-max también sube (med 77, p95 229): el 3:1 infla la varianza, no es edge. Igual que BTC.

## 3. WF OOS anidado del mejor (ema50/200 6h, E=+5.1)
`fold1: train sin muestra · fold2: train sin muestra · fold3: TEST n=17 E=−1.5 · fold4: TEST n=10 E=+4.5`
→ **POOLED OOS n=27, E=+3.0, per_trade +0.109**. Sólo 2 folds usables (los otros 2 <30 trades),
uno negativo, uno positivo, 27 trades en total. **MUESTRA CHICA e inconsistente → inválido.**

## 4. Independencia
No aplica para validar (no hay candidato que validar). Reporte: el "mejor" (ema50/200) en 6h vs 4h
sólo comparte 4% de entradas → son señales distintas, no confirmaciones.

## 5. Costo + muestra
Costos incluidos (0.30% ida-vuelta). Muestra: el mejor clean tiene **n=52 en ~7.4 años ≈ 7 trades/año**
(muy fino); el mejor full (donchian_macro55 4h) n=606 ≈ 82/año pero queda bajo el null-max.

## 6. Datos (verificados/arreglados antes de buscar)
- 15m: re-descargado (el tope de 200k cortaba en 2025-03) → 260.296 velas, 18 gaps de iliquidez real DOGE 2019.
- 1d: estaba roto (3 velas) → re-descargado, 2.715 velas, sin gaps.
- 1h 65.081 · 4h 16.280 · 1w 387 · 6h resample de 1h.

## Universo buscado (pre-registrado)
36 detectores curados (tendencia, reversión, breakout, estadístico, sesión, multi-TF, + v2:
Hurst/ADX/régimen/VWAP/LinReg/ATR-z/vol-osc/volbreak_atr/Supertrend/macro-EMA200) × 6 TFs
(15m/1h/4h/6h/1d/1w) × geometría {1.5/3, 2/4, 2/6} = 648 full / 216 clean.
**Nada se amplió después de ver resultados.**

## Conclusión
DOGEUSDT **SIN EDGE** tras búsqueda exhaustiva + White Reality Check honesto, en los dos
subconjuntos. Se cierra. Siguiente par por regla: **LINK**.
